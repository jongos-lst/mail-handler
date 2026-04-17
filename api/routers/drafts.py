"""AI-composed draft emails — generate, list, save to Gmail."""

from __future__ import annotations

import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.db.base import SessionLocal, get_session
from api.db.models import ClassifiedEmail, Draft, Run, User, UserSettings
from api.deps import get_current_user
from api.services.crypto import decrypt
from api.services.drafts import build_raw_message, create_gmail_draft, fetch_message_meta
from api.services.oauth import load_user_credentials
from src.ai_agent import ExtractionAgent

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/drafts", tags=["drafts"])


class DraftCreate(BaseModel):
    tone: str = "friendly"
    prompt: str
    reply_to_email_id: int | None = None
    to_address: str | None = None


class DraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reply_to_email_id: int | None
    tone: str
    prompt: str
    to_address: str | None
    subject: str | None
    body: str
    status: str
    gmail_draft_id: str | None
    gmail_thread_id: str | None
    error: str | None
    created_at: datetime
    updated_at: datetime


@router.get("", response_model=list[DraftOut])
def list_drafts(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
    limit: int = 50,
) -> list[DraftOut]:
    rows = db.scalars(
        select(Draft)
        .where(Draft.user_id == user.id)
        .order_by(Draft.id.desc())
        .limit(limit)
    ).all()
    return [DraftOut.model_validate(r) for r in rows]


@router.get("/{draft_id}", response_model=DraftOut)
def get_draft(
    draft_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> DraftOut:
    d = db.get(Draft, draft_id)
    if d is None or d.user_id != user.id:
        raise HTTPException(status_code=404, detail="Draft not found")
    return DraftOut.model_validate(d)


@router.post("", status_code=202, response_model=DraftOut)
def create_draft(
    body: DraftCreate,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> DraftOut:
    # Validate reply target (tenant-scoped).
    if body.reply_to_email_id is not None:
        ok = db.scalar(
            select(ClassifiedEmail.id)
            .join(Run, Run.id == ClassifiedEmail.run_id)
            .where(
                ClassifiedEmail.id == body.reply_to_email_id,
                Run.user_id == user.id,
            )
        )
        if ok is None:
            raise HTTPException(status_code=404, detail="Source email not found")

    d = Draft(
        user_id=user.id,
        reply_to_email_id=body.reply_to_email_id,
        tone=body.tone,
        prompt=body.prompt,
        to_address=body.to_address,
        subject=None,
        body="",
        status="pending",
    )
    db.add(d)
    db.commit()
    db.refresh(d)
    background.add_task(_generate_draft, d.id, user.id)
    return DraftOut.model_validate(d)


@router.post("/{draft_id}/save", response_model=DraftOut)
def save_draft_to_gmail(
    draft_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> DraftOut:
    d = db.get(Draft, draft_id)
    if d is None or d.user_id != user.id:
        raise HTTPException(status_code=404, detail="Draft not found")
    if d.status != "ready":
        raise HTTPException(status_code=409, detail=f"Draft is {d.status}, not ready")

    creds = load_user_credentials(db, user.id)

    in_reply_to: str | None = None
    thread_id: str | None = None
    to_address = d.to_address
    if d.reply_to_email_id is not None:
        ce = db.get(ClassifiedEmail, d.reply_to_email_id)
        if ce is not None:
            try:
                meta = fetch_message_meta(creds, ce.gmail_id)
                in_reply_to = meta["message_id_header"]
                thread_id = meta["thread_id"]
                to_address = to_address or meta["from"]
            except Exception as e:  # noqa: BLE001
                logger.warning("Could not fetch source message meta: %s", e)

    raw = build_raw_message(
        to_address=to_address,
        subject=d.subject or "(no subject)",
        body=d.body,
        in_reply_to=in_reply_to,
    )
    try:
        resp = create_gmail_draft(creds=creds, raw=raw, thread_id=thread_id)
        d.gmail_draft_id = resp.get("id")
        d.gmail_thread_id = thread_id
        d.status = "saved"
        d.error = None
        db.commit()
        db.refresh(d)
    except Exception as e:  # noqa: BLE001
        d.status = "error"
        d.error = str(e)[:500]
        db.commit()
        raise HTTPException(status_code=502, detail=d.error)
    return DraftOut.model_validate(d)


def _generate_draft(draft_id: int, user_id: int) -> None:
    with SessionLocal() as db:
        d = db.get(Draft, draft_id)
        if d is None:
            return
        try:
            settings_row = db.get(UserSettings, user_id)
            if settings_row is None:
                raise LookupError(f"UserSettings missing for user_id={user_id}")
            api_key = (
                decrypt(settings_row.llm_api_key_enc)
                if settings_row.llm_api_key_enc
                else None
            )
            agent = ExtractionAgent(
                provider=settings_row.llm_provider,
                api_key=api_key,
                model=settings_row.llm_model,
            )
            if d.reply_to_email_id is not None:
                ce = db.get(ClassifiedEmail, d.reply_to_email_id)
                if ce is None:
                    raise LookupError("Source email vanished")
                content = agent.draft_reply(
                    original_subject=ce.subject or "",
                    original_sender=ce.sender or "",
                    original_body=ce.body_excerpt or "",
                    tone=d.tone,
                    user_prompt=d.prompt,
                )
            else:
                content = agent.draft_new(tone=d.tone, user_prompt=d.prompt)
            d.subject = content.subject
            d.body = content.body
            d.status = "ready"
            d.error = None
            db.commit()
        except Exception as e:  # noqa: BLE001
            logger.exception("Draft %s generation failed", draft_id)
            d.status = "error"
            d.error = str(e)[:500]
            db.commit()
