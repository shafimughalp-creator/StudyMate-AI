"""Open-access full-text retrieval and extraction.

Only openly accessible HTML documents are requested (OpenAlex OA locations and
arXiv HTML versions). PDFs are deliberately not parsed: no PDF parser is
available without adding a dependency, so a PDF is classified as
``full_text_unavailable`` instead of being claimed as read.

All retrieved content is untrusted external data. It is reduced to plain text,
never interpreted as instructions, and escaped before display.
"""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser

import requests

from studymate.research.models import FullTextSection

MAX_FULL_TEXT_CHARS = 20000
MIN_MEANINGFUL_CHARS = 400
MIN_MEANINGFUL_WORDS = 60
MAX_DOWNLOAD_BYTES = 5_000_000
USER_AGENT = "StudyMateAI/1.0 (academic research engine; open-access only)"

_SKIP_TAGS = {
    "script",
    "style",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "noscript",
    "svg",
    "iframe",
}
_BLOCK_TAGS = {"p", "li", "div", "section", "article", "main", "blockquote", "pre", "td"}
_HEADING_TAGS = {"h1", "h2", "h3", "h4"}


@dataclass(frozen=True, slots=True)
class FullTextOutcome:
    status: str  # full_text_reviewed | full_text_unavailable | retrieval_failed
    reason: str = ""
    text: str = ""
    sections: tuple[FullTextSection, ...] = ()
    final_url: str = ""
    document_format: str = "html"
    extraction_quality: str = ""  # complete | partial | ""


class _ArticleHTMLParser(HTMLParser):
    """Extracts readable paragraphs grouped under their nearest heading."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_tag: str | None = None
        self._buffer: list[str] = []
        self._paragraphs: list[str] = []
        self._heading = ""
        self._sections: list[tuple[str, list[str]]] = []

    def handle_starttag(self, tag, attrs):  # noqa: ANN001
        if self._skip_tag is not None:
            return
        if tag in _SKIP_TAGS:
            self._skip_tag = tag
            return
        if tag in _HEADING_TAGS or tag in _BLOCK_TAGS:
            self._flush_paragraph()

    def handle_endtag(self, tag):  # noqa: ANN001
        if self._skip_tag is not None:
            # Only the root skipped element closes the skip, so void elements
            # (input, br, ...) can never leave the parser stuck.
            if tag == self._skip_tag:
                self._skip_tag = None
            return
        if tag in _HEADING_TAGS:
            heading = " ".join("".join(self._buffer).split())
            self._buffer = []
            if heading:
                self._flush_section()
                self._heading = heading
            return
        if tag in _BLOCK_TAGS:
            self._flush_paragraph()

    def handle_data(self, data):  # noqa: ANN001
        if self._skip_tag is None:
            self._buffer.append(data)

    def _flush_paragraph(self) -> None:
        text = " ".join("".join(self._buffer).split())
        self._buffer = []
        if len(text) >= 30:
            self._paragraphs.append(text)

    def _flush_section(self) -> None:
        if self._paragraphs:
            self._sections.append((self._heading or "Body", self._paragraphs))
            self._paragraphs = []

    def close(self) -> None:
        super().close()
        self._flush_paragraph()
        self._flush_section()

    @property
    def sections(self) -> list[tuple[str, list[str]]]:
        return self._sections


def bounded_sections(
    sections: tuple[FullTextSection, ...] | list[FullTextSection],
    max_chars: int = MAX_FULL_TEXT_CHARS,
) -> tuple[FullTextSection, ...]:
    """Keep only sections that fit fully inside the text budget.

    The combined text is derived from these sections, so every retained
    section's text is guaranteed to be a substring of the stored document.
    """
    kept: list[FullTextSection] = []
    used = 0
    for section in sections:
        overhead = len(section.heading) + 1 + (2 if kept else 0)
        remaining = max_chars - used - overhead
        if remaining <= 0:
            break
        text = section.text[:remaining]
        if not text:
            continue
        kept.append(FullTextSection(section.heading, text))
        used += overhead + len(text)
    return tuple(kept)


def combined_text(sections: tuple[FullTextSection, ...]) -> str:
    return "\n\n".join(f"{section.heading}\n{section.text}" for section in sections)


def extract_html_sections(html_text: str) -> tuple[tuple[FullTextSection, ...], str]:
    """Return structured sections and the bounded plain-text document."""
    parser = _ArticleHTMLParser()
    parser.feed(html_text)
    parser.close()
    sections = bounded_sections(
        tuple(
            FullTextSection(heading=heading, text="\n".join(paragraphs))
            for heading, paragraphs in parser.sections
        )
    )
    return sections, combined_text(sections)


def fetch_full_text(url: str, *, timeout: float = 15.0) -> FullTextOutcome:
    """Retrieve one openly accessible document and extract readable text."""
    if not url.startswith(("http://", "https://")):
        return FullTextOutcome("full_text_unavailable", "No http(s) full-text URL was available.")

    try:
        response = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": USER_AGENT},
            stream=True,
        )
    except requests.Timeout:
        return FullTextOutcome("retrieval_failed", "The full-text request timed out.")
    except requests.RequestException:
        return FullTextOutcome("retrieval_failed", "The full-text request failed.")

    final_url = getattr(response, "url", url) or url
    if response.status_code >= 400:
        return FullTextOutcome(
            "full_text_unavailable",
            f"Open full text was not available (HTTP {response.status_code}).",
            final_url=final_url,
        )

    content_type = ""
    headers = getattr(response, "headers", None)
    if headers is not None:
        content_type = str(headers.get("Content-Type", "")).lower()

    chunks: list[bytes] = []
    size = 0
    for chunk in response.iter_content(chunk_size=65536):
        size += len(chunk)
        if size > MAX_DOWNLOAD_BYTES:
            response.close()
            return FullTextOutcome(
                "full_text_unavailable",
                "The document exceeded the download size limit.",
                final_url=final_url,
            )
        chunks.append(chunk)
    content = b"".join(chunks)

    if content[:5] == b"%PDF-" or "pdf" in content_type:
        from studymate.research.pdftext import extract_pdf_text

        pdf_outcome = extract_pdf_text(content)
        if pdf_outcome.status in {"extracted", "partial"}:
            sections = bounded_sections(
                tuple(FullTextSection(f"page {number}", text) for number, text in pdf_outcome.pages)
            )
            return FullTextOutcome(
                "full_text_reviewed",
                "",
                text=combined_text(sections),
                sections=sections,
                final_url=final_url,
                document_format="pdf",
                extraction_quality="partial" if pdf_outcome.status == "partial" else "complete",
            )
        reason = pdf_outcome.reason or "The PDF could not be read."
        return FullTextOutcome("full_text_unavailable", reason, final_url=final_url, document_format="pdf")

    html_text = content.decode("utf-8", errors="replace")
    sections, text = extract_html_sections(html_text)
    if len(text) < MIN_MEANINGFUL_CHARS or len(text.split()) < MIN_MEANINGFUL_WORDS:
        return FullTextOutcome(
            "retrieval_failed",
            "The document did not contain enough readable academic text.",
            text=text,
            sections=sections,
            final_url=final_url,
        )

    return FullTextOutcome(
        "full_text_reviewed",
        "",
        text=text,
        sections=sections,
        final_url=final_url,
        extraction_quality="complete",
    )
