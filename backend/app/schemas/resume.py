from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ResumeSummary(BaseModel):
    id: str
    original_filename: str | None
    predicted_job_category: str
    created_at: datetime


class SkillEvidence(BaseModel):
    text: str
    start: int
    end: int


class DetectedResumeSkill(BaseModel):
    name: str
    category: str
    evidence: list[SkillEvidence]
    proficiency_verified: Literal[False] = False


class ResumeAnalysisResponse(BaseModel):
    original_filename: str | None
    page_count: int
    extracted_text_length: int
    detected_skills: list[DetectedResumeSkill]
    normalized_skills: list[str]
    skill_categories: dict[str, list[str]]
    predicted_job_category: str
    model_version: str
    warnings: list[str]


class SavedResumeAnalysis(ResumeAnalysisResponse):
    id: str
    created_at: datetime
