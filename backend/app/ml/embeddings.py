"""Lazy, cached access to the local sentence-transformer model."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol, cast

import numpy as np

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class EmbeddingEncoder(Protocol):
    def encode(
        self,
        sentences: list[str],
        *,
        convert_to_numpy: bool,
        normalize_embeddings: bool,
        show_progress_bar: bool,
    ) -> np.ndarray: ...


class EmbeddingModelUnavailable(RuntimeError):
    """Raised when the optional embedding model cannot be used."""


@dataclass(frozen=True)
class _Unavailable:
    reason: str


@lru_cache(maxsize=1)
def _load_cached_model() -> EmbeddingEncoder | _Unavailable:
    try:
        from huggingface_hub.errors import HfHubHTTPError
        from requests.exceptions import RequestException
        from sentence_transformers import SentenceTransformer
    except (ImportError, OSError, RuntimeError) as exc:
        return _Unavailable(type(exc).__name__)

    try:
        return cast(EmbeddingEncoder, SentenceTransformer(MODEL_NAME))
    except (
        AttributeError,
        HfHubHTTPError,
        OSError,
        RequestException,
        RuntimeError,
        ValueError,
    ) as exc:
        return _Unavailable(type(exc).__name__)


def get_embedding_model() -> EmbeddingEncoder:
    """Return the process-cached model or raise a clear availability error."""
    model = _load_cached_model()
    if isinstance(model, _Unavailable):
        raise EmbeddingModelUnavailable(
            f"Embedding model unavailable: {model.reason}"
        )
    return model
