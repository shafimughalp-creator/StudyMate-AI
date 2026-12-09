"""Optional PDF text extraction with page-level provenance.

``pypdf`` (BSD, pure Python) is used when it is available in the runtime
environment. It is deliberately **not** added to ``requirements.txt``: without
it the engine degrades honestly to ``full_text_unavailable``. No AGPL PDF
library is used.

Extraction is treated as untrusted data and is bounded: page count, text size,
and per-page failures are all handled. Image-only (scanned) PDFs yield no text
and are never reported as reviewed.
"""

from __future__ import annotations

import io
import re
from collections import Counter
from dataclasses import dataclass

try:  # optional runtime dependency, same pattern as python-dotenv
    import pypdf
except Exception:  # pragma: no cover - depends on the runtime environment
    pypdf = None

PDF_EXTRACTION_AVAILABLE = pypdf is not None

MAX_PDF_PAGES = 40
MAX_PAGE_CHARS = 20000

_PAGE_NUMBER_LINE = re.compile(r"^[-–—\s]*\d{1,4}[-–—\s]*$")


@dataclass(frozen=True, slots=True)
class PdfTextOutcome:
    status: str  # extracted | partial | empty | encrypted | malformed | unsupported
    pages: tuple[tuple[int, str], ...] = ()
    reason: str = ""


def _clean_text(text: str) -> str:
    lines = [" ".join(line.split()) for line in str(text).splitlines()]
    return "\n".join(line for line in lines if line)


def _strip_repeated_lines(pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Remove running headers/footers and bare page numbers."""
    if len(pages) < 2:
        cleaned: list[tuple[int, str]] = []
        for number, text in pages:
            lines = [
                line
                for line in text.splitlines()
                if not _PAGE_NUMBER_LINE.match(line)
            ]
            cleaned.append((number, "\n".join(lines)))
        return cleaned

    counts: Counter[str] = Counter()
    for _number, text in pages:
        for line in set(text.splitlines()):
            counts[line] += 1
    threshold = max(2, len(pages) // 2 + 1)

    cleaned = []
    for number, text in pages:
        lines = [
            line
            for line in text.splitlines()
            if counts[line] < threshold and not _PAGE_NUMBER_LINE.match(line)
        ]
        cleaned.append((number, "\n".join(lines)))
    return cleaned


def extract_pdf_text(data: bytes) -> PdfTextOutcome:
    """Extract page text from PDF bytes, classifying failures honestly."""
    if not data.startswith(b"%PDF-"):
        return PdfTextOutcome("malformed", reason="The document is not a PDF.")
    if b"/Encrypt" in data[:4096] or b"/Encrypt" in data:
        return PdfTextOutcome("encrypted", reason="The PDF is encrypted and was not opened.")
    if pypdf is None:
        return PdfTextOutcome("unsupported", reason="No PDF parser is installed in this environment.")

    try:
        reader = pypdf.PdfReader(io.BytesIO(data), strict=False)
    except Exception:
        return PdfTextOutcome("malformed", reason="The PDF structure could not be read.")

    if getattr(reader, "is_encrypted", False):
        return PdfTextOutcome("encrypted", reason="The PDF is encrypted and was not opened.")

    try:
        page_count = len(reader.pages)
    except Exception:
        return PdfTextOutcome("malformed", reason="The PDF page tree could not be read.")

    pages: list[tuple[int, str]] = []
    failed_pages = 0
    for index in range(min(page_count, MAX_PDF_PAGES)):
        try:
            page = reader.pages[index]
            text = page.extract_text() or ""
        except Exception:
            failed_pages += 1
            continue
        cleaned = _clean_text(text)[:MAX_PAGE_CHARS]
        if cleaned:
            pages.append((index + 1, cleaned))

    if not pages:
        return PdfTextOutcome(
            "empty",
            reason="No extractable text was found (the document may be scanned or image-only).",
        )

    pages = _strip_repeated_lines(pages)
    pages = [(number, text) for number, text in pages if text.strip()]
    if not pages:
        return PdfTextOutcome(
            "empty", reason="Only headers, footers, or page numbers were extractable."
        )

    if failed_pages or page_count > MAX_PDF_PAGES or len(pages) < page_count:
        return PdfTextOutcome(
            "partial",
            pages=tuple(pages),
            reason=(
                f"Partial extraction: {failed_pages} page(s) failed, "
                f"{page_count - len(pages)} page(s) had no extractable text, and/or only "
                f"{MAX_PDF_PAGES} of {page_count} pages were processed."
            ),
        )
    return PdfTextOutcome("extracted", pages=tuple(pages))
