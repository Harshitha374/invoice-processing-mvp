
import logging
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException

from app.ai_extractor import extract_invoice_fields
from app.processor import process_document
from app.schemas import ProcessedDocument
from app.reconciliation import reconcile_invoice

from app.verification import (
    verify_mandatory_fields,
    verify_arithmetic,
    verify_dates,
    verify_duplicate,
    verify_extraction_reliability,
    verify_purchase_order,
    verify_tax_exemption,
)

from app.decision_engine import build_final_decision


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# SQLite database is created in the backend project root.
DATABASE_PATH = Path(__file__).resolve().parent.parent / "smartdocs.db"


app = FastAPI(
    title="SmartDocs Invoice Processor",
    description=(
        "MVP document ingestion, invoice extraction, "
        "verification and risk assessment."
    ),
    version="0.5.0",
)


# ---------------------------------------------------------
# DATABASE FUNCTIONS
# ---------------------------------------------------------

def normalize_invoice_number(value: str) -> str:
    """Normalize invoice numbers for duplicate comparison."""
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def initialize_database():
    """Create the invoice registry and history tables."""

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with sqlite3.connect(DATABASE_PATH) as conn:

        # Existing duplicate detection table.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS processed_invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT NOT NULL,
                normalized_invoice_number TEXT NOT NULL UNIQUE,
                filename TEXT,
                processed_at TEXT NOT NULL
            )
        """)

        # New invoice history table.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS invoice_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT,
                vendor_name TEXT,
                processed_at TEXT NOT NULL
            )
        """)

        conn.commit()


def check_and_register_invoice(invoice, filename: str) -> list:
    """
    Atomically check for an existing invoice number and register
    a new one.

    BEGIN IMMEDIATE prevents two concurrent uploads from both
    passing the duplicate check before either is registered.

    A duplicate is not inserted again into the duplicate registry.
    """

    invoice_number = getattr(
        invoice,
        "invoice_number",
        None,
    )

    if not invoice_number or not str(invoice_number).strip():
        return run_verification(
            "duplicate",
            verify_duplicate,
            invoice,
            [],
        )

    invoice_number = str(invoice_number).strip()
    normalized_number = normalize_invoice_number(invoice_number)

    if not normalized_number:
        return [
            {
                "rule_code": "DUPLICATE_CHECK_INVALID_NUMBER",
                "category": "DUPLICATE",
                "result": "ERROR",
                "severity": "HOLD",
                "explanation": (
                    "Invoice number could not be normalized "
                    "for duplicate checking."
                ),
            }
        ]

    try:
        initialize_database()

        with sqlite3.connect(
            DATABASE_PATH,
            timeout=15,
        ) as conn:

            conn.execute("BEGIN IMMEDIATE")

            existing_rows = conn.execute("""
                SELECT invoice_number
                FROM processed_invoices
            """).fetchall()

            existing_invoice_numbers = [
                row[0] for row in existing_rows
            ]

            duplicate_findings = verify_duplicate(
                invoice,
                existing_invoice_numbers,
            )

            if not isinstance(duplicate_findings, list):
                raise TypeError(
                    "Duplicate verification did not return a list."
                )

            has_blocking_finding = any(
                finding.get("result") in {"FAIL", "ERROR"}
                for finding in duplicate_findings
                if isinstance(finding, dict)
            )

            # Register only invoices that are not duplicates
            # and whose duplicate check completed successfully.
            if not has_blocking_finding:
                conn.execute("""
                    INSERT INTO processed_invoices (
                        invoice_number,
                        normalized_invoice_number,
                        filename,
                        processed_at
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    invoice_number,
                    normalized_number,
                    filename,
                    datetime.now(timezone.utc).isoformat(),
                ))

            conn.commit()

            return duplicate_findings

    except Exception:
        logger.exception(
            "Persistent duplicate verification failed."
        )

        return [
            {
                "rule_code": "DUPLICATE_DATABASE_CHECK_ERROR",
                "category": "SYSTEM",
                "result": "ERROR",
                "severity": "HOLD",
                "explanation": (
                    "Persistent duplicate verification could not "
                    "be completed. The invoice was not registered "
                    "and must not be automatically approved."
                ),
            }
        ]


def save_invoice_history(invoice):
    """
    Save the invoice number and vendor name in the history table.

    Every completed processing attempt is recorded, including
    invoices identified as duplicates.
    """

    invoice_number = getattr(
        invoice,
        "invoice_number",
        None,
    )

    vendor_name = getattr(
        invoice,
        "vendor_name",
        None,
    )

    initialize_database()

    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.execute("""
            INSERT INTO invoice_history (
                invoice_number,
                vendor_name,
                processed_at
            )
            VALUES (?, ?, ?)
        """, (
            invoice_number,
            vendor_name,
            datetime.now(timezone.utc).isoformat(),
        ))

        conn.commit()


# ---------------------------------------------------------
# HEALTH AND HISTORY ENDPOINTS
# ---------------------------------------------------------

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "smartdocs-document-processor",
    }


@app.get("/api/v1/invoices")
def get_invoice_history():
    """
    Return invoice history.

    The frontend only needs the invoice number and vendor name.
    """

    try:
        initialize_database()

        with sqlite3.connect(DATABASE_PATH) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT
                    id,
                    invoice_number,
                    vendor_name
                FROM invoice_history
                ORDER BY id DESC
            """).fetchall()

        return {
            "invoices": [
                dict(row) for row in rows
            ]
        }

    except Exception as exc:
        logger.exception("Could not retrieve invoice history.")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve invoice history.",
        ) from exc


# ---------------------------------------------------------
# SAFE VERIFICATION EXECUTION
# ---------------------------------------------------------

