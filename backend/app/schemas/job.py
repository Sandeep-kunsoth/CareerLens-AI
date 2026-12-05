from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.resume_processing.skill_normalizer import normalize_skill
from app.schemas.resume import ResumeAnalysisResponse

NonEmptyString = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class JobSummary(BaseModel):
    id: str
    title: str


class JobPosting(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
    ]
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
    ]
    company: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
    ]
    job_description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=20, max_length=10000)
    ]
    required_skills: list[NonEmptyString] = Field(min_length=1, max_length=50)
    preferred_skills: list[NonEmptyString] = Field(default_factory=list, max_length=50)
    experience_level: Literal["internship", "entry_level", "junior", "mid", "senior"]
    location: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
    ]
    employment_type: Literal["full_time", "part_time", "contract", "internship"]
    is_synthetic: bool = True

    @field_validator("required_skills", "preferred_skills")
    @classmethod
    def normalize_job_skills(cls, skills: list[str]) -> list[str]:
        normalized: list[str] = []
        for skill in skills:
            canonical = normalize_skill(skill)
            if canonical is None:
                raise ValueError(f"Unknown skill in job requirements: {skill!r}")
            if canonical not in normalized:
                normalized.append(canonical)
        return normalized


class JobMatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resume_analysis: ResumeAnalysisResponse
    resume_text: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=100000),
    ] | None = None
    top_k: int = Field(default=5, ge=1, le=10)


class JobMatchResult(BaseModel):
    job: JobPosting
    overall_match_score: float = Field(ge=0, le=100)
    required_skill_coverage: float = Field(ge=0, le=100)
    preferred_skill_coverage: float | None = Field(default=None, ge=0, le=100)
    semantic_similarity_score: float | None = Field(
        default=None,
        ge=-1,
        le=1,
        description="Raw cosine similarity from the sentence embedding model; not a probability.",
    )
    matched_skills: list[str]
    missing_skills: list[str]
    matched_required_skills: list[str]
    missing_required_skills: list[str]
    matched_preferred_skills: list[str]
    missing_preferred_skills: list[str]
    explanation: str
    suggested_skills_to_learn: list[str]


class JobMatchResponse(BaseModel):
    matches: list[JobMatchResult]
    warnings: list[str]
    semantic_model: str
    semantic_status: Literal["not_requested", "unavailable", "available"]
    scoring_formula: str
