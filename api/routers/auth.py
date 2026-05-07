"""Google OAuth endpoints.

Flow:
    1. Frontend opens `/auth/login` → 302 to Google's consent page.
    2. Google redirects to `/auth/callback?code=...&state=...`.
    3. We exchange the code, upsert User + OAuthToken, set a signed cookie,
       and redirect to the dashboard.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from api.config import settings
from api.db.base import get_session
from api.services import oauth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

STATE_COOKIE = "mh_oauth_state"
VERIFIER_COOKIE = "mh_oauth_verifier"
SESSION_COOKIE = "mh_user_id"


@router.get("/login")
def login() -> RedirectResponse:
    url, state, verifier = oauth.build_authorize_url()
    resp = RedirectResponse(url=url, status_code=302)
    cookie_secure = settings.env != "dev"
    for name, value in ((STATE_COOKIE, state), (VERIFIER_COOKIE, verifier)):
        resp.set_cookie(
            name,
            value,
            max_age=600,
            httponly=True,
            secure=cookie_secure,
            samesite="lax",
            path="/auth",
        )
    return resp


@router.get("/callback")
def callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    oauth_state: str | None = Cookie(default=None, alias=STATE_COOKIE),
    oauth_verifier: str | None = Cookie(default=None, alias=VERIFIER_COOKIE),
    db: Session = Depends(get_session),
) -> RedirectResponse:
    if error:
        raise HTTPException(status_code=400, detail=f"OAuth error: {error}")
    if not code:
        raise HTTPException(status_code=400, detail="Missing authorization code")
    if not state or not oauth_state or state != oauth_state:
        raise HTTPException(status_code=400, detail="State mismatch — possible CSRF")
    if not oauth_verifier:
        raise HTTPException(
            status_code=400,
            detail="Missing PKCE verifier cookie — restart the login flow",
        )

    creds = oauth.exchange_code_for_tokens(code, oauth_verifier)
    userinfo = oauth.fetch_userinfo(creds)
    user = oauth.upsert_user_and_token(db, creds, userinfo)
    logger.info("OAuth success: user_id=%s email=%s", user.id, user.email)

    resp = RedirectResponse(url=f"{settings.web_url}/dashboard", status_code=302)
    resp.delete_cookie(STATE_COOKIE, path="/auth")
    resp.delete_cookie(VERIFIER_COOKIE, path="/auth")
    # Frontend (Vercel) and backend (Render) live on different sites, so the
    # session cookie has to ride cross-site fetches. SameSite=Lax would only
    # send it on top-level navigations, which means /auth/me from the
    # dashboard's JS would arrive without the cookie and 401. SameSite=None
    # is the only option for cross-site credentials, and browsers reject it
    # without Secure — which is fine because we're https in prod. Local dev
    # falls back to Lax so the cookie still works against http://localhost.
    is_prod = settings.env != "dev"
    resp.set_cookie(
        SESSION_COOKIE,
        str(user.id),
        max_age=60 * 60 * 24 * 30,
        httponly=True,
        secure=is_prod,
        samesite="none" if is_prod else "lax",
        path="/",
    )
    return resp


@router.post("/logout")
def logout(response: Response) -> dict[str, bool]:
    # delete_cookie has to mirror the set_cookie attrs above — Chrome/Safari
    # reject cross-site cookie deletion when SameSite/Secure don't match.
    is_prod = settings.env != "dev"
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        secure=is_prod,
        samesite="none" if is_prod else "lax",
    )
    return {"ok": True}


@router.get("/me")
def me(
    mh_user_id: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_session),
) -> dict[str, object]:
    if not mh_user_id:
        raise HTTPException(status_code=401, detail="Not signed in")
    from api.db.models import User

    user = db.get(User, int(mh_user_id))
    if user is None:
        raise HTTPException(status_code=401, detail="Stale session")
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "picture": user.picture,
    }