def run_verification(check_name, check_function, *args, **kwargs):
    """
    Execute an individual verification safely.

    If a verification function crashes, return a HOLD finding
    instead of allowing the invoice to bypass that check.
    """

    try:
        result = check_function(*args, **kwargs)

        if not isinstance(result, list):
            raise TypeError(
                f"{check_name} did not return a list."
            )

        return result

    except Exception:
        logger.exception(
            "Verification failed: %s",
            check_name,
        )

        return [
            {
                "rule_code": f"{check_name.upper()}_CHECK_ERROR",
                "category": "SYSTEM",
                "result": "ERROR",
                "severity": "HOLD",
                "explanation": (
                    f"The {check_name} verification "
                    "could not be completed."
                ),
            }
        ]


# ---------------------------------------------------------
# ENDPOINT 1: DOCUMENT PROCESSING + OCR
# ---------------------------------------------------------

@app.post(
    "/api/v1/documents/process",
    response_model=ProcessedDocument,
)
async def process_invoice_document(
    file: UploadFile = File(...),
):
    try:
        file_bytes = await file.read()

        result = process_document(
            filename=file.filename or "uploaded-file",
            content_type=file.content_type,
            file_bytes=file_bytes,
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("Document processing failed.")

        raise HTTPException(
            status_code=422,
            detail=(
                "Document processing failed. "
                "Check the file format and server logs."
            ),
        ) from exc

    finally:
        await file.close()


# ---------------------------------------------------------
# ENDPOINT 2: FULL INVOICE EXTRACTION + VERIFICATION
# ---------------------------------------------------------

@app.post("/api/v1/documents/extract")
async def extract_invoice_document(
    file: UploadFile = File(...),
):
    try:
        # STEP 1: Read uploaded document.
        file_bytes = await file.read()

        filename = file.filename or "uploaded-file"
        extension = Path(filename).suffix.lower()

        if not file_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        # STEP 2: Determine MIME type.
        mime_types = {
            ".pdf": "application/pdf",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
        }

        mime_type = mime_types.get(extension)

        if not mime_type:
            raise HTTPException(
                status_code=400,
                detail="Unsupported document format.",
            )

        # STEP 3: Process document and perform OCR.
        processed = process_document(
            filename=filename,
            content_type=mime_type,
            file_bytes=file_bytes,
        )

        # STEP 4: Combine OCR text from all pages.
        ocr_text = "\n\n".join(
            f"PAGE {page.page_number}\n{page.text}"
            for page in processed.pages
        )

        # STEP 5: Extract invoice fields using Gemini.
        invoice = extract_invoice_fields(
            file_bytes=file_bytes,
            mime_type=mime_type,
            ocr_text=ocr_text,
        )

        # STEP 6: Reconcile AI extraction against OCR.
        reconciliation = reconcile_invoice(
            invoice=invoice,
            processed_document=processed,
        )

        # -------------------------------------------------
        # STEP 7: RUN ALL SEVEN VERIFICATION CHECKS
        # -------------------------------------------------

        # Check 1: Mandatory fields.
        mandatory_findings = run_verification(
            "mandatory_fields",
            verify_mandatory_fields,
            invoice,
        )

        # Check 2: Arithmetic consistency.
        arithmetic_findings = run_verification(
            "arithmetic",
            verify_arithmetic,
            invoice,
        )

        # Check 3: Invoice and due date validation.
        date_findings = run_verification(
            "dates",
            verify_dates,
            invoice,
        )

        # Check 4: Persistent duplicate detection.
        duplicate_findings = check_and_register_invoice(
            invoice,
            filename,
        )

        # Check 5: Extraction reliability.
        extraction_findings = run_verification(
            "extraction_reliability",
            verify_extraction_reliability,
            reconciliation,
        )

        # Check 6: Purchase order reference comparison.
        purchase_order_findings = run_verification(
            "purchase_order",
            verify_purchase_order,
            invoice,
        )

        # Check 7: Tax exemption certificate verification.
        tax_exemption_findings = run_verification(
            "tax_exemption",
            verify_tax_exemption,
            invoice,
        )

        # -------------------------------------------------
        # STEP 8: BUILD FINAL DECISION
        # -------------------------------------------------

        final_decision = build_final_decision(
            mandatory_field_findings=mandatory_findings,
            arithmetic_findings=arithmetic_findings,
            date_findings=date_findings,
            duplicate_findings=duplicate_findings,
            extraction_findings=extraction_findings,
            purchase_order_findings=purchase_order_findings,
            tax_exemption_findings=tax_exemption_findings,
        )

        # -------------------------------------------------
        # STEP 9: BUILD COMPLETE RESPONSE
        # -------------------------------------------------

        response_data = {
            "filename": filename,

            "document_processing": processed.model_dump(),

            "invoice_extraction": invoice.model_dump(),

            "reconciliation": reconciliation,

            "verification": {
                "mandatory_fields": mandatory_findings,
                "arithmetic": arithmetic_findings,
                "dates": date_findings,
                "duplicate": duplicate_findings,
                "extraction_reliability": extraction_findings,
                "purchase_order": purchase_order_findings,
                "tax_exemption": tax_exemption_findings,
            },

            "final_decision": final_decision,
        }

        # STEP 10: SAVE INVOICE HISTORY.
        try:
            save_invoice_history(invoice)

        except Exception:
            # Do not discard a successfully processed invoice
            # just because the history insertion failed.
            logger.exception(
                "Invoice processed, but history could not be saved."
            )

        return response_data

    except HTTPException:
        raise

    except ValueError as exc:
        logger.exception("Invalid document or input.")

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception(
            "Invoice extraction and verification failed."
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Invoice processing failed. "
                "Check the server logs."
            ),
        ) from exc

    finally:
        await file.close()
