"""Symmetric encryption for OAuth tokens + user-supplied API keys.

Backed by `cryptography.fernet` with a single key from `APP_ENCRYPTION_KEY`.
Rotating the key today means re-encrypting existing rows; accept that and
document it if rotation ever happens.
"""

from __future__ import annotations

from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from api.config import settings


class EncryptionKeyMissing(RuntimeError):
    """Raised when APP_ENCRYPTION_KEY is not configured."""


@lru_cache(maxsize=1)
def _fernet() -> Fernet:
    key = settings.app_encryption_key
    if not key:
        raise EncryptionKeyMissing(
            "APP_ENCRYPTION_KEY is missing. Generate with "
            '`python -c "from cryptography.fernet import Fernet; '
            'print(Fernet.generate_key().decode())"` and set it in api/.env.'
        )
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as e:
        raise ValueError("Failed to decrypt — key rotated or corrupt ciphertext") from e
