"""Boundary-aware technical skill extraction using spaCy EntityRuler."""

from functools import lru_cache
from typing import TypedDict

import spacy
from spacy.language import Language

from app.resume_processing.skill_normalizer import (
    get_skill_aliases,
    get_skill_category,
)


class SkillEvidence(TypedDict):
    text: str
    start: int
    end: int


class DetectedSkill(TypedDict):
    name: str
    category: str
    evidence: list[SkillEvidence]
    proficiency_verified: bool


@lru_cache(maxsize=1)
def _get_skill_pipeline() -> Language:
    nlp = spacy.blank("en")
    nlp.max_length = 1_000_001
    ruler = nlp.add_pipe(
        "entity_ruler",
        config={"phrase_matcher_attr": "LOWER", "validate": True},
    )
    ruler.add_patterns(
        [
            {"label": canonical, "pattern": alias}
            for alias, canonical in get_skill_aliases().items()
        ]
    )
    return nlp


def extract_skills(text: str) -> list[DetectedSkill]:
    """Extract taxonomy matches with source spans; mentions do not prove skill."""
    if not isinstance(text, str):
        raise TypeError("Resume text must be a string.")
    if len(text) > 1_000_000:
        raise ValueError("Resume text exceeds the skill extraction limit.")

    document = _get_skill_pipeline()(text)
    results: dict[str, DetectedSkill] = {}
    seen_spans: set[tuple[str, int, int]] = set()

    for entity in document.ents:
        canonical = entity.label_
        if canonical == "C":
            following = text[entity.end_char : entity.end_char + 2]
            if entity.text != "C" or following.startswith(("+", "#")):
                continue

        span_key = (canonical, entity.start_char, entity.end_char)
        if span_key in seen_spans:
            continue
        seen_spans.add(span_key)

        category = get_skill_category(canonical)
        if category is None:
            continue
        result = results.setdefault(
            canonical,
            {
                "name": canonical,
                "category": category,
                "evidence": [],
                "proficiency_verified": False,
            },
        )
        result["evidence"].append(
            {
                "text": entity.text,
                "start": entity.start_char,
                "end": entity.end_char,
            }
        )

    return sorted(results.values(), key=lambda item: item["evidence"][0]["start"])
