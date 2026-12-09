"""Tests for open-access full-text retrieval and access-level classification."""

from __future__ import annotations

from dataclasses import replace

import pytest

from _research_data import FakeProvider, raw_source, research_settings, run_pipeline
from studymate.research.discovery import to_research_source
from studymate.research.fulltext import (
    FullTextOutcome,
    extract_html_sections,
    fetch_full_text,
)
from studymate.research.models import FullTextSection

ARTICLE_HTML = """
<html>
  <head><title>Amortized Analysis of Dynamic Arrays</title><script>alert(1)</script></head>
  <body>
    <nav>Home | About</nav>
    <article>
      <h1>Introduction</h1>
      <p>Dynamic arrays grow by doubling their capacity, so a single append can be expensive.</p>
      <h2>Amortized Analysis</h2>
      <p>The aggregate method spreads the total cost of a sequence of operations over that sequence.</p>
      <p>The potential method assigns a potential to the data structure state to bound amortized cost.</p>
    </article>
    <footer>Copyright notice</footer>
  </body>
</html>
"""


class FakeStreamResponse:
    def __init__(self, status_code=200, content: bytes = b"", content_type="text/html", url="https://example.org/doc"):
        self.status_code = status_code
        self._content = content
        self.headers = {"Content-Type": content_type}
        self.url = url

    def iter_content(self, chunk_size=65536):
        for index in range(0, len(self._content), chunk_size):
            yield self._content[index : index + chunk_size]

    def close(self) -> None:
        return None


def _patch_get(monkeypatch, response):
    captured: dict = {}

    def fake_get(url, **kwargs):
        captured.update(url=url, **kwargs)
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr("studymate.research.fulltext.requests.get", fake_get)
    return captured


def test_extract_html_sections_preserves_headings_and_skips_navigation() -> None:
    sections, text = extract_html_sections(ARTICLE_HTML)
    headings = [section.heading for section in sections]
    assert "Introduction" in headings
    assert "Amortized Analysis" in headings
    assert "Copyright notice" not in text
    assert "Home | About" not in text
    assert "alert(1)" not in text
    assert "amortized cost" in text.lower()


def test_valid_open_access_html_is_reviewed(monkeypatch) -> None:
    body = (
        "<html><body><article><h1>Dynamic Arrays</h1>"
        + "<p>" + "Dynamic arrays double capacity and copy elements when full. " * 12 + "</p>"
        + "</article></body></html>"
    ).encode("utf-8")
    captured = _patch_get(monkeypatch, FakeStreamResponse(content=body))
    outcome = fetch_full_text("https://example.org/paper", timeout=3)
    assert captured["url"] == "https://example.org/paper"
    assert captured["timeout"] == 3
    assert outcome.status == "full_text_reviewed"
    assert outcome.sections
    assert "Dynamic arrays double capacity" in outcome.text


def test_pdf_is_never_claimed_as_reviewed(monkeypatch) -> None:
    _patch_get(monkeypatch, FakeStreamResponse(content=b"%PDF-1.7 fake", content_type="application/pdf"))
    outcome = fetch_full_text("https://example.org/paper.pdf")
    assert outcome.status == "full_text_unavailable"
    assert "PDF" in outcome.reason


def test_http_error_is_unavailable(monkeypatch) -> None:
    _patch_get(monkeypatch, FakeStreamResponse(status_code=404))
    assert fetch_full_text("https://example.org/missing").status == "full_text_unavailable"


def test_network_error_is_a_retrieval_failure(monkeypatch) -> None:
    import requests

    _patch_get(monkeypatch, requests.ConnectionError())
    assert fetch_full_text("https://example.org/paper").status == "retrieval_failed"


def test_timeout_is_a_retrieval_failure(monkeypatch) -> None:
    import requests

    _patch_get(monkeypatch, requests.Timeout())
    assert fetch_full_text("https://example.org/paper").status == "retrieval_failed"


def test_invalid_html_without_meaningful_text_is_a_failure(monkeypatch) -> None:
    _patch_get(monkeypatch, FakeStreamResponse(content=b"<html><body><p>tiny</p></body></html>"))
    outcome = fetch_full_text("https://example.org/paper")
    assert outcome.status == "retrieval_failed"


def test_oversized_document_is_unavailable(monkeypatch) -> None:
    huge = b"x" * (5_000_001)
    _patch_get(monkeypatch, FakeStreamResponse(content=huge))
    outcome = fetch_full_text("https://example.org/huge")
    assert outcome.status == "full_text_unavailable"
    assert "size limit" in outcome.reason


def test_non_http_full_text_url_is_unavailable() -> None:
    assert fetch_full_text("javascript:alert(1)").status == "full_text_unavailable"


