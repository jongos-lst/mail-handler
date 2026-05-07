"""Stateless JWT session tokens (HS256, no external dependency).

Issued by /auth/callback after Google OAuth succeeds, then carried by the
frontend in localStorage and sent as `Authorization: Bearer <token>` on
every API request. Replaces the prior cookie-based session, which broke
in Brave (Shields blocks cross-site cookies) and Safari (ITP blocks
third-party cookies in third-party contexts) — both of which Vercel ↔
Render deployments hit by default.

The signing key is derived from `APP_ENCRYPTION_KEY` via HMAC-SHA256 with
a domain-separator label. That keeps the JWT secret distinct from the
Fernet key used for OAuth tokens (key separation: a future Fernet
weakness or rotation event doesn't invalidate every issued JWT, and vice
versa).
"""

from __future__ import annotations

import base64
import hmac
import json
import time
from hashlib import sha256

from api.config import settings

_DEFAULT_TTL_S = 30 * 24 * 60 * 60  # 30 days
_DOMAIN_SEPARATOR = b"mh-jwt-session-v1"


def _signing_key() -> bytes:
    """HKDF-style domain separation: derive a JWT subkey from the master key
    so a JWT compromise doesn't bleed into the Fernet path (or vice versa)."""
    base = settings.app_encryption_key
    if not base:
        raise RuntimeError(
            "APP_ENCRYPTION_KEY is missing — cannot sign session tokens."
        )
    base_bytes = base.encode("utf-8") if isinstance(base, str) else base
    return hmac.new(base_bytes, _DOMAIN_SEPARATOR, sha256).digest()


def _b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def issue_token(user_id: int, ttl_s: int = _DEFAULT_TTL_S) -> str:
    header = _b64url(b'{"alg":"HS256","typ":"JWT"}')
    payload = _b64url(
        json.dumps(
            {"sub": str(user_id), "iat": int(time.time()), "exp": int(time.time()) + ttl_s},
            separators=(",", ":"),
        ).encode("utf-8")
    )
    msg = f"{header}.{payload}".encode("ascii")
    sig = _b64url(hmac.new(_signing_key(), msg, sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_token(token: str | None) -> int | None:
    """Returns user_id on success, None on any failure (bad sig, expired,
    malformed, missing). Constant-time signature compare."""
    if not token or token.count(".") != 2:
        return None
    header_b64, payload_b64, sig_b64 = token.split(".")
    msg = f"{header_b64}.{payload_b64}".encode("ascii")
    expected = _b64url(hmac.new(_signing_key(), msg, sha256).digest())
    if not hmac.compare_digest(expected, sig_b64):
        return None
    try:
        data = json.loads(_b64url_decode(payload_b64))
        if int(data.get("exp", 0)) < int(time.time()):
            return None
        return int(data["sub"])
    except (ValueError, KeyError, json.JSONDecodeError):
        return None
