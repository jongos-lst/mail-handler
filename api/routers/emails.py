"""Classified emails listing with category + date-range filters."""

from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from api.db.base import get_session
from api.db.models import ClassifiedEmail, Run, User
from api.deps import get_current_user
from api.services import scheduler as scheduler_svc
from api.services.image_proxy import sign_url

router = APIRouter(prefix="/emails", tags=["emails"])

# Match an `<img>` tag up to the end of its `src` attribute value. We capture
# the prefix and the value separately so the replacement targets the value
# only — never any other attribute that happens to share the same string.
#
# Group 1: full prefix `<img...src=` (including any preceding attributes).
# Group 2: opening quote (`"` or `'`) or empty when unquoted.
# Group 3: quoted URL (when group 2 is set).
# Group 4: unquoted URL (when group 2 is empty). Browsers render
#          `<img src=http://x>` so we have to handle it too — otherwise an
#          unquoted src silently leaks the user's IP through the tracking
#          pixel we exist to block.
_IMG_SRC_RE = re.compile(
    r"""(?ix)
    (<img\b[^>]*?\bsrc\s*=\s*)         # prefix incl. any earlier attrs
    (?: (["']) ([^"'>]*) \2            # quoted form
      | ([^\s"'>=`]+)                  # unquoted form (HTML5 unquoted-attr rules)
    )
    """,
)


def _rewrite_img_src_to_proxy(html: str | None) -> str | None:
    """Replace remote http(s) <img src=...> with our HMAC-signed proxy URL.

    Leaves `data:` and `cid:` URIs untouched — those are inline payloads, not
    network fetches, so they pose no SSRF/tracking risk and the iframe can
    render them directly.
    """
    if not html:
        return html

    def _repl(m: re.Match[str]) -> str:
        prefix = m.group(1)
        url = m.group(3) if m.group(2) else m.group(4)
        if not url or not url.lower().startswith(("http://", "https://")):
            return m.group(0)
        payload, sig = sign_url(url)
        proxied = f"/img-proxy?u={payload}&sig={sig}"
        # Always emit a quoted value, even if the source was unquoted — keeps
        # the output unambiguous and matches what bleach produces.
        return f'{prefix}"{proxied}"'

    return _IMG_SRC_RE.sub(_repl, html)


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
    read_at: datetime | None
    classified_at: datetime


class EmailDetail(EmailOut):
    body_excerpt: str | None
    body_html: str | None


class EmailsPage(BaseModel):
    items: list[EmailOut]
    total: int
    limit: int
    offset: int


class MarkAllReadOut(BaseModel):
    updated: int


@router.get("", response_model=EmailsPage)
def list_emails(
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
    category: str | None = Query(None, description="Filter by exact category"),
    q: str | None = Query(None, description="Keyword across subject/sender/summary"),
    sender: str | None = Query(None, description="Sender ILIKE filter"),
    read: bool | None = Query(None, description="True = only read, False = only unread"),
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
    if q:
        like = f"%{q}%"
        base = base.where(
            or_(
                ClassifiedEmail.subject.ilike(like),
                ClassifiedEmail.sender.ilike(like),
                ClassifiedEmail.summary.ilike(like),
            )
        )
    if sender:
        base = base.where(ClassifiedEmail.sender.ilike(f"%{sender}%"))
    if read is True:
        base = base.where(ClassifiedEmail.read_at.is_not(None))
    elif read is False:
        base = base.where(ClassifiedEmail.read_at.is_(None))

    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(ClassifiedEmail.id.desc()).limit(limit).offset(offset)
    ).all()

    # Lazy refresh: kick off a poll in the background if the user is eligible
    # and their last run is older than the debounce window. Returns the
    # already-classified rows immediately; new ones appear on the next refresh.
    if scheduler_svc.should_lazy_refresh(db, user.id):
        background.add_task(scheduler_svc.poll_for_user, user.id)

    return EmailsPage(
        items=[EmailOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/mark-all-read", response_model=MarkAllReadOut)
def mark_all_read(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
    category: str | None = Query(None),
    q: str | None = Query(None),
    sender: str | None = Query(None),
    from_: datetime | None = Query(None, alias="from"),
    to: datetime | None = None,
) -> MarkAllReadOut:
    stmt = (
        select(ClassifiedEmail.id)
        .join(Run, Run.id == ClassifiedEmail.run_id)
        .where(Run.user_id == user.id, ClassifiedEmail.read_at.is_(None))
    )
    if category:
        stmt = stmt.where(ClassifiedEmail.category == category)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(
                ClassifiedEmail.subject.ilike(like),
                ClassifiedEmail.sender.ilike(like),
                ClassifiedEmail.summary.ilike(like),
            )
        )
    if sender:
        stmt = stmt.where(ClassifiedEmail.sender.ilike(f"%{sender}%"))
    if from_ is not None:
        stmt = stmt.where(ClassifiedEmail.classified_at >= from_)
    if to is not None:
        stmt = stmt.where(ClassifiedEmail.classified_at <= to)

    ids = list(db.scalars(stmt).all())
    if ids:
        db.execute(
            update(ClassifiedEmail)
            .where(ClassifiedEmail.id.in_(ids))
            .values(read_at=datetime.now(timezone.utc))
        )
        db.commit()
    return MarkAllReadOut(updated=len(ids))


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
    detail = EmailDetail.model_validate(row)
    detail.body_html = _rewrite_img_src_to_proxy(detail.body_html)
    return detail


@router.patch("/{email_id}", status_code=204)
def mark_email_read(
    email_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> None:
    row = db.scalar(
        select(ClassifiedEmail)
        .join(Run, Run.id == ClassifiedEmail.run_id)
        .where(ClassifiedEmail.id == email_id, Run.user_id == user.id)
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Email not found")
    if row.read_at is None:
        row.read_at = datetime.now(timezone.utc)
        db.commit()
