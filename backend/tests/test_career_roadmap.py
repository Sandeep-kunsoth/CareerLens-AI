from typing import Any
from contextlib import contextmanager
from datetime import datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.dependencies import get_current_user
from app.main import app
from app.repositories.roadmap_repository import (
    InMemoryRoadmapRepository,
    MongoRoadmapRepository,
    RoadmapRepositoryError,
    get_roadmap_repository,
)
from app.config import Settings
from app.database.indexes import ensure_database_indexes
from app.database.mongodb import MongoDatabaseUnavailable
import app.repositories.roadmap_repository as repository_module

pytestmark = pytest.mark.anyio
_TEST_USER = {
    "user_id": "test-user",
    "name": "Test User",
    "email": "test@example.com",
}


@pytest.fixture
async def roadmap_client():
    repository = InMemoryRoadmapRepository()
    app.dependency_overrides[get_roadmap_repository] = lambda: repository
    app.dependency_overrides[get_current_user] = lambda: _TEST_USER
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_roadmap_repository, None)
        app.dependency_overrides.pop(get_current_user, None)


async def _create_roadmap(
    client: AsyncClient,
    *,
    job_id: str = "demo-python-developer",
    skills: list[str] | None = None,
):
    return await client.post(
        "/api/v1/roadmaps",
        json={
            "target_job_id": job_id,
            "current_resume_skills": skills or [],
        },
    )


async def test_roadmap_prioritizes_required_before_preferred(
    roadmap_client: AsyncClient,
) -> None:
    response = await _create_roadmap(roadmap_client)

    assert response.status_code == 201
    skills = response.json()["skills"]
    assert [item["skill_name"] for item in skills] == [
        "Python",
        "FastAPI",
        "SQL",
        "PostgreSQL",
        "Docker",
        "Git",
    ]
    assert [item["requirement_type"] for item in skills] == [
        "required",
        "required",
        "required",
        "preferred",
        "preferred",
        "preferred",
    ]
    assert [item["priority"] for item in skills] == [
        "high",
        "high",
        "high",
        "medium",
        "medium",
        "medium",
    ]
    assert [item["priority_order"] for item in skills] == list(range(1, 7))


async def test_roadmap_uses_match_results_and_omits_known_skills(
    roadmap_client: AsyncClient,
) -> None:
    response = await _create_roadmap(
        roadmap_client,
        skills=["Python", "PYTHON", "FastAPI"],
    )

    assert response.status_code == 201
    roadmap = response.json()
    assert roadmap["current_resume_skills"] == ["Python", "FastAPI"]
    assert roadmap["required_skill_coverage"] == pytest.approx(200 / 3)
    assert "Python" not in [item["skill_name"] for item in roadmap["skills"]]
    assert "FastAPI" not in [item["skill_name"] for item in roadmap["skills"]]
    assert all(item["prerequisite_skills"] == [] for item in roadmap["skills"])
    assert all(item["estimated_learning_duration"] is None for item in roadmap["skills"])


async def test_preferred_skills_follow_required_skills(
    roadmap_client: AsyncClient,
) -> None:
    response = await _create_roadmap(
        roadmap_client,
        skills=["Python", "FastAPI", "SQL"],
    )

    assert response.status_code == 201
    skills = response.json()["skills"]
    assert [item["skill_name"] for item in skills] == [
        "PostgreSQL",
        "Docker",
        "Git",
    ]
    assert all(item["requirement_type"] == "preferred" for item in skills)
    assert all(item["priority"] == "medium" for item in skills)


async def test_roadmap_normalizes_aliases_and_deduplicates(
    roadmap_client: AsyncClient,
) -> None:
    response = await _create_roadmap(
        roadmap_client,
        job_id="demo-frontend-developer",
        skills=["JS", "JavaScript"],
    )

    assert response.status_code == 201
    roadmap = response.json()
    assert roadmap["current_resume_skills"] == ["JavaScript"]
    assert "JavaScript" not in [item["skill_name"] for item in roadmap["skills"]]


