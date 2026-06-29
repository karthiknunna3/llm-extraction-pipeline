"""
Pydantic schemas defining the structured fields we expect Gemini to extract
for each supported document type. These schemas serve two purposes:

1. They are converted to a JSON Schema and given to Gemini as the required
   output shape (structured output / controlled generation).
2. They validate whatever Gemini returns -- if a field is missing, has the
   wrong type, or violates a constraint, validation fails loudly instead of
   silently letting bad data into storage.
"""
from __future__ import annotations
from typing import Literal, Optional
from pydantic import BaseModel, Field


class InvoiceLineItem(BaseModel):
    item_code: Optional[str] = Field(None, description="SKU or item code, if present")
    description: str = Field(..., description="Description of the line item")
    quantity: float = Field(..., description="Quantity ordered")
    unit_price: float = Field(..., description="Price per unit in USD")
    line_total: float = Field(..., description="Total price for this line (quantity * unit_price)")


class Invoice(BaseModel):
    doc_type: Literal["invoice"] = "invoice"
    invoice_number: str = Field(..., description="The invoice number/ID")
    invoice_date: str = Field(..., description="Invoice date, ISO format YYYY-MM-DD if possible")
    due_date: Optional[str] = Field(None, description="Payment due date, ISO format if possible")
    vendor_name: str = Field(..., description="Name of the company issuing the invoice")
    vendor_address: Optional[str] = Field(None, description="Vendor's mailing address")
    bill_to_name: Optional[str] = Field(None, description="Name of the entity being billed")
    bill_to_address: Optional[str] = Field(None, description="Billing address of the customer")
    line_items: list[InvoiceLineItem] = Field(default_factory=list)
    subtotal: Optional[float] = Field(None, description="Subtotal before tax")
    tax: Optional[float] = Field(None, description="Tax amount")
    total_due: float = Field(..., description="Final total amount due in USD")


class WorkExperienceEntry(BaseModel):
    job_title: str = Field(..., description="Job title / role")
    company: str = Field(..., description="Employer / company name")
    location: Optional[str] = Field(None, description="City, State of the role")
    start_date: Optional[str] = Field(None, description="Start date, e.g. 'June 2022'")
    end_date: Optional[str] = Field(None, description="End date, e.g. 'Present' or a month/year")
    responsibilities: list[str] = Field(default_factory=list, description="Bullet points describing the role")


class Resume(BaseModel):
    doc_type: Literal["resume"] = "resume"
    full_name: str = Field(..., description="Candidate's full name")
    email: Optional[str] = Field(None, description="Candidate's email address")
    phone: Optional[str] = Field(None, description="Candidate's phone number")
    location: Optional[str] = Field(None, description="Candidate's city/state")
    summary: Optional[str] = Field(None, description="Professional summary / objective")
    work_experience: list[WorkExperienceEntry] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list, description="Education entries as free text")
    skills: list[str] = Field(default_factory=list, description="Flat list of skills/technologies")


class LabResultRow(BaseModel):
    test_name: str = Field(..., description="Name of the lab test")
    result: str = Field(..., description="The measured result value")
    units: Optional[str] = Field(None, description="Units of measurement")
    reference_range: Optional[str] = Field(None, description="Normal/reference range for this test")
    flag: Optional[str] = Field(None, description="Abnormal flag, e.g. HIGH, LOW, or empty/null if normal")


class LabReport(BaseModel):
    doc_type: Literal["lab_report"] = "lab_report"
    lab_name: str = Field(..., description="Name of the laboratory/clinic issuing the report")
    patient_name: str = Field(..., description="Patient's full name")
    patient_id: Optional[str] = Field(None, description="Patient ID/MRN")
    date_of_birth: Optional[str] = Field(None, description="Patient date of birth, ISO format if possible")
    collection_date: Optional[str] = Field(None, description="Specimen collection date")
    report_date: Optional[str] = Field(None, description="Report issue date")
    ordering_physician: Optional[str] = Field(None, description="Name of the ordering physician")
    results: list[LabResultRow] = Field(default_factory=list)
    notes: Optional[str] = Field(None, description="Any free-text notes/interpretation on the report")


# Registry mapping a document-type key to its schema class.
# This is what lets the pipeline generalize across document types
# instead of being hardcoded to one layout.
SCHEMA_REGISTRY: dict[str, type[BaseModel]] = {
    "invoice": Invoice,
    "resume": Resume,
    "lab_report": LabReport,
}
