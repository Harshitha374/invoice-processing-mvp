from decimal import Decimal, InvalidOperation
from app.invoice_schemas import InvoiceExtraction
from datetime import datetime
import re

REQUIRED_FIELDS = [
    "vendor_name",
    "invoice_number",
    "invoice_date_raw",
    "bill_to_name",
    "currency",
    "grand_total",
    "line_items",
]



INVALID_PLACEHOLDERS = {
    "n/a",
    "na",
    "none",
    "null",
    "unknown",
    "not available",
    "enter description here",
    "company name here",
}


def is_missing_or_invalid(value) -> bool:
    if value is None:
        return True

    if isinstance(value, str):
        cleaned = value.strip()

        if not cleaned:
            return True

        if cleaned.lower() in INVALID_PLACEHOLDERS:
            return True

    if isinstance(value, list):
        return len(value) == 0

    return False


def verify_mandatory_fields(invoice: InvoiceExtraction) -> list[dict]:
    findings = []

    for field_name in REQUIRED_FIELDS:
        value = getattr(invoice, field_name)

        if is_missing_or_invalid(value):
            findings.append({
                "rule_code": "MISSING_MANDATORY_FIELD",
                "category": "MANDATORY_FIELDS",
                "result": "FAIL",
                "severity": "HIGH",
                "field": field_name,
                "expected": "A valid, non-empty value",
                "actual": value,
                "explanation": (
                    f"Mandatory field '{field_name}' "
                    "is missing or contains a placeholder."
                )
            })

    return findings


def to_decimal(value):
    if value is None or str(value).strip() == "":
        return None

    try:
        cleaned = (
            str(value)
            .replace(",", "")
            .replace("$", "")
            .replace("£", "")
            .replace("€", "")
            .replace("₹", "")
            .strip()
        )
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def arithmetic_result(
    rule_code,
    result,
    explanation,
    expected=None,
    actual=None
):
    return {
        "rule_code": rule_code,
        "category": "ARITHMETIC",
        "result": result,
        "severity": (
            "MEDIUM" if result == "FAIL"
            else "HOLD" if result == "ERROR"
            else None
        ),
        "expected": str(expected) if expected is not None else None,
        "actual": str(actual) if actual is not None else None,
        "explanation": explanation
    }


def verify_arithmetic(invoice: InvoiceExtraction) -> list[dict]:
    findings = []
    tolerance = Decimal("0.01")
    calculated_line_totals = []
    line_items_complete = True

    # 1. Individual line-item calculations
    for index, item in enumerate(invoice.line_items, start=1):
        quantity = to_decimal(item.quantity)
        unit_price = to_decimal(item.unit_price)
        line_total = to_decimal(item.line_total)

        if quantity is None or unit_price is None or line_total is None:
            line_items_complete = False

            findings.append(arithmetic_result(
                "LINE_ITEM_CALCULATION_UNVERIFIABLE",
                "ERROR",
                f"Could not verify line item {index}: "
                "quantity, unit price or line total is missing or invalid."
            ))
            continue

        calculated = (quantity * unit_price).quantize(
            Decimal("0.01")
        )

        calculated_line_totals.append(line_total)

        if abs(calculated - line_total) > tolerance:
            findings.append(arithmetic_result(
                "LINE_ITEM_TOTAL_MISMATCH",
                "FAIL",
                f"Line item {index}: quantity multiplied by "
                "unit price does not match the stated line total.",
                calculated,
                line_total
            ))
        else:
            findings.append(arithmetic_result(
                "LINE_ITEM_CALCULATION",
                "PASS",
                f"Line item {index} calculation is correct.",
                calculated,
                line_total
            ))

    # 2. Subtotal validation
    subtotal = to_decimal(invoice.subtotal)

    if subtotal is None:
        findings.append(arithmetic_result(
            "SUBTOTAL_UNAVAILABLE",
            "ERROR",
            "Subtotal is missing or invalid."
        ))

    elif not invoice.line_items:
        findings.append(arithmetic_result(
            "SUBTOTAL_UNVERIFIABLE",
            "ERROR",
            "No line items are available for subtotal verification."
        ))

    elif not line_items_complete:
        findings.append(arithmetic_result(
            "SUBTOTAL_UNVERIFIABLE",
            "ERROR",
            "Subtotal could not be verified because one or more "
            "line-item calculations are incomplete."
        ))

    else:
        calculated_subtotal = sum(
            calculated_line_totals, Decimal("0.00")
        ).quantize(Decimal("0.01"))

        if abs(calculated_subtotal - subtotal) > tolerance:
            findings.append(arithmetic_result(
                "SUBTOTAL_MISMATCH",
                "FAIL",
                "The sum of line-item totals does not match the invoice subtotal.",
                calculated_subtotal,
                subtotal
            ))
        else:
            findings.append(arithmetic_result(
                "SUBTOTAL_CHECK",
                "PASS",
                "Line-item sum matches invoice subtotal.",
                calculated_subtotal,
                subtotal
            ))

    # 3. Grand-total validation
    tax_amount = to_decimal(invoice.tax_amount)
    grand_total = to_decimal(invoice.grand_total)

    if subtotal is None or tax_amount is None or grand_total is None:
        findings.append(arithmetic_result(
            "GRAND_TOTAL_UNVERIFIABLE",
            "ERROR",
            "Grand total verification requires valid subtotal, "
            "tax amount and grand total."
        ))

    else:
        calculated_grand_total = (
            subtotal + tax_amount
        ).quantize(Decimal("0.01"))

        if abs(calculated_grand_total - grand_total) > tolerance:
            findings.append(arithmetic_result(
                "GRAND_TOTAL_MISMATCH",
                "FAIL",
                "Subtotal plus tax does not match the invoice grand total.",
                calculated_grand_total,
                grand_total
            ))
        else:
            findings.append(arithmetic_result(
                "GRAND_TOTAL_CHECK",
                "PASS",
                "Subtotal plus tax matches invoice grand total.",
                calculated_grand_total,
                grand_total
            ))

    return findings


