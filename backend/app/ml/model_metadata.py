"""Read metadata for the trained resume classifier."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.ml.model_loader import ModelArtifactError

METADATA_PATH = (
    Path(__file__).resolve().parents[2]
    / "trained_models"
    / "model_metadata.json"
)


@lru_cache(maxsize=1)
def load_model_metadata() -> dict[str, Any]:
    if not METADATA_PATH.is_file():
        raise FileNotFoundError(f"Model metadata not found: {METADATA_PATH}")
    try:
        metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ModelArtifactError(
            f"Unable to read model metadata from {METADATA_PATH}: {exc}"
        ) from exc

    if not isinstance(metadata, dict) or not isinstance(
        metadata.get("model_version"), str
    ):
        raise ModelArtifactError(
            f"Model metadata is missing a valid model_version: {METADATA_PATH}"
        )
    return metadata
