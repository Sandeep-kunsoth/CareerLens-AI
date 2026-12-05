import pytest
from httpx import AsyncClient

from app.ml.recommendation_engine import rank_jobs
from app.services.job_service import list_jobs

pytestmark = pytest.mark.anyio


async def _simulate(
    client: AsyncClient,
    current_skills: list[str],
    proposed_skills: list[str],
    job_id: str = "demo-python-developer",
):
    return await client.post(
        "/api/career/simulate",
        json={
            "job_id": job_id,
            "current_resume_skills": current_skills,
            "proposed_additional_skills": proposed_skills,
        },
    )


async def test_adding_required_skill_updates_coverage_and_score(
    client: AsyncClient,
) -> None:
    response = await _simulate(client, ["Python", "FastAPI"], ["SQL"])

    assert response.status_code == 200
    result = response.json()
    assert result["current_score"] == 53.33
    assert result["simulated_score"] == 80
    assert result["score_difference"] == 26.67
    assert result["required_skill_coverage_before"] == pytest.approx(200 / 3)
    assert result["required_skill_coverage_after"] == 100
    assert result["newly_matched_skills"] == ["SQL"]
    assert result["remaining_missing_skills"] == ["PostgreSQL", "Docker", "Git"]


async def test_adding_preferred_skill_changes_preferred_coverage(
    client: AsyncClient,
) -> None:
    response = await _simulate(
        client,
        ["Python", "FastAPI", "SQL"],
        ["Docker"],
    )

    result = response.json()
    assert response.status_code == 200
    assert result["required_skill_coverage_before"] == 100
    assert result["required_skill_coverage_after"] == 100
    assert result["preferred_skill_coverage_before"] == 0
    assert result["preferred_skill_coverage_after"] == pytest.approx(100 / 3)
    assert result["score_difference"] == 6.67
    assert result["newly_matched_skills"] == ["Docker"]


async def test_irrelevant_skill_does_not_change_score(client: AsyncClient) -> None:
    response = await _simulate(client, ["Python"], ["JavaScript"])

    result = response.json()
    assert response.status_code == 200
    assert result["current_score"] == result["simulated_score"]
    assert result["score_difference"] == 0
    assert result["newly_matched_skills"] == []
    assert "FastAPI" in result["remaining_missing_skills"]
    assert "JavaScript" not in result["newly_matched_skills"]


async def test_adding_an_existing_skill_has_no_effect(client: AsyncClient) -> None:
    response = await _simulate(client, ["Python"], ["python", "PYTHON"])

    result = response.json()
    assert response.status_code == 200
    assert result["proposed_additional_skills"] == ["Python"]
    assert result["current_score"] == result["simulated_score"]
    assert result["newly_matched_skills"] == []


async def test_multiple_skills_are_normalized_deduplicated_and_matched(
    client: AsyncClient,
) -> None:
    response = await _simulate(
        client,
        ["Python"],
        ["FastAPI", "SQL", "Docker", "Docker"],
    )

    result = response.json()
    assert response.status_code == 200
    assert result["proposed_additional_skills"] == ["FastAPI", "SQL", "Docker"]
    assert result["newly_matched_skills"] == ["FastAPI", "SQL", "Docker"]
    assert result["remaining_missing_skills"] == ["PostgreSQL", "Git"]


async def test_skill_aliases_are_canonicalized(client: AsyncClient) -> None:
    response = await _simulate(
        client,
        ["HTML", "CSS"],
        ["JS", "javascript", "React.js"],
        job_id="demo-frontend-developer",
    )

    result = response.json()
    assert response.status_code == 200
    assert result["proposed_additional_skills"] == ["JavaScript", "React"]
    assert result["newly_matched_skills"] == ["JavaScript", "React"]


async def test_empty_skill_lists_are_valid(client: AsyncClient) -> None:
    response = await _simulate(client, [], [])

    result = response.json()
    assert response.status_code == 200
    assert result["current_score"] == result["simulated_score"] == 0
    assert result["required_skill_coverage_before"] == 0
    assert result["required_skill_coverage_after"] == 0
    assert result["preferred_skill_coverage_before"] == 0
    assert result["preferred_skill_coverage_after"] == 0
    assert result["current_matched_skills"] == []
    assert result["newly_matched_skills"] == []


async def test_invalid_job_id_returns_not_found(client: AsyncClient) -> None:
    response = await _simulate(client, ["Python"], [], job_id="missing-job")

    assert response.status_code == 404


async def test_unknown_skill_is_rejected(client: AsyncClient) -> None:
    response = await _simulate(client, ["Python"], ["NotARealSkill"])

    assert response.status_code == 422


async def test_simulated_scores_match_existing_matching_engine(
    client: AsyncClient,
) -> None:
    job = next(job for job in list_jobs() if job.job_id == "demo-python-developer")
    current_skills = ["Python", "Docker"]
    added_skills = ["SQL"]
    current_match = rank_jobs([job], current_skills, None, top_k=1)[0]
    simulated_match = rank_jobs(
        [job],
        [*current_skills, *added_skills],
        None,
        top_k=1,
    )[0]

    response = await _simulate(client, current_skills, added_skills)
    result = response.json()

    assert response.status_code == 200
    assert result["current_score"] == current_match.overall_match_score
    assert result["simulated_score"] == simulated_match.overall_match_score


async def test_job_matching_endpoint_remains_available(client: AsyncClient) -> None:
    response = await client.post(
        "/api/jobs/match",
        json={
            "resume_analysis": {
                "original_filename": None,
                "page_count": 1,
                "extracted_text_length": 100,
                "detected_skills": [],
                "normalized_skills": ["Python", "FastAPI", "SQL"],
                "skill_categories": {},
                "predicted_job_category": "ENGINEERING",
                "model_version": "1.0",
                "warnings": [],
            },
            "top_k": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["matches"][0]["job"]["job_id"] == "demo-python-developer"
