"""Explicit skill requirement coverage for job matching."""

from dataclasses import dataclass

from app.resume_processing.skill_normalizer import normalize_skill
from app.schemas.job import JobPosting


@dataclass(frozen=True)
class SkillCoverage:
    required_coverage: float
    preferred_coverage: float | None
    matched_required: tuple[str, ...]
    missing_required: tuple[str, ...]
    matched_preferred: tuple[str, ...]
    missing_preferred: tuple[str, ...]


def normalize_resume_skills(skills: list[str]) -> tuple[str, ...]:
    """Canonicalize resume skill aliases without inventing unknown skills."""
    normalized: list[str] = []
    unknown: list[str] = []
    for skill in skills:
        canonical = normalize_skill(skill)
        if canonical is None:
            unknown.append(skill)
        elif canonical not in normalized:
            normalized.append(canonical)
    if unknown:
        raise ValueError(f"Unknown resume skill(s): {', '.join(unknown)}")
    return tuple(normalized)


def calculate_skill_coverage(
    resume_skills: tuple[str, ...],
    job: JobPosting,
) -> SkillCoverage:
    resume_skill_set = set(resume_skills)
    matched_required = tuple(
        skill for skill in job.required_skills if skill in resume_skill_set
    )
    missing_required = tuple(
        skill for skill in job.required_skills if skill not in resume_skill_set
    )
    matched_preferred = tuple(
        skill for skill in job.preferred_skills if skill in resume_skill_set
    )
    missing_preferred = tuple(
        skill for skill in job.preferred_skills if skill not in resume_skill_set
    )

    return SkillCoverage(
        required_coverage=100.0 * len(matched_required) / len(job.required_skills),
        preferred_coverage=(
            100.0 * len(matched_preferred) / len(job.preferred_skills)
            if job.preferred_skills
            else None
        ),
        matched_required=matched_required,
        missing_required=missing_required,
        matched_preferred=matched_preferred,
        missing_preferred=missing_preferred,
    )