def parse_invoice_date(value):
    if not value or not value.strip():
        return None, "MISSING"

    value = value.strip()

    # Numeric dates with two possible day/month interpretations
    numeric_formats = [
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%m-%d-%Y"
    ]

    if re.fullmatch(r"\d{1,2}[/\-]\d{1,2}[/\-]\d{4}", value):
        numeric_formats = [
            "%m/%d/%Y",
            "%m-%d-%Y"
        ]

        for date_format in numeric_formats:
            try:
                return datetime.strptime(
                    value, date_format
                ).date(), "VALID"
            except ValueError:
                continue

        return None, "INVALID"

    # Unambiguous textual date formats
    textual_formats = [
        "%d %B %Y",
        "%d %B, %Y",
        "%d %b %Y",
        "%d %b, %Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%Y-%m-%d"
    ]

    for date_format in textual_formats:
        try:
            return datetime.strptime(value, date_format).date(), "VALID"
        except ValueError:
            continue

    return None, "INVALID"


def verify_dates(invoice: InvoiceExtraction) -> list[dict]:
    findings = []

    invoice_date, invoice_status = parse_invoice_date(
        invoice.invoice_date_raw
    )

    due_date, due_status = parse_invoice_date(
        invoice.due_date_raw
    )

    # 1. Invoice date validation
    if invoice_status == "MISSING":
        findings.append({
            "rule_code": "INVOICE_DATE_MISSING",
            "category": "DATES",
            "result": "FAIL",
            "severity": "HIGH",
            "field": "invoice_date_raw",
            "explanation": "Invoice date is missing."
        })

    elif invoice_status == "INVALID":
        findings.append({
            "rule_code": "INVOICE_DATE_INVALID",
            "category": "DATES",
            "result": "FAIL",
            "severity": "HIGH",
            "field": "invoice_date_raw",
            "explanation": "Invoice date is not a valid supported date."
        })

    elif invoice_status == "AMBIGUOUS":
        findings.append({
            "rule_code": "INVOICE_DATE_AMBIGUOUS",
            "category": "DATES",
            "result": "FAIL",
            "severity": "MEDIUM",
            "field": "invoice_date_raw",
            "explanation": "Invoice date has multiple possible interpretations."
        })

    else:
        findings.append({
            "rule_code": "INVOICE_DATE_VALID",
            "category": "DATES",
            "result": "PASS",
            "severity": None,
            "field": "invoice_date_raw",
            "explanation": "Invoice date is valid and unambiguous."
        })

    # 2. Due date validation
    if due_status == "MISSING":
        findings.append({
            "rule_code": "DUE_DATE_MISSING",
            "category": "DATES",
            "result": "PASS",
            "severity": None,
            "field": "due_date_raw",
            "explanation": "Due date is optional and was not provided."
        })

    elif due_status == "INVALID":
        findings.append({
            "rule_code": "DUE_DATE_INVALID",
            "category": "DATES",
            "result": "FAIL",
            "severity": "MEDIUM",
            "field": "due_date_raw",
            "explanation": "Due date is not a valid supported date."
        })

    elif due_status == "AMBIGUOUS":
        findings.append({
            "rule_code": "DUE_DATE_AMBIGUOUS",
            "category": "DATES",
            "result": "FAIL",
            "severity": "MEDIUM",
            "field": "due_date_raw",
            "explanation": "Due date has multiple possible interpretations."
        })

    else:
        findings.append({
            "rule_code": "DUE_DATE_VALID",
            "category": "DATES",
            "result": "PASS",
            "severity": None,
            "field": "due_date_raw",
            "explanation": "Due date is valid and unambiguous."
        })

    # 3. Compare dates only when both are unambiguous
    if invoice_date and due_date:
        if due_date < invoice_date:
            findings.append({
                "rule_code": "DUE_DATE_BEFORE_INVOICE_DATE",
                "category": "DATES",
                "result": "FAIL",
                "severity": "MEDIUM",
                "field": "due_date_raw",
                "expected": f"On or after {invoice_date}",
                "actual": str(due_date),
                "explanation": "Due date is earlier than invoice date."
            })
        else:
            findings.append({
                "rule_code": "DATE_ORDER_VALID",
                "category": "DATES",
                "result": "PASS",
                "severity": None,
                "explanation": "Due date is on or after invoice date."
            })

    return findings

