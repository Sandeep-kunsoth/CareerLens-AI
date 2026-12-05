"""Persistence adapters for registered user accounts."""

import logging
from copy import deepcopy
from functools import lru_cache
from threading import RLock
from typing import Any, Protocol

from bson.codec_options import CodecOptions
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.config import Settings, get_settings
from app.database.collections import Collection
from app.database.mongodb import MongoDatabaseUnavailable, is_atlas_url, open_database

logger = logging.getLogger(__name__)


class UserRepositoryError(RuntimeError):
    """Raised when user persistence fails."""


class DuplicateUserError(RuntimeError):
    """Raised when a normalized email address is already registered."""


class UserRepository(Protocol):
    def create_user(self, user: dict[str, Any]) -> None: ...

    def get_user_by_email(self, email: str) -> dict[str, Any] | None: ...

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None: ...


class InMemoryUserRepository:
    """Thread-safe in-memory user storage for isolated tests."""

    def __init__(self) -> None:
        self._users: dict[str, dict[str, Any]] = {}
        self._email_ids: dict[str, str] = {}
        self._lock = RLock()

    def create_user(self, user: dict[str, Any]) -> None:
        with self._lock:
            email = str(user["email"])
            user_id = str(user["user_id"])
            if email in self._email_ids or user_id in self._users:
                raise DuplicateUserError("An account with this email already exists.")
            self._users[user_id] = deepcopy(user)
            self._email_ids[email] = user_id

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self._lock:
            user_id = self._email_ids.get(email)
            user = self._users.get(user_id) if user_id else None
            return deepcopy(user) if user is not None else None

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        with self._lock:
            user = self._users.get(user_id)
            return deepcopy(user) if user is not None else None


class MongoUserRepository:
    """MongoDB adapter using the existing users collection."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create_user(self, user: dict[str, Any]) -> None:
        try:
            with open_database(self._settings) as database:
                _users_collection(database).insert_one(deepcopy(user))
        except DuplicateKeyError as exc:
            raise DuplicateUserError(
                "An account with this email already exists."
            ) from exc
        except (PyMongoError, MongoDatabaseUnavailable) as exc:
            raise UserRepositoryError("Unable to save the user account.") from exc

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        return self._find_one({"email": email})

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        return self._find_one({"user_id": user_id})

    def _find_one(self, query: dict[str, str]) -> dict[str, Any] | None:
        try:
            with open_database(self._settings) as database:
                result = _users_collection(database).find_one(query)
            if result is None:
                return None
            result.pop("_id", None)
            return result
        except (PyMongoError, MongoDatabaseUnavailable) as exc:
            raise UserRepositoryError("Unable to retrieve the user account.") from exc


def _users_collection(database: Database) -> Any:
    return database.get_collection(
        Collection.USERS.value,
        codec_options=CodecOptions(tz_aware=True),
    )


@lru_cache(maxsize=1)
def get_user_repository() -> UserRepository:
    settings = get_settings()
    if settings.mongodb_storage_mode == "memory":
        logger.warning(
            "CareerLens user storage is explicitly configured for process-local memory."
        )
        return InMemoryUserRepository()
    if not settings.mongodb_url:
        raise UserRepositoryError(
            "MONGODB_URL is required when MONGODB_STORAGE_MODE=mongo."
        )
    if not is_atlas_url(settings.mongodb_url):
        raise UserRepositoryError("MONGODB_URL must use a MongoDB Atlas hostname.")
    return MongoUserRepository(settings)
