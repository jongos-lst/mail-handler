"""Tests for the stateless poller and the /internal/poll cron endpoint.

The pipeline call inside `poll_for_user` is patched out — we only verify the
state machine (eligibility check, Run row insertion, debounce, secret guard).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker

from api.db.base import Base
from api.db.models import Run, User, UserSettings


# SQLite only auto-increments INTEGER primary keys, not BIGINT. Tell the
# SQLite dialect to compile BigInteger as INTEGER so the production model
# (Postgres BIGINT in real life) auto-increments under in-memory test DBs.
@compiles(BigInteger, "sqlite")
def _bigint_as_integer(element, compiler, **kw):  # noqa: ARG001
    return "INTEGER"


# --- DB fixture --------------------------------------------------------------

@pytest.fixture
def session(monkeypatch):
    """Per-test SQLite in-memory DB. Patches `SessionLocal` everywhere it's
    used so the poller and its callers all see the same engine."""
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TestSessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)

    monkeypatch.setattr("api.db.base.engine", engine)
    monkeypatch.setattr("api.db.base.SessionLocal", TestSessionLocal)
    monkeypatch.setattr("api.services.scheduler.SessionLocal", TestSessionLocal)

    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


_user_seq = [0]


def _make_user(db, eligible: bool = True) -> int:
    # SQLite autoincrement on BigInteger PKs is finicky; just hand-roll IDs.
    _user_seq[0] += 1
    uid = _user_seq[0]
    u = User(id=uid, google_sub=f"sub-{uid}", email=f"u{uid}@b.test", name="A")
    db.add(u)
    db.commit()
    s = UserSettings(
        user_id=uid,
        llm_provider="groq",
        llm_api_key_enc="enc-key" if eligible else None,
        sheet_id="sheet-123" if eligible else None,
    )
    db.add(s)
    db.commit()
    return uid


# --- Eligibility -------------------------------------------------------------

class TestIsEligible:
    def test_requires_api_key_and_sheet(self):
        from api.services.scheduler import is_eligible

        assert is_eligible(None) is False
        assert is_eligible(UserSettings(user_id=1)) is False
        assert (
            is_eligible(UserSettings(user_id=1, llm_api_key_enc="x")) is False
        )
        assert (
            is_eligible(UserSettings(user_id=1, sheet_id="x")) is False
        )
        assert (
            is_eligible(
                UserSettings(user_id=1, llm_api_key_enc="x", sheet_id="y")
            )
            is True
        )


# --- poll_for_user -----------------------------------------------------------

class TestPollForUser:
    def test_skips_ineligible(self, session):
        from api.services import scheduler

        user_id = _make_user(session, eligible=False)
        assert scheduler.poll_for_user(user_id) is None
        # No Run row was created.
        assert session.query(Run).count() == 0

    def test_creates_run_and_calls_pipeline(self, session):
        from api.services import scheduler

        user_id = _make_user(session, eligible=True)
        with (
            patch("api.services.scheduler.load_user_credentials", return_value=object()),
            patch("api.services.scheduler.pipeline_svc.run_pipeline") as mock_run,
        ):
            run_id = scheduler.poll_for_user(user_id)
        assert run_id is not None
        mock_run.assert_called_once()
        # The Run row exists in the test DB.
        run = session.get(Run, run_id)
        assert run is not None
        assert run.mode == "scheduled"

    def test_swallows_pipeline_exception(self, session):
        from api.services import scheduler

        user_id = _make_user(session, eligible=True)
        with (
            patch("api.services.scheduler.load_user_credentials", return_value=object()),
            patch(
                "api.services.scheduler.pipeline_svc.run_pipeline",
                side_effect=RuntimeError("boom"),
            ),
        ):
            # Must not raise — failures must not bubble up to the cron caller.
            run_id = scheduler.poll_for_user(user_id)
        assert run_id is not None  # Run row was still created


# --- should_lazy_refresh -----------------------------------------------------

class TestLazyRefreshDebounce:
    def test_no_runs_yet_triggers(self, session):
        from api.services import scheduler

        user_id = _make_user(session, eligible=True)
        assert scheduler.should_lazy_refresh(session, user_id) is True

    def test_recent_run_blocks(self, session):
        from api.services import scheduler

        user_id = _make_user(session, eligible=True)
        # Insert a fake "just-now" run; SQLAlchemy server_default doesn't
        # fire under SQLite the same as Postgres so we set explicitly.
        session.add(
            Run(
                user_id=user_id,
                status="completed",
                mode="scheduled",
                created_at=datetime.now(timezone.utc),
            )
        )
        session.commit()
        assert scheduler.should_lazy_refresh(session, user_id) is False

    def test_old_run_triggers(self, session):
        from api.services import scheduler

        user_id = _make_user(session, eligible=True)
        session.add(
            Run(
                user_id=user_id,
                status="completed",
                mode="scheduled",
                created_at=datetime.now(timezone.utc) - timedelta(minutes=30),
            )
        )
        session.commit()
        assert scheduler.should_lazy_refresh(session, user_id) is True

    def test_ineligible_blocks(self, session):
        from api.services import scheduler

        user_id = _make_user(session, eligible=False)
        assert scheduler.should_lazy_refresh(session, user_id) is False


# --- /internal/poll ----------------------------------------------------------

class TestInternalPollRoute:
    def _client(self, monkeypatch, secret: str | None = "test-secret"):
        # Late import so config patching takes effect before app construction.
        monkeypatch.setattr(
            "api.config.settings.cron_shared_secret", secret, raising=False
        )
        # Reach into the already-imported module too.
        import api.routers.internal as internal_mod

        monkeypatch.setattr(internal_mod.settings, "cron_shared_secret", secret)
        from api.main import create_app

        return TestClient(create_app())

    def test_rejects_missing_header(self, monkeypatch):
        client = self._client(monkeypatch)
        with patch("api.services.scheduler.poll_all_eligible") as mock_poll:
            r = client.post("/internal/poll")
        assert r.status_code == 403
        mock_poll.assert_not_called()

    def test_rejects_wrong_secret(self, monkeypatch):
        client = self._client(monkeypatch)
        with patch("api.services.scheduler.poll_all_eligible") as mock_poll:
            r = client.post(
                "/internal/poll", headers={"x-cron-secret": "nope"}
            )
        assert r.status_code == 403
        mock_poll.assert_not_called()

    def test_503_when_server_secret_unset(self, monkeypatch):
        # Misconfigured server: route refuses everything rather than
        # accepting any secret (or worse, accepting empty).
        client = self._client(monkeypatch, secret=None)
        r = client.post(
            "/internal/poll", headers={"x-cron-secret": "anything"}
        )
        assert r.status_code == 503

    def test_accepts_correct_secret_and_dispatches(self, monkeypatch):
        client = self._client(monkeypatch)
        with patch("api.services.scheduler.poll_all_eligible") as mock_poll:
            r = client.post(
                "/internal/poll", headers={"x-cron-secret": "test-secret"}
            )
        assert r.status_code == 200
        assert r.json() == {"status": "accepted"}
        # Background task fires after the response is dispatched; the
        # TestClient waits for it on context exit.
        mock_poll.assert_called_once()
