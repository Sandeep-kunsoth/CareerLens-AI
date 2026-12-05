import numpy as np
import pytest
from httpx import AsyncClient

from app.ml.embeddings import EmbeddingModelUnavailable
from app.ml.hybrid_scorer import combine_scores
from app.ml.recommendation_engine import rank_jobs
from app.ml.requirement_matcher import (
    calculate_skill_coverage,
    normalize_resume_skills,
)
from app.ml.semantic_matcher import semantic_similarities
from app.schemas.job import JobPosting
from app.schemas.resume import ResumeAnalysisResponse

pytestmark = pytest.mark.anyio


def _job(
    job_id: str = "demo-test-job",
    required_skills: list[str] | None = None,
    preferred_skills: list[str] | None = None,
) -> JobPosting:
    return JobPosting(
        job_id=job_id,
        title="Synthetic Test Role",
        company="CareerLens Synthetic Demo",
        job_description=(
            "Synthetic demonstration role for testing skill match behavior only."
        ),
        required_skills=(
            required_skills if required_skills is not None else ["Python", "SQL"]
        ),
        preferred_skills=(
            preferred_skills if preferred_skills is not None else ["Docker"]
        ),
        experience_level="entry_level",
        location="Remote (synthetic demo)",
        employment_type="full_time",
        is_synthetic=True,
    )


def _resume_analysis(skills: list[str]) -> dict[str, object]:
    return {
        "original_filename": None,
        "page_count": 1,
        "extracted_text_length": 100,
        "detected_skills": [],
        "normalized_skills": skills,
        "skill_categories": {},
        "predicted_job_category": "ENGINEERING",
        "model_version": "1.0",
        "warnings": [],
    }


def test_perfect_skill_match_and_alias_normalization() -> None:
    job = _job(required_skills=["Python", "JavaScript"], preferred_skills=["Docker"])
    skills = normalize_resume_skills(["Python", "JS", "Docker", "Docker"])

    coverage = calculate_skill_coverage(skills, job)
    score = combine_scores(
        coverage.required_coverage,
        coverage.preferred_coverage,
        semantic_similarity=None,
    )

    assert skills == ("Python", "JavaScript", "Docker")
    assert coverage.required_coverage == 100
    assert coverage.preferred_coverage == 100
    assert coverage.missing_required == ()
    assert score == 100


def test_partial_match_reports_missing_required_and_preferred_skills() -> None:
    job = _job(
        required_skills=["Python", "SQL"],
        preferred_skills=["Docker", "PostgreSQL"],
    )
    coverage = calculate_skill_coverage(("Python", "Docker"), job)

    assert coverage.required_coverage == 50
    assert coverage.preferred_coverage == 50
    assert coverage.missing_required == ("SQL",)
    assert coverage.missing_preferred == ("PostgreSQL",)
    assert combine_scores(50, 50, None) == 50


def test_no_skill_overlap_has_zero_skill_score() -> None:
    job = _job(required_skills=["Python"], preferred_skills=["Docker"])
    coverage = calculate_skill_coverage(("SQL",), job)

    assert coverage.required_coverage == 0
    assert coverage.preferred_coverage == 0
    assert combine_scores(0, 0, None) == 0


def test_job_without_preferred_skills_uses_required_coverage_only() -> None:
    job = _job(required_skills=["Python", "SQL"], preferred_skills=[])
    coverage = calculate_skill_coverage(("Python",), job)

    assert coverage.preferred_coverage is None
    assert combine_scores(coverage.required_coverage, None, None) == 50


def test_unrecognized_resume_skill_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown resume skill"):
        normalize_resume_skills(["MadeUpSkill"])


def test_ranking_ties_are_stable_by_job_id() -> None:
    jobs = [_job("demo-z"), _job("demo-a")]
    first = rank_jobs(jobs, ["Python", "SQL", "Docker"], None, top_k=2)
    second = rank_jobs(list(reversed(jobs)), ["Python", "SQL", "Docker"], None, 2)

    assert [match.job.job_id for match in first] == ["demo-a", "demo-z"]
    assert [match.job.job_id for match in first] == [
        match.job.job_id for match in second
    ]


def test_semantic_score_contributes_separately_to_overall_score() -> None:
    assert combine_scores(100, 100, 0.5) == 95
    assert combine_scores(100, 100, None) == 100


