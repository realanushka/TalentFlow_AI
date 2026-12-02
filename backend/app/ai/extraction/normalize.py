"""Clean extracted resume text so later steps (and humans) can read it reliably."""

import re
import unicodedata

_BULLETS = "•●▪◦‣∙○■□➢➤►–—"
_BULLET_LINE = re.compile(rf"^[ \t]*[{re.escape(_BULLETS)}*][ \t]*", re.MULTILINE)
_HYPHEN_BREAK = re.compile(r"([a-z])-\n([a-z])")  # only mid-word breaks, keeps "Self-\nManaged"
_SPACES = re.compile(r"[ \t ]+")
_MANY_NEWLINES = re.compile(r"\n{3,}")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)  # ligatures (ﬁ→fi), full-width chars
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL.sub("", text)
    text = _HYPHEN_BREAK.sub(r"\1\2", text)  # "develop-\nment" -> "development"
    text = _BULLET_LINE.sub("- ", text)  # all bullet styles -> "- "
    text = _SPACES.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = _MANY_NEWLINES.sub("\n\n", text)
    return text.strip()
