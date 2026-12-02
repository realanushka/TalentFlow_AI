"""Local PDF text extraction (no AI, no network): PyMuPDF first, pdfplumber as fallback."""

import io
import logging
from dataclasses import dataclass

import pdfplumber
import pymupdf

logger = logging.getLogger(__name__)

MIN_TEXT_CHARS = 30  # less than this across the whole file = scanned / image-only PDF


class NoTextLayer(Exception):
    """The PDF has no extractable text (e.g. a scan). OCR is on the roadmap."""

    code = "no_text_layer"


class UnreadablePdf(Exception):
    code = "unreadable_pdf"


@dataclass(frozen=True)
class ExtractedText:
    text: str
    page_count: int
    method: str  # parser_version stored on the document


def _with_pymupdf(data: bytes) -> tuple[str, int]:
    with pymupdf.open(stream=data, filetype="pdf") as pdf:  # type: ignore[no-untyped-call]
        pages = [page.get_text("text") for page in pdf]
        return "\n\n".join(pages), pdf.page_count


def _with_pdfplumber(data: bytes) -> tuple[str, int]:
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n\n".join(pages), len(pdf.pages)


def extract_text(data: bytes) -> ExtractedText:
    attempts = (("pymupdf-1", _with_pymupdf), ("pdfplumber-1", _with_pdfplumber))
    page_count = 0
    errors = 0
    for method, extractor in attempts:
        try:
            text, page_count = extractor(data)
        except Exception as exc:  # a broken file in one library may open in the other
            errors += 1
            logger.warning(
                "pdf_extractor_failed", extra={"method": method, "error_type": type(exc).__name__}
            )
            continue
        if len(text.strip()) >= MIN_TEXT_CHARS:
            return ExtractedText(text=text, page_count=page_count, method=method)
    if errors == len(attempts):
        raise UnreadablePdf()
    raise NoTextLayer()
