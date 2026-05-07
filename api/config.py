"""Runtime configuration for the FastAPI service.

All settings are loaded from environment variables (or a `.env` file at repo root
or inside `api/`). Secrets must never be committed — see `.env.example`.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Load .env from api/ first, then fall back to repo root (for shared creds).
_API_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _API_DIR.parent
load_dotenv(_API_DIR / ".env")
load_dotenv(_REPO_ROOT / ".env")

# Google expands `email`/`profile` scopes into `userinfo.email`/`userinfo.profile`
# in token responses; oauthlib treats that as a scope-changed error. Relax it.
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")


class Settings:
    """Centralized settings accessor. Import `settings` from this module."""

    # --- App
    app_name: str = "mail-handler-api"
    env: str = os.getenv("APP_ENV", "dev")
    debug: bool = os.getenv("APP_DEBUG", "false").lower() == "true"

    # --- CORS
    cors_origins: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,https://mail-handler.vercel.app",
        ).split(",")
        if origin.strip()
    ]

    # --- Database
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./mail_handler.db")

    # --- Crypto
    app_encryption_key: str | None = os.getenv("APP_ENCRYPTION_KEY")

    # --- Cron / internal endpoints
    # Shared secret guarding `/internal/poll`. The GH Actions cron sends this
    # in the `x-cron-secret` header; the route rejects mismatches with 403.
    # Generate with `python -c 'import secrets; print(secrets.token_urlsafe(32))'`.
    cron_shared_secret: str | None = os.getenv("CRON_SHARED_SECRET")

    # --- Google OAuth
    google_client_id: str | None = os.getenv("GOOGLE_CLIENT_ID")
    google_client_secret: str | None = os.getenv("GOOGLE_CLIENT_SECRET")
    google_redirect_uri: str = os.getenv(
        "GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/callback"
    )
    google_scopes: list[str] = [
        "openid",
        "email",
        "profile",
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/spreadsheets",
    ]

    # --- LLM providers
    llm_provider: str = os.getenv("LLM_PROVIDER", "ollama")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "https://ollama.com")
    ollama_api_key: str | None = os.getenv("OLLAMA_API_KEY")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "minimax-m2.7:cloud")
    groq_api_key: str | None = os.getenv("GROQ_API_KEY")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    google_ai_api_key: str | None = os.getenv("GOOGLE_AI_API_KEY")
    openrouter_api_key: str | None = os.getenv("OPENROUTER_API_KEY")

    # --- Pipeline
    pipeline_throttle_s: float = float(os.getenv("PIPELINE_THROTTLE_S", "10"))

    # --- Frontend url (for OAuth redirects post-auth)
    web_url: str = os.getenv("WEB_URL", "http://localhost:3000")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
