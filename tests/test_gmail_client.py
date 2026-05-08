import base64
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from src.gmail_client import GmailClient


def _make_client() -> GmailClient:
    """Create a GmailClient with a mocked Google API service."""
    with patch("src.gmail_client.build") as mock_build:
        mock_build.return_value = MagicMock()
        return GmailClient(credentials=MagicMock())


class TestExtractBody:
    def test_plain_text_body(self):
        client = _make_client()
        encoded = base64.urlsafe_b64encode(b"Hello World").decode()
        payload = {"body": {"data": encoded}}
        assert client._extract_body(payload) == "Hello World"

    def test_multipart_plain_text(self):
        client = _make_client()
        encoded = base64.urlsafe_b64encode(b"Body content").decode()
        payload = {
            "parts": [
                {"mimeType": "text/plain", "body": {"data": encoded}},
                {"mimeType": "text/html", "body": {"data": "ignored"}},
            ]
        }
        assert client._extract_body(payload) == "Body content"

    def test_multipart_alternative_nested(self):
        client = _make_client()
        encoded = base64.urlsafe_b64encode(b"Nested body").decode()
        payload = {
            "parts": [
                {
                    "mimeType": "multipart/alternative",
                    "parts": [
                        {"mimeType": "text/plain", "body": {"data": encoded}},
                    ],
                }
            ]
        }
        assert client._extract_body(payload) == "Nested body"

    def test_empty_payload(self):
        client = _make_client()
        assert client._extract_body({}) == ""

    def test_no_text_plain(self):
        client = _make_client()
        payload = {
            "parts": [
                {"mimeType": "text/html", "body": {"data": "html only"}},
            ]
        }
        assert client._extract_body(payload) == ""


class TestExtractHtmlBody:
    def test_html_single_part(self):
        client = _make_client()
        encoded = base64.urlsafe_b64encode(b"<p>hi</p>").decode()
        payload = {"mimeType": "text/html", "body": {"data": encoded}}
        assert client._extract_html_body(payload) == "<p>hi</p>"

    def test_html_in_multipart_alternative(self):
        client = _make_client()
        encoded = base64.urlsafe_b64encode(b"<h1>x</h1>").decode()
        payload = {
            "parts": [
                {"mimeType": "text/plain", "body": {"data": "ignored"}},
                {"mimeType": "text/html", "body": {"data": encoded}},
            ]
        }
        assert client._extract_html_body(payload) == "<h1>x</h1>"

    def test_html_nested_multipart_related(self):
        client = _make_client()
        encoded = base64.urlsafe_b64encode(b"<p>nested</p>").decode()
        payload = {
            "parts": [
                {
                    "mimeType": "multipart/related",
                    "parts": [
                        {
                            "mimeType": "multipart/alternative",
                            "parts": [
                                {"mimeType": "text/plain", "body": {"data": "t"}},
                                {"mimeType": "text/html", "body": {"data": encoded}},
                            ],
                        }
                    ],
                }
            ]
        }
        assert client._extract_html_body(payload) == "<p>nested</p>"

    def test_no_html_returns_empty(self):
        client = _make_client()
        payload = {"parts": [{"mimeType": "text/plain", "body": {"data": "t"}}]}
        assert client._extract_html_body(payload) == ""

    def test_empty_payload(self):
        client = _make_client()
        assert client._extract_html_body({}) == ""


class TestDateRangeQuery:
    def test_query_construction_with_to_date(self):
        client = _make_client()
        # Mock fetch_emails to capture the query string
        client.fetch_emails = MagicMock(return_value=[])
        client.fetch_emails_in_date_range(from_date="2024-01-15", to_date="2024-01-15")

        call_args = client.fetch_emails.call_args[0][0]
        assert "after:2024/01/15" in call_args
        # to_date is exclusive in Gmail, so 2024-01-15 → before:2024/01/16
        assert "before:2024/01/16" in call_args

    def test_query_construction_without_to_date(self):
        client = _make_client()
        client.fetch_emails = MagicMock(return_value=[])
        client.fetch_emails_in_date_range(from_date="2024-06-01")

        call_args = client.fetch_emails.call_args[0][0]
        assert "after:2024/06/01" in call_args
        assert "before:" in call_args  # should be tomorrow's date

    def test_date_format_conversion(self):
        client = _make_client()
        client.fetch_emails = MagicMock(return_value=[])
        client.fetch_emails_in_date_range(from_date="2024-12-25", to_date="2024-12-31")

        call_args = client.fetch_emails.call_args[0][0]
        # Hyphens should be converted to slashes
        assert "after:2024/12/25" in call_args
        assert "before:2025/01/01" in call_args


class TestFetchEmailsSince:
    def test_builds_after_query(self):
        client = _make_client()
        client.fetch_emails = MagicMock(return_value=[])
        since = datetime(2025, 11, 15, 9, 0, tzinfo=timezone.utc)

        client.fetch_emails_since(since)

        assert client.fetch_emails.call_args[0][0] == "after:2025/11/15"

    def test_naive_datetime_treated_as_utc(self):
        client = _make_client()
        client.fetch_emails = MagicMock(return_value=[])
        since = datetime(2025, 11, 15, 9, 0)

        client.fetch_emails_since(since)

        assert client.fetch_emails.call_args[0][0] == "after:2025/11/15"

    def test_non_utc_timezone_normalized(self):
        client = _make_client()
        client.fetch_emails = MagicMock(return_value=[])
        # 2025-11-15 02:00 UTC == 2025-11-14 21:00 in UTC-5; both round to
        # the UTC date (2025/11/15).
        from datetime import timedelta
        tz_minus5 = timezone(timedelta(hours=-5))
        since = datetime(2025, 11, 14, 21, 0, tzinfo=tz_minus5)

        client.fetch_emails_since(since)

        assert client.fetch_emails.call_args[0][0] == "after:2025/11/15"
