"""Tests for the HMAC image-proxy signing/verification + SSRF guard.

The HTTP fetch path itself is exercised manually — mocking httpx.Client.stream
brings little value vs the cost of brittle test setup, and the route is small.
"""

from __future__ import annotations

from api.routers.emails import _rewrite_img_src_to_proxy
from api.services.image_proxy import (
    is_safe_target,
    sign_url,
    verify_signed_url,
)


class TestSignVerify:
    def test_roundtrip(self):
        url = "https://example.com/path/to/cat.jpg?x=1&y=2"
        payload, sig = sign_url(url)
        assert verify_signed_url(payload, sig) == url

    def test_tampered_sig(self):
        payload, _ = sign_url("https://example.com/a.png")
        assert verify_signed_url(payload, "AAAA") is None

    def test_tampered_payload(self):
        payload, sig = sign_url("https://example.com/a.png")
        # Flip a byte
        bad = "X" + payload[1:]
        assert verify_signed_url(bad, sig) is None

    def test_url_with_unicode(self):
        url = "https://example.com/猫.jpg"
        payload, sig = sign_url(url)
        assert verify_signed_url(payload, sig) == url


class TestSSRFGuard:
    def test_blocks_loopback_v4(self):
        assert not is_safe_target("http://127.0.0.1/foo")

    def test_blocks_loopback_v6(self):
        assert not is_safe_target("http://[::1]/foo")

    def test_blocks_ipv4_mapped_ipv6_loopback(self):
        # ::ffff:127.0.0.1 — DNS could return this for a hostile host.
        # The unwrap step must catch it.
        from unittest.mock import patch

        with patch(
            "api.services.image_proxy.socket.getaddrinfo",
            return_value=[(0, 0, 0, "", ("::ffff:127.0.0.1", 0, 0, 0))],
        ):
            assert not is_safe_target("http://attacker.example/x")

    def test_blocks_ipv4_mapped_ipv6_metadata(self):
        from unittest.mock import patch

        with patch(
            "api.services.image_proxy.socket.getaddrinfo",
            return_value=[(0, 0, 0, "", ("::ffff:169.254.169.254", 0, 0, 0))],
        ):
            assert not is_safe_target("http://attacker.example/x")

    def test_blocks_rfc1918(self):
        for u in [
            "http://10.0.0.1/",
            "http://172.16.5.4/",
            "http://192.168.1.1/",
        ]:
            assert not is_safe_target(u), u

    def test_blocks_metadata(self):
        assert not is_safe_target("http://169.254.169.254/latest/meta-data/")

    def test_blocks_non_http(self):
        assert not is_safe_target("file:///etc/passwd")
        assert not is_safe_target("ftp://example.com/")
        assert not is_safe_target("javascript:alert(1)")

    def test_allows_public_https(self):
        # google.com always resolves to public IPs.
        assert is_safe_target("https://www.google.com/")


class TestRewriteImgSrc:
    def test_rewrites_http_and_https(self):
        html = '<img src="http://a.example/x.png"><img src="https://b.example/y.gif">'
        out = _rewrite_img_src_to_proxy(html)
        assert out.count("/img-proxy?u=") == 2
        assert "http://a.example" not in out
        assert "https://b.example" not in out

    def test_preserves_data_and_cid(self):
        html = (
            '<img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=">'
            '<img src="cid:embedded@123">'
        )
        out = _rewrite_img_src_to_proxy(html)
        assert "data:image/gif" in out
        assert "cid:embedded@123" in out
        assert "/img-proxy" not in out

    def test_handles_single_quotes_and_attrs(self):
        html = "<img alt='x' src='https://c.example/z.jpg' width=\"40\">"
        out = _rewrite_img_src_to_proxy(html)
        assert "/img-proxy?u=" in out
        assert "width=\"40\"" in out
        assert "alt='x'" in out

    def test_none_passthrough(self):
        assert _rewrite_img_src_to_proxy(None) is None
        assert _rewrite_img_src_to_proxy("") == ""

    def test_does_not_corrupt_other_attrs_with_same_url(self):
        # If `data-original` carries the same URL string, only `src` should
        # be rewritten. The tracker check earlier was rewriting both.
        html = (
            '<img data-original="http://x.example/p.png" '
            'src="http://x.example/p.png">'
        )
        out = _rewrite_img_src_to_proxy(html)
        assert out.count("/img-proxy?u=") == 1
        assert 'data-original="http://x.example/p.png"' in out

    def test_rewrites_unquoted_src(self):
        # Browsers render bare `src=http://...` so we must too — otherwise
        # the tracking pixel leaks the user's IP unrewritten.
        html = '<img src=http://a.example/x.png>'
        out = _rewrite_img_src_to_proxy(html)
        assert "/img-proxy?u=" in out
        assert "http://a.example" not in out
