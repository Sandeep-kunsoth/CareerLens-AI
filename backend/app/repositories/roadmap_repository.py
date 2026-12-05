"""Persistence adapters for roadmap and skill-progress records."""

import logging
from copy import deepcopy
from datetime import datetime
from functools import lru_cache
from threading import RLock
from typing import Any, Protocol

from bson.codec_options import CodecOptions
from pymongo.errors import PyMongoError
from pymongo.database import Database

from app.config import Settings, get_settings
from app.database.collections import Collection
from app.database.mongodb import MongoDatabaseUnavailable, is_atlas_url, open_database

logger = logging.getLogger(__name__)


class RoadmapRepositoryError(RuntimeError):
    """Raised when roadmap or progress persistence fails."""


class RoadmapRepository(Protocol):
    def create_roadmap(self, roadmap: dict[str, Any]) -> None: ...

    def create_progress(self, progress: dict[str, Any]) -> None: ...

    def get_roadmap(
        self, roadmap_id: str, owner_user_id: str
    ) -> dict[str, Any] | None: ...

    def latest_roadmap(self, owner_user_id: str) -> dict[str, Any] | None: ...

    def get_progress(
        self, roadmap_id: str, owner_user_id: str
    ) -> dict[str, Any] | None: ...

    def update_skill_progress(
        self,
        roadmap_id: str,
        owner_user_id: str,
        skill_name: str,
        status: str,
        milestone_completed: bool,
        completion_source: str | None,
        milestone_completion_source: str | None,
        updated_at: datetime,
    ) -> dict[str, Any] | None: ...


class InMemoryRoadmapRepository:
    """Isolated in-memory adapter for tests and unconfigured local development."""

    def __init__(self) -> None:
        self._roadmaps: dict[str, dict[str, Any]] = {}
        self._progress: dict[str, dict[str, Any]] = {}
        self._lock = RLock()

    def create_roadmap(self, roadmap: dict[str, Any]) -> None:
        with self._lock:
            roadmap_id = str(roadmap["roadmap_id"])
            if roadmap_id in self._roadmaps:
                raise RoadmapRepositoryError("Roadmap ID already exists.")
            self._roadmaps[roadmap_id] = deepcopy(roadmap)

    def create_progress(self, progress: dict[str, Any]) -> None:
        with self._lock:
            roadmap_id = str(progress["roadmap_id"])
            if roadmap_id in self._progress:
                raise RoadmapRepositoryError("Progress record already exists.")
            self._progress[roadmap_id] = deepcopy(progress)

    def get_roadmap(
        self, roadmap_id: str, owner_user_id: str
    ) -> dict[str, Any] | None:
        with self._lock:
            roadmap = self._roadmaps.get(roadmap_id)
            if roadmap is None or roadmap.get("owner_user_id") != owner_user_id:
                return None
            return deepcopy(roadmap) if roadmap is not None else None

    def get_progress(
        self, roadmap_id: str, owner_user_id: str
    ) -> dict[str, Any] | None:
        with self._lock:
            progress = self._progress.get(roadmap_id)
            if progress is None or progress.get("owner_user_id") != owner_user_id:
                return None
            return deepcopy(progress) if progress is not None else None

    def latest_roadmap(self, owner_user_id: str) -> dict[str, Any] | None:
        with self._lock:
            record = max(
                (item for item in self._roadmaps.values() if item.get("owner_user_id") == owner_user_id),
                key=lambda item: (item["created_at"], item["roadmap_id"]),
                default=None,
            )
            return deepcopy(record)

    def update_skill_progress(
        self,
        roadmap_id: str,
        owner_user_id: str,
        skill_name: str,
        status: str,
        milestone_completed: bool,
        completion_source: str | None,
        milestone_completion_source: str | None,
        updated_at: datetime,
    ) -> dict[str, Any] | None:
        with self._lock:
            progress = self._progress.get(roadmap_id)
            if progress is None or progress.get("owner_user_id") != owner_user_id:
                return None
            entry = next(
                (
                    item
                    for item in progress["skills"]
                    if item["skill_name"] == skill_name
                ),
                None,
            )
            if entry is None:
                return None
            entry.update(
                {
                    "status": status,
                    "milestone_completed": milestone_completed,
                    "completion_source": completion_source,
                    "milestone_completion_source": milestone_completion_source,
                    "updated_at": updated_at,
                }
            )
            progress["updated_at"] = updated_at
            return deepcopy(progress)


