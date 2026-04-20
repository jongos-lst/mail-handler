"""Classified emails listing with category + date-range filters."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.db.base import get_session
from api.db.models import ClassifiedEmail, Run, User
from api.deps import get_current_user

router = APIRouter(prefix="/emails", tags=["emails"])


class EmailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: int
    gmail_id: str
    subject: str | None
    sender: str | None
    date_received: str | None
    category: str | None
    summary: str | None
    snippet: str | None
    rows_written: int | None
    error: str | None
    classified_at: datetime


class EmailDetail(EmailOut):
    body_excerpt: str | None
    body_html: str | None


class EmailsPage(BaseModel):
    items: list[EmailOut]
    total: int
    limit: int
    offset: int


@router.get("", response_model=EmailsPage)
def list_emails(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
    category: str | None = Query(None, description="Filter by exact category"),
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = None,
    run_id: int | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> EmailsPage:
    base = (
        select(ClassifiedEmail)
        .join(Run, Run.id == ClassifiedEmail.run_id)
        .where(Run.user_id == user.id)
    )
    if category:
        base = base.where(ClassifiedEmail.category == category)
    if run_id is not None:
        base = base.where(ClassifiedEmail.run_id == run_id)
    if from_ is not None:
        base = base.where(ClassifiedEmail.classified_at >= from_)
    if to is not None:
        base = base.where(ClassifiedEmail.classified_at <= to)

    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(ClassifiedEmail.id.desc()).limit(limit).offset(offset)
    ).all()

    return EmailsPage(
        items=[EmailOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{email_id}", response_model=EmailDetail)
def get_email(
    email_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> EmailDetail:
    row = db.scalar(
        select(ClassifiedEmail)
        .join(Run, Run.id == ClassifiedEmail.run_id)
        .where(ClassifiedEmail.id == email_id, Run.user_id == user.id)
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Email not found")
    return EmailDetail.model_validate(row)
