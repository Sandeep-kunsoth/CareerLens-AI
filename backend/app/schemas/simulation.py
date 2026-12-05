from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.resume_processing.skill_normalizer import normalize_skill

SkillName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]


class SimulationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
    ]
    current_resume_skills: list[SkillName] = Field(max_length=100)
    proposed_additional_skills: list[SkillName] = Field(max_length=100)

    @field_validator("current_resume_skills", "proposed_additional_skills")
    @classmethod
    def validate_known_skills(cls, skills: list[str]) -> list[str]:
        unknown = [skill for skill in skills if normalize_skill(skill) is None]
        if unknown:
            raise ValueError(f"Unknown skill(s): {', '.join(unknown)}")
        return skills


class SimulationResponse(BaseModel):
    job_id: str
    job_title: str
    proposed_additional_skills: list[str]
    current_score: float = Field(ge=0, le=100)
    simulated_score: float = Field(ge=0, le=100)
    score_difference: float
    current_matched_skills: list[str]
    newly_matched_skills: list[str]
    remaining_missing_skills: list[str]
    required_skill_coverage_before: float = Field(ge=0, le=100)
    required_skill_coverage_after: float = Field(ge=0, le=100)
    preferred_skill_coverage_before: float | None = Field(
        default=None, ge=0, le=100
    )
    preferred_skill_coverage_after: float | None = Field(
        default=None, ge=0, le=100
    )
    score_basis: Literal["skill_coverage_only"] = "skill_coverage_only"
    explanation: str
