"""Evidence verification: every extracted value must be backed by text that really is in
the resume. Values whose evidence can't be found are kept but flagged (confidence
"low", `flagged: true`), so the UI can show them as uncertain and matching ignores them.
"""

import re
import unicodedata
from typing import Any

from app.schemas.ai.parsed_resume import ParsedResume

_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})
_NON_WORD = re.compile(r"[^a-z0-9+#@.]+")

VERIFIED = "verified"  # the evidence snippet is in the text
VALUE_IN_TEXT = "value_in_text"  # snippet not found, but the value itself is
NOT_FOUND = "not_found"


def canonical(text: str) -> str:
    """Compare loosely: case, unicode forms, quotes/dashes, punctuation and spacing ignored."""
    text = unicodedata.normalize("NFKC", text).translate(_QUOTES).lower()
    return " ".join(_NON_WORD.sub(" ", text).split())


def _status(value: str | None, evidence: str | None, haystack: str) -> str:
    if evidence and canonical(evidence) and canonical(evidence) in haystack:
        return VERIFIED
    if value and canonical(value) and canonical(value) in haystack:
        return VALUE_IN_TEXT
    return NOT_FOUND


def _mark(item: dict[str, Any], value: str | None, haystack: str) -> bool:
    """Annotate one evidenced item in place. Returns True when it was flagged."""
    status = _status(value, item.get("evidence"), haystack)
    item["evidence_status"] = status
    item["flagged"] = status == NOT_FOUND
    if status == NOT_FOUND and "confidence" in item:
        item["confidence"] = "low"
    return bool(item["flagged"])


def verify_evidence(parsed: ParsedResume, resume_text: str) -> tuple[dict[str, Any], int]:
    """Return the profile as JSON with evidence flags, plus the number of flagged values."""
    haystack = canonical(resume_text)
    profile: dict[str, Any] = parsed.model_dump(mode="json")
    flagged = 0
    for key in ("full_name", "email", "phone", "location", "headline"):
        item = profile[key]
        if item.get("value") is None:
            item.update(evidence_status=None, flagged=False)
        else:
            flagged += _mark(item, item["value"], haystack)
    for item in profile["skills"]:
        flagged += _mark(item, item["name"], haystack)
    for item in profile["certifications"]:
        flagged += _mark(item, item.get("value"), haystack)
    for item in profile["work_history"]:
        flagged += _mark(item, item.get("employer") or item.get("title"), haystack)
    for item in profile["education"]:
        flagged += _mark(item, item.get("institution") or item.get("degree"), haystack)
    for item in profile["projects"]:
        flagged += _mark(item, item.get("name"), haystack)
    return profile, flagged
