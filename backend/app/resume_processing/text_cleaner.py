"""Conservative resume text normalization."""

import re
import unicodedata

_INVISIBLE_FORMATTING = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
_CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HORIZONTAL_WHITESPACE = re.compile(r"[^\S\n]+")
_EXCESSIVE_LINE_BREAKS = re.compile(r"\n{3,}")


def normalize_whitespace(text: str) -> str:
    """Normalize spaces and line endings while retaining section breaks."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _HORIZONTAL_WHITESPACE.sub(" ", text)
    text = re.sub(r" *\n *", "\n", text)
    return _EXCESSIVE_LINE_BREAKS.sub("\n\n", text).strip()


def clean_resume_text(text: str) -> str:
    """Remove non-content formatting artifacts without rewriting resume text."""
    if not isinstance(text, str):
        raise TypeError("Resume text must be a string.")

    normalized = unicodedata.normalize("NFKC", text)
    normalized = _INVISIBLE_FORMATTING.sub("", normalized)
    normalized = _CONTROL_CHARACTERS.sub("", normalized)
    return normalize_whitespace(normalized)
