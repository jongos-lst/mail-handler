"""Endpoints called by trusted callers, not the dashboard.

Everything here is gated by `x-cron-secret` matching `settings.cron_shared_secret`.
The route is `include_in_schema=False` so it doesn't show up in OpenAPI.
"""

from __future__ import annotations

import hmac
import logging

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException

from api.config import settings
from api.services import scheduler as scheduler_svc

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/internal", tags=["internal"], include_in_schema=False)


def _verify(x_cron_secret: str | None) -> None:
    expected = settings.cron_shared_secret
    if not expected:
        # Misconfigured server: refuse rather than accept anything. The
        # alternative — letting the route be open — would be a security hole.
        raise HTTPException(status_code=503, detail="Cron secret not configured")
    if not x_cron_secret or not hmac.compare_digest(expected, x_cron_secret):
        raise HTTPException(status_code=403, detail="Bad cron secret")


@router.post("/poll")
def poll(
    background: BackgroundTasks,
    x_cron_secret: str | None = Header(default=None),
) -> dict[str, str]:
    """Kick off `poll_all_eligible` on a background thread and return immediately.

    Cron callers should treat this as fire-and-forget: a 202 means "we accepted
    the trigger", not "every user has finished classifying their inbox". The
    actual poll usually takes seconds-to-minutes per eligible user.
    """
    _verify(x_cron_secret)
    background.add_task(scheduler_svc.poll_all_eligible)
    logger.info("Cron poll accepted")
    return {"status": "accepted"}
