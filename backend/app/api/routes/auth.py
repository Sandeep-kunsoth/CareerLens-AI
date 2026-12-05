from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_user
from app.config import Settings, get_settings
from app.repositories.user_repository import (
    UserRepository,
    UserRepositoryError,
    get_user_repository,
)
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserProfile
from app.services.auth_service import (
    InvalidCredentialsError,
    UserAlreadyExistsError,
    login_user,
    register_user,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserProfile,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
)
def register(
    request: RegisterRequest,
    repository: UserRepository = Depends(get_user_repository),
) -> UserProfile:
    try:
        return register_user(request, repository)
    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except UserRepositoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="User service is temporarily unavailable.",
        ) from exc


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in",
)
def login(
    request: LoginRequest,
    repository: UserRepository = Depends(get_user_repository),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    try:
        user, token, expires_in = login_user(request, repository, settings)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except UserRepositoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable.",
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured.",
        ) from exc
    return TokenResponse(access_token=token, expires_in=expires_in, user=user)


@router.get(
    "/me",
    response_model=UserProfile,
    summary="Get the authenticated user's profile",
)
def read_profile(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> UserProfile:
    return UserProfile(
        id=str(current_user["user_id"]),
        name=str(current_user["name"]),
        email=str(current_user["email"]),
        created_at=current_user["created_at"],
    )
