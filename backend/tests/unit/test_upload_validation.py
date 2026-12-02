"""Step 24: only real, reasonably sized PDFs get through."""

import pytest

from app.core.config import settings
from app.services.documents.validation import (
    FileTooLarge,
    UploadRejected,
    clean_filename,
    validate_pdf,
)
from tests.factories import make_pdf


def test_valid_pdf_passes() -> None:
    data = make_pdf(pages=2)
    result = validate_pdf(data, "resume.PDF")
    assert result.page_count == 2
    assert len(result.sha256) == 64
    assert result.size_bytes == len(data)


@pytest.mark.parametrize(
    ("data", "name", "code"),
    [
        (make_pdf(), "resume.docx", "unsupported_file_type"),
        (b"MZ\x90\x00 this is an exe", "invoice.pdf", "not_a_pdf"),  # renamed .exe
        (b"", "empty.pdf", "empty_file"),
        (b"%PDF-1.7 garbage that is not really a pdf", "broken.pdf", "invalid_pdf"),
    ],
)
def test_rejections(data: bytes, name: str, code: str) -> None:
    with pytest.raises(UploadRejected) as exc:
        validate_pdf(data, name)
    assert exc.value.code == code


def test_too_large(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "MAX_UPLOAD_MB", 0)
    with pytest.raises(FileTooLarge):
        validate_pdf(make_pdf(), "big.pdf")


def test_too_many_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "MAX_PDF_PAGES", 2)
    with pytest.raises(UploadRejected) as exc:
        validate_pdf(make_pdf(pages=3), "long.pdf")
    assert exc.value.code == "too_many_pages"


def test_same_file_same_hash() -> None:
    data = make_pdf()
    assert validate_pdf(data, "a.pdf").sha256 == validate_pdf(data, "b.pdf").sha256


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("C:\\Users\\x\\My CV.pdf", "My CV.pdf"),
        ("../../etc/passwd.pdf", "passwd.pdf"),
        ("cv\x00\x07.pdf", "cv.pdf"),
        (None, "resume.pdf"),
    ],
)
def test_clean_filename(raw: str | None, expected: str) -> None:
    assert clean_filename(raw) == expected
