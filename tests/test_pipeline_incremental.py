"""Cold-start vs. incremental fetch window selection.

When pipeline runs in non-`date-range` mode it computes a `since` watermark
and calls `gmail.fetch_emails_since(since)`. Two branches:

  - cold-start (no rows older than 30 days) → since = now - 30d
  - incremental (any row older than 30 days)  → since = max(classified_at) - 1d
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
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


def _setup_user(db) -> int:
    u = User(id=1, google_sub="sub-1", email="t@b.test", name="T")
    db.add(u)
    db.commit()
    db.add(
        UserSettings(
            user_id=u.id, llm_provider="groq",
            llm_api_key_enc="enc", sheet_id="sheet-1",
            pipeline_throttle_s=0.0,
        )
    )
    db.commit()
    return u.id


def _add_classified(db, *, gmail_id: str, age_days: float) -> None:
    """Insert a ClassifiedEmail with classified_at forced to `age_days` ago."""
    run = db.get(Run, 1)
    if run is None:
        run = Run(id=1, user_id=1, status="completed", mode="scheduled")
        db.add(run)
        db.commit()
    ce = ClassifiedEmail(run_id=run.id, gmail_id=gmail_id, subject="x")
    db.add(ce)
    db.commit()
    # SQLite respects the assignment; Postgres would too. We override the
    # server_default=now() to control test fixtures precisely.
    ce.classified_at = datetime.now(timezone.utc) - timedelta(days=age_days)
    db.commit()


def _normalize(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _run_pipeline_capturing_since(session, user_id: int) -> datetime:
    """Run the pipeline with stubbed clients; return the `since` arg passed."""
    from api.services import pipeline as pipeline_svc

    gmail = MagicMock()
    gmail.fetch_emails_since.return_value = []
    agent = MagicMock()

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

    assert gmail.fetch_emails_since.called, "expected pipeline to call fetch_emails_since"
    return _normalize(gmail.fetch_emails_since.call_args[0][0])


class TestColdStart:
    def test_no_rows_uses_30d_window(self, session):
        user_id = _setup_user(session)

        before = datetime.now(timezone.utc)
        since = _run_pipeline_capturing_since(session, user_id)
        after = datetime.now(timezone.utc)

        # since should be ~30 days before "now". Allow ±1 minute slop.
        expected_lo = before - timedelta(days=30, minutes=1)
        expected_hi = after - timedelta(days=30) + timedelta(minutes=1)
        assert expected_lo <= since <= expected_hi, (
            f"expected ~30d ago window, got {since.isoformat()}"
        )

    def test_recent_rows_only_uses_30d_window(self, session):
        """User has rows but all aged <30d → still cold-start window."""
        user_id = _setup_user(session)
        _add_classified(session, gmail_id="recent", age_days=10)

        before = datetime.now(timezone.utc)
        since = _run_pipeline_capturing_since(session, user_id)

        # since should be ~30 days ago (cold-start), not ~10 days ago.
        expected_lo = before - timedelta(days=30, minutes=1)
        expected_hi = before - timedelta(days=30) + timedelta(minutes=1)
        assert expected_lo <= since <= expected_hi, (
            f"expected cold-start window even with recent rows, got {since.isoformat()}"
        )


class TestIncremental:
    def test_uses_latest_minus_1d_when_history_older_than_30d(self, session):
        """User has one row aged 35d (forces incremental) and a fresher
        row aged 2d. Watermark = max(classified_at) - 1d ≈ 3d ago."""
        user_id = _setup_user(session)
        _add_classified(session, gmail_id="old", age_days=35)
        _add_classified(session, gmail_id="recent", age_days=2)

        before = datetime.now(timezone.utc)
        since = _run_pipeline_capturing_since(session, user_id)

        # since ≈ now - 2d - 1d = now - 3d (with ±1 minute slop)
        expected_lo = before - timedelta(days=3, minutes=1)
        expected_hi = before - timedelta(days=3) + timedelta(minutes=1)
        assert expected_lo <= since <= expected_hi, (
            f"expected ~3d ago (latest_2d - 1d overlap), got {since.isoformat()}"
        )
