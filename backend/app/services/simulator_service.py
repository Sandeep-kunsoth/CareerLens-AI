"""Skill-only what-if simulation for a selected job."""

from app.ml.hybrid_scorer import combine_scores
from app.ml.requirement_matcher import (
    calculate_skill_coverage,
    normalize_resume_skills,
)
from app.schemas.simulation import SimulationRequest, SimulationResponse
from app.services.job_service import list_jobs


class JobNotFoundError(LookupError):
    """Raised when a requested job ID is not in the job catalog."""


def _matched_skills(required: tuple[str, ...], preferred: tuple[str, ...]) -> list[str]:
    return list(dict.fromkeys((*required, *preferred)))


def _missing_skills(required: tuple[str, ...], preferred: tuple[str, ...]) -> list[str]:
    return list(dict.fromkeys((*required, *preferred)))


def _format_coverage(coverage: float | None) -> str:
    return "not applicable" if coverage is None else f"{coverage:.2f}%"


def simulate_career(request: SimulationRequest) -> SimulationResponse:
    job = next(
        (job for job in list_jobs() if job.job_id == request.job_id),
        None,
    )
    if job is None:
        raise JobNotFoundError(f"Unknown job ID: {request.job_id}")

    current_skills = normalize_resume_skills(request.current_resume_skills)
    proposed_skills = normalize_resume_skills(request.proposed_additional_skills)
    current_skill_set = set(current_skills)
    simulated_skills = (
        *current_skills,
        *(skill for skill in proposed_skills if skill not in current_skill_set),
    )

    current_coverage = calculate_skill_coverage(current_skills, job)
    simulated_coverage = calculate_skill_coverage(simulated_skills, job)
    current_score = combine_scores(
        current_coverage.required_coverage,
        current_coverage.preferred_coverage,
        semantic_similarity=None,
    )
    simulated_score = combine_scores(
        simulated_coverage.required_coverage,
        simulated_coverage.preferred_coverage,
        semantic_similarity=None,
    )

    current_matched = _matched_skills(
        current_coverage.matched_required,
        current_coverage.matched_preferred,
    )
    simulated_matched = _matched_skills(
        simulated_coverage.matched_required,
        simulated_coverage.matched_preferred,
    )
    newly_matched = [
        skill for skill in simulated_matched if skill not in current_matched
    ]
    remaining_missing = _missing_skills(
        simulated_coverage.missing_required,
        simulated_coverage.missing_preferred,
    )
    score_difference = round(simulated_score - current_score, 2)

    if newly_matched:
        change_detail = (
            "The proposed skills newly match "
            + ", ".join(newly_matched)
            + "."
        )
    elif proposed_skills:
        change_detail = (
            "The proposed skills do not match any additional job requirements "
            "beyond the current skill set."
        )
    else:
        change_detail = "No additional skills were proposed."

    explanation = (
        "Proposed skills are hypothetical and do not verify proficiency. "
        f"{change_detail} Required coverage changes from "
        f"{current_coverage.required_coverage:.2f}% to "
        f"{simulated_coverage.required_coverage:.2f}%; preferred coverage "
        f"changes from {_format_coverage(current_coverage.preferred_coverage)} "
        f"to {_format_coverage(simulated_coverage.preferred_coverage)}. "
        f"The skill-only compatibility score changes from {current_score:.2f} "
        f"to {simulated_score:.2f} ({score_difference:+.2f} points). "
        "Semantic similarity is not recomputed by this endpoint; it is not "
        "included in either score."
    )

    return SimulationResponse(
        job_id=job.job_id,
        job_title=job.title,
        proposed_additional_skills=list(proposed_skills),
        current_score=current_score,
        simulated_score=simulated_score,
        score_difference=score_difference,
        current_matched_skills=current_matched,
        newly_matched_skills=newly_matched,
        remaining_missing_skills=remaining_missing,
        required_skill_coverage_before=current_coverage.required_coverage,
        required_skill_coverage_after=simulated_coverage.required_coverage,
        preferred_skill_coverage_before=current_coverage.preferred_coverage,
        preferred_skill_coverage_after=simulated_coverage.preferred_coverage,
        explanation=explanation,
    )