# ---------------------------------------------------------------------------
# Service integration: access levels and evidence provenance
# ---------------------------------------------------------------------------


def test_service_reviews_full_text_and_marks_evidence_origin(monkeypatch) -> None:
    sections = (
        FullTextSection(
            "Search",
            "The ordering invariant of a binary search tree ensures that search follows a single path in sorted order.",
        ),
    )
    monkeypatch.setattr(
        "studymate.research.service.fetch_full_text",
        lambda url, timeout=15.0: FullTextOutcome(
            "full_text_reviewed", "", text="\n".join(s.text for s in sections), sections=sections, final_url=url
        ),
    )
    provider = FakeProvider("openalex", sources=[raw_source(full_text_url="https://example.org/html")])
    result = run_pipeline(providers=[provider], settings=research_settings(max_queries=1))
    assert result.sources[0].access_level == "full_text_reviewed"
    assert result.sources[0].has_full_text is True
    assert result.coverage.sources_with_full_text == 1
    full_text_findings = [
        finding for finding in result.findings if "full_text" in finding.evidence[0].location
    ]
    assert full_text_findings
    assert all(
        evidence.location.startswith("full_text")
        for finding in full_text_findings
        for evidence in finding.evidence
    )


def test_service_records_unavailable_full_text_honestly(monkeypatch) -> None:
    monkeypatch.setattr(
        "studymate.research.service.fetch_full_text",
        lambda url, timeout=15.0: FullTextOutcome("full_text_unavailable", "Open full text was not available."),
    )
    provider = FakeProvider("openalex", sources=[raw_source(full_text_url="https://example.org/html")])
    result = run_pipeline(providers=[provider], settings=research_settings(max_queries=1))
    assert result.sources[0].access_level == "full_text_unavailable"
    assert result.sources[0].full_text == ""
    assert result.coverage.sources_with_full_text == 0


def test_full_text_fetch_count_is_bounded(monkeypatch) -> None:
    calls: list[str] = []

    def fake_fetch(url, timeout=15.0):
        calls.append(url)
        return FullTextOutcome("full_text_unavailable", "not available")

    monkeypatch.setattr("studymate.research.service.fetch_full_text", fake_fetch)
    sources = [
        raw_source(
            doi=f"10.1234/bound{index}",
            url=f"https://example.org/{index}",
            full_text_url=f"https://example.org/html/{index}",
            title=f"Binary search tree study {index}",
        )
        for index in range(5)
    ]
    provider = FakeProvider("openalex", sources=sources)
    run_pipeline(
        providers=[provider],
        settings=research_settings(max_queries=1, max_full_text_sources=2),
    )
    assert len(calls) == 2


def test_abstract_only_sources_are_not_called_full_text() -> None:
    result = run_pipeline()
    assert all(source.access_level != "full_text_reviewed" for source in result.sources)
    assert all(not source.full_text for source in result.sources)


def test_void_elements_inside_skipped_tags_do_not_hide_content() -> None:
    """Regression: <input> inside <form> previously left the parser stuck."""
    html = (
        "<html><body>"
        "<form><input type='text'><div>form chrome</div></form>"
        "<article><h1>Real Content</h1>"
        "<p>" + "Dynamic arrays double capacity and copy elements when full. " * 10 + "</p>"
        "</article></body></html>"
    )
    sections, text = extract_html_sections(html)
    assert "form chrome" not in text
    assert "Real Content" in [section.heading for section in sections]
    assert "Dynamic arrays double capacity" in text


def test_sections_never_exceed_the_bounded_text() -> None:
    """Regression: every kept section must be a substring of the stored text."""
    html = (
        "<html><body>"
        + "".join(
            f"<h2>Section {index}</h2><p>unique{index} " + "word " * 400 + "</p>"
            for index in range(20)
        )
        + "</body></html>"
    )
    sections, text = extract_html_sections(html)
    assert sections
    assert len(text) <= 20000
    assert all(section.text in text for section in sections)


def test_html_full_text_reports_complete_quality(monkeypatch) -> None:
    """Regression: HTML reviews must carry an explicit extraction quality."""
    body = (
        "<html><body><article><h1>Dynamic Arrays</h1><p>"
        + "Dynamic arrays double capacity and copy elements when full. " * 12
        + "</p></article></body></html>"
    ).encode("utf-8")
    _patch_get(monkeypatch, FakeStreamResponse(content=body))
    outcome = fetch_full_text("https://example.org/paper")
    assert outcome.status == "full_text_reviewed"
    assert outcome.document_format == "html"
    assert outcome.extraction_quality == "complete"
