"""Image proxy endpoint — see api/services/image_proxy.py for the design.

    GET /img-proxy?u=<b64url>&sig=<b64url>
"""

from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from api.services.image_proxy import is_safe_target, verify_signed_url

logger = logging.getLogger(__name__)

router = APIRouter(tags=["proxy"])

# Hard caps. 8 MB covers a fat hero JPEG; 8s is generous but bounded.
_MAX_BYTES = 8 * 1024 * 1024
_TIMEOUT_S = 8.0
_MAX_REDIRECTS = 4
_UA = "Mozilla/5.0 (compatible; MailHandlerImageProxy/1.0)"


@router.get("/img-proxy")
def img_proxy(
    u: str = Query(..., description="URL-safe base64 of the original URL"),
    sig: str = Query(..., description="HMAC signature"),
) -> Response:
    original = verify_signed_url(u, sig)
    if original is None:
        raise HTTPException(status_code=403, detail="Bad signature")
    if not is_safe_target(original):
        raise HTTPException(status_code=400, detail="Refused target")

    try:
        # Manual redirect loop — `follow_redirects=True` would let an attacker
        # hop from a public URL to 169.254.169.254 / RFC1918, bypassing the
        # SSRF guard. We re-validate every Location header.
        with httpx.Client(
            follow_redirects=False,
            timeout=_TIMEOUT_S,
            headers={"User-Agent": _UA, "Accept": "image/*,*/*;q=0.8"},
        ) as client:
            target = original
            for _ in range(_MAX_REDIRECTS + 1):
                # `stream` keeps the body unread so we can resolve redirects
                # cheaply and abort large responses before buffering them.
                with client.stream("GET", target) as resp:
                    if resp.is_redirect:
                        next_url = resp.headers.get("location") or ""
                        next_url = str(httpx.URL(target).join(next_url))
                        if not is_safe_target(next_url):
                            raise HTTPException(
                                status_code=400, detail="Refused redirect target"
                            )
                        target = next_url
                        continue

                    if resp.status_code != 200:
                        logger.info("img-proxy upstream %s for %s", resp.status_code, target)
                        raise HTTPException(status_code=502, detail="Upstream error")

                    ct = (resp.headers.get("content-type") or "").lower().split(";", 1)[0].strip()
                    if not ct.startswith("image/"):
                        logger.info("img-proxy non-image content-type %s for %s", ct, target)
                        raise HTTPException(status_code=415, detail="Not an image")
                    # SVG carries scriptable XML; reject defensively even though
                    # the email body renders inside a sandboxed iframe.
                    if ct in ("image/svg+xml", "image/svg"):
                        raise HTTPException(status_code=415, detail="SVG not allowed")

                    chunks: list[bytes] = []
                    total = 0
                    for chunk in resp.iter_bytes():
                        total += len(chunk)
                        if total > _MAX_BYTES:
                            raise HTTPException(status_code=413, detail="Image too large")
                        chunks.append(chunk)
                    body = b"".join(chunks)
                    break
            else:
                raise HTTPException(status_code=502, detail="Too many redirects")
    except HTTPException:
        raise
    except (httpx.RequestError, httpx.TimeoutException) as e:
        logger.info("img-proxy fetch failed for %s: %s", original, e)
        raise HTTPException(status_code=502, detail="Fetch failed") from e

    return Response(
        content=body,
        media_type=ct,
        headers={
            # Browsers happily cache; keeps load off both the proxy and the
            # sender CDN. Public is fine — content is non-personal.
            "Cache-Control": "public, max-age=86400, immutable",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
        },
    )
