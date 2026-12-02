"""Upload safety checks. Nothing reaches storage unless every check passes."""

import hashlib
from dataclasses import dataclass

import pymupdf

from app.core.config import settings
from app.core.errors import AppError

PDF_MAGIC = b"%PDF-"


class UploadRejected(AppError):
    status, code, title = 422, "upload_rejected", "This file can't be accepted"


class FileTooLarge(UploadRejected):
    status, code, title = 413, "file_too_large", "File is too large"


@dataclass(frozen=True)
class ValidatedPdf:
    data: bytes
    filename: str
    sha256: str
    page_count: int
    size_bytes: int


def clean_filename(name: str | None) -> str:
    """Keep only the base name, drop control characters, cap the length."""
    base = (name or "resume.pdf").replace("\\", "/").rsplit("/", 1)[-1]
    base = "".join(c for c in base if c.isprintable()).strip() or "resume.pdf"
    return base[-255:]


def validate_pdf(data: bytes, filename: str | None) -> ValidatedPdf:
    name = clean_filename(filename)
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024

    if not name.lower().endswith(".pdf"):
        raise UploadRejected("Only PDF files are accepted", code="unsupported_file_type")
    if len(data) == 0:
        raise UploadRejected("The file is empty", code="empty_file")
    if len(data) > max_bytes:
        raise FileTooLarge(f"Maximum size is {settings.MAX_UPLOAD_MB} MB")
    # Content check: the extension and browser-sent MIME type can be faked; magic bytes can't.
    if not data.startswith(PDF_MAGIC):
        raise UploadRejected("This file is not a real PDF", code="not_a_pdf")

    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:  # type: ignore[no-untyped-call]
            if pdf.needs_pass:
                raise UploadRejected(
                    "Password-protected PDFs aren't supported", code="encrypted_pdf"
                )
            page_count = pdf.page_count
    except UploadRejected:
        raise
    except Exception as exc:
        raise UploadRejected("The PDF is damaged or unreadable", code="invalid_pdf") from exc

    if page_count == 0:
        raise UploadRejected("The PDF has no pages", code="invalid_pdf")
    if page_count > settings.MAX_PDF_PAGES:
        raise UploadRejected(
            f"Resumes can have at most {settings.MAX_PDF_PAGES} pages", code="too_many_pages"
        )

    return ValidatedPdf(
        data=data,
        filename=name,
        sha256=hashlib.sha256(data).hexdigest(),
        page_count=page_count,
        size_bytes=len(data),
    )
