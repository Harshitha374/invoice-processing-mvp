
import re
from app.invoice_schemas import InvoiceExtraction


def normalize_text(value: str) -> str:
    """Normalize text for basic OCR-to-AI matching."""
    return re.sub(r"[^a-z0-9]", "", value.lower())


def text_is_supported(value: str | None, document_text: str) -> bool:
    """Check whether an extracted value appears in document text."""
    if not value or not document_text:
        return False

    value = value.strip()

    currency_symbols = {"$", "£", "€", "¥", "₹"}

    if value in currency_symbols:
        return value in document_text

    normalized_value = normalize_text(value)
    normalized_document = normalize_text(document_text)

    if not normalized_value:
        return False

    return normalized_value in normalized_document


def corroborate_boolean_field(
    field_name: str,
    value: bool | None,
    document_text: str,
) -> bool:
    """
    Check boolean extraction claims against explicit document wording.

    This deliberately requires textual evidence rather than relying
    on the AI's interpretation alone.
    """
    if value is None or not document_text:
        return False

    text = document_text.lower()
    text = re.sub(r"\s+", " ", text)

    if field_name == "tax_exemption_claimed":
        positive_patterns = [
            r"\btax[\s-]*exempt\b",
            r"\bexempt from (?:sales )?tax\b",
            r"\btax[\s-]*exemption\b",
            r"\bsales tax exemption\b",
        ]

        negative_patterns = [
            r"\bnot tax[\s-]*exempt\b",
            r"\bnon[\s-]*exempt\b",
            r"\btaxable\b",
            r"\bsales tax applies\b",
        ]

    elif field_name == "tax_exemption_certificate_attached":
        positive_patterns = [
            r"\bcertificate (?:is )?attached\b",
            r"\bcertificate (?:is )?enclosed\b",
            r"\battached tax exemption certificate\b",
            r"\btax exemption certificate enclosed\b",
        ]

        negative_patterns = [
            r"\bcertificate (?:is )?not attached\b",
            r"\bno certificate attached\b",
            r"\bcertificate missing\b",
            r"\bcertificate (?:was )?not provided\b",
            r"\bwithout (?:the )?certificate\b",
        ]

    else:
        return False

    positive_match = any(
        re.search(pattern, text)
        for pattern in positive_patterns
    )

    negative_match = any(
        re.search(pattern, text)
        for pattern in negative_patterns
    )

    # Contradictory wording is not reliable corroboration.
    if positive_match and negative_match:
        return False

    if value is True:
        return positive_match and not negative_match

    return negative_match and not positive_match


