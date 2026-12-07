import pymupdf

from app.ocr_engine import extract_image_text

MAX_PDF_PAGES = 10
NATIVE_TEXT_MIN_CHARS = 50


def process_pdf(pdf_bytes: bytes) -> list[dict]:
    """Process each PDF page with native extraction or OCR fallback."""
    try:
        document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ValueError("Could not read PDF. It may be malformed or encrypted.") from exc

    try:
        if document.needs_pass:
            raise ValueError("Password-protected PDFs are not supported")

        if document.page_count == 0:
            raise ValueError("PDF contains no pages")

        if document.page_count > MAX_PDF_PAGES:
            raise ValueError(f"Maximum {MAX_PDF_PAGES} PDF pages allowed")

        pages = []

        for index, page in enumerate(document):
            native_text = page.get_text("text").strip()

            if len(native_text) >= NATIVE_TEXT_MIN_CHARS:
                words = page.get_text("words")
                blocks = [
                    {
                        "text": word[4],
                        "bbox": [float(value) for value in word[:4]],
                        "confidence": None,
                    }
                    for word in words
                ]
                method = "NATIVE_TEXT"
                text = native_text
            else:
                # Render at 2x scale for OCR. OCR boxes are in rendered pixels.
                pixmap = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
                image_bytes = pixmap.tobytes("png")
                result = extract_image_text(image_bytes)
                method = "OCR"
                text = result["text"]
                blocks = result["blocks"]

            pages.append({
                "page_number": index + 1,
                "processing_method": method,
                "text": text,
                "blocks": blocks,
            })

        return pages
    finally:
        document.close()
