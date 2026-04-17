"""APScheduler wrapper that drives per-user scheduled runs.

The FastAPI lifespan calls `start()` on boot — which enumerates all users with
a non-null `schedule_cron` and registers one job per user. `/settings` PUT
calls `refresh_user()` so toggling a cron takes effect without a reboot.
"""

from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from croniter import croniter
from sqlalchemy import select

from api.db.base import SessionLocal
from api.db.models import Run, UserSettings
from api.services import pipeline as pipeline_svc
from api.services.oauth import load_user_credentials

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="UTC")

_JOB_PREFIX = "user-"


def _job_id(user_id: int) -> str:
    return f"{_JOB_PREFIX}{user_id}"


def _valid_cron(expr: str) -> bool:
    try:
        croniter(expr)
    except Exception:  # noqa: BLE001
        return False
    return True


def _run_for_user(user_id: int) -> None:
    """APScheduler callback — one DB session + fresh creds per tick."""
    db = SessionLocal()
    try:
        s = db.get(UserSettings, user_id)
        if s is None:
            logger.info("Scheduler skip user_id=%s reason=no_settings", user_id)
            return
        if not s.llm_api_key_enc:
            logger.info("Scheduler skip user_id=%s reason=no_api_key", user_id)
            return
        if not s.sheet_id:
            logger.info("Scheduler skip user_id=%s reason=no_sheet", user_id)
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


def _upsert(user_id: int, cron: str) -> None:
    trigger = CronTrigger.from_crontab(cron, timezone="UTC")
    scheduler.add_job(
        _run_for_user,
        trigger=trigger,
        id=_job_id(user_id),
        args=[user_id],
        replace_existing=True,
        misfire_grace_time=600,
        max_instances=1,
        coalesce=True,
    )
    logger.info("Scheduler upsert user_id=%s cron=%r", user_id, cron)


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
            if s.schedule_cron and _valid_cron(s.schedule_cron):
                _upsert(s.user_id, s.schedule_cron)
                active_ids.add(s.user_id)

        for job in list(scheduler.get_jobs()):
            if job.id.startswith(_JOB_PREFIX):
                uid = int(job.id[len(_JOB_PREFIX):])
                if uid not in active_ids:
                    scheduler.remove_job(job.id)

        logger.info("Scheduler reconciled: %d active jobs", len(active_ids))
    finally:
        db.close()


def refresh_user(user_id: int, cron: str | None) -> None:
    if not scheduler.running:
        return
    if cron and _valid_cron(cron):
        _upsert(user_id, cron)
        return
    logger.info("Scheduler remove user_id=%s", user_id)
    try:
        scheduler.remove_job(_job_id(user_id))
    except Exception:  # noqa: BLE001
        pass