def normalize_invoice_number(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]", "", value).upper()


def verify_duplicate(
    invoice: InvoiceExtraction,
    existing_invoice_numbers: list[str]
) -> list[dict]:

    current_number = normalize_invoice_number(
        invoice.invoice_number
    )

    if not current_number:
        return [{
            "rule_code": "DUPLICATE_CHECK_UNAVAILABLE",
            "category": "DUPLICATE",
            "result": "ERROR",
            "severity": "HOLD",
            "explanation": "Invoice number is unavailable."
        }]

    for existing_number in existing_invoice_numbers:
        normalized_existing = normalize_invoice_number(
            existing_number
        )

        if current_number == normalized_existing:
            return [{
                "rule_code": "EXACT_DUPLICATE",
                "category": "DUPLICATE",
                "result": "FAIL",
                "severity": "HIGH",
                "expected": "A unique invoice number",
                "actual": invoice.invoice_number,
                "explanation": (
                    "This invoice number already exists "
                    "in the processed invoice records."
                )
            }]

    return [{
        "rule_code": "DUPLICATE_CHECK",
        "category": "DUPLICATE",
        "result": "PASS",
        "severity": None,
        "actual": invoice.invoice_number,
        "explanation": "No matching invoice number was found."
    }]



def verify_extraction_reliability(reconciliation: dict) -> list[dict]:
    """
    Convert reconciliation results into standard verification findings.

    Supports both native-text PDFs and OCR-processed PDFs.
    Native-text documents do not require OCR confidence scores.
    """

    findings = []

    critical_fields = {
        "vendor_name",
        "invoice_number",
        "invoice_date_raw",
        "bill_to_name",
        "currency",
        "grand_total",
    }

    non_critical_fields = {
        "vendor_address",
        "vendor_tax_id",
        "due_date_raw",
        "bill_to_address",
        "subtotal",
        "tax_amount",
    }

    # 1. Validate reconciliation output.
    if not isinstance(reconciliation, dict):
        return [{
            "rule_code": "EXTRACTION_VERIFICATION_ERROR",
            "category": "EXTRACTION_RELIABILITY",
            "result": "ERROR",
            "severity": "HOLD",
            "explanation": "Reconciliation output is missing or invalid.",
        }]

    ocr_quality = reconciliation.get("ocr_quality")
    field_results = reconciliation.get("field_results")

    if (
        not isinstance(ocr_quality, dict)
        or not isinstance(field_results, dict)
    ):
        return [{
            "rule_code": "EXTRACTION_VERIFICATION_ERROR",
            "category": "EXTRACTION_RELIABILITY",
            "result": "ERROR",
            "severity": "HOLD",
            "explanation": (
                "Required reconciliation results are unavailable."
            ),
        }]

    # 2. Check extraction quality.
    quality_status = ocr_quality.get("status")

    if quality_status == "POOR":
        findings.append({
            "rule_code": "POOR_OCR_QUALITY",
            "category": "EXTRACTION_RELIABILITY",
            "result": "FAIL",
            "severity": "HIGH",
            "actual": quality_status,
            "explanation": (
                "OCR quality is too poor to reliably corroborate "
                "extracted invoice values."
            ),
        })

    elif quality_status == "LOW":
        findings.append({
            "rule_code": "LOW_OCR_QUALITY",
            "category": "EXTRACTION_RELIABILITY",
            "result": "FAIL",
            "severity": "MEDIUM",
            "actual": quality_status,
            "explanation": (
                "OCR quality is low. Human review is recommended."
            ),
        })

    elif quality_status == "NOT_APPLICABLE":
        # Native-text PDFs do not have OCR confidence scores.
        # This is an expected extraction method, not an error.
        pass

    elif quality_status == "GOOD":
        # OCR quality is acceptable.
        pass

    elif quality_status == "CONFIDENCE_UNAVAILABLE":
        findings.append({
            "rule_code": "OCR_CONFIDENCE_UNAVAILABLE",
            "category": "EXTRACTION_RELIABILITY",
            "result": "ERROR",
            "severity": "HOLD",
            "actual": quality_status,
            "explanation": (
                "OCR was used, but confidence information "
                "is unavailable. Verification requires review."
            ),
        })

    else:
        findings.append({
            "rule_code": "OCR_QUALITY_UNAVAILABLE",
            "category": "EXTRACTION_RELIABILITY",
            "result": "ERROR",
            "severity": "HOLD",
            "actual": quality_status,
            "explanation": "Extraction quality could not be determined.",
        })

    # 3. Check support for critical and non-critical fields.
    for field_name in critical_fields | non_critical_fields:

        field_result = field_results.get(field_name)

        if not isinstance(field_result, dict):
            findings.append({
                "rule_code": "FIELD_RECONCILIATION_UNAVAILABLE",
                "category": "EXTRACTION_RELIABILITY",
                "result": "ERROR",
                "severity": "HOLD",
                "field": field_name,
                "explanation": (
                    f"Reconciliation result for '{field_name}' "
                    "is unavailable."
                ),
            })
            continue

        status = field_result.get("status")

        if status == "OCR_SUPPORTED":
            continue

        if status == "UNAVAILABLE":
            # Mandatory-field validation handles missing critical fields.
            # Missing optional fields are not errors.
            continue

        if status == "AI_ONLY":

            severity = (
                "HIGH"
                if field_name in critical_fields
                else "MEDIUM"
            )

            findings.append({
                "rule_code": "FIELD_NOT_DOCUMENT_SUPPORTED",
                "category": "EXTRACTION_RELIABILITY",
                "result": "FAIL",
                "severity": severity,
                "field": field_name,
                "actual": field_result.get("value"),
                "explanation": (
                    f"Extracted field '{field_name}' could not "
                    "be corroborated against the document text."
                ),
            })

        else:
            findings.append({
                "rule_code": "UNKNOWN_FIELD_RECONCILIATION_STATUS",
                "category": "EXTRACTION_RELIABILITY",
                "result": "ERROR",
                "severity": "HOLD",
                "field": field_name,
                "actual": status,
                "explanation": (
                    f"Unknown reconciliation status for '{field_name}'."
                ),
            })

    # 4. Check individual line items.
    line_item_results = reconciliation.get("line_item_results")

    if not isinstance(line_item_results, list):
        findings.append({
            "rule_code": "LINE_ITEM_RECONCILIATION_UNAVAILABLE",
            "category": "EXTRACTION_RELIABILITY",
            "result": "ERROR",
            "severity": "HOLD",
            "explanation": (
                "Line item reconciliation results are unavailable."
            ),
        })

    else:
        for item in line_item_results:

            if not isinstance(item, dict):
                findings.append({
                    "rule_code": "INVALID_LINE_ITEM_RECONCILIATION",
                    "category": "EXTRACTION_RELIABILITY",
                    "result": "ERROR",
                    "severity": "HOLD",
                    "explanation": (
                        "A line item reconciliation result is invalid."
                    ),
                })
                continue

            item_status = item.get("status")

            if item_status == "AI_ONLY":
                findings.append({
                    "rule_code": "LINE_ITEM_NOT_DOCUMENT_SUPPORTED",
                    "category": "EXTRACTION_RELIABILITY",
                    "result": "FAIL",
                    "severity": "MEDIUM",
                    "actual": item.get("description"),
                    "explanation": (
                        "A line item description could not be "
                        "corroborated against the document text."
                    ),
                })

            elif item_status != "OCR_SUPPORTED":
                findings.append({
                    "rule_code": "LINE_ITEM_RECONCILIATION_ERROR",
                    "category": "EXTRACTION_RELIABILITY",
                    "result": "ERROR",
                    "severity": "HOLD",
                    "actual": item_status,
                    "explanation": (
                        "A line item has an unknown reconciliation status."
                    ),
                })

    return findings


