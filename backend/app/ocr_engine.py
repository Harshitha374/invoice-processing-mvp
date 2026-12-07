from io import BytesIO

import pytesseract
from PIL import Image, UnidentifiedImageError


def extract_image_text(image_bytes: bytes) -> dict:
    """Extract word-level text, bounding boxes, and Tesseract confidence."""
    try:
        image = Image.open(BytesIO(image_bytes)).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Invalid or unsupported image file") from exc

    data = pytesseract.image_to_data(
        image,
        lang="eng",
        output_type=pytesseract.Output.DICT,
    )

    blocks = []
    words = []

    for index, raw_word in enumerate(data["text"]):
        word = raw_word.strip()
        if not word:
            continue

        try:
            confidence = float(data["conf"][index])
        except (TypeError, ValueError):
            continue

        if confidence < 0:
            continue

        x = int(data["left"][index])
        y = int(data["top"][index])
        width = int(data["width"][index])
        height = int(data["height"][index])

        blocks.append({
            "text": word,
            "bbox": [x, y, x + width, y + height],
            "confidence": round(confidence / 100, 4),
        })
        words.append(word)

    return {"text": " ".join(words), "blocks": blocks}
