"""PDF-to-text resume parsing."""

from dataclasses import dataclass

from app.resume_processing.pdf_extractor import (
    EmptyPDFError,
    extract_pdf,
)
from app.resume_processing.text_cleaner import clean_resume_text


@dataclass(frozen=True)
class ParsedResume:
    text: str
    page_count: int

    @property
    def text_length(self) -> int:
        return len(self.text)


def parse_resume(pdf_content: bytes) -> ParsedResume:
    """Extract and conservatively clean text from a PDF resume."""
    extracted = extract_pdf(pdf_content)
    cleaned_text = clean_resume_text(extracted.text)
    if not cleaned_text:
        raise EmptyPDFError(
            "The PDF contains no extractable text; OCR is not performed."
        )
    return ParsedResume(text=cleaned_text, page_count=extracted.page_count)