async def test_unknown_job_and_skill_are_rejected(
    roadmap_client: AsyncClient,
) -> None:
    unknown_job = await _create_roadmap(roadmap_client, job_id="not-a-job")
    unknown_skill = await _create_roadmap(
        roadmap_client,
        skills=["MadeUpSkill"],
    )

    assert unknown_job.status_code == 404
    assert unknown_skill.status_code == 422


async def test_saved_roadmap_and_progress_are_retrievable(
    roadmap_client: AsyncClient,
) -> None:
    created = await _create_roadmap(roadmap_client)
    roadmap = created.json()

    retrieved = await roadmap_client.get(
        f"/api/v1/roadmaps/{roadmap['roadmap_id']}"
    )
    progress = await roadmap_client.get(
        f"/api/v1/progress/{roadmap['roadmap_id']}"
    )

    assert created.status_code == 201
    assert retrieved.status_code == 200
    assert retrieved.json()["target_job_id"] == roadmap["target_job_id"]
    assert progress.status_code == 200
    assert all(entry["status"] == "planned" for entry in progress.json()["skills"])
    assert all(
        entry["proficiency_verified"] is False for entry in progress.json()["skills"]
    )


async def test_progress_update_tracks_self_report_and_roadmap_status(
    roadmap_client: AsyncClient,
) -> None:
    created = await _create_roadmap(roadmap_client)
    roadmap_id = created.json()["roadmap_id"]
    learning_update = await roadmap_client.patch(
        f"/api/v1/progress/{roadmap_id}",
        json={"skill_name": "Python", "status": "learning"},
    )
    learning_entry = next(
        item
        for item in learning_update.json()["skills"]
        if item["skill_name"] == "Python"
    )
    update = await roadmap_client.patch(
        f"/api/v1/progress/{roadmap_id}",
        json={
            "skill_name": "Python",
            "status": "completed",
            "milestone_completed": True,
        },
    )
    status_response = await roadmap_client.get(
        f"/api/v1/roadmaps/{roadmap_id}/status"
    )

    assert learning_update.status_code == 200
    assert learning_entry["status"] == "learning"
    assert learning_entry["completion_source"] is None
    assert update.status_code == 200
    python_progress = next(
        item for item in update.json()["skills"] if item["skill_name"] == "Python"
    )
    assert python_progress["completion_source"] == "self_reported"
    assert python_progress["milestone_completion_source"] == "self_reported"
    assert python_progress["updated_at"]
    assert python_progress["proficiency_verified"] is False
    assert status_response.status_code == 200
    status_data = status_response.json()
    assert status_data["total_skills"] == 6
    assert status_data["completed_skills"] == 1
    assert status_data["completed_milestones"] == 1
    assert status_data["completion_percentage"] == pytest.approx(16.67)
    assert status_data["completion_is_self_reported"] is True
    assert status_data["proficiency_verified"] is False


async def test_invalid_progress_states_are_rejected(
    roadmap_client: AsyncClient,
) -> None:
    created = await _create_roadmap(roadmap_client)
    roadmap_id = created.json()["roadmap_id"]

    invalid_status = await roadmap_client.patch(
        f"/api/v1/progress/{roadmap_id}",
        json={"skill_name": "Python", "status": "verified"},
    )
    planned_with_completed_milestone = await roadmap_client.patch(
        f"/api/v1/progress/{roadmap_id}",
        json={
            "skill_name": "Python",
            "status": "planned",
            "milestone_completed": True,
        },
    )

    assert invalid_status.status_code == 422
    assert planned_with_completed_milestone.status_code == 422


async def test_missing_roadmap_and_unplanned_skill_return_not_found(
    roadmap_client: AsyncClient,
) -> None:
    missing_roadmap = await roadmap_client.get("/api/v1/roadmaps/missing")
    created = await _create_roadmap(
        roadmap_client,
        skills=["Python", "FastAPI", "SQL", "PostgreSQL", "Docker", "Git"],
    )
    roadmap_id = created.json()["roadmap_id"]
    unplanned_skill = await roadmap_client.patch(
        f"/api/v1/progress/{roadmap_id}",
        json={"skill_name": "Angular", "status": "learning"},
    )

    assert missing_roadmap.status_code == 404
    assert unplanned_skill.status_code == 404


