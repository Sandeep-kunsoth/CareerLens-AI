from collections.abc import Iterator
from contextlib import contextmanager

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import OperationFailure, PyMongoError

from app.config import Settings


def is_atlas_url(url: str) -> bool:
    # The authority can contain multiple hosts in Atlas's standard URI format.
    authority = url.partition("://")[2].split("/", 1)[0]
    hosts = authority.rsplit("@", 1)[-1].split("?", 1)[0].split(",")
    return all(
        host.partition(":")[0].lower().rstrip(".").endswith(".mongodb.net")
        for host in hosts
    )


@contextmanager
def open_database(settings: Settings) -> Iterator[Database]:
    if not settings.mongodb_url:
        raise MongoDatabaseUnavailable("MONGODB_URL is not configured.")
    tls_options = {}
    if is_atlas_url(settings.mongodb_url):
        tls_options = {
            "tls": True,
            "tlsAllowInvalidCertificates": False,
            "tlsAllowInvalidHostnames": False,
        }
    try:
        client = MongoClient(
            settings.mongodb_url,
            serverSelectionTimeoutMS=settings.mongodb_server_selection_timeout_ms,
            connectTimeoutMS=settings.mongodb_connect_timeout_ms,
            retryWrites=True,
            **tls_options,
        )
    except (PyMongoError, ValueError) as exc:
        raise MongoDatabaseUnavailable("MongoDB connection configuration is invalid.") from exc

    # Repository operations need their original errors, e.g. DuplicateKeyError.
    with client:
        yield client[settings.mongodb_database]


def verify_database(database: Database) -> None:
    try:
        database.client.admin.command("ping")
    except PyMongoError as exc:
        # Driver details can include connection configuration. Expose only the category.
        details = str(exc).lower()
        if isinstance(exc, OperationFailure) and (
            exc.code == 18 or "authentication failed" in details
        ):
            reason = "MongoDB rejected authentication."
        elif "certificate_verify_failed" in details:
            reason = "MongoDB TLS certificate verification failed."
        elif "ssl handshake failed" in details:
            reason = "MongoDB TLS handshake failed."
        else:
            reason = "MongoDB could not be reached."
        raise MongoDatabaseUnavailable(reason) from exc


class MongoDatabaseUnavailable(RuntimeError):
    """Raised when the configured MongoDB database cannot be reached."""
