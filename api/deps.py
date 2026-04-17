"""FastAPI dependencies — auth + per-user Google credentials."""

from __future__ import annotations

from fastapi import Cookie, Depends, HTTPException
from google.oauth2.credentials import Credentials
from sqlalchemy.orm import Session

from api.db.base import get_session
from api.db.models import User
from api.routers.auth import SESSION_COOKIE
from api.services.oauth import load_user_credentials


def get_current_user(
    mh_user_id: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_session),
) -> User:
    if not mh_user_id:
        raise HTTPException(status_code=401, detail="Not signed in")
    user = db.get(User, int(mh_user_id))
    if user is None:
        raise HTTPException(status_code=401, detail="Stale session")
    return user


def get_user_credentials(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> Credentials:
    return load_user_credentials(db, user.id)