async def test_repository_failure_returns_service_unavailable(
    client: AsyncClient,
) -> None:
    class FailingRepository(InMemoryRoadmapRepository):
        def create_roadmap(self, roadmap: dict[str, Any]) -> None:
            del roadmap
            raise RoadmapRepositoryError("Injected repository failure.")

    app.dependency_overrides[get_roadmap_repository] = FailingRepository
    app.dependency_overrides[get_current_user] = lambda: _TEST_USER
    try:
        response = await _create_roadmap(client)
    finally:
        app.dependency_overrides.pop(get_roadmap_repository, None)
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 503


async def test_existing_job_matching_api_remains_available(
    roadmap_client: AsyncClient,
) -> None:
    response = await roadmap_client.post(
        "/api/jobs/match",
        json={
            "resume_analysis": {
                "original_filename": None,
                "page_count": 1,
                "extracted_text_length": 100,
                "detected_skills": [],
                "normalized_skills": ["Python", "FastAPI", "SQL"],
                "skill_categories": {},
                "predicted_job_category": "ENGINEERING",
                "model_version": "1.0",
                "warnings": [],
            },
            "top_k": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["matches"][0]["job"]["job_id"] == "demo-python-developer"


class _FakeUpdateResult:
    matched_count = 1


class _FakeCollection:
    def __init__(self) -> None:
        self.documents: dict[str, dict[str, Any]] = {}
        self.indexes: list[tuple[tuple[tuple[str, int], ...], dict[str, Any]]] = []

    def insert_one(self, document: dict[str, Any]) -> None:
        key = str(document.get("roadmap_id", document.get("_id")))
        if key in self.documents:
            raise RoadmapRepositoryError("Duplicate record.")
        self.documents[key] = dict(document)

    def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        roadmap_id = query.get("roadmap_id")
        document = self.documents.get(str(roadmap_id))
        if document is None:
            return None
        owner_user_id = query.get("owner_user_id")
        if owner_user_id is not None and document.get("owner_user_id") != owner_user_id:
            return None
        return dict(document)

    def update_one(
        self,
        query: dict[str, Any],
        update: dict[str, Any],
    ) -> _FakeUpdateResult:
        roadmap_id = query["roadmap_id"]
        skill_name = query["skills.skill_name"]
        document = self.documents.get(str(roadmap_id))
        if document is None or document.get("owner_user_id") != query.get(
            "owner_user_id"
        ):
            return _FakeUpdateResult()
        fields = update["$set"]
        for entry in document["skills"]:
            if entry["skill_name"] == skill_name:
                entry.update(
                    {
                        "status": fields["skills.$.status"],
                        "milestone_completed": fields[
                            "skills.$.milestone_completed"
                        ],
                        "completion_source": fields["skills.$.completion_source"],
                        "milestone_completion_source": fields[
                            "skills.$.milestone_completion_source"
                        ],
                        "updated_at": fields["skills.$.updated_at"],
                    }
                )
        document["updated_at"] = fields["updated_at"]
        return _FakeUpdateResult()

    def create_index(self, key: Any, **kwargs: Any) -> str:
        self.indexes.append(((key, 1), kwargs))
        return str(key)


class _FakeDatabase:
    def __init__(self) -> None:
        self.collections = {
            "roadmaps": _FakeCollection(),
            "progress": _FakeCollection(),
            "users": _FakeCollection(),
            "resumes": _FakeCollection(),
            "matches": _FakeCollection(),
        }

    def __getitem__(self, name: str) -> _FakeCollection:
        return self.collections[name]

    def get_collection(self, name: str, **kwargs: Any) -> _FakeCollection:
        del kwargs
        return self.collections[name]


def test_repository_factory_requires_explicit_persistent_or_memory_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    get_roadmap_repository.cache_clear()
    monkeypatch.setattr(
        repository_module,
        "get_settings",
        lambda: Settings(
            mongodb_url="mongodb+srv://example.mongodb.net",
            mongodb_database="careerlens_ai",
            mongodb_storage_mode="mongo",
        ),
    )
    assert isinstance(
        get_roadmap_repository(),
        MongoRoadmapRepository,
    )

    monkeypatch.setattr(
        repository_module,
        "get_settings",
        lambda: Settings(
            mongodb_url=None,
            mongodb_database="careerlens_ai",
            mongodb_storage_mode="memory",
        ),
    )
    get_roadmap_repository.cache_clear()
    assert isinstance(get_roadmap_repository(), InMemoryRoadmapRepository)
    get_roadmap_repository.cache_clear()

    monkeypatch.setattr(
        repository_module,
        "get_settings",
        lambda: Settings(
            mongodb_url="mongodb://127.0.0.1:27017",
            mongodb_database="careerlens_ai",
            mongodb_storage_mode="mongo",
        ),
    )
    get_roadmap_repository.cache_clear()
    with pytest.raises(RoadmapRepositoryError, match="mongodb.net"):
        get_roadmap_repository()


def test_mongo_repository_round_trip_and_progress_update(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database = _FakeDatabase()

    @contextmanager
    def fake_open_database(settings: Settings):
        del settings
        yield database

    monkeypatch.setattr(repository_module, "open_database", fake_open_database)
    repo = MongoRoadmapRepository(
        Settings(
            mongodb_url="mongodb+srv://example.mongodb.net",
            mongodb_database="careerlens_ai",
        )
    )
    now = datetime.now(timezone.utc)
    roadmap = {
        "roadmap_id": "roadmap-one",
        "target_job_id": "demo-python",
        "owner_user_id": "test-user",
    }
    progress = {
        "roadmap_id": "roadmap-one",
        "owner_user_id": "test-user",
        "skills": [
            {
                "skill_name": "Python",
                "status": "planned",
                "milestone_completed": False,
                "completion_source": None,
                "milestone_completion_source": None,
                "updated_at": now,
            }
        ],
        "updated_at": now,
    }

    repo.create_roadmap(roadmap)
    repo.create_progress(progress)
    assert repo.get_roadmap("roadmap-one", "test-user")["target_job_id"] == "demo-python"

    updated = repo.update_skill_progress(
        roadmap_id="roadmap-one",
        owner_user_id="test-user",
        skill_name="Python",
        status="completed",
        milestone_completed=True,
        completion_source="self_reported",
        milestone_completion_source="self_reported",
        updated_at=now,
    )
    assert updated is not None
    assert updated["skills"][0]["status"] == "completed"
    assert updated["skills"][0]["completion_source"] == "self_reported"


def test_database_failure_is_translated_to_repository_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    @contextmanager
    def unavailable_database(settings: Settings):
        del settings
        raise MongoDatabaseUnavailable("Injected Atlas outage.")
        yield

    monkeypatch.setattr(repository_module, "open_database", unavailable_database)
    repo = MongoRoadmapRepository(
        Settings(
            mongodb_url="mongodb+srv://example.mongodb.net",
            mongodb_database="careerlens_ai",
        )
    )

    with pytest.raises(RoadmapRepositoryError):
        repo.create_roadmap({"roadmap_id": "failure"})


def test_roadmap_index_definitions() -> None:
    database = _FakeDatabase()
    ensure_database_indexes(database)

    roadmap_indexes = database.collections["roadmaps"].indexes
    progress_indexes = database.collections["progress"].indexes
    user_indexes = database.collections["users"].indexes
    assert ((("roadmap_id", 1)), {"unique": True, "name": "roadmap_id_unique"}) in roadmap_indexes
    assert ((("roadmap_id", 1)), {"unique": True, "name": "roadmap_id_unique"}) in progress_indexes
    assert ((("email", 1)), {"unique": True, "name": "user_email_unique"}) in user_indexes
