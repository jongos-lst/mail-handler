"""Regression test for pipeline dedup against ClassifiedEmail.

Bug observed live: emails that had already been classified were being
processed again on every run. Root cause was that pipeline relied
solely on `gmail.mark_as_read()` to keep them out of the next
`is:unread` fetch — and that call is best-effort (Gmail throttle, scope
lapse, manual re-mark). One mark failure caused permanent re-billing of
the LLM and duplicate sheet rows.

The fix: dedup against ClassifiedEmail (per user) before processing,
and retry mark-as-read for the skipped ones so the next fetch is clean.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

from api.db.base import Base
from api.db.models import ClassifiedEmail, Run, User, UserSettings


@compiles(BigInteger, "sqlite")
def _bigint_as_integer(element, compiler, **kw):  # noqa: ARG001
    return "INTEGER"


@pytest.fixture
def session(monkeypatch):
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TestSessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)

    monkeypatch.setattr("api.db.base.engine", engine)
    monkeypatch.setattr("api.db.base.SessionLocal", TestSessionLocal)

    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


def _setup_user(db, *, classified_gmail_ids: list[str] = ()) -> int:
    """Create a user + a prior Run with N already-classified emails."""
    u = User(id=1, google_sub="sub-1", email="t@b.test", name="T")
    db.add(u)
    db.commit()
    db.add(
        UserSettings(
            user_id=u.id, llm_provider="groq",
            llm_api_key_enc="enc", sheet_id="sheet-1",
            pipeline_throttle_s=0.0,  # don't sleep between emails in tests
        )
    )
    db.commit()
    if classified_gmail_ids:
        prior = Run(id=1, user_id=u.id, status="completed", mode="scheduled")
        db.add(prior)
        db.commit()
        for gid in classified_gmail_ids:
            db.add(ClassifiedEmail(run_id=prior.id, gmail_id=gid, subject="x"))
        db.commit()
    return u.id


def _patch_clients(stub_gmail: MagicMock):
    """Patch the third-party clients so run_pipeline never hits the network."""
    return [
        patch("api.services.pipeline.GmailClient", return_value=stub_gmail),
        patch("api.services.pipeline.SheetsClient", return_value=MagicMock()),
        patch("api.services.pipeline.ExtractionAgent", return_value=MagicMock()),
        patch("api.services.pipeline.decrypt", return_value="fake-key"),
    ]


class TestDedup:
    def test_skips_already_classified_and_retries_mark_read(self, session):
        """Two emails fetched from Gmail. One is in our DB already.
        Pipeline should classify only the new one AND mark the duplicate
        as read (retry, since previous attempt presumably failed)."""
        from api.services import pipeline as pipeline_svc

        user_id = _setup_user(session, classified_gmail_ids=["dup-1"])

        gmail = MagicMock()
        gmail.fetch_all_unread_emails.return_value = [
            {"id": "dup-1", "subject": "Already classified", "body": "x"},
            {"id": "new-2", "subject": "Fresh", "body": "y"},
        ]
        # Make classify return Others so we exercise the success path.
        agent = MagicMock()
        agent.classify_email.return_value = "Others"
        agent.summarize_email.return_value = MagicMock(summary="s", snippet="sn")
        agent.extract_data.return_value = MagicMock()

        run = Run(user_id=user_id, status="pending", mode="scheduled")
        session.add(run)
        session.commit()
        session.refresh(run)

        stack = [
            patch("api.services.pipeline.GmailClient", return_value=gmail),
            patch("api.services.pipeline.SheetsClient", return_value=MagicMock()),
            patch("api.services.pipeline.ExtractionAgent", return_value=agent),
            patch("api.services.pipeline.decrypt", return_value="fake-key"),
        ]
        for p in stack:
            p.start()
        try:
            pipeline_svc.run_pipeline(
                db=session, user_id=user_id, creds=MagicMock(),
                mode="unread", run_id=run.id,
            )
        finally:
            for p in stack:
                p.stop()

        # Exactly ONE retry mark-as-read on the dup, plus the normal
        # mark-as-read on the new email after classification = 2 total.
        marked_ids = [c.args[0] for c in gmail.mark_as_read.call_args_list]
        assert "dup-1" in marked_ids, "dedup must retry mark-as-read on the duplicate"
        assert "new-2" in marked_ids, "new email should still be marked-read after success"

        # Run.total reflects only the new emails — not the skipped duplicates.
        session.refresh(run)
        assert run.total == 1, f"expected 1 new email, got {run.total}"

        # And we only created ONE additional ClassifiedEmail row (for new-2).
        new_rows = (
            session.query(ClassifiedEmail)
            .where(ClassifiedEmail.run_id == run.id)
            .all()
        )
        assert len(new_rows) == 1
        assert new_rows[0].gmail_id == "new-2"

    def test_no_duplicates_no_skip(self, session):
        """When nothing has been classified yet, every email is processed."""
        from api.services import pipeline as pipeline_svc

        user_id = _setup_user(session)

        gmail = MagicMock()
        gmail.fetch_all_unread_emails.return_value = [
            {"id": "a", "subject": "one", "body": "."},
            {"id": "b", "subject": "two", "body": "."},
        ]
        agent = MagicMock()
        agent.classify_email.return_value = "Others"
        agent.summarize_email.return_value = MagicMock(summary="s", snippet="sn")
        agent.extract_data.return_value = MagicMock()

        run = Run(user_id=user_id, status="pending", mode="scheduled")
        session.add(run)
        session.commit()

        stack = [
            patch("api.services.pipeline.GmailClient", return_value=gmail),
            patch("api.services.pipeline.SheetsClient", return_value=MagicMock()),
            patch("api.services.pipeline.ExtractionAgent", return_value=agent),
            patch("api.services.pipeline.decrypt", return_value="fake-key"),
        ]
        for p in stack:
            p.start()
        try:
            pipeline_svc.run_pipeline(
                db=session, user_id=user_id, creds=MagicMock(),
                mode="unread", run_id=run.id,
            )
        finally:
            for p in stack:
                p.stop()

        session.refresh(run)
        assert run.total == 2
