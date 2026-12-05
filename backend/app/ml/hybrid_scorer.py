"""Deterministic combination of explicit skill coverage and semantic evidence."""

SCORING_FORMULA = (
    "skill_score = 0.8 * required_skill_coverage + "
    "0.2 * preferred_skill_coverage; "
    "overall = 0.8 * skill_score + "
    "0.2 * ((semantic_cosine + 1) / 2 * 100). "
    "If preferred skills or semantic similarity are unavailable, omit that "
    "component and renormalize the remaining weights."
)


def combine_scores(
    required_coverage: float,
    preferred_coverage: float | None,
    semantic_similarity: float | None,
) -> float:
    """Return a 0-100 compatibility score, never a hiring probability."""
    skill_score = (
        required_coverage
        if preferred_coverage is None
        else 0.8 * required_coverage + 0.2 * preferred_coverage
    )
    if semantic_similarity is None:
        return round(skill_score, 2)

    semantic_score = ((semantic_similarity + 1.0) / 2.0) * 100.0
    return round(0.8 * skill_score + 0.2 * semantic_score, 2)
