
from pydantic import BaseModel, Field


class InvoiceLineItem(BaseModel):
    description: str | None = None
    quantity: str | None = None
    unit_price: str | None = None
    line_total: str | None = None


class FieldEvidence(BaseModel):
    field_name: str
    quoted_text: str
    page_number: int | None = None


class InvoiceExtraction(BaseModel):
    # Supplier details
    vendor_name: str | None = None
    vendor_address: str | None = None
    vendor_tax_id: str | None = None

    # Invoice identification
    invoice_number: str | None = None
    invoice_date_raw: str | None = None
    due_date_raw: str | None = None

    # Purchase order references
    invoice_po_reference: str | None = None
    buyer_po_reference: str | None = None

    # Customer details
    bill_to_name: str | None = None
    bill_to_address: str | None = None

    # Financial details
    currency: str | None = None
    line_items: list[InvoiceLineItem] = Field(default_factory=list)
    subtotal: str | None = None
    tax_amount: str | None = None
    grand_total: str | None = None

    # Tax exemption details
    tax_exemption_claimed: bool | None = None
    tax_exemption_certificate_attached: bool | None = None

    # Extraction quality
    evidence: list[FieldEvidence] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
