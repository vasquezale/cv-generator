"""Text normalization helpers for technical skill identity."""

from __future__ import annotations

import re

_SKILL_BOUNDARY_CHARS = "A-Za-z0-9+#"
_SEPARATOR_PATTERN = r"[\s._-]*"


def normalize_skill_key(value: str) -> str:
    """Normalize superficial formatting while preserving technical identity."""
    normalized = " ".join(value.strip().casefold().split())
    result: list[str] = []

    for index, character in enumerate(normalized):
        if character.isalnum() or character in {"+", "#"}:
            result.append(character)
            continue

        if character == "." and index == 0:
            result.append(character)

    return "".join(result)


def skill_keys_equal(left: str, right: str) -> bool:
    """Return whether two skill labels normalize to the same technical key."""
    return normalize_skill_key(left) == normalize_skill_key(right)


def contains_skill_term(text: str, skill_term: str) -> bool:
    """Check whether text contains a skill term without unsafe substring matches."""
    return re.search(_skill_term_pattern(skill_term), text, flags=re.IGNORECASE) is not None


def remove_skill_terms(text: str, skill_terms: list[str]) -> str:
    """Remove explicit skill terms from text while avoiding partial-word removals."""
    cleaned = text
    for term in skill_terms:
        cleaned = re.sub(_skill_term_pattern(term), "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+,", ",", cleaned)
    cleaned = re.sub(r",\s*,", ",", cleaned)
    cleaned = re.sub(r"^([^,]+),\s+", r"\1 ", cleaned)
    cleaned = re.sub(r",\s*([.;:])", r"\1", cleaned)
    cleaned = re.sub(r"\s+([.;:])", r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip(" ,")


def _skill_term_pattern(skill_term: str) -> str:
    stripped_term = skill_term.strip()
    escaped_parts = []
    for index, character in enumerate(stripped_term):
        if character.isspace() or character in {"-", "_"}:
            escaped_parts.append(_SEPARATOR_PATTERN)
            continue

        if character == "." and index != 0:
            escaped_parts.append(_SEPARATOR_PATTERN)
            continue

        escaped_parts.append(re.escape(character))

    body = "".join(escaped_parts)
    left_boundary = rf"(?<![{_SKILL_BOUNDARY_CHARS}])"
    if not stripped_term.startswith("."):
        left_boundary = rf"{left_boundary}(?<!\.)"
    return rf"{left_boundary}{body}(?![{_SKILL_BOUNDARY_CHARS}])"
