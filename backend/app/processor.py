from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from app.ocr_engine import extract_image_text
from app.pdf_handler import process_pdf
from app.schemas import ProcessedDocument

MAX_FILE_SIZE = 15 * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def process_document(
    filename: str,
    content_type: str | None,
    file_bytes: bytes,
) -> ProcessedDocument:
    if not file_bytes:
        raise ValueError("Uploaded file is empty")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("File exceeds the 15 MB limit")

    extension = Path(filename).suffix.lower()

    if extension == ".pdf":
        if not file_bytes.startswith(b"%PDF-"):
            raise ValueError("File extension says PDF, but PDF signature is missing")

        pages = process_pdf(file_bytes)
        document_type = "PDF"

    elif extension in ALLOWED_IMAGE_EXTENSIONS:
        try:
            image = Image.open(BytesIO(file_bytes))
            image.verify()
        except (UnidentifiedImageError, OSError) as exc:
            raise ValueError("Invalid or corrupted image file") from exc

        result = extract_image_text(file_bytes)
        pages = [{
            "page_number": 1,
            "processing_method": "OCR",
            "text": result["text"],
            "blocks": result["blocks"],
        }]
        document_type = "IMAGE"

    else:
        raise ValueError("Unsupported file format. Upload PDF, JPG, JPEG, or PNG")

    return ProcessedDocument(
        filename=Path(filename).name,
        document_type=document_type,
        processing_status="COMPLETED",
        total_pages=len(pages),
        pages=pages,
        errors=[],
    )
