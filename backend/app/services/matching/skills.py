"""Skill normalization. Week 3 (Step 36) adds the synonym map (js -> javascript, ...)."""

import re

_SPACES = re.compile(r"\s+")


def clean_skill(skill: str) -> str:
    """Display form: trimmed, single spaces."""
    return _SPACES.sub(" ", skill).strip()


def normalize_skill(skill: str) -> str:
    """Comparison key: lowercase, trimmed, single spaces."""
    return clean_skill(skill).lower()
