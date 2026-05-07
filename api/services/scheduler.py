"""Stateless poller that runs the Gmail → Sheet pipeline for one or more users.

This module replaced an in-process APScheduler that polled every minute. We
moved to a pull model so the API can run on hosts that scale to zero:
- An external cron (GitHub Actions) hits `POST /internal/poll` on a fixed
  cadence as the safety net.
- Dashboard / emails GETs schedule a background `poll_for_user` if the user's
  most recent run is older than `_LAZY_REFRESH_AGE_S`, so opening the app
  always sees fresh classifications without waiting on cron jitter.

`poll_for_user` and `poll_all_eligible` each open and close their own
`SessionLocal()` so they're safe to call from BackgroundTasks or external
cron handlers.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.db.base import SessionLocal
from api.db.models import Run, UserSettings
from api.services import pipeline as pipeline_svc
from api.services.oauth import load_user_credentials

logger = logging.getLogger(__name__)

# Don't kick off a lazy-refresh poll if the user already has a run from the
# last N seconds. Keeps page navigation from spamming the pipeline.
_LAZY_REFRESH_AGE_S = 5 * 60


def is_eligible(s: UserSettings | None) -> bool:
    return s is not None and bool(s.llm_api_key_enc) and bool(s.sheet_id)


def should_lazy_refresh(db: Session, user_id: int) -> bool:
    """True iff the user is eligible AND has no run newer than the debounce."""
    s = db.get(UserSettings, user_id)
    if not is_eligible(s):
        return False
    last = db.scalar(
        select(Run.created_at)
        .where(Run.user_id == user_id)
        .order_by(Run.id.desc())
        .limit(1)
    )
    if last is None:
        return True
    age = (datetime.now(timezone.utc) - last.replace(tzinfo=last.tzinfo or timezone.utc)).total_seconds()
    return age > _LAZY_REFRESH_AGE_S


def poll_for_user(user_id: int) -> int | None:
    """Run one pipeline tick for one user. Opens its own DB session.

    Returns the created Run.id, or None if the user wasn't eligible.
    """
    db = SessionLocal()
    try:
        s = db.get(UserSettings, user_id)
        if not is_eligible(s):
            logger.info("Poll skip user_id=%s reason=ineligible", user_id)
            return None

        run = Run(user_id=user_id, status="pending", mode="scheduled")
        db.add(run)
        db.commit()
        db.refresh(run)

        logger.info("Poll firing user_id=%s run_id=%s", user_id, run.id)
        try:
            creds = load_user_credentials(db, user_id)
            pipeline_svc.run_pipeline(
                db=db, user_id=user_id, creds=creds,
                mode="unread", run_id=run.id,
            )
        except Exception:
            # Pipeline marks the Run row as errored; we just log and move on
            # so a single user's failure doesn't bubble up to /internal/poll.
            logger.exception("Poll failed user_id=%s run_id=%s", user_id, run.id)
        return run.id
    finally:
        db.close()


def poll_all_eligible() -> dict[str, int]:
    """Iterate every eligible user once. Used by the cron safety net."""
    db = SessionLocal()
    try:
        eligible_ids = list(
            db.scalars(
                select(UserSettings.user_id).where(
                    UserSettings.llm_api_key_enc.is_not(None),
                    UserSettings.sheet_id.is_not(None),
                )
            ).all()
        )
    finally:
        db.close()

    ran = 0
    for uid in eligible_ids:
        if poll_for_user(uid) is not None:
            ran += 1
    logger.info("Poll cycle complete: %d/%d users ran", ran, len(eligible_ids))
    return {"eligible": len(eligible_ids), "ran": ran}
