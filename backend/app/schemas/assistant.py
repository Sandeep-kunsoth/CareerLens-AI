from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class AssistantChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]
    roadmap_id: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
    ] | None = None


class AssistantChatResponse(BaseModel):
    answer: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)
    ]
    model: str
    context_used: bool
    context_sources: list[Literal["saved_roadmap", "self_reported_progress"]]


class AssistantSkillProgressContext(BaseModel):
    skill_name: str
    status: Literal["planned", "learning", "completed"]
    status_is_self_reported: Literal[True] = True
    milestone_completed: bool
    completion_is_self_reported: bool
    proficiency_verified: Literal[False] = False


class AssistantCareerContext(BaseModel):
    target_role: str
    resume_listed_skills_not_independently_verified: list[str] = Field(
        max_length=50
    )
    missing_skills: list[dict[str, str]] = Field(max_length=40)
    skill_progress: list[AssistantSkillProgressContext] = Field(max_length=40)
