from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr

from app.config import Settings, get_settings
from app.main import app
from app.repositories.roadmap_repository import (
    InMemoryRoadmapRepository,
    get_roadmap_repository,
)
from app.repositories.user_repository import (
    InMemoryUserRepository,
    UserRepositoryError,
    get_user_repository,
)
from app.services.auth_service import validate_auth_settings

pytestmark = pytest.mark.anyio

_JWT_SECRET = "test-only-signing-secret-with-at-least-32-characters"
_PASSWORD = "CareerLens$Pass1234"


@pytest.fixture
async def auth_client() -> AsyncIterator[AsyncClient]:
    users = InMemoryUserRepository()
    roadmaps = InMemoryRoadmapRepository()
    settings = Settings(
        mongodb_storage_mode="memory",
        auth_jwt_secret=SecretStr(_JWT_SECRET),
    )
    app.dependency_overrides[get_user_repository] = lambda: users
    app.dependency_overrides[get_roadmap_repository] = lambda: roadmaps
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_user_repository, None)
        app.dependency_overrides.pop(get_roadmap_repository, None)
        app.dependency_overrides.pop(get_settings, None)


async def _register(
    client: AsyncClient,
    *,
    email: str = "ada@example.com",
) -> dict:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ada Lovelace",
            "email": email,
            "password": _PASSWORD,
        },
    )
    assert response.status_code == 201
    return response.json()


async def _login(client: AsyncClient, email: str = "ada@example.com") -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": _PASSWORD},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


async def test_register_hashes_password_and_returns_public_profile(
    auth_client: AsyncClient,
) -> None:
    response = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "  Ada Lovelace  ",
            "email": "Ada@Example.com",
            "password": _PASSWORD,
        },
    )

    assert response.status_code == 201
    profile = response.json()
    assert profile["name"] == "Ada Lovelace"
    assert profile["email"] == "ada@example.com"
    assert "password" not in profile
    assert "password_hash" not in profile

    users = app.dependency_overrides[get_user_repository]()
    stored = users.get_user_by_email("ada@example.com")
    assert stored is not None
    assert stored["password_hash"].startswith("$argon2id$")
    assert _PASSWORD not in stored["password_hash"]


async def test_duplicate_email_is_case_insensitive(auth_client: AsyncClient) -> None:
    await _register(auth_client)
    duplicate = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Another Ada",
            "email": "ADA@EXAMPLE.COM",
            "password": _PASSWORD,
        },
    )

    assert duplicate.status_code == 409


async def test_invalid_email_and_weak_password_are_rejected(
    auth_client: AsyncClient,
) -> None:
    invalid_email = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ada",
            "email": "not-an-email",
            "password": _PASSWORD,
        },
    )
    weak_password = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ada",
            "email": "ada@example.com",
            "password": "short",
        },
    )

    assert invalid_email.status_code == 422
    assert weak_password.status_code == 422


async def test_login_errors_are_generic(auth_client: AsyncClient) -> None:
    await _register(auth_client)
    incorrect = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "ada@example.com", "password": "WrongPassword$123"},
    )
    unknown = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "unknown@example.com", "password": "WrongPassword$123"},
    )

    assert incorrect.status_code == unknown.status_code == 401
    assert incorrect.json() == unknown.json()


async def test_login_token_and_authenticated_profile(auth_client: AsyncClient) -> None:
    registered = await _register(auth_client)
    response = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "ada@example.com", "password": _PASSWORD},
    )

    assert response.status_code == 200
    token_data = response.json()
    assert token_data["token_type"] == "bearer"
    assert token_data["expires_in"] == 1800
    assert token_data["user"]["id"] == registered["id"]
    assert "password_hash" not in response.text

    profile = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
    )
    assert profile.status_code == 200
    assert profile.json()["id"] == registered["id"]
    assert profile.json()["email"] == "ada@example.com"
    assert profile.json()["created_at"]


