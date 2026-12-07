
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.invoice_schemas import InvoiceExtraction


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from the .env file")

client = genai.Client(api_key=API_KEY)


EXTRACTION_PROMPT = """
You are an invoice data extraction assistant.

Extract information from the supplied invoice document.

The document may contain:
- One or multiple pages.
- Scanned or digitally generated content.
- Tables and line items that continue across pages.
- OCR errors or unclear text.
- Purchase order references.
- Tax exemption statements and supporting documentation references.

Instructions:

GENERAL EXTRACTION

1. Extract only information supported by the document.
2. Never invent missing values. Use null when a field is absent or unreadable.
3. Preserve dates exactly as printed. Do not assume whether a date is DD/MM/YYYY or MM/DD/YYYY.
4. Identify the supplier as the vendor, not the customer in the Bill To section.
5. Extract every line item across all pages. Do not omit continuation pages.
6. Preserve monetary values as strings, including decimal places.
7. Do not calculate or correct subtotals, taxes, or totals.
8. Do not assume that an OCR result is correct. Compare it with the original document.
9. Record important extraction uncertainties.
10. Include short supporting text excerpts in the evidence field wherever possible.
11. Do not approve, reject, or assign a risk level to the invoice.

PURCHASE ORDER REFERENCES

12. Extract invoice_po_reference from the PO number explicitly printed on the invoice.
    Examples of labels include:
    - PO Number
    - PO No.
    - Purchase Order
    - PO Reference

13. Extract buyer_po_reference only when the document explicitly identifies a
    separate buyer-side or purchasing-system PO reference.
    Examples:
    - Buyer PO reference on file
    - Purchase order reference in buyer records

14. Do not copy one PO reference into both fields.
15. Preserve the exact reference strings. Do not normalize, correct, or reconcile them.
16. If only one reference is present, populate only its corresponding field.
17. If a PO reference is absent or unreadable, use null.

TAX EXEMPTION

18. Set tax_exemption_claimed to true only when the invoice explicitly claims
    tax exemption, tax-exempt status, or equivalent wording.
19. Set tax_exemption_claimed to false when the invoice explicitly indicates
    that tax exemption is not claimed or that ordinary tax applies.
20. If the document does not provide enough information, use null.
21. Set tax_exemption_certificate_attached to false only when the document
    explicitly states that the certificate is not attached, missing, or not provided.
22. Set tax_exemption_certificate_attached to true only when the document
    explicitly confirms that the certificate is attached or included.
23. If certificate attachment status is not stated, use null.
24. Do not treat a tax exemption claim as proof that a certificate is attached.
25. Do not make legal or tax-compliance conclusions.

EVIDENCE

26. Include supporting evidence for PO references and tax exemption fields
    wherever the relevant text is available.
27. Preserve contradictory statements as separate extracted values where possible.
28. Never silently resolve conflicting PO references or tax statements.

The OCR text below is additional reference material.
The original document is the primary source of evidence.

Return only data matching the supplied response schema.

OCR TEXT:
"""


def extract_invoice_fields(
    file_bytes: bytes,
    mime_type: str,
    ocr_text: str,
) -> InvoiceExtraction:

    if not file_bytes:
        raise ValueError("Cannot extract data from an empty file.")

    if mime_type not in {
        "application/pdf",
        "image/jpeg",
        "image/png",
    }:
        raise ValueError(f"Unsupported MIME type: {mime_type}")

    document_part = types.Part.from_bytes(
        data=file_bytes,
        mime_type=mime_type,
    )

    prompt = EXTRACTION_PROMPT + (
        ocr_text if ocr_text.strip() else
        "No usable OCR text was extracted. Read the original document directly."
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            prompt,
            document_part,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=InvoiceExtraction,
            temperature=0,
        ),
    )

    if response.parsed is not None:
        if isinstance(response.parsed, InvoiceExtraction):
            return response.parsed

        return InvoiceExtraction.model_validate(response.parsed)

    if not response.text:
        raise RuntimeError("Gemini returned an empty extraction response.")

    return InvoiceExtraction.model_validate_json(response.text)
