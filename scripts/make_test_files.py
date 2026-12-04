"""Create the "bad" files used in testing.md to check upload safety rules.

    python scripts/make_test_files.py

Writes to test_files/ (git-ignored, because one file is deliberately 11 MB):
- scanned.pdf        a real PDF with no text layer (like a scan)  → fails "scanned PDF"
- fake.pdf           a text file renamed to .pdf                  → rejected "not a real PDF"
- empty.pdf          0 bytes                                      → rejected "file is empty"
- too-many-pages.pdf 21 pages (limit is 20)                       → rejected "at most 20 pages"
- too-big.pdf        about 11 MB (limit is 10 MB)                 → rejected "too large"
- locked.pdf         password-protected                           → rejected "password-protected"
- notes.txt          not a PDF at all                             → rejected "only PDF files"
Everything is synthetic.
"""

import os
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parents[1] / "test_files"


def text_pdf(pages: int, text: str = "Synthetic Test Person\nSkills: Python") -> bytes:
    doc = pymupdf.open()
    for i in range(pages):
        doc.new_page().insert_text((72, 72), f"{text}\n(page {i + 1})", fontsize=11)
    data: bytes = doc.tobytes()
    doc.close()
    return data


def main() -> None:
    OUT.mkdir(exist_ok=True)

    doc = pymupdf.open()
    page = doc.new_page()
    page.draw_rect(pymupdf.Rect(50, 50, 400, 500), color=(0, 0, 0), fill=(0.6, 0.6, 0.6))
    (OUT / "scanned.pdf").write_bytes(doc.tobytes())
    doc.close()

    (OUT / "fake.pdf").write_bytes(b"This is plain text pretending to be a PDF.\n")
    (OUT / "empty.pdf").write_bytes(b"")
    (OUT / "too-many-pages.pdf").write_bytes(text_pdf(21))
    (OUT / "notes.txt").write_text("Not a resume.\n", encoding="utf-8")

    # A valid PDF padded past 10 MB with random bytes in an embedded file.
    doc = pymupdf.open(stream=text_pdf(1), filetype="pdf")
    doc.embfile_add("padding.bin", os.urandom(11 * 1024 * 1024))
    (OUT / "too-big.pdf").write_bytes(doc.tobytes())
    doc.close()

    doc = pymupdf.open(stream=text_pdf(1), filetype="pdf")
    data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="user")
    (OUT / "locked.pdf").write_bytes(data)
    doc.close()

    for f in sorted(OUT.iterdir()):
        print(f"{f.stat().st_size / 1024:10.1f} KB  {f.relative_to(OUT.parent)}")


if __name__ == "__main__":
    main()
