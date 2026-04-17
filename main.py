import os
import time
import logging
import argparse
from typing import TypedDict
from openai import RateLimitError
try:
    from google.api_core.exceptions import ResourceExhausted
except ImportError:
    ResourceExhausted = None  # type: ignore[assignment,misc]
from config import (
    get_google_credentials, GOOGLE_SHEET_ID,
    OPENROUTER_API_KEY, GOOGLE_AI_API_KEY, LLM_PROVIDER, OLLAMA_BASE_URL,
)
from src.model import JobAlert, JobApplication, Subscription, EInvoice, TravelBooking, Others
from src.gmail_client import GmailClient
from src.sheet_client import SheetsClient
from src.ai_agent import ExtractionAgent

os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("logs/app.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


class CategoryEntry(TypedDict):
    schema: type
    tab: str


CATEGORY_REGISTRY: dict[str, CategoryEntry] = {
    "Job Alerts":       {"schema": JobAlert,       "tab": "Job Alerts"},
    "Job Applications": {"schema": JobApplication, "tab": "Job Applications"},
    "Subscriptions":    {"schema": Subscription,   "tab": "Subscriptions"},
    "E-Invoices":       {"schema": EInvoice,       "tab": "E-Invoices"},
    "Travel Bookings":  {"schema": TravelBooking,  "tab": "Travel Bookings"},
    "Others":           {"schema": Others,          "tab": "Others"},
}


def _to_row(model: object, date_col: str) -> list[str]:
    """Convert a Pydantic model to a Sheet row, prepending the date column."""
    values = [str(v) if v is not None else "" for v in model.model_dump().values()]  # type: ignore[union-attr]
    return [date_col] + values


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AI Email Extraction Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
Examples:
  python main.py                                               # all unread (default)
  python main.py --mode date-range --from-date 2024-01-15      # single day
  python main.py --mode date-range --from-date 2024-01-01 --to-date 2024-01-31
""",
    )
    parser.add_argument("--mode", choices=["unread", "date-range"], default="unread",
                        help="Fetch mode (default: unread)")
    parser.add_argument("--from-date", metavar="YYYY-MM-DD",
                        help="Start date for date-range mode")
    parser.add_argument("--to-date", metavar="YYYY-MM-DD", default=None,
                        help="End date for date-range mode (default: today)")
    return parser.parse_args()


def process_emails(emails: list[dict], agent: ExtractionAgent, sheets: SheetsClient, gmail: GmailClient):
    """Classify, extract, and write each email to its corresponding Sheet tab."""
    logger.info(f"Processing {len(emails)} email(s)...")

    for email in emails:
        try:
            sender = email.get("sender", "")
            date_received = email.get("date_received", "")

            # 1. Classify
            category_name = agent.classify_email(
                subject=email["subject"], sender=sender,
                date_received=date_received, body=email["body"],
            )
            category = CATEGORY_REGISTRY.get(category_name)
            if not category:
                logger.warning(f"Unknown category '{category_name}' — skipping.")
                continue
            time.sleep(10)

            # 2. Extract + write
            if category_name == "Job Alerts":
                jobs = agent.extract_job_alerts(
                    subject=email["subject"], sender=sender,
                    date_received=date_received, body=email["body"],
                )
                time.sleep(1)
                for job in jobs:
                    sheets.append_row(category["tab"], _to_row(job, date_received))
                logger.info(f"Written {len(jobs)} job row(s) for '{email['subject']}'.")
            else:
                parsed = agent.extract_data(
                    subject=email["subject"], sender=sender,
                    date_received=date_received, body=email["body"],
                    schema=category["schema"],
                )
                time.sleep(10)
                sheets.append_row(category["tab"], _to_row(parsed, date_received))
                logger.info(f"Written to '{category['tab']}' for '{email['subject']}'.")

            # 3. Mark as read
            gmail.mark_as_read(email["id"])

        except (RateLimitError, *([ResourceExhausted] if ResourceExhausted else [])) as e:
            logger.error(f"Quota exhausted ({email['id']}). Aborting — remaining emails left unread. {e}")
            break
        except Exception as e:
            logger.error(f"Pipeline failed for {email['id']}. Left as unread. {e}")

        time.sleep(1)


def main():
    args = parse_args()

    if args.mode == "date-range" and not args.from_date:
        logger.error("--from-date is required for date-range mode.")
        raise SystemExit(1)

    logger.info(f"Starting pipeline [mode={args.mode}]")

    try:
        creds = get_google_credentials()
        gmail = GmailClient(credentials=creds)
        sheets = SheetsClient(credentials=creds, spreadsheet_id=GOOGLE_SHEET_ID)
        api_key = GOOGLE_AI_API_KEY if LLM_PROVIDER == "gemini" else OPENROUTER_API_KEY
        agent = ExtractionAgent(
            provider=LLM_PROVIDER, api_key=api_key,
            base_url=OLLAMA_BASE_URL if LLM_PROVIDER == "ollama" else None,
        )
    except Exception as e:
        logger.critical(f"Failed to initialize clients: {e}")
        return

    if args.mode == "date-range":
        logger.info(f"Date-range: from={args.from_date}, to={args.to_date or 'today'}")
        emails = gmail.fetch_emails_in_date_range(from_date=args.from_date, to_date=args.to_date)
    else:
        emails = gmail.fetch_all_unread_emails()

    if not emails:
        logger.info("No emails found.")
        return

    process_emails(emails, agent, sheets, gmail)
    logger.info("Pipeline completed.")


if __name__ == "__main__":
    main()