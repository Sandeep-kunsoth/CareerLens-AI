import pytest

from app.resume_processing.pdf_extractor import (
    MAX_UPLOAD_BYTES,
    EmptyPDFError,
    EncryptedPDFError,
    InvalidPDFError,
    PDFTooLargeError,
    extract_pdf,
)
from tests.pdf_helpers import create_pdf


def test_extracts_text_and_preserves_multipage_boundaries() -> None:
    pdf = create_pdf(
        [
            "Experience\nPython and FastAPI",
            "Skills\nPostgreSQL and Docker",
        ]
    )

    result = extract_pdf(pdf)

    assert result.page_count == 2
    assert "Experience\nPython and FastAPI" in result.text
    assert "FastAPI\n\nSkills" in result.text
    assert "PostgreSQL and Docker" in result.text


def test_rejects_content_that_is_not_a_pdf() -> None:
    with pytest.raises(InvalidPDFError, match="not a PDF"):
        extract_pdf(b"This is not a PDF.")


def test_rejects_corrupted_pdf() -> None:
    with pytest.raises(InvalidPDFError, match="corrupted or unsupported"):
        extract_pdf(b"%PDF-1.7\nnot a valid PDF structure")


def test_rejects_oversized_pdf_before_parsing() -> None:
    with pytest.raises(PDFTooLargeError, match="5 MB"):
        extract_pdf(b"x" * (MAX_UPLOAD_BYTES + 1))


def test_rejects_password_protected_pdf() -> None:
    pdf = create_pdf(["Confidential resume text"], password="not-empty")

    with pytest.raises(EncryptedPDFError, match="Password-protected"):
        extract_pdf(pdf)


def test_rejects_pdf_without_extractable_text() -> None:
    pdf = create_pdf([""])

    with pytest.raises(EmptyPDFError, match="no extractable text"):
        extract_pdf(pdf)