def test_semantic_matcher_returns_raw_cosine_scores(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeEncoder:
        def encode(
            self,
            sentences: list[str],
            *,
            convert_to_numpy: bool,
            normalize_embeddings: bool,
            show_progress_bar: bool,
        ) -> np.ndarray:
            assert sentences[0] == "resume contents"
            assert convert_to_numpy is True
            assert normalize_embeddings is True
            assert show_progress_bar is False
            return np.asarray([[1.0, 0.0], [0.6, 0.8]])

    monkeypatch.setattr(
        "app.ml.semantic_matcher.get_embedding_model",
        lambda: FakeEncoder(),
    )

    scores = semantic_similarities("resume contents", [_job()])

    assert scores == {"demo-test-job": pytest.approx(0.6)}


def test_semantic_matcher_chunks_long_resume_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeTokenizer:
        def encode(self, text: str, *, add_special_tokens: bool) -> list[int]:
            assert text == "long resume"
            assert add_special_tokens is False
            return list(range(7))

        def decode(
            self,
            token_ids: list[int],
            *,
            skip_special_tokens: bool,
        ) -> str:
            assert skip_special_tokens is True
            return ",".join(str(token) for token in token_ids)

    class FakeEncoder:
        tokenizer = FakeTokenizer()
        max_seq_length = 5

        def encode(
            self,
            sentences: list[str],
            *,
            convert_to_numpy: bool,
            normalize_embeddings: bool,
            show_progress_bar: bool,
        ) -> np.ndarray:
            assert sentences[:3] == ["0,1,2", "3,4,5", "6"]
            return np.asarray(
                [[1.0, 0.0], [1.0, 0.0], [0.0, 1.0], [0.6, 0.8]]
            )

    monkeypatch.setattr(
        "app.ml.semantic_matcher.get_embedding_model",
        lambda: FakeEncoder(),
    )

    scores = semantic_similarities("long resume", [_job()])

    assert scores["demo-test-job"] == pytest.approx(2 / np.sqrt(5))


async def test_list_jobs_returns_synthetic_sample_data(client: AsyncClient) -> None:
    response = await client.get("/api/jobs")

    assert response.status_code == 200
    jobs = response.json()
    assert len(jobs) == 10
    assert all(job["is_synthetic"] is True for job in jobs)
    assert {job["title"].split(" (")[0] for job in jobs} >= {
        "Python Developer",
        "Java Developer",
        "Frontend Developer",
        "Backend Developer",
        "Full Stack Developer",
        "Machine Learning Engineer",
        "Data Analyst",
        "Data Scientist",
        "AI Engineer",
        "DevOps Engineer",
    }


async def test_match_api_uses_resume_analysis_and_explains_evidence(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/jobs/match",
        json={
            "resume_analysis": _resume_analysis(
                ["Python", "FastAPI", "SQL", "PostgreSQL", "Docker", "Git"]
            ),
            "top_k": 3,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["matches"]) == 3
    best = payload["matches"][0]
    assert best["job"]["job_id"] == "demo-python-developer"
    assert best["overall_match_score"] == 100
    assert best["required_skill_coverage"] == 100
    assert best["semantic_similarity_score"] is None
    assert best["matched_required_skills"] == ["Python", "FastAPI", "SQL"]
    assert best["missing_required_skills"] == []
    assert best["suggested_skills_to_learn"] == []
    assert "3 of 3 required skills" in best["explanation"]
    assert payload["semantic_status"] == "not_requested"
    assert payload["warnings"]


async def test_match_api_uses_semantic_score_when_available(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.matching_service.semantic_similarities",
        lambda resume_text, jobs: {
            job.job_id: 0.5 if job.job_id == "demo-python-developer" else -1.0
            for job in jobs
        },
    )

    response = await client.post(
        "/api/jobs/match",
        json={
            "resume_analysis": _resume_analysis(
                ["Python", "FastAPI", "SQL", "PostgreSQL", "Docker", "Git"]
            ),
            "resume_text": "Python API developer using SQL and Docker.",
            "top_k": 1,
        },
    )

    assert response.status_code == 200
    result = response.json()["matches"][0]
    assert result["semantic_similarity_score"] == 0.5
    assert result["overall_match_score"] == 95
    assert "cosine similarity: 0.500" in result["explanation"]
    assert response.json()["semantic_status"] == "available"


async def test_match_api_falls_back_when_semantic_model_is_unavailable(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def unavailable(resume_text: str, jobs: list[JobPosting]) -> dict[str, float]:
        raise EmbeddingModelUnavailable(
            f"Embedding model unavailable for {resume_text}"
        )

    monkeypatch.setattr(
        "app.services.matching_service.semantic_similarities",
        unavailable,
    )

    response = await client.post(
        "/api/jobs/match",
        json={
            "resume_analysis": _resume_analysis(["Python", "FastAPI", "SQL"]),
            "resume_text": "PRIVATE-SYNTHETIC-RESUME Python API developer using SQL.",
            "top_k": 1,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["semantic_status"] == "unavailable"
    assert "Semantic model unavailable" in payload["warnings"][0]
    assert payload["matches"][0]["semantic_similarity_score"] is None
    assert payload["matches"][0]["overall_match_score"] == 80
    assert "PRIVATE-SYNTHETIC-RESUME" not in caplog.text


async def test_match_api_rejects_invalid_requests(client: AsyncClient) -> None:
    response = await client.post(
        "/api/jobs/match",
        json={"resume_analysis": _resume_analysis(["Python"]), "top_k": 0},
    )

    assert response.status_code == 422


async def test_versioned_jobs_route_remains_available(client: AsyncClient) -> None:
    response = await client.get("/api/v1/jobs")

    assert response.status_code == 200
    assert len(response.json()) == 10
