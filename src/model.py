from pydantic import BaseModel, Field
from typing import Literal, Optional


class EmailSummary(BaseModel):
    summary: str = Field(description="2-3 sentence summary of the email.")
    snippet: str = Field(description="Single-sentence snippet, max 140 chars.")


class DraftContent(BaseModel):
    subject: str = Field(description="Email subject line.")
    body: str = Field(description="Plain-text email body, no signature.")


class EmailClassification(BaseModel):
    category: Literal[
        "Job Alerts", "Job Applications", "Subscriptions",
        "E-Invoices", "Travel Bookings", "Others"
    ] = Field(description="The category this email belongs to.")
    reasoning: Optional[str] = Field(default=None, description="Brief reasoning for the classification.")

class JobAlertList(BaseModel):
    """Wrapper schema for extracting multiple job positions from a single email."""
    jobs: list["JobAlert"] = Field(description="List of individual job positions found in the email")

class JobAlert(BaseModel):
    sender: Optional[str] = Field(default=None, description="Sender of the email")
    summary: Optional[str] = Field(default=None, description="A brief summary of the email content")
    company_name: Optional[str] = Field(default=None, description="Name of the hiring company")
    job_title: Optional[str] = Field(default=None, description="Title of the job position")
    location: Optional[str] = Field(default=None, description="Job location (city, state, remote, etc.)")
    salary_range: Optional[str] = Field(default=None, description="Salary range or compensation details")
    application_link: Optional[str] = Field(default=None, description="URL to apply for the job")
    important_links: Optional[str] = Field(default=None, description="Any other important URLs, comma-separated")

class JobApplication(BaseModel):
    sender: Optional[str] = Field(default=None, description="Sender of the email")
    summary: Optional[str] = Field(default=None, description="A brief summary of the email content")
    company_name: Optional[str] = Field(default=None, description="Name of the company applied to")
    role: Optional[str] = Field(default=None, description="The role applied for")
    current_status: Optional[str] = Field(default=None, description="Current status of the application")
    next_steps: Optional[str] = Field(default=None, description="Any action items or next steps mentioned")
    date_applied: Optional[str] = Field(default=None, description="Date the application was submitted")
    important_links: Optional[str] = Field(default=None, description="Any other important URLs, comma-separated")

class Subscription(BaseModel):
    sender: Optional[str] = Field(default=None, description="Sender of the email")
    summary: Optional[str] = Field(default=None, description="A brief summary of the email content")
    service_name: Optional[str] = Field(default=None, description="Name of the subscription service")
    billing_amount: Optional[str] = Field(default=None, description="Amount billed or to be billed")
    renewal_frequency: Optional[str] = Field(default=None, description="Monthly, annually, etc.")
    next_billing_date: Optional[str] = Field(default=None, description="Date of the next scheduled charge")
    important_links: Optional[str] = Field(default=None, description="Any other important URLs, comma-separated")

class EInvoice(BaseModel):
    sender: Optional[str] = Field(default=None, description="Sender of the email")
    summary: Optional[str] = Field(default=None, description="A brief summary of the email content")
    vendor_name: Optional[str] = Field(default=None, description="Name of the vendor or store")
    invoice_number: Optional[str] = Field(default=None, description="Invoice or receipt number")
    total_amount: Optional[str] = Field(default=None, description="Total cost on the invoice")
    date_of_purchase: Optional[str] = Field(default=None, description="Date the purchase was made")
    tax_amount: Optional[str] = Field(default=None, description="Tax amount paid, if any")
    important_links: Optional[str] = Field(default=None, description="Any other important URLs, comma-separated")

class TravelBooking(BaseModel):
    sender: Optional[str] = Field(default=None, description="Sender of the email")
    summary: Optional[str] = Field(default=None, description="A brief summary of the email content")
    booking_type: Optional[str] = Field(default=None, description="Flight, Hotel, Rental Car, etc.")
    provider: Optional[str] = Field(default=None, description="Airline, hotel chain, or agency name")
    confirmation_number: Optional[str] = Field(default=None, description="Booking reference or confirmation code")
    start_date: Optional[str] = Field(default=None, description="Check-in or departure date")
    end_date: Optional[str] = Field(default=None, description="Check-out or return date")
    total_cost: Optional[str] = Field(default=None, description="Total cost of the booking")
    important_links: Optional[str] = Field(default=None, description="Any other important URLs, comma-separated")

class Others(BaseModel):
    sender: Optional[str] = Field(default=None, description="Sender of the email")
    subject: Optional[str] = Field(default=None, description="Subject of the email")
    summary: Optional[str] = Field(default=None, description="A brief summary of the email content")
    body: Optional[str] = Field(default=None, description="Body of the email")
    important_links: Optional[str] = Field(default=None, description="Any other important URLs, comma-separated")