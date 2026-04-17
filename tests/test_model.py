import pytest
from pydantic import ValidationError
from src.model import (
    EmailClassification, JobAlert, JobAlertList, JobApplication,
    Subscription, EInvoice, TravelBooking, Others,
)


class TestEmailClassification:
    def test_valid_categories(self):
        for cat in ["Job Alerts", "Job Applications", "Subscriptions", "E-Invoices", "Travel Bookings", "Others"]:
            result = EmailClassification(category=cat)
            assert result.category == cat

    def test_invalid_category_rejected(self):
        with pytest.raises(ValidationError):
            EmailClassification(category="Spam")

    def test_reasoning_optional(self):
        result = EmailClassification(category="Others")
        assert result.reasoning is None

        result = EmailClassification(category="Others", reasoning="Not relevant")
        assert result.reasoning == "Not relevant"


class TestJobAlert:
    def test_all_optional_fields_default_none(self):
        job = JobAlert()
        for field in ["sender", "summary", "company_name", "job_title", "location",
                       "salary_range", "application_link", "important_links"]:
            assert getattr(job, field) is None

    def test_full_job_alert(self):
        job = JobAlert(
            sender="LinkedIn", company_name="Google", job_title="SWE",
            location="Remote", salary_range="$150k-$200k",
            application_link="https://example.com/apply",
        )
        assert job.company_name == "Google"
        assert job.job_title == "SWE"

    def test_job_alert_list(self):
        jobs = JobAlertList(jobs=[
            JobAlert(company_name="A", job_title="Eng"),
            JobAlert(company_name="B", job_title="DS"),
        ])
        assert len(jobs.jobs) == 2

    def test_job_alert_list_empty(self):
        result = JobAlertList(jobs=[])
        assert result.jobs == []


class TestJobApplication:
    def test_defaults(self):
        app = JobApplication()
        assert app.sender is None
        assert app.company_name is None

    def test_with_values(self):
        app = JobApplication(company_name="Meta", role="MLE", current_status="Interview")
        assert app.role == "MLE"


class TestSubscription:
    def test_defaults(self):
        sub = Subscription()
        assert sub.service_name is None

    def test_with_values(self):
        sub = Subscription(service_name="Netflix", billing_amount="$15.99", renewal_frequency="Monthly")
        assert sub.billing_amount == "$15.99"


class TestEInvoice:
    def test_defaults(self):
        inv = EInvoice()
        assert inv.vendor_name is None

    def test_with_values(self):
        inv = EInvoice(vendor_name="Amazon", total_amount="$99.00", invoice_number="INV-001")
        assert inv.total_amount == "$99.00"


class TestTravelBooking:
    def test_defaults(self):
        booking = TravelBooking()
        assert booking.booking_type is None

    def test_with_values(self):
        booking = TravelBooking(booking_type="Flight", provider="EVA Air", confirmation_number="ABC123")
        assert booking.confirmation_number == "ABC123"


class TestOthers:
    def test_defaults(self):
        other = Others()
        assert other.subject is None
        assert other.body is None

    def test_with_values(self):
        other = Others(sender="test@example.com", subject="Hello", summary="Greeting email")
        assert other.sender == "test@example.com"
