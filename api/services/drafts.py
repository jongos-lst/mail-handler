"""Build Gmail drafts from LangChain-composed content.

Encodes RFC822 messages and calls `users.drafts.create`. For replies, fetches
Message-ID and threadId from the source email so the draft lands in the
correct Gmail thread.
"""

from __future__ import annotations

import base64
import logging
from email.message import EmailMessage
from typing import Any

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

logger = logging.getLogger(__name__)


def build_raw_message(
    *,
    to_address: str | None,
    subject: str,
    body: str,
    in_reply_to: str | None = None,
    references: str | None = None,
) -> str:
    """Return base64url-encoded RFC822 bytes."""
    msg = EmailMessage()
    if to_address:
        msg["To"] = to_address
    msg["Subject"] = subject
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = references or in_reply_to
    msg.set_content(body)
    return base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")


def create_gmail_draft(
    *,
    creds: Credentials,
    raw: str,
    thread_id: str | None = None,
) -> dict[str, Any]:
    """POST users.drafts.create. Returns draft resource dict."""
    service = build("gmail", "v1", credentials=creds, cache_discovery=False)
    message: dict[str, Any] = {"raw": raw}
    if thread_id:
        message["threadId"] = thread_id
    draft = service.users().drafts().create(
        userId="me", body={"message": message}
    ).execute()
    logger.info("Created Gmail draft id=%s thread=%s", draft.get("id"), thread_id)
    return draft  # type: ignore[no-any-return]


def fetch_message_meta(creds: Credentials, gmail_message_id: str) -> dict[str, str | None]:
    """Return {'message_id_header', 'thread_id', 'from'} for reply threading."""
    service = build("gmail", "v1", credentials=creds, cache_discovery=False)
    msg = service.users().messages().get(
        userId="me",
        id=gmail_message_id,
        format="metadata",
        metadataHeaders=["Message-ID", "From"],
    ).execute()
    headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
    return {
        "message_id_header": headers.get("message-id"),
        "thread_id": msg.get("threadId"),
        "from": headers.get("from"),
    }
