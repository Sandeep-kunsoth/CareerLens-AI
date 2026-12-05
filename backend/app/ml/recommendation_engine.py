"""Rank jobs and generate explanations from explicit matching evidence."""

from app.ml.hybrid_scorer import combine_scores
from app.ml.requirement_matcher import (
    SkillCoverage,
    calculate_skill_coverage,
    normalize_resume_skills,
)
from app.schemas.job import JobMatchResult, JobPosting


def _explain_match(
    coverage: SkillCoverage,
    job: JobPosting,
    semantic_similarity: float | None,
) -> str:
    explanation = (
        f"Detected {len(coverage.matched_required)} of "
        f"{len(job.required_skills)} required skills."
    )
    if job.preferred_skills:
        explanation += (
            f" Detected {len(coverage.matched_preferred)} of "
            f"{len(job.preferred_skills)} preferred skills."
        )
    if semantic_similarity is not None:
        explanation += (
            f" Resume-to-description cosine similarity: "
            f"{semantic_similarity:.3f}."
        )
    else:
        explanation += " Semantic similarity was unavailable or not requested."
    explanation += (
        " Missing skills are not detected in the supplied analysis; "
        "they do not establish lack of proficiency."
    )
    return explanation


def rank_jobs(
    jobs: list[JobPosting],
    resume_skills: list[str],
    semantic_scores: dict[str, float] | None,
    top_k: int,
) -> list[JobMatchResult]:
    canonical_skills = normalize_resume_skills(resume_skills)
    results: list[JobMatchResult] = []
    for job in jobs:
        coverage = calculate_skill_coverage(canonical_skills, job)
        semantic_similarity = (
            semantic_scores.get(job.job_id)
            if semantic_scores is not None
            else None
        )
        matched_skills = list(
            dict.fromkeys((*coverage.matched_required, *coverage.matched_preferred))
        )
        missing_skills = list(
            dict.fromkeys((*coverage.missing_required, *coverage.missing_preferred))
        )
        results.append(
            JobMatchResult(
                job=job,
                overall_match_score=combine_scores(
                    coverage.required_coverage,
                    coverage.preferred_coverage,
                    semantic_similarity,
                ),
                required_skill_coverage=coverage.required_coverage,
                preferred_skill_coverage=coverage.preferred_coverage,
                semantic_similarity_score=semantic_similarity,
                matched_skills=matched_skills,
                missing_skills=missing_skills,
                matched_required_skills=list(coverage.matched_required),
                missing_required_skills=list(coverage.missing_required),
                matched_preferred_skills=list(coverage.matched_preferred),
                missing_preferred_skills=list(coverage.missing_preferred),
                explanation=_explain_match(coverage, job, semantic_similarity),
                suggested_skills_to_learn=missing_skills,
            )
        )

    results.sort(
        key=lambda result: (
            -result.overall_match_score,
            -result.required_skill_coverage,
            -(result.preferred_skill_coverage or 0.0),
            result.job.job_id,
        )
    )
    return results[:top_k]
