from unittest.mock import MagicMock

import pytest
from pymongo.errors import DuplicateKeyError, OperationFailure, ServerSelectionTimeoutError

from app.config import Settings
from app.database import mongodb
from app.repositories.user_repository import DuplicateUserError, MongoUserRepository


def test_atlas_config_uses_verified_tls_and_preserves_duplicate_key_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(_env_file=None, mongodb_url="mongodb://example.mongodb.net")
    client = MagicMock()
    mongo_client = MagicMock(return_value=client)
    monkeypatch.setattr(mongodb, "MongoClient", mongo_client)
    users = client[settings.mongodb_database].get_collection.return_value
    users.insert_one.side_effect = DuplicateKeyError("duplicate email")

    with pytest.raises(DuplicateUserError):
        MongoUserRepository(settings).create_user({"email": "duplicate@example.com"})

    options = mongo_client.call_args.kwargs
    assert options["tls"] is True
    assert options["tlsAllowInvalidCertificates"] is False
    assert options["tlsAllowInvalidHostnames"] is False


def test_ping_reports_the_tls_failure_without_connection_details() -> None:
    database = MagicMock()
    database.client.admin.command.side_effect = ServerSelectionTimeoutError(
        "SSL handshake failed: driver diagnostic",
    )
    with pytest.raises(mongodb.MongoDatabaseUnavailable) as error:
        mongodb.verify_database(database)
    assert str(error.value) == "MongoDB TLS handshake failed."
    database.client.admin.command.assert_called_once_with("ping")


@pytest.mark.parametrize(
    ("code", "details"),
    [(18, "driver diagnostic"), (8000, "bad auth : authentication failed: driver diagnostic")],
)
def test_ping_reports_authentication_failure_without_connection_details(
    code: int, details: str,
) -> None:
    database = MagicMock()
    database.client.admin.command.side_effect = OperationFailure(details, code=code)

    with pytest.raises(mongodb.MongoDatabaseUnavailable) as error:
        mongodb.verify_database(database)

    assert str(error.value) == "MongoDB rejected authentication."
