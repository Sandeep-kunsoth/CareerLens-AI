"""Owner-scoped storage for analyzed resumes and matching results."""

from copy import deepcopy
from functools import lru_cache
from threading import RLock
from typing import Any, Literal, Protocol

from bson.codec_options import CodecOptions
from pymongo.errors import PyMongoError

from app.config import Settings, get_settings
from app.database.collections import Collection
from app.database.mongodb import MongoDatabaseUnavailable, open_database

WorkspaceCollection = Literal[Collection.RESUMES, Collection.MATCHES]


class WorkspaceRepositoryError(RuntimeError):
    """Raised when a workspace record cannot be saved or read."""


class WorkspaceRepository(Protocol):
    def save(self, collection: WorkspaceCollection, owner: str, record: dict[str, Any]) -> None: ...

    def delete(
        self, collection: WorkspaceCollection, owner: str, record_id: str
    ) -> bool: ...

    def find(
        self, collection: WorkspaceCollection, owner: str, filters: dict[str, str],
        *, limit: int = 1, offset: int = 0, fields: tuple[str, ...] = (),
    ) -> list[dict[str, Any]]: ...


class InMemoryWorkspaceRepository:
    def __init__(self) -> None:
        self._records: dict[WorkspaceCollection, list[dict[str, Any]]] = {
            Collection.RESUMES: [],
            Collection.MATCHES: [],
        }
        self._lock = RLock()

    def save(self, collection: WorkspaceCollection, owner: str, record: dict[str, Any]) -> None:
        with self._lock:
            self._records[collection].append(deepcopy({**record, "owner_user_id": owner}))

    def delete(
        self, collection: WorkspaceCollection, owner: str, record_id: str
    ) -> bool:
        with self._lock:
            for index, record in enumerate(self._records[collection]):
                if (
                    record.get("id") == record_id
                    and record.get("owner_user_id") == owner
                ):
                    del self._records[collection][index]
                    return True
        return False

    def find(
        self, collection: WorkspaceCollection, owner: str, filters: dict[str, str],
        *, limit: int = 1, offset: int = 0, fields: tuple[str, ...] = (),
    ) -> list[dict[str, Any]]:
        query = {**filters, "owner_user_id": owner}
        with self._lock:
            records = sorted(
                (record for record in self._records[collection]
                 if all(record.get(key) == value for key, value in query.items())),
                key=lambda record: (record["created_at"], record["id"]),
                reverse=True,
            )
            page = records[offset:offset + limit]
            if fields:
                return [{key: deepcopy(record[key]) for key in fields} for record in page]
            return deepcopy(page)


class MongoWorkspaceRepository:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def save(self, collection: WorkspaceCollection, owner: str, record: dict[str, Any]) -> None:
        try:
            with open_database(self._settings) as database:
                database[collection.value].insert_one({**record, "owner_user_id": owner})
        except (MongoDatabaseUnavailable, PyMongoError) as exc:
            raise WorkspaceRepositoryError("Unable to save workspace record.") from exc

    def delete(
        self, collection: WorkspaceCollection, owner: str, record_id: str
    ) -> bool:
        try:
            with open_database(self._settings) as database:
                result = database[collection.value].delete_one(
                    {"id": record_id, "owner_user_id": owner}
                )
            return result.deleted_count == 1
        except (MongoDatabaseUnavailable, PyMongoError) as exc:
            raise WorkspaceRepositoryError(
                "Unable to delete workspace record."
            ) from exc

    def find(
        self, collection: WorkspaceCollection, owner: str, filters: dict[str, str],
        *, limit: int = 1, offset: int = 0, fields: tuple[str, ...] = (),
    ) -> list[dict[str, Any]]:
        query = {"id": {"$exists": True}, **filters, "owner_user_id": owner}
        projection = {"_id": 0, **dict.fromkeys(fields, 1)}
        try:
            with open_database(self._settings) as database:
                records = (
                    database.get_collection(collection.value, codec_options=CodecOptions(tz_aware=True))
                    .find(query, projection)
                    .sort([("created_at", -1), ("id", -1)])
                    .skip(offset)
                    .limit(limit)
                )
                return list(records)
        except (MongoDatabaseUnavailable, PyMongoError) as exc:
            raise WorkspaceRepositoryError("Unable to retrieve workspace records.") from exc


@lru_cache(maxsize=1)
def get_workspace_repository() -> WorkspaceRepository:
    settings = get_settings()
    if settings.mongodb_storage_mode == "memory":
        return InMemoryWorkspaceRepository()
    return MongoWorkspaceRepository(settings)
