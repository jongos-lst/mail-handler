"""FastAPI dependencies — auth + per-user Google credentials.

Auth is bearer-token in the `Authorization` header (JWT issued by
`/auth/callback`, carried in localStorage on the frontend). The legacy
cookie path is gone because Brave/Safari block cross-site cookies even
with `SameSite=None`, breaking the Vercel ↔ Render split.
"""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException
from google.oauth2.credentials import Credentials
from sqlalchemy.orm import Session

from api.db.base import get_session
from api.db.models import User
from api.services.auth_token import verify_token
from api.services.oauth import load_user_credentials


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_session),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Not signed in")
    token = authorization.split(" ", 1)[1].strip()
    user_id = verify_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Stale or invalid session")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Stale session")
    return user


def get_user_credentials(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
) -> Credentials:
    return load_user_credentials(db, user.id)
