import base64
import logging
from datetime import date, datetime, timedelta, timezone
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

logger = logging.getLogger(__name__)

class GmailClient:
    def __init__(self, credentials: Credentials):
        self.service = build("gmail", "v1", credentials=credentials, cache_discovery=False)

    def fetch_all_unread_emails(self) -> list[dict]:
        """Fetches all unread emails from the inbox."""
        return self.fetch_emails("is:unread")

    def fetch_emails_in_date_range(self, from_date: str, to_date: str | None = None) -> list[dict]:
        """Fetches all emails (read and unread) within a date range.

        Args:
            from_date: Start date, inclusive. Format: YYYY-MM-DD or YYYY/MM/DD.
            to_date:   End date, inclusive. Format: YYYY-MM-DD or YYYY/MM/DD.
                       Defaults to today if not provided.

        Gmail's before: operator is exclusive, so to_date is advanced by 1 day
        to make the range fully inclusive.
        """
        after = from_date.replace("-", "/")

        if to_date:
            end = datetime.strptime(to_date.replace("-", "/"), "%Y/%m/%d").date() + timedelta(days=1)
            before = end.strftime("%Y/%m/%d")
        else:
            before = (date.today() + timedelta(days=1)).strftime("%Y/%m/%d")

        query = f"after:{after} before:{before}"
        logger.info(f"Date-range mode: fetching emails with query: {query}")
        return self.fetch_emails(query)

    def fetch_emails_since(self, since: datetime) -> list[dict]:
        """Fetches all emails (read and unread) received on/after `since`.

        `since` is treated as UTC; naïve datetimes are assumed UTC. Gmail's
        `after:` operator is inclusive at date granularity (YYYY/MM/DD), so
        we round down to the date — a small over-fetch that the pipeline's
        per-user dedup handles cleanly.
        """
        if since.tzinfo is None:
            since = since.replace(tzinfo=timezone.utc)
        else:
            since = since.astimezone(timezone.utc)
        after = since.strftime("%Y/%m/%d")
        query = f"after:{after}"
        logger.info(f"Incremental mode: fetching emails with query: {query}")
        return self.fetch_emails(query)

    def fetch_emails(self, query: str) -> list[dict]:
        """Fetches emails matching a Gmail search query string."""
        logger.info(f"Querying Gmail: {query}")
        results = self.service.users().messages().list(userId="me", q=query).execute()
        messages = results.get("messages", [])

        email_data = []
        for msg in messages:
            msg_id = msg["id"]
            try:
                message = self.service.users().messages().get(userId="me", id=msg_id, format="full").execute()
                payload = message.get("payload", {})
                headers = payload.get("headers", [])

                subject = next((h["value"] for h in headers if h["name"].lower() == "subject"), "No Subject")
                sender = next((h["value"] for h in headers if h["name"].lower() == "from"), "Unknown Sender")
                date_received = next((h["value"] for h in headers if h["name"].lower() == "date"), "Unknown Date")
                body = self._extract_body(payload)
                body_html = self._extract_html_body(payload)

                email_data.append({
                    "date_received": date_received,
                    "id": msg_id,
                    "subject": subject,
                    "sender": sender,
                    "body": body,
                    "body_html": body_html,
                })
            except Exception as e:
                logger.error(f"Failed to fetch details for message {msg_id}: {e}")

        return email_data

    def _extract_body(self, payload: dict) -> str:
        """Recursively extracts plain text body from the email payload."""
        if "data" in payload.get("body", {}):
            data = payload["body"]["data"]
            return base64.urlsafe_b64decode(data).decode("utf-8")

        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("mimeType") == "text/plain":
                    data = part["body"].get("data", "")
                    return base64.urlsafe_b64decode(data).decode("utf-8")
                elif part.get("mimeType") == "multipart/alternative":
                    return self._extract_body(part)
        return ""

    def _extract_html_body(self, payload: dict) -> str:
        """Recursively extracts the text/html part of the payload. Returns '' if none."""
        if payload.get("mimeType") == "text/html" and "data" in payload.get("body", {}):
            return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")
        for part in payload.get("parts", []):
            mime = part.get("mimeType", "")
            if mime == "text/html" and "data" in part.get("body", {}):
                return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
            if mime.startswith("multipart/"):
                found = self._extract_html_body(part)
                if found:
                    return found
        return ""

    def mark_as_read(self, msg_id: str):
        """Removes the UNREAD label from an email."""
        try:
            self.service.users().messages().modify(
                userId="me",
                id=msg_id,
                body={"removeLabelIds": ["UNREAD"]}
            ).execute()
            logger.info(f"Message {msg_id} marked as read.")
        except Exception as e:
            logger.error(f"Failed to mark message {msg_id} as read: {e}")