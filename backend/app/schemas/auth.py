from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator, model_validator

from app.schemas.user import UserProfile


class _CredentialsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().casefold()


class RegisterRequest(_CredentialsRequest):
    full_name: Annotated[str, Field(min_length=1, max_length=120)]

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name must not be blank.")
        return value

    @model_validator(mode="after")
    def validate_password_strength(self) -> "RegisterRequest":
        password = self.password.get_secret_value()
        categories = (
            any(char.islower() for char in password),
            any(char.isupper() for char in password),
            any(char.isdigit() for char in password),
            any(not char.isalnum() for char in password),
        )
        if len(password) < 12 or sum(categories) < 3:
            raise ValueError(
                "Password must be at least 12 characters and use at least "
                "three of lowercase, uppercase, digits, or symbols."
            )
        return self


class LoginRequest(_CredentialsRequest):
    pass


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfile
