"""Google OAuth endpoints.

Flow:
    1. Frontend opens `/auth/login` → 302 to Google's consent page.
    2. Google redirects to `/auth/callback?code=...&state=...`.
    3. We exchange the code, upsert User + OAuthToken, mint a JWT, and
       redirect to `${WEB_URL}/auth/complete?token=<jwt>`. The frontend
       captures the token from the URL, stashes it in localStorage, and
       sends it as `Authorization: Bearer <jwt>` on every subsequent
       request.

Why bearer-in-localStorage instead of an HttpOnly cookie:
- Vercel and Render are different sites. Cross-site cookies require
  `SameSite=None; Secure`, which Brave Shields and Safari ITP block by
  default. Bearer tokens travel in the request body / header and are
  not subject to those policies.
- Trade-off: localStorage tokens are reachable to JS, so the frontend
  must keep the surface area tight (no `eval`, sanitize email-body
  iframes — already done).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from api.config import settings
from api.db.base import get_session
from api.db.models import User
from api.services import oauth
from api.services.auth_token import issue_token, verify_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

STATE_COOKIE = "mh_oauth_state"
VERIFIER_COOKIE = "mh_oauth_verifier"


@router.get("/login")
def login() -> RedirectResponse:
    url, state, verifier = oauth.build_authorize_url()
    resp = RedirectResponse(url=url, status_code=302)
    # State + verifier still ride cookies — they only need to survive the
    # top-level navigation back from Google to /auth/callback, which works
    # fine with SameSite=Lax.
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

    token = issue_token(user.id)

    # Land on a frontend route that captures the token from the URL fragment
    # and stores it in localStorage, then replaces the URL so the token doesn't
    # linger in browser history. We use the query string (not the fragment) so
    # the redirect_url survives the server-side 302 — the frontend strips it
    # immediately after reading.
    target = f"{settings.web_url}/auth/complete?token={token}"
    resp = RedirectResponse(url=target, status_code=302)
    resp.delete_cookie(STATE_COOKIE, path="/auth")
    resp.delete_cookie(VERIFIER_COOKIE, path="/auth")
    return resp


@router.post("/logout")
def logout() -> dict[str, bool]:
    # Stateless tokens — there's nothing to revoke server-side. The frontend
    # drops the token from localStorage; the JWT's exp eventually invalidates
    # any leaked copy. If we ever need server-side revocation, add a denylist
    # keyed on JWT id (jti).
    return {"ok": True}


@router.get("/me")
def me(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_session),
) -> dict[str, object]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Not signed in")
    user_id = verify_token(authorization.split(" ", 1)[1].strip())
    if user_id is None:
        raise HTTPException(status_code=401, detail="Stale or invalid session")

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Stale session")
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "picture": user.picture,
    }
