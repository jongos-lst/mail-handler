"""Test-wide setup that has to happen BEFORE any `api.*` import.

`api.config.Settings` reads environment variables once at module load time,
so setting an env var inside a test fixture is too late — by then the
production code has already cached `settings.app_encryption_key = None`.
We set a deterministic test key here, before the first import.

Local dev typically has these in `api/.env` already, but CI doesn't.
"""

from __future__ import annotations

import os

# Fernet keys are 32-byte url-safe base64. Hard-code a fixed test key so
# any signature/encryption assertions are reproducible across runs.
os.environ.setdefault(
    "APP_ENCRYPTION_KEY", "WrcTQrn7d9qg-c0wVXOGrR3MixEoejZKfECrQ-Hl3jY="
)
os.environ.setdefault("CRON_SHARED_SECRET", "test-cron-secret")
