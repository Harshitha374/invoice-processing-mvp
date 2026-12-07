from typing import Literal
from pydantic import BaseModel, Field


class TextBlock(BaseModel):
    text: str
    # Coordinates are in PDF points for native PDF text and image pixels for OCR.
    bbox: list[float]
    confidence: float | None = None


class ProcessedPage(BaseModel):
    page_number: int
    processing_method: Literal["NATIVE_TEXT", "OCR"]
    text: str
    blocks: list[TextBlock] = Field(default_factory=list)


class ProcessedDocument(BaseModel):
    filename: str
    document_type: Literal["PDF", "IMAGE"]
    processing_status: Literal["COMPLETED", "PARTIAL"]
    total_pages: int
    pages: list[ProcessedPage] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
