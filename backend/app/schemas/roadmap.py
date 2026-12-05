from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.resume_processing.skill_normalizer import normalize_skill

SkillName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]
RoadmapPriority = Literal["high", "medium"]
RequirementType = Literal["required", "preferred"]
ProgressStatus = Literal["planned", "learning", "completed"]


class RoadmapGenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_job_id: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
    ]
    current_resume_skills: list[SkillName] = Field(max_length=100)

    @field_validator("current_resume_skills")
    @classmethod
    def validate_known_skills(cls, skills: list[str]) -> list[str]:
        unknown = [skill for skill in skills if normalize_skill(skill) is None]
        if unknown:
            raise ValueError(f"Unknown skill(s): {', '.join(unknown)}")
        return skills


class RoadmapSkillRecommendation(BaseModel):
    skill_name: str
    reason: str
    requirement_type: RequirementType
    priority: RoadmapPriority
    priority_order: int = Field(ge=1)
    learning_activities: list[str]
    prerequisite_skills: list[str] = Field(default_factory=list)
    suggested_milestone: str
    estimated_learning_duration: str | None = None


class RoadmapResponse(BaseModel):
    roadmap_id: str
    target_job_id: str
    target_job_title: str
    current_resume_skills: list[str]
    current_match_score: float = Field(ge=0, le=100)
    required_skill_coverage: float = Field(ge=0, le=100)
    preferred_skill_coverage: float | None = Field(default=None, ge=0, le=100)
    skills: list[RoadmapSkillRecommendation]
    created_at: datetime


class ProgressUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_name: SkillName
    status: ProgressStatus
    milestone_completed: bool = False

    @field_validator("skill_name")
    @classmethod
    def validate_known_skill(cls, skill: str) -> str:
        canonical = normalize_skill(skill)
        if canonical is None:
            raise ValueError(f"Unknown skill: {skill}")
        return canonical

    @model_validator(mode="after")
    def validate_milestone_state(self) -> "ProgressUpdateRequest":
        if self.status == "planned" and self.milestone_completed:
            raise ValueError("A planned skill cannot have a completed milestone.")
        return self


class SkillProgressEntry(BaseModel):
    skill_name: str
    status: ProgressStatus
    milestone_completed: bool
    completion_source: Literal["self_reported"] | None = None
    milestone_completion_source: Literal["self_reported"] | None = None
    proficiency_verified: Literal[False] = False
    updated_at: datetime


class ProgressResponse(BaseModel):
    roadmap_id: str
    skills: list[SkillProgressEntry]
    updated_at: datetime


class RoadmapStatusResponse(BaseModel):
    roadmap_id: str
    total_skills: int = Field(ge=0)
    planned_skills: int = Field(ge=0)
    learning_skills: int = Field(ge=0)
    completed_skills: int = Field(ge=0)
    completed_milestones: int = Field(ge=0)
    total_milestones: int = Field(ge=0)
    completion_percentage: float = Field(ge=0, le=100)
    completion_is_self_reported: bool
    proficiency_verified: Literal[False] = False
    updated_at: datetime
