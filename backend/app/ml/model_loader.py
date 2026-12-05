"""Load the trusted CareerLens resume-classification pipeline."""

import pickle
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "trained_models"
    / "resume_classifier.joblib"
)


class ModelArtifactError(RuntimeError):
    """Raised when the trained model artifact cannot be used."""


@lru_cache(maxsize=1)
def _load_model() -> Any:
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}")
    if MODEL_PATH.stat().st_size == 0:
        raise ModelArtifactError(f"Trained model file is empty: {MODEL_PATH}")

    # joblib uses pickle; only place the trusted Colab export at MODEL_PATH.
    try:
        return joblib.load(MODEL_PATH)
    except (
        AttributeError,
        EOFError,
        ImportError,
        OSError,
        pickle.UnpicklingError,
        ValueError,
    ) as exc:
        raise ModelArtifactError(
            f"Unable to load trained model from {MODEL_PATH}: {exc}"
        ) from exc


def predict_category(resume_text: str) -> str:
    """Predict a job category from resume text."""
    if not isinstance(resume_text, str):
        raise TypeError("resume_text must be a string")
    if not resume_text.strip():
        raise ValueError("resume_text must not be empty")

    predictions = _load_model().predict([resume_text])
    if len(predictions) == 0:
        raise ModelArtifactError("The trained model returned no category.")
    return str(predictions[0])