def reconcile_invoice(
    invoice: InvoiceExtraction,
    processed_document,
) -> dict:
    """
    Compare Gemini's extracted fields against document text.

    Native-text PDFs do not have OCR confidence scores.
    OCR quality is evaluated only when OCR was actually used.

    This is textual corroboration, not a guarantee of correctness.
    """

    pages = processed_document.pages

    document_text = "\n".join(
        page.text or "" for page in pages
    )

    all_blocks = [
        block
        for page in pages
        for block in page.blocks
        if block.text and block.text.strip()
    ]

    word_count = len(all_blocks)

    extraction_methods = {
        str(
            getattr(
                page,
                "processing_method",
                getattr(page, "method", "")
            )
        ).upper()
        for page in pages
    }

    native_text_only = (
        bool(extraction_methods)
        and all(
            "NATIVE_TEXT" in method
            for method in extraction_methods
        )
    )

    confidence_values = [
        block.confidence
        for block in all_blocks
        if block.confidence is not None
    ]

    if native_text_only:
        average_confidence = None
        ocr_quality = "NOT_APPLICABLE"

    elif not confidence_values:
        average_confidence = None
        ocr_quality = "CONFIDENCE_UNAVAILABLE"

    else:
        average_confidence = (
            sum(confidence_values) / len(confidence_values)
        )

        if word_count < 5 or average_confidence < 0.50:
            ocr_quality = "POOR"
        elif average_confidence < 0.75:
            ocr_quality = "LOW"
        else:
            ocr_quality = "GOOD"

    evidence_map = {
        item.field_name: item.quoted_text
        for item in invoice.evidence
    }

    field_names = [
        "vendor_name",
        "vendor_address",
        "vendor_tax_id",
        "invoice_number",
        "invoice_date_raw",
        "due_date_raw",
        "bill_to_name",
        "bill_to_address",
        "currency",
        "subtotal",
        "tax_amount",
        "grand_total",

        # Purchase order fields
        "invoice_po_reference",
        "buyer_po_reference",

        # Tax exemption fields
        "tax_exemption_claimed",
        "tax_exemption_certificate_attached",
    ]

    field_results = {}

    boolean_fields = {
        "tax_exemption_claimed",
        "tax_exemption_certificate_attached",
    }

    for field_name in field_names:
        value = getattr(invoice, field_name, None)

        if value is None or (
            not isinstance(value, bool)
            and not str(value).strip()
        ):
            field_results[field_name] = {
                "value": None,
                "status": "UNAVAILABLE",
                "ocr_supported": False,
            }
            continue

        if field_name in boolean_fields:
            supported = corroborate_boolean_field(
                field_name,
                value,
                document_text,
            )

        else:
            evidence_text = evidence_map.get(field_name)

            # Prefer the evidence quote; fall back to the extracted value.
            text_to_check = evidence_text or str(value)

            supported = text_is_supported(
                text_to_check,
                document_text,
            )

        field_results[field_name] = {
            "value": value,
            "status": (
                "OCR_SUPPORTED" if supported else "AI_ONLY"
            ),
            "ocr_supported": supported,
            "evidence_quote": evidence_map.get(field_name),
        }

    # Check individual line-item descriptions.
    line_item_results = []

    for index, item in enumerate(invoice.line_items):
        description_supported = text_is_supported(
            item.description,
            document_text,
        )

        line_item_results.append({
            "item_number": index + 1,
            "description": item.description,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "line_total": item.line_total,
            "status": (
                "OCR_SUPPORTED"
                if description_supported
                else "AI_ONLY"
            ),
            "ocr_supported": description_supported,
        })

    ai_only_fields = [
        name
        for name, result in field_results.items()
        if result["status"] == "AI_ONLY"
    ]

    unavailable_fields = [
        name
        for name, result in field_results.items()
        if result["status"] == "UNAVAILABLE"
    ]

    critical_fields = [
        "vendor_name",
        "invoice_number",
        "invoice_date_raw",
        "bill_to_name",
        "currency",
        "grand_total",
    ]

    critical_ai_only = [
        name
        for name in critical_fields
        if field_results[name]["status"] == "AI_ONLY"
    ]

    critical_unavailable = [
        name
        for name in critical_fields
        if field_results[name]["status"] == "UNAVAILABLE"
    ]

    # PO and tax fields also need document support.
    review_sensitive_fields = [
        "invoice_po_reference",
        "buyer_po_reference",
        "tax_exemption_claimed",
        "tax_exemption_certificate_attached",
    ]

    review_sensitive_ai_only = [
        name
        for name in review_sensitive_fields
        if field_results[name]["status"] == "AI_ONLY"
    ]

    if ocr_quality == "POOR":
        review_recommendation = {
            "status": "HUMAN_REVIEW_REQUIRED",
            "reason": (
                "OCR quality is poor. AI-extracted values "
                "cannot be reliably corroborated."
            ),
        }

    elif ocr_quality == "CONFIDENCE_UNAVAILABLE":
        review_recommendation = {
            "status": "HUMAN_REVIEW_REQUIRED",
            "reason": (
                "OCR confidence information is unavailable."
            ),
        }

    elif critical_unavailable:
        review_recommendation = {
            "status": "HUMAN_REVIEW_REQUIRED",
            "reason": (
                "One or more critical invoice fields "
                "could not be extracted."
            ),
        }

    elif critical_ai_only:
        review_recommendation = {
            "status": "HUMAN_REVIEW_REQUIRED",
            "reason": (
                "One or more critical fields are supported "
                "only by AI extraction."
            ),
        }

    elif review_sensitive_ai_only:
        review_recommendation = {
            "status": "HUMAN_REVIEW_REQUIRED",
            "reason": (
                "One or more purchase-order or tax-exemption "
                "fields could not be corroborated against "
                "the original document."
            ),
        }

    else:
        review_recommendation = {
            "status": "NO_EXTRACTION_REVIEW_REQUIRED",
            "reason": (
                "Critical fields and available PO/tax fields "
                "have document-text support, and extraction "
                "quality checks are acceptable."
            ),
        }

    return {
        "ocr_quality": {
            "status": ocr_quality,
            "word_count": word_count,
            "average_confidence": (
                round(average_confidence, 3)
                if average_confidence is not None
                else None
            ),
            "extraction_methods": sorted(extraction_methods),
        },
        "review_recommendation": review_recommendation,
        "field_results": field_results,
        "line_item_results": line_item_results,
        "summary": {
            "total_fields": len(field_results),
            "ocr_supported_fields": sum(
                1
                for result in field_results.values()
                if result["status"] == "OCR_SUPPORTED"
            ),
            "ai_only_fields": len(ai_only_fields),
            "unavailable_fields": len(unavailable_fields),
            "ai_only_field_names": ai_only_fields,
            "unavailable_field_names": unavailable_fields,
            "line_items_total": len(line_item_results),
            "line_items_ocr_supported": sum(
                1
                for item in line_item_results
                if item["ocr_supported"]
            ),
        },
    }
