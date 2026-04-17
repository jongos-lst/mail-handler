import json
import logging
import re
try:
    from google.api_core.exceptions import ResourceExhausted
except ImportError:
    ResourceExhausted = None  # type: ignore[assignment,misc]
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_ollama.chat_models import ChatOllama  # type: ignore[import-untyped]
from pydantic import BaseModel
from src.model import DraftContent, EmailClassification, EmailSummary, JobAlertList, JobAlert

logger = logging.getLogger(__name__)

BODY_CHAR_LIMIT = 3000
FUNCTION_CALLING_PROVIDERS = {"gemini", "openrouter", "groq"}

CATEGORIES_DESCRIPTION = (
    "- Job Alerts: Emails listing SPECIFIC open job positions with job titles, company names, and apply links. "
    "Typically from job boards (LinkedIn Job Alerts, Indeed, Glassdoor) or recruiters.\n"
    "  → INCLUDE: LinkedIn 'jobs similar to...', 'is hiring a...' emails with job listings.\n"
    "  → EXCLUDE: LinkedIn social posts ('recently posted'), connection invites ('wants to connect', "
    "'follow', 'is someone you may want to connect with'), LinkedIn notifications, "
    "and newsletters about careers/skills.\n\n"

    "- Job Applications: Emails about YOUR OWN submitted job application status — "
    "confirmations, rejections, interview invitations, or next-step instructions.\n"
    "  → EXCLUDE: Job listings (those are Job Alerts).\n\n"

    "- Subscriptions: Emails about RECURRING subscription services you are actively paying for — "
    "renewal notices, billing confirmations, upcoming charges, plan changes.\n"
    "  → INCLUDE: SaaS renewals, streaming service billing, membership dues.\n"
    "  → EXCLUDE: Bank statements, credit card spending summaries, account balance notifications, "
    "loan promotions, and marketing from banks. Those are 'Others'.\n\n"

    "- E-Invoices: Emails containing a ONE-TIME purchase receipt, invoice, or order confirmation "
    "from a vendor or online store.\n"
    "  → INCLUDE: e-invoice notifications (電子發票開立通知), delivery receipts.\n"
    "  → EXCLUDE: Recurring subscription billing (those are Subscriptions).\n\n"

    "- Travel Bookings: Emails CONFIRMING a specific reservation — flight, hotel, rental car, or tour booking.\n"
    "  → INCLUDE: Booking confirmations with dates, confirmation numbers.\n"
    "  → EXCLUDE: Travel deal promotions, price-drop alerts, and marketing from travel sites "
    "(Agoda, Trip.com, airlines). Those are 'Others' unless they confirm a booking you made.\n\n"

    "- Others: Any email that does NOT clearly fit the above categories.\n"
    "  → INCLUDE: Newsletters, marketing/promotional emails, social media notifications, "
    "bank statements, credit card summaries, connection invites, "
    "login alerts, and general informational emails."
)


def build_llm(
    provider: str,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> BaseChatModel:
    """Factory that returns the appropriate LangChain chat model."""
    if provider == "gemini":
        return ChatGoogleGenerativeAI(
            model=model or "gemini-2.5-flash", google_api_key=api_key, temperature=0.0,
        )
    elif provider == "openrouter":
        return ChatOpenAI(
            model=model or "openai/gpt-oss-120b:free", api_key=api_key,  # type: ignore[arg-type]
            base_url="https://openrouter.ai/api/v1", temperature=0.0,
        )
    elif provider == "ollama":
        return ChatOllama(
            model=model or "gpt-oss:120b-cloud",
            base_url=base_url or "http://localhost:11434",
            client_kwargs={"headers": {"Authorization": f"Bearer {api_key}"}} if api_key else None,
            temperature=0.0, format="json",
        )
    elif provider == "groq":
        from langchain_groq import ChatGroq  # type: ignore[import-not-found]

        return ChatGroq(
            model=model or "llama-3.3-70b-versatile",
            api_key=api_key,  # type: ignore[arg-type]
            temperature=0.0,
        )
    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER '{provider}'. Use 'gemini', 'openrouter', 'ollama', or 'groq'."
        )