def normalize_po_reference(value: str) -> str:
    """Normalize a PO reference for comparison."""
    return re.sub(r"[^a-zA-Z0-9]", "", value).upper()


def verify_purchase_order(invoice: InvoiceExtraction) -> list[dict]:
    """
    Compare the PO reference printed on the invoice with the
    buyer-side PO reference, when both are available.

    A missing reference is not automatically treated as an error.
    """

    invoice_po = invoice.invoice_po_reference
    buyer_po = invoice.buyer_po_reference

    if not invoice_po or not invoice_po.strip():
        return [{
            "rule_code": "PO_COMPARISON_NOT_AVAILABLE",
            "category": "PURCHASE_ORDER",
            "result": "PASS",
            "severity": None,
            "explanation": (
                "No invoice PO reference was provided. "
                "A PO comparison could not be performed."
            )
        }]

    if not buyer_po or not buyer_po.strip():
        return [{
            "rule_code": "BUYER_PO_REFERENCE_UNAVAILABLE",
            "category": "PURCHASE_ORDER",
            "result": "PASS",
            "severity": None,
            "actual": invoice_po,
            "explanation": (
                "An invoice PO reference exists, but no separate "
                "buyer-side PO reference is available for comparison."
            )
        }]

    normalized_invoice_po = normalize_po_reference(invoice_po)
    normalized_buyer_po = normalize_po_reference(buyer_po)

    if not normalized_invoice_po or not normalized_buyer_po:
        return [{
            "rule_code": "PO_COMPARISON_UNVERIFIABLE",
            "category": "PURCHASE_ORDER",
            "result": "ERROR",
            "severity": "HOLD",
            "explanation": (
                "One or both PO references could not be normalized "
                "for comparison."
            )
        }]

    if normalized_invoice_po != normalized_buyer_po:
        return [{
            "rule_code": "PURCHASE_ORDER_MISMATCH",
            "category": "PURCHASE_ORDER",
            "result": "FAIL",
            "severity": "MEDIUM",
            "expected": buyer_po,
            "actual": invoice_po,
            "explanation": (
                "The PO reference printed on the invoice does not "
                "match the buyer-side PO reference. Human review is required."
            )
        }]

    return [{
        "rule_code": "PURCHASE_ORDER_MATCH",
        "category": "PURCHASE_ORDER",
        "result": "PASS",
        "severity": None,
        "expected": buyer_po,
        "actual": invoice_po,
        "explanation": "Invoice PO reference matches the buyer-side reference."
    }]


