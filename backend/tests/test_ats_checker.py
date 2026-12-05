import json
from typing import Any

import pytest
import pymupdf
from httpx import AsyncClient
from pydantic import SecretStr, ValidationError

from app.config import DEFAULT_ATS_SCORING_WEIGHTS, Settings
from app.resume_processing.pdf_extractor import MAX_UPLOAD_BYTES
from tests.pdf_helpers import create_pdf

pytestmark = pytest.mark.anyio

SAMPLE_RESUME = """Jordan Example
jordan@example.com | +1 415 555 0134 | linkedin.com/in/jordan-example

SUMMARY
Software engineer building reliable services and improving customer experiences.

EXPERIENCE
- Built Python and FastAPI services for 12 internal teams.
- Improved response time by 35% using PostgreSQL and Docker.

EDUCATION
Bachelor of Science in Computer Science

SKILLS
Python, FastAPI, PostgreSQL, Docker, JavaScript
"""

STRONG_RESUME = """Avery Example
avery@example.com | +1 415 555 0134 | linkedin.com/in/avery-example

SUMMARY
Aviation operations leader with a decade of experience improving fleet reliability, safety performance, and passenger service across regional operations.

EXPERIENCE
- Led a 24-person ground operations team and reduced aircraft turnaround delays by 32% across 18 routes.
- Improved audit compliance from 91% to 99% by redesigning recurrent safety training.
- Saved $180K annually by optimizing vendor contracts and maintenance scheduling.
- Coordinated service recovery for 40,000 annual passengers while maintaining safety procedures.

EDUCATION
Bachelor of Aviation Management, Example University

SKILLS
Aviation safety, crew scheduling, fleet planning, audit readiness, stakeholder communication, budget control

PROJECTS
- Designed a dispatch handoff process that reduced missed connections by 18%."""

AVERAGE_RESUME = """Morgan Example
morgan@example.com

SUMMARY
Business professional with experience supporting customers and internal teams.

EXPERIENCE
- Supported client accounts and prepared routine reports for managers.
- Helped coordinate a team of 12 during seasonal work.

EDUCATION
Business studies

SKILLS
Customer service, reporting"""

WEAK_RESUME = """Casey Example
Some work before. Helped with things.
Retail and different tasks.
"""

OUTCOME_RESUME = """Taylor Example
taylor@example.com | +1 206 555 0198

SUMMARY
Client operations specialist improving response quality and dependable service delivery.

EXPERIENCE
- Reduced customer wait time by 28% by reorganizing the daily intake process.
- Improved first-contact resolution by 16% through staff coaching and clearer handoffs.

EDUCATION
Operations Certificate

SKILLS
Client service, intake planning, team coaching, quality review, reporting"""

SCOPE_ONLY_RESUME = """Taylor Example
taylor@example.com | +1 206 555 0198

SUMMARY
Client operations specialist improving response quality and dependable service delivery.

EXPERIENCE
- Improved the daily service model and managed 28 customer requests across 6 teams.
- Reduced wait times through coaching and coordinated 16 client handoffs each week.

EDUCATION
Operations Certificate

SKILLS
Client service, intake planning, team coaching, quality review, reporting"""


def create_image_only_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    image = pymupdf.Pixmap(
        pymupdf.csRGB,
        pymupdf.IRect(0, 0, 20, 20),
        0,
    )
    image.clear_with(255)
    page.insert_image(page.rect, pixmap=image)
    content = document.tobytes()
    document.close()
    return content


async def check_resume(
    client: AsyncClient, text: str, filename: str
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/resumes/ats-check",
        files={"file": (filename, create_pdf([text]), "application/pdf")},
    )
    assert response.status_code == 200, response.text
    return response.json()


