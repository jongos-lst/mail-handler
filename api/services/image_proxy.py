"""HMAC-signed image proxy.

Pattern matches Gmail's `ci{n}.googleusercontent.com/proxy/`:
- We sign every image URL with a server secret so the proxy refuses to fetch
  arbitrary URLs the user couldn't influence.
- The proxy fetches with `Referer:` stripped and a generic UA — sender CDNs
  see Mail Handler's IP, not the user's, and don't get a useful referrer header.
- Content-Type must start with `image/`; everything else is rejected (defends
  against tricked-MIME payloads + drive-by binary downloads).
- Private/loopback/link-local targets are refused (SSRF defense).
"""

from __future__ import annotations

import base64
import hmac
import ipaddress
import socket
from hashlib import sha256
from urllib.parse import urlsplit

from api.config import settings


def _secret() -> bytes:
    """Use the existing app encryption key as the HMAC secret. Falls back to a
    static dev string so local dev still works; production deployments must
    set APP_ENCRYPTION_KEY."""
    key = settings.app_encryption_key or "mh-dev-image-proxy-secret"
    return key.encode("utf-8") if isinstance(key, str) else key


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def sign_url(original_url: str) -> tuple[str, str]:
    """Returns (encoded_payload, sig). Both are URL-safe base64."""
    payload = _b64url(original_url.encode("utf-8"))
    sig = _b64url(hmac.new(_secret(), payload.encode("ascii"), sha256).digest())
    return payload, sig


def verify_signed_url(payload: str, sig: str) -> str | None:
    """Constant-time verify; returns the original URL or None if invalid."""
    expected = _b64url(hmac.new(_secret(), payload.encode("ascii"), sha256).digest())
    if not hmac.compare_digest(expected, sig):
        return None
    try:
        return _b64url_decode(payload).decode("utf-8")
    except Exception:
        return None


_BLOCKED_NETS = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # link-local / metadata
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def is_safe_target(url: str) -> bool:
    """SSRF guard: only allow http(s) targets that resolve to public IPs."""
    try:
        parts = urlsplit(url)
    except Exception:
        return False
    if parts.scheme not in ("http", "https"):
        return False
    host = parts.hostname
    if not host:
        return False
    # Resolve and refuse if any answer is in a blocked range.
    try:
        infos = socket.getaddrinfo(host, None)
    except Exception:
        return False
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            return False
        # Unwrap IPv4-mapped IPv6 (::ffff:x.x.x.x) so loopback/RFC1918 checks
        # match the underlying IPv4 address.
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if any(ip in net for net in _BLOCKED_NETS):
            return False
    return True