def verify_tax_exemption(invoice: InvoiceExtraction) -> list[dict]:
    """
    Check whether an explicitly claimed tax exemption has
    an explicitly confirmed supporting certificate.

    This checks document presence only, not legal tax compliance.
    """

    claimed = invoice.tax_exemption_claimed
    certificate_attached = invoice.tax_exemption_certificate_attached

    # No explicit exemption claim: no certificate check is required.
    if claimed is False:
        return [{
            "rule_code": "TAX_EXEMPTION_NOT_CLAIMED",
            "category": "TAX_EXEMPTION",
            "result": "PASS",
            "severity": None,
            "explanation": "The invoice does not claim tax exemption."
        }]

    # No evidence either way: do not invent a claim.
    if claimed is None:
        return [{
            "rule_code": "TAX_EXEMPTION_STATUS_UNKNOWN",
            "category": "TAX_EXEMPTION",
            "result": "PASS",
            "severity": None,
            "explanation": (
                "The document does not establish whether tax exemption "
                "is being claimed."
            )
        }]

    # An exemption is claimed, but attachment status is unknown.
    if certificate_attached is None:
        return [{
            "rule_code": "TAX_EXEMPTION_CERTIFICATE_UNVERIFIED",
            "category": "TAX_EXEMPTION",
            "result": "FAIL",
            "severity": "MEDIUM",
            "explanation": (
                "Tax exemption is claimed, but the document does not "
                "confirm whether the supporting certificate is attached."
            )
        }]

    # Exemption claimed and certificate explicitly absent.
    if certificate_attached is False:
        return [{
            "rule_code": "TAX_EXEMPTION_CERTIFICATE_MISSING",
            "category": "TAX_EXEMPTION",
            "result": "FAIL",
            "severity": "MEDIUM",
            "expected": "Certificate attached",
            "actual": "Certificate explicitly stated as not attached",
            "explanation": (
                "Tax exemption is claimed, but the supporting certificate "
                "is explicitly stated as missing or not attached. "
                "Human review is required."
            )
        }]

    # Exemption claimed and certificate explicitly confirmed.
    return [{
        "rule_code": "TAX_EXEMPTION_CERTIFICATE_PRESENT",
        "category": "TAX_EXEMPTION",
        "result": "PASS",
        "severity": None,
        "explanation": (
            "Tax exemption is claimed and the document confirms "
            "that the supporting certificate is attached."
        )
    }]
