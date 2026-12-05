"""Password and short-lived access-token operations."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from pydantic import SecretStr

from app.config import Settings, get_settings
from app.repositories.user_repository import DuplicateUserError, UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.user import UserProfile

_PASSWORD_HASHER = PasswordHasher()
_DUMMY_PASSWORD_HASH = _PASSWORD_HASHER.hash(
    "CareerLens invalid-account timing protection value"
)


class UserAlreadyExistsError(RuntimeError):
    """Raised when an email address is already registered."""


class InvalidCredentialsError(RuntimeError):
    """Raised for any invalid login credentials."""


class TokenValidationError(RuntimeError):
    """Raised when an access token is invalid or expired."""


def validate_auth_settings(settings: Settings) -> None:
    secret = settings.auth_jwt_secret
    if secret is None or len(secret.get_secret_value()) < 32:
        raise RuntimeError(
            "AUTH_JWT_SECRET must be configured with at least 32 characters "
            "before the API starts."
        )


def _jwt_secret(settings: Settings) -> str:
    validate_auth_settings(settings)
    if settings.auth_jwt_secret is None:
        raise RuntimeError("AUTH_JWT_SECRET is not configured.")
    return settings.auth_jwt_secret.get_secret_value()


def hash_password(password: SecretStr) -> str:
    return _PASSWORD_HASHER.hash(password.get_secret_value())


def _verify_password(password: str, password_hash: str) -> bool:
    try:
        return _PASSWORD_HASHER.verify(password_hash, password)
    except (InvalidHashError, VerificationError):
        return False


def register_user(
    request: RegisterRequest,
    repository: UserRepository,
) -> UserProfile:
    user_id = str(uuid4())
    user = {
        "user_id": user_id,
        "name": request.full_name,
        "email": str(request.email),
        "password_hash": hash_password(request.password),
        "created_at": datetime.now(timezone.utc),
    }
    try:
        repository.create_user(user)
    except DuplicateUserError as exc:
        raise UserAlreadyExistsError(
            "An account with this email already exists."
        ) from exc
    return _to_profile(user)


def login_user(
    request: LoginRequest,
    repository: UserRepository,
    settings: Settings,
) -> tuple[UserProfile, str, int]:
    validate_auth_settings(settings)
    user = repository.get_user_by_email(str(request.email))
    password = request.password.get_secret_value()
    password_hash = (
        str(user["password_hash"]) if user is not None else _DUMMY_PASSWORD_HASH
    )
    password_matches = _verify_password(password, password_hash)
    if user is None or not password_matches:
        raise InvalidCredentialsError("Invalid email or password.")

    expires_in = settings.auth_access_token_minutes * 60
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": str(user["user_id"]),
            "iat": now,
            "exp": now + timedelta(seconds=expires_in),
            "iss": settings.auth_jwt_issuer,
        },
        _jwt_secret(settings),
        algorithm="HS256",
    )
    return _to_profile(user), token, expires_in


def decode_access_token(
    token: str,
    settings: Settings | None = None,
) -> str:
    resolved_settings = settings or get_settings()
    validate_auth_settings(resolved_settings)
    try:
        payload = jwt.decode(
            token,
            _jwt_secret(resolved_settings),
            algorithms=["HS256"],
            issuer=resolved_settings.auth_jwt_issuer,
            options={"require": ["sub", "iat", "exp", "iss"]},
        )
    except jwt.InvalidTokenError as exc:
        raise TokenValidationError("Invalid or expired access token.") from exc

    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id:
        raise TokenValidationError("Invalid or expired access token.")
    return user_id


def _to_profile(user: dict[str, object]) -> UserProfile:
    return UserProfile(
        id=str(user["user_id"]),
        name=str(user["name"]),
        email=str(user["email"]),
        created_at=user["created_at"],
    )