def _strip_fences(text: str) -> str:
    """Remove markdown code fences from LLM output."""
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s*```$", "", text.strip()).strip()


def _normalize_dict(d: dict) -> dict:
    """Coerce values: join lists into strings, cast numbers/bools to str."""
    for k, v in d.items():
        if isinstance(v, list):
            d[k] = ", ".join(str(x) for x in v) if v else None
        elif isinstance(v, (int, float, bool)):
            d[k] = str(v)
    return d


class ExtractionAgent:
    def __init__(
        self,
        provider: str,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ):
        self.llm = build_llm(provider, api_key, base_url, model)
        self.use_fc = provider in FUNCTION_CALLING_PROVIDERS
        logger.info(f"LLM provider: {provider} (function_calling={self.use_fc})")

    def _truncate(self, body: str) -> str:
        return body[:BODY_CHAR_LIMIT] + "\n... [truncated]" if len(body) > BODY_CHAR_LIMIT else body

    def _invoke_fc(self, system: str, email_vars: dict, schema: type[BaseModel]) -> BaseModel:
        """Function-calling path: uses with_structured_output."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", system),
            ("human", "From: {sender}\nDate: {date_received}\nSubject: {subject}\n\nEmail Body:\n{body}"),
        ])
        return (prompt | self.llm.with_structured_output(schema)).invoke(email_vars)  # type: ignore[return-value]

    def _invoke_json(self, template: str, variables: dict, schema: type[BaseModel]) -> BaseModel:
        """JSON fallback path: parses raw text output."""
        chain = PromptTemplate.from_template(template) | self.llm
        raw = chain.invoke(variables).content
        parsed = json.loads(_strip_fences(raw))
        if isinstance(parsed, list):
            parsed = parsed[0] if parsed else {}
        if isinstance(parsed, dict):
            _normalize_dict(parsed)
        return schema.model_validate(parsed)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def classify_email(self, subject: str, sender: str, date_received: str, body: str) -> str:
        """Classify the email into a category. Falls back to 'Others' on error."""
        email_vars = {"sender": sender, "date_received": date_received, "subject": subject, "body": self._truncate(body)}
        try:
            if self.use_fc:
                result = self._invoke_fc(
                    f"Classify the email into exactly one category:\n\n{CATEGORIES_DESCRIPTION}",
                    email_vars, EmailClassification,
                )
            else:
                result = self._invoke_json(
                    "Classify the email into exactly one category.\n\n"
                    "Categories:\n{categories}\n\n"
                    "From: {sender}\nDate: {date_received}\nSubject: {subject}\n\nEmail Body:\n{body}\n\n"
                    'Respond with ONLY a raw JSON object, e.g.:\n'
                    '{{"category": "Job Alerts", "reasoning": "..."}}',
                    {**email_vars, "categories": CATEGORIES_DESCRIPTION},
                    EmailClassification,
                )
            logger.info(f"Classified '{subject}' → '{result.category}'")
            return result.category  # type: ignore[union-attr]
        except Exception as e:
            if ResourceExhausted and isinstance(e, ResourceExhausted):
                raise
            logger.error(f"Classification failed for '{subject}', defaulting to 'Others': {e}")
            return "Others"

    def extract_data(self, subject: str, sender: str, date_received: str, body: str, schema: type[BaseModel]) -> BaseModel:
        """Extract structured data into the provided Pydantic schema."""
        email_vars = {"sender": sender, "date_received": date_received, "subject": subject, "body": self._truncate(body)}
        try:
            if self.use_fc:
                return self._invoke_fc(
                    "Extract all relevant information from the email. Leave missing fields as null.",
                    email_vars, schema,
                )
            else:
                fields = ", ".join(schema.model_fields.keys())
                return self._invoke_json(
                    "Extract the relevant information from this email.\n\n"
                    "From: {sender}\nDate: {date_received}\nSubject: {subject}\n\nEmail Body:\n{body}\n\n"
                    "Respond with ONLY a JSON object using these fields: {fields}",
                    {**email_vars, "fields": fields}, schema,
                )
        except Exception as e:
            if ResourceExhausted and isinstance(e, ResourceExhausted):
                raise
            logger.error(f"Extraction failed for '{subject}': {e}")
            raise

    def summarize_email(
        self, subject: str, sender: str, date_received: str, body: str
    ) -> EmailSummary:
        """Produce a 2-3 sentence summary and short snippet. Never raises — returns a fallback on error."""
        email_vars = {
            "sender": sender, "date_received": date_received,
            "subject": subject, "body": self._truncate(body),
        }
        fallback = EmailSummary(summary=(subject or "")[:300], snippet=(subject or "")[:140])
        try:
            if self.use_fc:
                result = self._invoke_fc(
                    "Summarize the email. 'summary' must be 2-3 sentences capturing the main ask, "
                    "key facts, and any dates/amounts. 'snippet' must be ONE sentence, max 140 characters.",
                    email_vars, EmailSummary,
                )
            else:
                result = self._invoke_json(
                    "Summarize the email.\n\n"
                    "From: {sender}\nDate: {date_received}\nSubject: {subject}\n\nEmail Body:\n{body}\n\n"
                    'Respond with ONLY a JSON object: {{"summary": "...", "snippet": "..."}}. '
                    "summary = 2-3 sentences. snippet = ONE sentence, max 140 chars.",
                    email_vars, EmailSummary,
                )
            snippet = (result.snippet or "")[:140]  # type: ignore[union-attr]
            summary = (result.summary or subject or "")[:1200]  # type: ignore[union-attr]
            return EmailSummary(summary=summary or fallback.summary, snippet=snippet or fallback.snippet)
        except Exception as e:
            if ResourceExhausted and isinstance(e, ResourceExhausted):
                raise
            logger.error(f"Summary failed for '{subject}': {e}")
            return fallback

    def draft_reply(
        self,
        *,
        original_subject: str,
        original_sender: str,
        original_body: str,
        tone: str,
        user_prompt: str,
    ) -> DraftContent:
        """Compose a reply. Returns subject (prefixed 'Re:' if not already) and body."""
        system = (
            f"You are drafting an email reply. Use a {tone} tone. Be concise. "
            "Do NOT hallucinate facts. If the user's intent is ambiguous, ask a clarifying "
            "question inside the reply body."
        )
        prompt = ChatPromptTemplate.from_messages([
            ("system", system),
            ("human",
             "Original email:\nFrom: {sender}\nSubject: {subject}\n\n{body}\n\n"
             "My intent for the reply:\n{user_prompt}\n\n"
             "Output a JSON object with keys 'subject' (start with 'Re:' if the original subject "
             "doesn't already) and 'body' (plain text, no signature)."),
        ])
        variables = {
            "sender": original_sender,
            "subject": original_subject,
            "body": self._truncate(original_body),
            "user_prompt": user_prompt,
        }
        if self.use_fc:
            return (prompt | self.llm.with_structured_output(DraftContent)).invoke(variables)  # type: ignore[return-value]
        raw = (prompt | self.llm).invoke(variables).content
        return DraftContent.model_validate(json.loads(_strip_fences(raw)))

    def draft_new(self, *, tone: str, user_prompt: str) -> DraftContent:
        """Compose a brand-new email from a prompt."""
        system = (
            f"You are drafting a brand-new email. Use a {tone} tone. "
            "Keep it tight and actionable. Do NOT hallucinate facts."
        )
        prompt = ChatPromptTemplate.from_messages([
            ("system", system),
            ("human",
             "My intent:\n{user_prompt}\n\n"
             "Output a JSON object with keys 'subject' and 'body' (plain text, no signature)."),
        ])
        variables = {"user_prompt": user_prompt}
        if self.use_fc:
            return (prompt | self.llm.with_structured_output(DraftContent)).invoke(variables)  # type: ignore[return-value]
        raw = (prompt | self.llm).invoke(variables).content
        return DraftContent.model_validate(json.loads(_strip_fences(raw)))

    def extract_job_alerts(self, subject: str, sender: str, date_received: str, body: str) -> list[JobAlert]:
        """Extract all job positions from a job-alert email, one JobAlert per position."""
        email_vars = {"sender": sender, "date_received": date_received, "subject": subject, "body": self._truncate(body)}
        try:
            if self.use_fc:
                result = self._invoke_fc(
                    "Extract each job position as a separate item in the 'jobs' list. "
                    "Repeat shared metadata (sender, summary) in every item.",
                    email_vars, JobAlertList,
                )
            else:
                fields = ", ".join(JobAlert.model_fields.keys())
                chain = PromptTemplate.from_template(
                    "Extract all job listings from this email.\n\n"
                    "From: {sender}\nDate: {date_received}\nSubject: {subject}\n\nEmail Body:\n{body}\n\n"
                    "Respond with ONLY a JSON ARRAY. Each element has fields: {fields}\n"
                    'Example: [{{"company_name":"Google","job_title":"SWE",...}}]'
                ) | self.llm
                raw = chain.invoke({**email_vars, "fields": fields}).content
                parsed = json.loads(_strip_fences(raw))
                if isinstance(parsed, dict):
                    parsed = [parsed]
                jobs = []
                for i, item in enumerate(parsed):
                    if isinstance(item, dict):
                        _normalize_dict(item)
                        try:
                            jobs.append(JobAlert.model_validate(item))
                        except Exception as e:
                            logger.warning(f"Skipping malformed job #{i+1}: {e}")
                if not jobs:
                    raise ValueError("No valid job alerts extracted.")
                result = JobAlertList(jobs=jobs)

            if not result.jobs:  # type: ignore[union-attr]
                raise ValueError("Empty job list returned.")
            logger.info(f"Extracted {len(result.jobs)} job(s) from '{subject}'.")  # type: ignore[union-attr]
            return result.jobs  # type: ignore[union-attr]
        except Exception as e:
            if ResourceExhausted and isinstance(e, ResourceExhausted):
                raise
            logger.error(f"Job alert extraction failed for '{subject}': {e}")
            raise