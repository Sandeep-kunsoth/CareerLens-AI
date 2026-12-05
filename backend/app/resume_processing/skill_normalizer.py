"""Canonical skill names and categories loaded from the project taxonomy."""

import json
from functools import lru_cache
from pathlib import Path

TAXONOMY_DIRECTORY = (
    Path(__file__).resolve().parents[3] / "datasets" / "taxonomy"
)


@lru_cache(maxsize=1)
def _load_taxonomy() -> tuple[frozenset[str], dict[str, str], dict[str, str]]:
    try:
        skills_data = json.loads(
            (TAXONOMY_DIRECTORY / "skills.json").read_text(encoding="utf-8")
        )
        aliases_data = json.loads(
            (TAXONOMY_DIRECTORY / "skill_aliases.json").read_text(encoding="utf-8")
        )
        categories_data = json.loads(
            (TAXONOMY_DIRECTORY / "skill_categories.json").read_text(
                encoding="utf-8"
            )
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Unable to load skill taxonomy: {exc}") from exc

    skills = frozenset(skills_data.get("skills", []))
    if not skills or not isinstance(aliases_data, dict) or not isinstance(
        categories_data, dict
    ):
        raise ValueError("Skill taxonomy files have an invalid structure.")

    category_by_skill = {
        skill: category
        for category, category_skills in categories_data.items()
        for skill in category_skills
    }
    if skills != frozenset(category_by_skill):
        raise ValueError("Every canonical skill must have exactly one category.")

    aliases = {skill.casefold(): skill for skill in skills}
    for alias, canonical in aliases_data.items():
        if canonical not in skills:
            raise ValueError(f"Alias {alias!r} maps to unknown skill {canonical!r}.")
        aliases[alias.casefold()] = canonical

    return skills, aliases, category_by_skill


def list_canonical_skills() -> list[str]:
    skills, _, _ = _load_taxonomy()
    return sorted(skills, key=str.casefold)


def normalize_skill(skill: str) -> str | None:
    """Return a canonical skill name, or None for an unknown term."""
    if not isinstance(skill, str):
        raise TypeError("Skill name must be a string.")
    _, aliases, _ = _load_taxonomy()
    return aliases.get(skill.strip().casefold())


def get_skill_category(skill: str) -> str | None:
    """Return the taxonomy category for a canonical or aliased skill."""
    canonical = normalize_skill(skill)
    if canonical is None:
        return None
    _, _, category_by_skill = _load_taxonomy()
    return category_by_skill[canonical]


def get_skill_aliases() -> dict[str, str]:
    """Return matchable aliases, including each canonical name itself."""
    skills, _, _ = _load_taxonomy()
    aliases_data: dict[str, str] = json.loads(
        (TAXONOMY_DIRECTORY / "skill_aliases.json").read_text(encoding="utf-8")
    )
    aliases = {skill: skill for skill in sorted(skills)}
    aliases.update(aliases_data)
    return dict(sorted(aliases.items(), key=lambda item: item[0].casefold()))