class MongoRoadmapRepository:
    """MongoDB adapter using the existing roadmaps and progress collections."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create_roadmap(self, roadmap: dict[str, Any]) -> None:
        try:
            with open_database(self._settings) as database:
                _collection(database, Collection.ROADMAPS).insert_one(
                    deepcopy(roadmap)
                )
        except (PyMongoError, MongoDatabaseUnavailable) as exc:
            raise RoadmapRepositoryError(
                "Unable to save the roadmap record."
            ) from exc

    def create_progress(self, progress: dict[str, Any]) -> None:
        try:
            with open_database(self._settings) as database:
                _collection(database, Collection.PROGRESS).insert_one(
                    deepcopy(progress)
                )
        except (PyMongoError, MongoDatabaseUnavailable) as exc:
            raise RoadmapRepositoryError(
                "Unable to save the progress record."
            ) from exc

    def get_roadmap(
        self, roadmap_id: str, owner_user_id: str
    ) -> dict[str, Any] | None:
        try:
            with open_database(self._settings) as database:
                result = _collection(database, Collection.ROADMAPS).find_one(
                    {"roadmap_id": roadmap_id, "owner_user_id": owner_user_id}
                )
            return _without_mongo_id(result)
        except (PyMongoError, MongoDatabaseUnavailable) as exc:
            raise RoadmapRepositoryError(
                "Unable to retrieve the roadmap record."
            ) from exc

    def get_progress(
        self, roadmap_id: str, owner_user_id: str
    ) -> dict[str, Any] | None:
        try:
            with open_database(self._settings) as database:
                result = _collection(database, Collection.PROGRESS).find_one(
                    {"roadmap_id": roadmap_id, "owner_user_id": owner_user_id}
                )
            return _without_mongo_id(result)
        except (PyMongoError, MongoDatabaseUnavailable) as exc:
            raise RoadmapRepositoryError(
                "Unable to retrieve the progress record."
            ) from exc

    def latest_roadmap(self, owner_user_id: str) -> dict[str, Any] | None:
        try:
            with open_database(self._settings) as database:
                result = _collection(database, Collection.ROADMAPS).find_one(
                    {"owner_user_id": owner_user_id},
                    sort=[("created_at", -1), ("roadmap_id", -1)],
                )
            return _without_mongo_id(result)
        except (PyMongoError, MongoDatabaseUnavailable) as exc:
            raise RoadmapRepositoryError("Unable to retrieve the latest roadmap.") from exc

    def update_skill_progress(
        self,
        roadmap_id: str,
        owner_user_id: str,
        skill_name: str,
        status: str,
        milestone_completed: bool,
        completion_source: str | None,
        milestone_completion_source: str | None,
        updated_at: datetime,
    ) -> dict[str, Any] | None:
        try:
            with open_database(self._settings) as database:
                collection = _collection(database, Collection.PROGRESS)
                result = collection.update_one(
                    {
                        "roadmap_id": roadmap_id,
                        "owner_user_id": owner_user_id,
                        "skills.skill_name": skill_name,
                    },
                    {
                        "$set": {
                            "skills.$.status": status,
                            "skills.$.milestone_completed": milestone_completed,
                            "skills.$.completion_source": completion_source,
                            "skills.$.milestone_completion_source": (
                                milestone_completion_source
                            ),
                            "skills.$.updated_at": updated_at,
                            "updated_at": updated_at,
                        }
                    },
                )
                if result.matched_count == 0:
                    return None
                progress = collection.find_one(
                    {"roadmap_id": roadmap_id, "owner_user_id": owner_user_id}
                )
            return _without_mongo_id(progress)
        except (PyMongoError, MongoDatabaseUnavailable) as exc:
            raise RoadmapRepositoryError(
                "Unable to update the skill-progress record."
            ) from exc


def _without_mongo_id(document: dict[str, Any] | None) -> dict[str, Any] | None:
    if document is None:
        return None
    result = dict(document)
    result.pop("_id", None)
    return result


def _collection(database: Database, collection: Collection) -> Any:
    return database.get_collection(
        collection.value,
        codec_options=CodecOptions(tz_aware=True),
    )


@lru_cache(maxsize=1)
def get_roadmap_repository() -> RoadmapRepository:
    settings = get_settings()
    if settings.mongodb_storage_mode == "memory":
        logger.warning(
            "CareerLens roadmap storage is explicitly configured for process-local memory."
        )
        return InMemoryRoadmapRepository()
    if not settings.mongodb_url:
        raise RoadmapRepositoryError(
            "MONGODB_URL is required when MONGODB_STORAGE_MODE=mongo."
        )
    if not is_atlas_url(settings.mongodb_url):
        raise RoadmapRepositoryError("MONGODB_URL must use a MongoDB Atlas hostname containing mongodb.net.")
    return MongoRoadmapRepository(settings)
