"""Step 26: local text extraction and normalization."""

import pytest

from app.ai.extraction.normalize import normalize_text
from app.ai.extraction.pdf_text import NoTextLayer, UnreadablePdf, extract_text
from tests.factories import make_pdf, make_scanned_pdf


def test_extracts_text_with_pymupdf() -> None:
    result = extract_text(make_pdf("Jordan Sample\nSkills: Python, FastAPI, PostgreSQL", pages=2))
    assert "Jordan Sample" in result.text
    assert "PostgreSQL" in result.text
    assert result.page_count == 2
    assert result.method == "pymupdf-1"


def test_scanned_pdf_has_no_text_layer() -> None:
    with pytest.raises(NoTextLayer):
        extract_text(make_scanned_pdf())


def test_garbage_is_unreadable() -> None:
    with pytest.raises(UnreadablePdf):
        extract_text(b"%PDF-1.4 not really a pdf")


def test_normalize_cleans_common_resume_noise() -> None:
    raw = (
        "Experiﬁence\r\n"  # 'ﬁ' ligature
        "• Built   APIs\n"
        "▪ Led a team\n"
        "Improved perfor-\nmance by 40%\n"
        "Self-\nManaged\n\n\n\n"
        "Next\x00 section"
    )
    clean = normalize_text(raw)
    assert "Experifience" in clean  # ligature expanded
    assert "- Built APIs" in clean
    assert "- Led a team" in clean
    assert "performance by 40%" in clean
    assert "Self-\nManaged" in clean  # capitalised continuation is kept as-is
    assert "\n\n\n" not in clean
    assert "\x00" not in clean
