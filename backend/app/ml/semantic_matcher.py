"""Semantic similarity using normalized sentence-transformer embeddings."""

import numpy as np

from app.ml.embeddings import EmbeddingModelUnavailable, get_embedding_model
from app.schemas.job import JobPosting


def _chunk_resume(text: str, model: object) -> list[str]:
    tokenizer = getattr(model, "tokenizer", None)
    max_seq_length = getattr(model, "max_seq_length", None)
    if tokenizer is None or not isinstance(max_seq_length, int):
        return [text]

    token_limit = max_seq_length - 2
    if token_limit < 1:
        raise EmbeddingModelUnavailable(
            "Embedding model has an invalid maximum sequence length."
        )
    token_ids = tokenizer.encode(text, add_special_tokens=False)
    if len(token_ids) <= token_limit:
        return [text]
    return [
        tokenizer.decode(
            token_ids[start : start + token_limit],
            skip_special_tokens=True,
        )
        for start in range(0, len(token_ids), token_limit)
    ]


def semantic_similarities(
    resume_text: str,
    jobs: list[JobPosting],
) -> dict[str, float]:
    """Return raw cosine similarities for a resume and each job description."""
    model = get_embedding_model()
    resume_chunks = _chunk_resume(resume_text, model)
    inputs = [*resume_chunks, *(job.job_description for job in jobs)]
    try:
        vectors = np.asarray(
            model.encode(
                inputs,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            ),
            dtype=np.float64,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        raise EmbeddingModelUnavailable(
            f"Embedding generation failed: {type(exc).__name__}"
        ) from exc

    if (
        vectors.ndim != 2
        or vectors.shape[0] != len(inputs)
        or vectors.shape[1] == 0
        or not np.isfinite(vectors).all()
    ):
        raise EmbeddingModelUnavailable("Embedding model returned invalid vectors.")

    resume_vector = vectors[: len(resume_chunks)].mean(axis=0)
    resume_norm = np.linalg.norm(resume_vector)
    if resume_norm == 0:
        raise EmbeddingModelUnavailable(
            "Embedding model returned an empty resume vector."
        )
    resume_vector /= resume_norm
    scores = np.clip(vectors[len(resume_chunks) :] @ resume_vector, -1.0, 1.0)
    return {job.job_id: float(score) for job, score in zip(jobs, scores, strict=True)}