@pytest.mark.parametrize("token", ["not-a-jwt", ""])
async def test_invalid_token_is_unauthorized(
    auth_client: AsyncClient,
    token: str,
) -> None:
    response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"} if token else {},
    )

    assert response.status_code == 401


async def test_expired_token_is_unauthorized(auth_client: AsyncClient) -> None:
    await _register(auth_client)
    expired = jwt.encode(
        {
            "sub": "expired-user",
            "iat": datetime.now(timezone.utc) - timedelta(minutes=5),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
            "iss": "careerlens-ai",
        },
        _JWT_SECRET,
        algorithm="HS256",
    )

    response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert response.status_code == 401


async def test_user_cannot_access_or_update_another_users_roadmap(
    auth_client: AsyncClient,
) -> None:
    await _register(auth_client)
    user_a_token = await _login(auth_client)
    await _register(auth_client, email="grace@example.com")
    user_b_token = await _login(auth_client, "grace@example.com")

    created = await auth_client.post(
        "/api/v1/roadmaps",
        headers={"Authorization": f"Bearer {user_a_token}"},
        json={
            "target_job_id": "demo-python-developer",
            "current_resume_skills": [],
        },
    )
    assert created.status_code == 201
    roadmap_id = created.json()["roadmap_id"]
    user_b_headers = {"Authorization": f"Bearer {user_b_token}"}

    read_roadmap = await auth_client.get(
        f"/api/v1/roadmaps/{roadmap_id}", headers=user_b_headers
    )
    read_progress = await auth_client.get(
        f"/api/v1/progress/{roadmap_id}", headers=user_b_headers
    )
    status_response = await auth_client.get(
        f"/api/v1/roadmaps/{roadmap_id}/status", headers=user_b_headers
    )
    update_progress = await auth_client.patch(
        f"/api/v1/progress/{roadmap_id}",
        headers=user_b_headers,
        json={"skill_name": "Python", "status": "learning"},
    )

    assert read_roadmap.status_code == 404
    assert read_progress.status_code == 404
    assert status_response.status_code == 404
    assert update_progress.status_code == 404


async def test_unowned_legacy_roadmap_is_not_exposed_or_claimed(
    auth_client: AsyncClient,
) -> None:
    await _register(auth_client)
    token = await _login(auth_client)
    repository = app.dependency_overrides[get_roadmap_repository]()
    repository.create_roadmap(
        {"roadmap_id": "legacy-unowned", "target_job_id": "demo-python-developer"}
    )
    headers = {"Authorization": f"Bearer {token}"}

    response = await auth_client.get(
        "/api/v1/roadmaps/legacy-unowned",
        headers=headers,
    )
    assert response.status_code == 404
    record = repository._roadmaps["legacy-unowned"]
    assert "owner_user_id" not in record


async def test_roadmap_endpoints_require_authentication(
    auth_client: AsyncClient,
) -> None:
    response = await auth_client.post(
        "/api/v1/roadmaps",
        json={
            "target_job_id": "demo-python-developer",
            "current_resume_skills": [],
        },
    )
    assert response.status_code == 401


async def test_user_repository_failure_is_reported_as_unavailable(
    auth_client: AsyncClient,
) -> None:
    class FailingRepository:
        def create_user(self, user: dict) -> None:
            del user
            raise UserRepositoryError("Injected persistence failure.")

        def get_user_by_email(self, email: str) -> None:
            del email
            return None

        def get_user_by_id(self, user_id: str) -> None:
            del user_id
            return None

    app.dependency_overrides[get_user_repository] = lambda: FailingRepository()
    try:
        response = await auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Ada",
                "email": "ada@example.com",
                "password": _PASSWORD,
            },
        )
    finally:
        app.dependency_overrides.pop(get_user_repository, None)

    assert response.status_code == 503


def test_missing_signing_secret_fails_configuration_validation() -> None:
    with pytest.raises(RuntimeError, match="AUTH_JWT_SECRET"):
        validate_auth_settings(Settings(auth_jwt_secret=None))
