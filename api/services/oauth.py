"""Google OAuth 2.0 flow: authorize URL + code-exchange callback.

Uses `google-auth-oauthlib` to keep parity with the CLI (`config.py`) while
running purely server-side — no browser `flow.run_local_server()` here.
"""

from __future__ import annotations

import os
import secrets
from datetime import datetime, timezone
from typing import Any

# Google returns the canonical scope URIs (e.g. `userinfo.email` instead of
# `email`), which oauthlib flags as a scope-changed mismatch. Relax the check.
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")

from google.auth.transport.requests import Request  # noqa: E402
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.config import settings
from api.db.models import OAuthToken, User, UserSettings
from api.services.crypto import decrypt, encrypt


def _client_config() -> dict[str, Any]:
    if not (settings.google_client_id and settings.google_client_secret):
        raise RuntimeError("GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET not configured")
    return {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_redirect_uri],
        }
    }


def build_authorize_url() -> tuple[str, str, str]:
    """Return (auth_url, state, code_verifier).

    Caller must persist both `state` (CSRF) and `code_verifier` (PKCE) across
    the redirect — typically in HTTP-only cookies — and pass them back into
    `exchange_code_for_tokens()` on the callback.
    """
    flow = Flow.from_client_config(
        _client_config(),
        scopes=settings.google_scopes,
        redirect_uri=settings.google_redirect_uri,
        autogenerate_code_verifier=True,
    )
    state = secrets.token_urlsafe(32)
    url, _ = flow.authorization_url(
        access_type="offline",
        prompt="consent",
        include_granted_scopes="true",
        state=state,
    )
    return url, state, flow.code_verifier


def exchange_code_for_tokens(code: str, code_verifier: str) -> Credentials:
    flow = Flow.from_client_config(
        _client_config(),
        scopes=settings.google_scopes,
        redirect_uri=settings.google_redirect_uri,
    )
    flow.code_verifier = code_verifier
    flow.fetch_token(code=code)
    return flow.credentials


def fetch_userinfo(creds: Credentials) -> dict[str, Any]:
    service = build("oauth2", "v2", credentials=creds, cache_discovery=False)
    return service.userinfo().get().execute()  # type: ignore[no-any-return]


def upsert_user_and_token(
    db: Session, creds: Credentials, userinfo: dict[str, Any]
) -> User:
    """Create or update the user + encrypted OAuth token rows."""
    google_sub: str = userinfo["id"]
    email: str = userinfo["email"]

    user = db.scalar(select(User).where(User.google_sub == google_sub))
    if user is None:
        user = User(
            google_sub=google_sub,
            email=email,
            name=userinfo.get("name"),
            picture=userinfo.get("picture"),
        )
        db.add(user)
        db.flush()
        db.add(UserSettings(user_id=user.id))
    else:
        user.email = email
        user.name = userinfo.get("name") or user.name
        user.picture = userinfo.get("picture") or user.picture

    expiry = creds.expiry
    if expiry is not None and expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)

    existing_token = db.get(OAuthToken, user.id)
    refresh = creds.refresh_token
    if existing_token is None:
        if refresh is None:
            raise RuntimeError(
                "Google did not return a refresh_token — revoke the app in "
                "https://myaccount.google.com/permissions and retry to trigger "
                "the first-consent flow."
            )
        db.add(
            OAuthToken(
                user_id=user.id,
                access_token_enc=encrypt(creds.token),
                refresh_token_enc=encrypt(refresh),
                expiry=expiry or datetime.now(timezone.utc),
                scope=" ".join(creds.scopes or settings.google_scopes),
            )
        )
    else:
        existing_token.access_token_enc = encrypt(creds.token)
        # Refresh token only returned on first consent — keep the old one otherwise.
        if refresh:
            existing_token.refresh_token_enc = encrypt(refresh)
        if expiry is not None:
            existing_token.expiry = expiry
        existing_token.scope = " ".join(creds.scopes or settings.google_scopes)

    db.commit()
    db.refresh(user)
    return user


def load_user_credentials(db: Session, user_id: int) -> Credentials:
    """Decrypt + hydrate a Credentials object. Refreshes if expired, persists back."""
    token = db.get(OAuthToken, user_id)
    if token is None:
        raise LookupError(f"No OAuth token for user_id={user_id}")

    creds = Credentials(
        token=decrypt(token.access_token_enc),
        refresh_token=decrypt(token.refresh_token_enc),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=token.scope.split(),
    )

    if not creds.valid:
        creds.refresh(Request())
        token.access_token_enc = encrypt(creds.token)
        if creds.expiry is not None:
            token.expiry = (
                creds.expiry
                if creds.expiry.tzinfo
                else creds.expiry.replace(tzinfo=timezone.utc)
            )
        db.commit()

    return creds
