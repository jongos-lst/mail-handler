"""Sheet helpers — initialize destination tabs. No Drive API.

The user pastes a sheet URL (parsed in /settings); we only need Sheets scope
to inspect and add tabs on the spreadsheet they already own.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from api.db.base import get_session
from api.db.models import User, UserSettings
from api.deps import get_current_user, get_user_credentials

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sheets", tags=["sheets"])

REQUIRED_TABS = [
    "Job Alerts",
    "Job Applications",
    "Subscriptions",
    "E-Invoices",
    "Travel Bookings",
    "Others",
]


@router.post("/initialize")
def initialize_sheet(
    user: User = Depends(get_current_user),
    creds: Credentials = Depends(get_user_credentials),
    db: Session = Depends(get_session),
) -> dict:
    s = db.get(UserSettings, user.id)
    if s is None or not s.sheet_id:
        raise HTTPException(
            status_code=400,
            detail="No sheet_id set — PUT /settings with sheet_url first",
        )

    service = build("sheets", "v4", credentials=creds, cache_discovery=False)
    try:
        meta = service.spreadsheets().get(spreadsheetId=s.sheet_id).execute()
    except Exception as e:  # noqa: BLE001
        raise HTTPException(
            status_code=400,
            detail=f"Cannot open spreadsheet: {e}",
        ) from e

    existing = {sh["properties"]["title"] for sh in meta.get("sheets", [])}
    missing = [t for t in REQUIRED_TABS if t not in existing]

    if not missing:
        return {"created": [], "existing": sorted(existing)}

    service.spreadsheets().batchUpdate(
        spreadsheetId=s.sheet_id,
        body={"requests": [{"addSheet": {"properties": {"title": t}}} for t in missing]},
    ).execute()
    logger.info("Sheets initialized for user_id=%s: added=%s", user.id, missing)
    return {"created": missing, "existing": sorted(existing | set(missing))}
