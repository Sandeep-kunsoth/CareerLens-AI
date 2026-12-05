"""Orchestration for transparent skill-based and semantic job matching."""

import logging

from app.ml.embeddings import EmbeddingModelUnavailable, MODEL_NAME
from app.ml.hybrid_scorer import SCORING_FORMULA
from app.ml.recommendation_engine import rank_jobs
from app.ml.semantic_matcher import semantic_similarities
from app.schemas.job import JobMatchRequest, JobMatchResponse
from app.services.job_service import list_jobs

logger = logging.getLogger(__name__)


def match_jobs(request: JobMatchRequest) -> JobMatchResponse:
    jobs = list_jobs()
    warnings: list[str] = []
    semantic_scores: dict[str, float] | None = None
    semantic_status = "not_requested"

    if request.resume_text is None:
        warnings.append(
            "No resume text was supplied; ranking uses explicit skill coverage only."
        )
    else:
        semantic_status = "unavailable"
        try:
            semantic_scores = semantic_similarities(request.resume_text, jobs)
            semantic_status = "available"
        except EmbeddingModelUnavailable as exc:
            logger.warning(
                "Semantic matching unavailable (%s); using skill coverage only.",
                type(exc).__name__,
            )
            warnings.append(
                "Semantic model unavailable; ranking uses explicit skill coverage only."
            )

    matches = rank_jobs(
        jobs,
        request.resume_analysis.normalized_skills,
        semantic_scores,
        request.top_k,
    )
    return JobMatchResponse(
        matches=matches,
        warnings=warnings,
        semantic_model=MODEL_NAME,
        semantic_status=semantic_status,
        scoring_formula=SCORING_FORMULA,
    )