async def test_public_ats_check_returns_evidence_and_unavailable_checks(
    client: AsyncClient,
) -> None:
    pdf = create_pdf([SAMPLE_RESUME])

    response = await client.post(
        "/api/v1/resumes/ats-check",
        files={"file": ("sample-resume.pdf", pdf, "application/pdf")},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["score_type"] == "heuristic_ats_readiness"
    assert 0 <= result["overall_score"] <= 100
    assert result["configured_weight"] == 100
    assert sum(DEFAULT_ATS_SCORING_WEIGHTS.values()) == 100
    assert sum(
        category["weight"] for category in result["category_scores"]
    ) == 100
    categories = {category["key"]: category for category in result["category_scores"]}
    assert categories["ats_parsing_readability"]["evidence"]
    assert categories["quantified_achievements"]["evidence"]
    assert categories["grammar_spelling"]["status"] == "unavailable"
    assert categories["grammar_spelling"]["available_weight"] == 0
    assert categories["grammar_spelling"]["points_awarded"] is None
    assert categories["quantified_achievements"]["deduction_reasons"]
    assert categories["quantified_achievements"]["recommendations"]
    assert result["overall_score"] == round(
        sum(category["points_awarded"] or 0 for category in result["category_scores"]),
        1,
    )
    checks = {check["key"]: check for check in result["checks"]}
    assert checks["ats_parse_rate"]["status"] == "unavailable"
    assert checks["ats_parse_rate"]["value"] is None
    assert checks["quantified_impact"]["value"] == "1 outcome-linked metric(s), 1 scope-only metric(s), 2 achievement bullet(s)"
    assert checks["section_organization"]["value"] == "Summary, Experience, Education, Skills"
    assert "not an official ATS score" in result["disclaimer"]


async def test_ats_check_rejects_scanned_or_empty_pdf_without_ocr_claim(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/v1/resumes/ats-check",
        files={"file": ("scanned.pdf", create_pdf([""]), "application/pdf")},
    )

    assert response.status_code == 422
    assert "OCR is not performed" in response.json()["detail"]


async def test_image_only_scanned_pdf_is_rejected(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/resumes/ats-check",
        files={
            "file": (
                "scanned-image.pdf",
                create_image_only_pdf(),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 422
    assert "OCR is not performed" in response.json()["detail"]


async def test_ats_check_rejects_oversized_pdf(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/resumes/ats-check",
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


async def test_ats_check_rejects_invalid_pdf(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/resumes/ats-check",
        files={"file": ("resume.pdf", b"not a PDF", "application/pdf")},
    )

    assert response.status_code == 400
    assert "not a PDF" in response.json()["detail"]


async def test_distinct_resume_content_changes_supported_category_scores(
    client: AsyncClient,
) -> None:
    strong = await check_resume(client, STRONG_RESUME, "strong-aviation.pdf")
    average = await check_resume(client, AVERAGE_RESUME, "average-business.pdf")
    weak = await check_resume(client, WEAK_RESUME, "weak-unstructured.pdf")

    strong_categories = {item["key"]: item for item in strong["category_scores"]}
    average_categories = {item["key"]: item for item in average["category_scores"]}
    weak_categories = {item["key"]: item for item in weak["category_scores"]}

    assert strong["overall_score"] > average["overall_score"] > weak["overall_score"]
    assert (
        strong_categories["quantified_achievements"]["points_awarded"]
        > average_categories["quantified_achievements"]["points_awarded"]
    )
    assert (
        strong_categories["resume_structure_sections"]["points_awarded"]
        > weak_categories["resume_structure_sections"]["points_awarded"]
    )
    assert (
        strong_categories["skills_presentation"]["points_awarded"]
        > weak_categories["skills_presentation"]["points_awarded"]
    )


async def test_outcome_metrics_score_more_than_numeric_scope_alone(
    client: AsyncClient,
) -> None:
    outcome = await check_resume(client, OUTCOME_RESUME, "outcome-evidence.pdf")
    scope = await check_resume(client, SCOPE_ONLY_RESUME, "scope-evidence.pdf")
    outcome_category = next(
        item for item in outcome["category_scores"]
        if item["key"] == "quantified_achievements"
    )
    scope_category = next(
        item for item in scope["category_scores"]
        if item["key"] == "quantified_achievements"
    )

    assert outcome_category["points_awarded"] > scope_category["points_awarded"]
    assert any("Outcome evidence:" in item for item in outcome_category["evidence"])
    assert (
        "0 of 2 achievement bullet(s) contain an outcome verb and metric"
        in scope_category["evidence"]
    )
    assert any("partial credit" in item for item in scope_category["deduction_reasons"])


async def test_unavailable_categories_do_not_recreate_the_94_2_inflation(
    client: AsyncClient,
) -> None:
    result = await check_resume(client, WEAK_RESUME, "sparse-resume.pdf")
    awarded = round(
        sum(category["points_awarded"] or 0 for category in result["category_scores"]),
        1,
    )

    # The previous 61.2/65 subtotal was normalized to 94.2/100.
    assert result["available_weight"] < result["configured_weight"]
    assert result["overall_score"] == awarded
    assert result["overall_score"] < round(
        awarded / result["available_weight"] * 100,
        1,
    )
    grammar = next(
        item for item in result["category_scores"]
        if item["key"] == "grammar_spelling"
    )
    assert grammar["status"] == "unavailable"
    assert grammar["points_awarded"] is None


async def test_nearly_empty_resume_scores_below_a_substantive_resume(
    client: AsyncClient,
) -> None:
    substantive = await check_resume(client, STRONG_RESUME, "substantive.pdf")
    minimal = await check_resume(client, "Avery", "nearly-empty.pdf")

    assert substantive["overall_score"] > minimal["overall_score"]
    assert minimal["overall_score"] < 20


async def test_identical_resume_content_produces_identical_scores(
    client: AsyncClient,
) -> None:
    first = await check_resume(client, STRONG_RESUME, "same-resume.pdf")
    second = await check_resume(client, STRONG_RESUME, "same-resume.pdf")

    assert first["overall_score"] == second["overall_score"]
    assert first["category_scores"] == second["category_scores"]
    assert first["available_weight"] == second["available_weight"]


def test_ats_weights_are_configurable_but_must_total_100() -> None:
    weights = DEFAULT_ATS_SCORING_WEIGHTS.copy()
    weights["ats_parsing_readability"] = 25
    weights["resume_structure_sections"] = 10
    settings = Settings(
        auth_jwt_secret=SecretStr("test-secret-with-more-than-thirty-two-characters"),
        ats_scoring_weights=weights,
    )
    assert settings.ats_scoring_weights == weights

    weights["ats_parsing_readability"] = 24
    with pytest.raises(ValidationError, match="must total 100"):
        Settings(ats_scoring_weights=weights)


def test_ats_weights_load_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    weights = DEFAULT_ATS_SCORING_WEIGHTS.copy()
    weights["ats_parsing_readability"] = 25
    weights["resume_structure_sections"] = 10
    monkeypatch.setenv("ATS_SCORING_WEIGHTS", json.dumps(weights))

    settings = Settings(_env_file=None)

    assert settings.ats_scoring_weights == weights
