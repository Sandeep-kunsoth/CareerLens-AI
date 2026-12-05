"""Safe text extraction for uploaded PDF resumes."""

import re
from dataclasses import dataclass

import pymupdf

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_PDF_PAGES = 100
MAX_EXTRACTED_TEXT_CHARS = 1_000_000
PDF_HEADER_PATTERN = re.compile(rb"%PDF-\d+\.\d+")


class PDFProcessingError(ValueError):
    """Base error for PDF validation and extraction failures."""


class PDFTooLargeError(PDFProcessingError):
    """Raised when a PDF exceeds an upload or processing limit."""


class InvalidPDFError(PDFProcessingError):
    """Raised when uploaded content is not a readable PDF."""


class EncryptedPDFError(PDFProcessingError):
    """Raised when a PDF requires a password to open."""


class EmptyPDFError(PDFProcessingError):
    """Raised when a PDF contains no extractable text."""


@dataclass(frozen=True)
class ExtractedPDF:
    text: str
    page_count: int


def extract_pdf(content: bytes) -> ExtractedPDF:
    """Validate PDF bytes and extract text from each page without OCR."""
    if not isinstance(content, bytes):
        raise TypeError("PDF content must be bytes.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise PDFTooLargeError("PDF exceeds the 5 MB upload limit.")
    if not content:
        raise InvalidPDFError("The uploaded file is empty.")
    if not PDF_HEADER_PATTERN.search(content[:1024]):
        raise InvalidPDFError("The uploaded content is not a PDF.")

    try:
        document = pymupdf.open(stream=content, filetype="pdf")
    except (pymupdf.EmptyFileError, pymupdf.FileDataError, RuntimeError) as exc:
        raise InvalidPDFError("The PDF is corrupted or unsupported.") from exc

    try:
        if document.needs_pass and not document.authenticate(""):
            raise EncryptedPDFError("Password-protected PDFs are not supported.")

        page_count = document.page_count
        if page_count == 0:
            raise InvalidPDFError("The PDF contains no pages.")
        if page_count > MAX_PDF_PAGES:
            raise PDFTooLargeError(
                f"PDF exceeds the {MAX_PDF_PAGES}-page processing limit."
            )

        page_texts: list[str] = []
        text_length = 0
        for page in document:
            page_text = page.get_text("text", sort=True)
            text_length += len(page_text)
            if text_length > MAX_EXTRACTED_TEXT_CHARS:
                raise PDFTooLargeError(
                    "Extracted PDF text exceeds the processing limit."
                )
            page_texts.append(page_text)

        text = "\n\n".join(page_texts).strip()
        if not text:
            raise EmptyPDFError(
                "The PDF contains no extractable text; OCR is not performed."
            )
        return ExtractedPDF(text=text, page_count=page_count)
    except PDFProcessingError:
        raise
    except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
        raise InvalidPDFError("The PDF is corrupted or unsupported.") from exc
    finally:
        document.close()
