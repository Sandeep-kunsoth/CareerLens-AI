from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.job import JobMatchResponse


class MatchResult(BaseModel):
    id: str
    resume_id: str
    job_id: str
    score: float


class SavedMatchRequest(BaseModel):
    resume_id: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    top_k: int = Field(default=5, ge=1, le=10)


class SavedJobMatch(JobMatchResponse):
    id: str
    resume_id: str
    created_at: datetime
