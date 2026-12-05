from pathlib import Path

import pytest
from httpx import AsyncClient

from app.ml import model_loader
from app.ml.model_metadata import load_model_metadata
from tests.pdf_helpers import create_pdf

pytestmark = pytest.mark.anyio

SAMPLE_TEXT = (
    "Professional Summary\nPython developer building REST APIs with FastAPI, "
    "PostgreSQL, Docker, JavaScript, and scikit-learn."
)


async def test_analyze_resume_returns_structured_result_for_multipage_pdf(
    client: AsyncClient,
) -> None:
    pdf = create_pdf(
        [
            SAMPLE_TEXT,
            "Experience\nBuilt services with NodeJS, PyTorch, and MongoDB.",
        ]
    )

    response = await client.post(
        "/api/resumes/analyze",
        files={"file": ("sample-resume.txt", pdf, "application/pdf")},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["original_filename"] == "sample-resume.txt"
    assert result["page_count"] == 2
    assert result["extracted_text_length"] > 0
    assert "resume_text" not in result
    assert result["predicted_job_category"] in load_model_metadata()["categories"]
    assert result["model_version"] == "1.0"
    assert {"Python", "FastAPI", "PostgreSQL", "Docker", "JavaScript"}.issubset(
        set(result["normalized_skills"])
    )
    assert "Node.js" in result["normalized_skills"]
    assert "PyTorch" in result["normalized_skills"]
    assert result["detected_skills"][0]["proficiency_verified"] is False
    assert result["skill_categories"]["Programming Languages"] == [
        "Python",
        "JavaScript",
    ]


async def test_analyze_resume_rejects_invalid_file_content(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/resumes/analyze",
        files={"file": ("resume.pdf", b"not a PDF", "application/pdf")},
    )

    assert response.status_code == 400
    assert "not a PDF" in response.json()["detail"]


async def test_analyze_resume_rejects_corrupted_pdf(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/resumes/analyze",
        files={
            "file": (
                "broken.pdf",
                b"%PDF-1.7\ninvalid structure",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 400
    assert "corrupted or unsupported" in response.json()["detail"]


async def test_analyze_resume_rejects_oversized_upload(
    client: AsyncClient,
) -> None:
    from app.resume_processing.pdf_extractor import MAX_UPLOAD_BYTES

    response = await client.post(
        "/api/resumes/analyze",
        files={
            "file": (
                "large.pdf",
                b"x" * (MAX_UPLOAD_BYTES + 1),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 413
    assert "5 MB" in response.json()["detail"]


async def test_analyze_resume_rejects_encrypted_pdf(
    client: AsyncClient,
) -> None:
    pdf = create_pdf(["Private resume"], password="secret")

    response = await client.post(
        "/api/resumes/analyze",
        files={"file": ("encrypted.pdf", pdf, "application/pdf")},
    )

    assert response.status_code == 400
    assert "Password-protected" in response.json()["detail"]


async def test_analyze_resume_rejects_pdf_without_text(
    client: AsyncClient,
) -> None:
    pdf = create_pdf([""])

    response = await client.post(
        "/api/resumes/analyze",
        files={"file": ("empty.pdf", pdf, "application/pdf")},
    )

    assert response.status_code == 422
    assert "no extractable text" in response.json()["detail"]


async def test_analyze_resume_reports_missing_model(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    model_loader._load_model.cache_clear()
    monkeypatch.setattr(model_loader, "MODEL_PATH", tmp_path / "missing.joblib")
    pdf = create_pdf([SAMPLE_TEXT])

    response = await client.post(
        "/api/resumes/analyze",
        files={"file": ("sample.pdf", pdf, "application/pdf")},
    )

    assert response.status_code == 503
    assert "Trained model not found" in response.json()["detail"]
