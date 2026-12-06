from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_ATS_SCORING_WEIGHTS = {
    "ats_parsing_readability": 20,
    "resume_structure_sections": 15,
    "skills_presentation": 15,
    "quantified_achievements": 15,
    "grammar_spelling": 10,
    "formatting_consistency": 10,
    "contact_information": 5,
    "action_verbs_content_quality": 10,
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
    )

    mongodb_url: str | None = None
    mongodb_database: str = "careerlens_ai"
    mongodb_server_selection_timeout_ms: int = 10000
    mongodb_connect_timeout_ms: int = 10000
    mongodb_storage_mode: Literal["mongo", "memory"] = "mongo"
    cors_origins: str = "http://localhost:4200"
    auth_jwt_secret: SecretStr | None = None
    auth_access_token_minutes: int = Field(default=30, ge=1, le=1440)
    auth_jwt_issuer: str = "careerlens-ai"
    ai_provider: Literal["groq"] = "groq"
    groq_api_key: SecretStr | None = None
    groq_model: str = Field(
        default="openai/gpt-oss-20b",
        min_length=1,
        max_length=100,
    )
    groq_timeout_seconds: int = Field(default=30, ge=1, le=120)
    ats_scoring_weights: dict[str, int] = Field(
        default_factory=lambda: DEFAULT_ATS_SCORING_WEIGHTS.copy()
    )

    @field_validator("ats_scoring_weights")
    @classmethod
    def validate_ats_scoring_weights(cls, value: dict[str, int]) -> dict[str, int]:
        if set(value) != set(DEFAULT_ATS_SCORING_WEIGHTS):
            raise ValueError("ATS scoring weights must define every supported category.")
        if any(type(weight) is not int or weight < 0 for weight in value.values()):
            raise ValueError("ATS scoring weights must be non-negative integers.")
        if sum(value.values()) != 100:
            raise ValueError("ATS scoring weights must total 100.")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
