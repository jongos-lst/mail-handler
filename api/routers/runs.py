"""Pipeline run endpoints.

    POST /runs              — kick off a run, returns Run row immediately
    GET  /runs              — list the current user's recent runs
    GET  /runs/{id}         — fetch one run
    GET  /runs/{id}/events  — SSE stream of progress events
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from typing import AsyncIterator, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.db.base import SessionLocal, get_session
from api.db.models import Run, User
from api.deps import get_current_user
from api.services import pipeline as pipeline_svc
from api.services import scheduler as scheduler_svc
from api.services.oauth import load_user_credentials
from api.services.run_broker import broker

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/runs", tags=["runs"])


class RunCreate(BaseModel):
    mode: Literal["unread", "date-range"] = "unread"
    date_from: str | None = None
    date_to: str | None = None


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    mode: str
    date_from: str | None
    date_to: str | None
    total: int | None
    written: int | None
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime


def _execute_run(
    run_id: int,
    user_id: int,
    mode: str,
    date_from: str | None,
    date_to: str | None,
) -> None:
    """Blocking pipeline execution — runs in the BackgroundTasks threadpool."""
    db = SessionLocal()
    try:
        creds = load_user_credentials(db, user_id)
        pipeline_svc.run_pipeline(
            db=db,
            user_id=user_id,
            creds=creds,
            mode=mode,
            date_from=date_from,
            date_to=date_to,
            progress_cb=lambda evt: broker.publish(run_id, evt),
            run_id=run_id,
        )
    except Exception:
        logger.exception("Background run %s crashed", run_id)
    finally:
        broker.publish(run_id, {"type": "end", "run_id": run_id})
        db.close()


@router.post("", response_model=RunOut, status_code=202)
def create_run(
    payload: RunCreate,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> Run:
    if payload.mode == "date-range" and not payload.date_from:
        raise HTTPException(
            status_code=400,
            detail="date_from is required for date-range mode",
        )

    run = Run(
        user_id=user.id,
        status="pending",
        mode=payload.mode,
        date_from=payload.date_from,
        date_to=payload.date_to,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    background.add_task(
        _execute_run,
        run.id,
        user.id,
        payload.mode,
        payload.date_from,
        payload.date_to,
    )
    logger.info("Run %s queued for user_id=%s mode=%s", run.id, user.id, payload.mode)
    return run


@router.get("", response_model=list[RunOut])
def list_runs(
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
    limit: int = 20,
) -> list[Run]:
    rows = db.scalars(
        select(Run)
        .where(Run.user_id == user.id)
        .order_by(Run.id.desc())
        .limit(limit)
    ).all()
    # Lazy refresh: dashboard landing page lands here, so when the user
    # is eligible and their freshest run is older than the debounce we
    # kick off a poll without making them click "Run unread now".
    if scheduler_svc.should_lazy_refresh(db, user.id):
        background.add_task(scheduler_svc.poll_for_user, user.id)
    return list(rows)


@router.get("/{run_id}", response_model=RunOut)
def get_run(
    run_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> Run:
    run = db.get(Run, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/{run_id}/events")
async def stream_events(
    run_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> StreamingResponse:
    run = db.get(Run, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(status_code=404, detail="Run not found")

    q = broker.subscribe(run_id)
    initial = {
        "type": "status",
        "run_id": run.id,
        "status": run.status,
        "total": run.total,
        "written": run.written,
    }
    terminal_statuses = {"success", "error"}

    async def event_gen() -> AsyncIterator[str]:
        try:
            yield f"data: {json.dumps(initial)}\n\n"
            if run.status in terminal_statuses:
                yield "data: {\"type\": \"end\"}\n\n"
                return

            while True:
                if await request.is_disconnected():
                    break
                try:
                    evt = await asyncio.wait_for(q.get(), timeout=15.0)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                yield f"data: {json.dumps(evt, default=str)}\n\n"
                if evt.get("type") == "end":
                    break
        finally:
            broker.unsubscribe(run_id, q)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
