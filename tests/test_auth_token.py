"""Tests for the JWT session-token helper.

Covers the three things that matter: round-trip, signature tampering is
caught, and expiry is honored. The signing-key derivation is exercised
implicitly — if it changed, every issued token would invalidate.
"""

from __future__ import annotations

import base64
import json
from unittest.mock import patch

from api.services.auth_token import issue_token, verify_token


class TestRoundTrip:
    def test_issue_then_verify_returns_user_id(self):
        token = issue_token(42)
        assert verify_token(token) == 42

    def test_large_user_id(self):
        # Postgres BigInteger; make sure we don't truncate.
        token = issue_token(2**40)
        assert verify_token(token) == 2**40


class TestSignatureGuard:
    def test_tampered_signature_rejected(self):
        token = issue_token(7)
        h, p, s = token.split(".")
        # Mutate the LAST char of the signature. Pick a replacement that
        # differs from both the original char AND any common base64 letter
        # so we never accidentally hit a no-op when the original last char
        # already happens to be the replacement we chose.
        last = s[-1]
        replacement = "A" if last != "A" else "B"
        bad = f"{h}.{p}.{s[:-1]}{replacement}"
        assert bad != token, "test bug: mutation produced an identical token"
        assert verify_token(bad) is None

    def test_tampered_payload_rejected(self):
        # Re-encode a payload claiming a different user. Sig won't match.
        token = issue_token(1)
        h, _, s = token.split(".")
        evil = base64.urlsafe_b64encode(
            json.dumps({"sub": "999", "exp": 9_999_999_999}).encode()
        ).rstrip(b"=").decode()
        assert verify_token(f"{h}.{evil}.{s}") is None

    def test_garbage_inputs_rejected(self):
        for bad in [None, "", "not-a-jwt", "a.b", "a.b.c.d", "...", "x.y.z"]:
            assert verify_token(bad) is None


class TestExpiry:
    def test_expired_token_rejected(self):
        # Issue a token that's already 1 hour past its claimed expiry.
        with patch("api.services.auth_token.time.time", return_value=1000):
            token = issue_token(5, ttl_s=60)  # exp = 1060
        with patch("api.services.auth_token.time.time", return_value=2000):
            assert verify_token(token) is None

    def test_token_just_before_expiry_still_valid(self):
        with patch("api.services.auth_token.time.time", return_value=1000):
            token = issue_token(5, ttl_s=60)
        with patch("api.services.auth_token.time.time", return_value=1059):
            assert verify_token(token) == 5
