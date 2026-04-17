"""User settings: LLM provider/key, destination sheet, schedule, throttle.

The sheet URL is parsed into a bare spreadsheet ID on write; the API key is
encrypted at rest and never returned to the client (we expose only
`has_api_key: bool`).
"""

from __future__ import annotations

import logging
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from api.db.base import get_session
from api.db.models import User, UserSettings
from api.deps import get_current_user
from api.services.crypto import encrypt
from api.services import scheduler as scheduler_svc

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/settings", tags=["settings"])

_SHEET_ID_RE = re.compile(r"/spreadsheets/d/([a-zA-Z0-9_-]+)")
_ALLOWED_PROVIDERS = {"gemini", "ollama", "groq", "openrouter"}


def _parse_sheet_id(value: str | None) -> str | None:
    if value is None:
        return None
    v = value.strip()
    if not v:
        return None
    m = _SHEET_ID_RE.search(v)
    return m.group(1) if m else v


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    llm_provider: str
    llm_model: str | None
    sheet_id: str | None
    schedule_cron: str | None
    pipeline_throttle_s: float
    has_api_key: bool = False


class SettingsUpdate(BaseModel):
    llm_provider: Literal["gemini", "ollama", "groq", "openrouter"] | None = None
    llm_model: str | None = None
    llm_api_key: str | None = None  # plaintext — encrypted on persist
    sheet_url: str | None = None
    schedule_cron: str | None = None
    pipeline_throttle_s: float | None = None


def _to_out(s: UserSettings) -> SettingsOut:
    return SettingsOut(
        llm_provider=s.llm_provider,
        llm_model=s.llm_model,
        sheet_id=s.sheet_id,
        schedule_cron=s.schedule_cron,
        pipeline_throttle_s=s.pipeline_throttle_s,
        has_api_key=bool(s.llm_api_key_enc),
    )


@router.get("", response_model=SettingsOut)
def get_settings(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> SettingsOut:
    s = db.get(UserSettings, user.id)
    if s is None:
        raise HTTPException(status_code=404, detail="Settings missing — re-run OAuth")
    return _to_out(s)


@router.put("", response_model=SettingsOut)
def update_settings(
    payload: SettingsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> SettingsOut:
    s = db.get(UserSettings, user.id)
    if s is None:
        raise HTTPException(status_code=404, detail="Settings missing")

    if payload.llm_provider is not None:
        if payload.llm_provider not in _ALLOWED_PROVIDERS:
            raise HTTPException(
                status_code=400, detail=f"unknown provider {payload.llm_provider}"
            )
        s.llm_provider = payload.llm_provider
    if payload.llm_model is not None:
        s.llm_model = payload.llm_model or None
    if payload.llm_api_key is not None:
        s.llm_api_key_enc = encrypt(payload.llm_api_key) if payload.llm_api_key else None
    if payload.sheet_url is not None:
        s.sheet_id = _parse_sheet_id(payload.sheet_url)
    if payload.schedule_cron is not None:
        s.schedule_cron = payload.schedule_cron or None
    if payload.pipeline_throttle_s is not None:
        if payload.pipeline_throttle_s < 0:
            raise HTTPException(status_code=400, detail="throttle must be ≥ 0")
        s.pipeline_throttle_s = payload.pipeline_throttle_s

    db.commit()
    db.refresh(s)

    if payload.schedule_cron is not None:
        scheduler_svc.refresh_user(user.id, s.schedule_cron)

    logger.info("Settings updated for user_id=%s", user.id)
    return _to_out(s)
