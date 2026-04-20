"""APScheduler wrapper that auto-enrolls every eligible user into a
1-minute polling job. Eligibility = has API key AND has sheet_id.

The FastAPI lifespan calls `start()` on boot — which enumerates all eligible
users and registers one interval job per user. `/settings` PUT calls
`refresh_user()` so granting or revoking eligibility takes effect immediately.
"""

from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select

from api.db.base import SessionLocal
from api.db.models import Run, UserSettings
from api.services import pipeline as pipeline_svc
from api.services.oauth import load_user_credentials

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="UTC")

_JOB_PREFIX = "user-"
_INTERVAL_MINUTES = 1


def _job_id(user_id: int) -> str:
    return f"{_JOB_PREFIX}{user_id}"


def _is_eligible(s: UserSettings) -> bool:
    return bool(s.llm_api_key_enc) and bool(s.sheet_id)


def _run_for_user(user_id: int) -> None:
    """APScheduler callback — one DB session + fresh creds per tick."""
    db = SessionLocal()
    try:
        s = db.get(UserSettings, user_id)
        if s is None or not _is_eligible(s):
            logger.info("Scheduler skip user_id=%s reason=ineligible", user_id)
            return

        run = Run(user_id=user_id, status="pending", mode="scheduled")
        db.add(run)
        db.commit()
        db.refresh(run)

        logger.info("Scheduler firing user_id=%s run_id=%s", user_id, run.id)
        try:
            creds = load_user_credentials(db, user_id)
            pipeline_svc.run_pipeline(
                db=db, user_id=user_id, creds=creds,
                mode="unread", run_id=run.id,
            )
        except Exception:
            logger.exception(
                "Scheduler run failed user_id=%s run_id=%s", user_id, run.id,
            )
    finally:
        db.close()


def _upsert(user_id: int) -> None:
    scheduler.add_job(
        _run_for_user,
        trigger=IntervalTrigger(minutes=_INTERVAL_MINUTES),
        id=_job_id(user_id),
        args=[user_id],
        replace_existing=True,
        misfire_grace_time=600,
        max_instances=1,
        coalesce=True,
    )
    logger.info("Scheduler upsert user_id=%s", user_id)


def _remove(user_id: int) -> None:
    logger.info("Scheduler remove user_id=%s", user_id)
    try:
        scheduler.remove_job(_job_id(user_id))
    except Exception:  # noqa: BLE001
        pass


def start() -> None:
    if scheduler.running:
        return
    scheduler.start()
    refresh_all()
    logger.info("Scheduler started with %d jobs", len(scheduler.get_jobs()))


def stop() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)


def refresh_all() -> None:
    db = SessionLocal()
    try:
        rows = db.scalars(select(UserSettings)).all()
        active_ids: set[int] = set()
        for s in rows:
            if _is_eligible(s):
                _upsert(s.user_id)
                active_ids.add(s.user_id)

        for job in list(scheduler.get_jobs()):
            if job.id.startswith(_JOB_PREFIX):
                uid = int(job.id[len(_JOB_PREFIX):])
                if uid not in active_ids:
                    scheduler.remove_job(job.id)

        logger.info("Scheduler reconciled: %d active jobs", len(active_ids))
    finally:
        db.close()


def refresh_user(user_id: int, settings: UserSettings | None) -> None:
    if not scheduler.running:
        return
    if settings is None or not _is_eligible(settings):
        _remove(user_id)
        return
    _upsert(user_id)
