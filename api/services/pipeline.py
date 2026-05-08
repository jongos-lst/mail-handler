"""Multi-tenant pipeline orchestrator.

Wraps the same Gmail→LLM→Sheet flow that `main.py` runs from the CLI, but
scoped to a single user's credentials + settings + DB run row. Emits progress
events via `progress_cb` so the /runs/{id}/events SSE stream can broadcast
live updates to the dashboard.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

from google.oauth2.credentials import Credentials
from sqlalchemy.orm import Session

from sqlalchemy import func, select

from api.db.models import ClassifiedEmail, Run, UserSettings
from api.services.crypto import decrypt
from api.services.sanitize import sanitize_html
from src.ai_agent import ExtractionAgent
from src.gmail_client import GmailClient
from src.model import EInvoice, JobAlert, JobApplication, Others, Subscription, TravelBooking
from src.sheet_client import SheetsClient

logger = logging.getLogger(__name__)

ProgressCb = Callable[[dict[str, Any]], None]


CATEGORY_REGISTRY: dict[str, dict[str, Any]] = {
    "Job Alerts": {"schema": JobAlert, "tab": "Job Alerts"},
    "Job Applications": {"schema": JobApplication, "tab": "Job Applications"},
    "Subscriptions": {"schema": Subscription, "tab": "Subscriptions"},
    "E-Invoices": {"schema": EInvoice, "tab": "E-Invoices"},
    "Travel Bookings": {"schema": TravelBooking, "tab": "Travel Bookings"},
    "Others": {"schema": Others, "tab": "Others"},
}


def _to_row(model: Any, date_col: str) -> list[str]:
    values = [str(v) if v is not None else "" for v in model.model_dump().values()]
    return [date_col] + values


def _noop(_event: dict[str, Any]) -> None:  # default progress_cb
    return None


_COLD_START_DAYS = 30
_INCREMENTAL_OVERLAP_DAYS = 1


def _as_utc(dt: datetime) -> datetime:
    """Postgres returns aware datetimes; SQLite (tests) returns naïve."""
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _compute_since_dt(db: Session, user_id: int) -> datetime:
    """Return the UTC `after:` watermark for an incremental fetch.

    Branching:
      - No ClassifiedEmail row older than 30 days (zero rows OR all rows
        within the last 30d) → cold-start window: now - 30d.
      - Otherwise → max(classified_at) - 1d. The 1-day overlap guarantees
        we don't drop emails that arrived between the previous poll's
        start and finish; pipeline dedup handles duplicates.
    """
    now = datetime.now(timezone.utc)
    cold_start_floor = now - timedelta(days=_COLD_START_DAYS)

    oldest = db.scalar(
        select(func.min(ClassifiedEmail.classified_at))
        .join(Run, Run.id == ClassifiedEmail.run_id)
        .where(Run.user_id == user_id)
    )
    if oldest is None or _as_utc(oldest) > cold_start_floor:
        return cold_start_floor

    latest = db.scalar(
        select(func.max(ClassifiedEmail.classified_at))
        .join(Run, Run.id == ClassifiedEmail.run_id)
        .where(Run.user_id == user_id)
    )
    return _as_utc(latest) - timedelta(days=_INCREMENTAL_OVERLAP_DAYS)


def run_pipeline(
    *,
    db: Session,
    user_id: int,
    creds: Credentials,
    mode: str = "unread",
    date_from: str | None = None,
    date_to: str | None = None,
    progress_cb: ProgressCb = _noop,
    run_id: int | None = None,
) -> Run:
    """Execute one pipeline run for `user_id`. Creates the Run row if needed.

    Events emitted to `progress_cb`:
        {type: "started", run_id, total?: int}
        {type: "email", run_id, gmail_id, subject, category?, rows_written?, error?}
        {type: "finished", run_id, total, written, error?}
    """
    settings_row = db.get(UserSettings, user_id)
    if settings_row is None:
        raise LookupError(f"UserSettings missing for user_id={user_id}")

    llm_api_key: Optional[str] = (
        decrypt(settings_row.llm_api_key_enc) if settings_row.llm_api_key_enc else None
    )

    if run_id is None:
        run = Run(
            user_id=user_id,
            status="running",
            mode=mode,
            date_from=date_from,
            date_to=date_to,
            started_at=datetime.now(timezone.utc),
        )
        db.add(run)
        db.commit()
        db.refresh(run)
    else:
        run = db.get(Run, run_id) or Run(id=run_id, user_id=user_id)
        if run.id is None:
            raise LookupError(f"Run {run_id} not found")
        run.status = "running"
        # run.mode intentionally NOT overwritten — caller owns the label when run_id is passed.
        run.date_from = date_from
        run.date_to = date_to
        run.started_at = datetime.now(timezone.utc)
        db.commit()

    logger.info("Run %s started for user_id=%s mode=%s", run.id, user_id, mode)
    progress_cb({"type": "started", "run_id": run.id})

    try:
        gmail = GmailClient(credentials=creds)
        sheets: SheetsClient | None = (
            SheetsClient(credentials=creds, spreadsheet_id=settings_row.sheet_id)
            if settings_row.sheet_id
            else None
        )
        agent = ExtractionAgent(
            provider=settings_row.llm_provider,
            api_key=llm_api_key,
            base_url=None,
            model=settings_row.llm_model,
        )

        if mode == "date-range":
            if not date_from:
                raise ValueError("date-range mode requires date_from")
            emails = gmail.fetch_emails_in_date_range(from_date=date_from, to_date=date_to)
        else:
            since = _compute_since_dt(db, user_id)
            logger.info(
                "Incremental fetch user_id=%s since=%s", user_id, since.isoformat()
            )
            emails = gmail.fetch_emails_since(since)

        # Dedup against past runs for THIS user. The pipeline relies on
        # `gmail.mark_as_read` to keep already-classified emails out of the
        # next `is:unread` fetch — but that call is best-effort (Gmail can
        # throttle, scope can lapse, the user can manually re-mark unread).
        # Without this guard, a single mark-as-read failure causes the same
        # email to be re-classified on every subsequent run, billing the LLM
        # and writing duplicate sheet rows. Skip + retry the mark instead.
        already_classified: set[str] = set(
            db.scalars(
                select(ClassifiedEmail.gmail_id)
                .join(Run, Run.id == ClassifiedEmail.run_id)
                .where(
                    Run.user_id == user_id,
                    ClassifiedEmail.gmail_id.in_([e["id"] for e in emails]),
                )
            ).all()
        ) if emails else set()

        new_emails = [e for e in emails if e["id"] not in already_classified]
        skipped_ids = [e["id"] for e in emails if e["id"] in already_classified]

        if skipped_ids:
            logger.info(
                "Pipeline skipping %d already-classified email(s) for user_id=%s; "
                "retrying mark-as-read so they leave the unread queue.",
                len(skipped_ids), user_id,
            )
            for gmail_id in skipped_ids:
                gmail.mark_as_read(gmail_id)

        run.total = len(new_emails)
        db.commit()
        progress_cb({
            "type": "started",
            "run_id": run.id,
            "total": len(new_emails),
            "skipped": len(skipped_ids),
        })

        written = 0
        throttle = settings_row.pipeline_throttle_s

        for email in new_emails:
            gmail_id = email["id"]
            subject = email["subject"]
            sender = email.get("sender", "")
            date_received = email.get("date_received", "")

            ce = ClassifiedEmail(
                run_id=run.id,
                gmail_id=gmail_id,
                subject=subject,
                sender=sender,
                date_received=date_received,
            )
            db.add(ce)
            db.commit()

            try:
                category_name = agent.classify_email(
                    subject=subject,
                    sender=sender,
                    date_received=date_received,
                    body=email["body"],
                )
                category = CATEGORY_REGISTRY.get(category_name)
                if category is None:
                    ce.category = "Others"
                    ce.error = f"Unknown category '{category_name}'"
                    db.commit()
                    progress_cb({
                        "type": "email", "run_id": run.id, "gmail_id": gmail_id,
                        "subject": subject, "error": ce.error,
                    })
                    continue

                ce.category = category_name
                # Persist excerpt + summary (best-effort; summary never raises).
                ce.body_excerpt = (email.get("body") or "")[:8192]
                ce.body_html = sanitize_html(email.get("body_html"))
                summary_obj = agent.summarize_email(
                    subject=subject,
                    sender=sender,
                    date_received=date_received,
                    body=email["body"],
                )
                ce.summary = summary_obj.summary
                ce.snippet = summary_obj.snippet
                db.commit()
                time.sleep(throttle)

                rows = 0
                if category_name == "Job Alerts":
                    jobs = agent.extract_job_alerts(
                        subject=subject, sender=sender,
                        date_received=date_received, body=email["body"],
                    )
                    time.sleep(1)
                    if sheets is not None:
                        for job in jobs:
                            sheets.append_row(category["tab"], _to_row(job, date_received))
                    rows = len(jobs)
                else:
                    parsed = agent.extract_data(
                        subject=subject, sender=sender,
                        date_received=date_received, body=email["body"],
                        schema=category["schema"],
                    )
                    time.sleep(throttle)
                    if sheets is not None:
                        sheets.append_row(category["tab"], _to_row(parsed, date_received))
                    rows = 1

                ce.rows_written = rows
                db.commit()
                written += rows

                gmail.mark_as_read(gmail_id)

                progress_cb({
                    "type": "email", "run_id": run.id, "gmail_id": gmail_id,
                    "subject": subject, "category": category_name, "rows_written": rows,
                    "snippet": ce.snippet,
                })

            except Exception as e:  # noqa: BLE001
                ce.error = str(e)[:500]
                db.commit()
                logger.exception("Pipeline failed for gmail_id=%s", gmail_id)
                progress_cb({
                    "type": "email", "run_id": run.id, "gmail_id": gmail_id,
                    "subject": subject, "error": ce.error,
                })

            time.sleep(1)

        run.status = "success"
        run.written = written
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
        logger.info("Run %s finished: total=%s written=%s", run.id, run.total, written)
        progress_cb({
            "type": "finished", "run_id": run.id,
            "total": run.total, "written": written,
        })
        return run

    except Exception as e:  # noqa: BLE001
        db.rollback()
        run = db.get(Run, run.id) or run
        run.status = "error"
        run.error = str(e)[:500]
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
        logger.exception("Run %s failed", run.id)
        progress_cb({"type": "finished", "run_id": run.id, "error": run.error})
        raise
