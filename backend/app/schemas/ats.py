from typing import Literal

from pydantic import BaseModel, Field


class ATSCategoryScore(BaseModel):
    key: str
    label: str
    weight: int = Field(ge=0)
    available_weight: float = Field(ge=0)
    points_awarded: float | None = Field(default=None, ge=0)
    status: Literal["available", "partial", "unavailable"]
    explanation: str
    evidence: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    deduction_reasons: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class ATSIssue(BaseModel):
    id: str
    title: str
    severity: Literal["high", "warning", "info"]
    explanation: str
    suggestion: str
    evidence: list[str] = Field(default_factory=list)


class ATSCheck(BaseModel):
    key: str
    label: str
    status: Literal["available", "partial", "unavailable"]
    value: str | None = None
    explanation: str
    suggestions: list[str] = Field(default_factory=list)


class ATSCheckResponse(BaseModel):
    overall_score: float | None = Field(default=None, ge=0, le=100)
    interpretation: str
    score_type: Literal["heuristic_ats_readiness"] = "heuristic_ats_readiness"
    available_weight: float = Field(ge=0)
    configured_weight: int = 100
    disclaimer: str
    category_scores: list[ATSCategoryScore]
    issues: list[ATSIssue]
    checks: list[ATSCheck]
    recommendations: list[str]
