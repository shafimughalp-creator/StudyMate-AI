"""PDF full-text extraction tests (real pypdf with handcrafted PDFs)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from _research_data import FakeProvider, raw_source, research_settings, run_pipeline
from studymate.research.fulltext import fetch_full_text
from studymate.research.models import FullTextSection
from studymate.research.pdftext import PDF_EXTRACTION_AVAILABLE, extract_pdf_text
from studymate.research.validation import validate_research
from _research_data import blueprint

pytestmark = pytest.mark.skipif(not PDF_EXTRACTION_AVAILABLE, reason="pypdf not installed")

PAGE_TEXT = "The ordering invariant of a binary search tree guarantees sorted traversal."
SECOND_PAGE_TEXT = "Amortized analysis bounds the average cost of a sequence of operations."


def _minimal_pdf(page_texts: list[str], *, content_override: str | None = None) -> bytes:
    """Build a small, valid PDF with one text line per page."""
    n_pages = len(page_texts)
    font_id = 3 + 2 * n_pages
    objects: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,  # pages object, built below
    ]
    kids = " ".join(f"{3 + 2 * index} 0 R" for index in range(n_pages))
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} >>".encode()

    for index, text in enumerate(page_texts):
        content_id = 4 + 2 * index
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Contents {content_id} 0 R "
                f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>"
            ).encode()
        )
        content = (content_override or f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET").encode("latin-1")
        objects.append(
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream"
        )
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    output = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_position = len(output)
    output += f"xref\n0 {len(objects) + 1}\n".encode()
    output += b"0000000000 65535 f \n"
    for offset in offsets:
        output += f"{offset:010d} 00000 n \n".encode()
    output += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_position}\n%%EOF"
    ).encode()
    return bytes(output)


def test_single_page_pdf_extracts_text() -> None:
    outcome = extract_pdf_text(_minimal_pdf([PAGE_TEXT]))
    assert outcome.status == "extracted"
    assert len(outcome.pages) == 1
    page_number, text = outcome.pages[0]
    assert page_number == 1
    assert "ordering invariant" in text


def test_multi_page_pdf_preserves_page_numbers() -> None:
    outcome = extract_pdf_text(_minimal_pdf([PAGE_TEXT, SECOND_PAGE_TEXT]))
    assert outcome.status == "extracted"
    assert [number for number, _ in outcome.pages] == [1, 2]
    assert "Amortized analysis" in outcome.pages[1][1]


def test_image_only_pdf_is_empty_not_reviewed() -> None:
    outcome = extract_pdf_text(_minimal_pdf([""], content_override="q 100 0 0 100 0 0 cm /Im1 Do Q"))
    assert outcome.status == "empty"
    assert outcome.pages == ()


def test_malformed_pdf_is_rejected() -> None:
    assert extract_pdf_text(b"%PDF-1.4 this is not really a pdf").status == "malformed"
    assert extract_pdf_text(b"not a pdf at all").status == "malformed"


def test_encrypted_pdf_is_not_opened() -> None:
    data = _minimal_pdf([PAGE_TEXT]).replace(
        b"trailer\n", b"trailer\n<< /Encrypt 9 0 R >>\n", 1
    )
    assert extract_pdf_text(data).status == "encrypted"


def test_over_many_pages_is_partial() -> None:
    outcome = extract_pdf_text(_minimal_pdf([f"{PAGE_TEXT} Section {index}" for index in range(41)]))
    assert outcome.status == "partial"
    assert len(outcome.pages) == 40


def test_fetch_full_text_classifies_pdf_and_keeps_page_sections(monkeypatch) -> None:
    data = _minimal_pdf([PAGE_TEXT, SECOND_PAGE_TEXT])

    class FakeStreamResponse:
        status_code = 200
        headers = {"Content-Type": "application/pdf"}
        url = "https://example.org/paper.pdf"

        def iter_content(self, chunk_size=65536):
            yield data

        def close(self) -> None:
            return None

    monkeypatch.setattr(
        "studymate.research.fulltext.requests.get", lambda *a, **k: FakeStreamResponse()
    )
    outcome = fetch_full_text("https://example.org/paper.pdf")
    assert outcome.status == "full_text_reviewed"
    assert outcome.document_format == "pdf"
    assert outcome.extraction_quality == "complete"
    assert [section.heading for section in outcome.sections] == ["page 1", "page 2"]


def test_service_marks_pdf_full_text_and_evidence_provenance(monkeypatch) -> None:
    from studymate.research.fulltext import FullTextOutcome

    sections = (
        FullTextSection(
            "page 1",
            "The ordering invariant of a binary search tree guarantees sorted in-order traversal.",
        ),
    )
    monkeypatch.setattr(
        "studymate.research.service.fetch_full_text",
        lambda url, timeout=15.0: FullTextOutcome(
            "full_text_reviewed",
            "",
            text="\n".join(section.text for section in sections),
            sections=sections,
            final_url=url,
            document_format="pdf",
            extraction_quality="complete",
        ),
    )
    provider = FakeProvider("openalex", sources=[raw_source(full_text_url="https://example.org/paper.pdf")])
    result = run_pipeline(providers=[provider], settings=research_settings(max_queries=1))
    source = result.sources[0]
    assert source.access_level == "full_text_reviewed"
    assert source.full_text_format == "pdf"
    assert source.extraction_quality == "complete"
    pdf_findings = [
        finding for finding in result.findings if finding.evidence[0].location.startswith("full_text_pdf")
    ]
    assert pdf_findings
    assert all(
        evidence.location.startswith("full_text_pdf: page")
        for finding in pdf_findings
        for evidence in finding.evidence
    )


def test_tampered_pdf_evidence_is_rejected_by_validation(monkeypatch) -> None:
    from studymate.research.fulltext import FullTextOutcome

    sections = (FullTextSection("page 1", "The ordering invariant of a binary search tree matters for search."),)
    monkeypatch.setattr(
        "studymate.research.service.fetch_full_text",
        lambda url, timeout=15.0: FullTextOutcome(
            "full_text_reviewed",
            "",
            text="\n".join(section.text for section in sections),
            sections=sections,
            final_url=url,
            document_format="pdf",
            extraction_quality="complete",
        ),
    )
    provider = FakeProvider("openalex", sources=[raw_source(full_text_url="https://example.org/paper.pdf")])
    result = run_pipeline(providers=[provider], settings=research_settings(max_queries=1))
    finding = result.findings[0]
    tampered = replace(
        finding,
        evidence=(replace(finding.evidence[0], excerpt="This text was never in the document."),),
    )
    corrupted = replace(result, findings=(tampered,) + result.findings[1:])
    with pytest.raises(Exception) as excinfo:
        validate_research(corrupted, blueprint())
    assert "evidence_is_verbatim" in str(excinfo.value)


def test_pages_without_text_make_extraction_partial() -> None:
    """Regression: unreadable pages must not be reported as a complete review."""
    outcome = extract_pdf_text(_minimal_pdf([PAGE_TEXT, ""]))
    assert outcome.status == "partial"


def test_pdf_evidence_page_references_match_the_page_sections(monkeypatch) -> None:
    from studymate.research.fulltext import FullTextOutcome
    from studymate.research.models import FullTextSection

    sections = (
        FullTextSection("page 1", "The ordering invariant of a binary search tree guarantees sorted in-order traversal."),
        FullTextSection("page 2", "Search in a binary search tree follows the ordering invariant at every visited node."),
    )
    monkeypatch.setattr(
        "studymate.research.service.fetch_full_text",
        lambda url, timeout=15.0: FullTextOutcome(
            "full_text_reviewed", "", text="\n".join(s.text for s in sections),
            sections=sections, final_url=url, document_format="pdf", extraction_quality="complete",
        ),
    )
    provider = FakeProvider("openalex", sources=[raw_source(full_text_url="https://example.org/paper.pdf")])
    result = run_pipeline(providers=[provider], settings=research_settings(max_queries=1))
    by_page = {section.heading: section.text for section in result.sources[0].full_text_sections}
    checked = 0
    for finding in result.findings:
        for evidence in finding.evidence:
            if evidence.location.startswith("full_text_pdf: page"):
                page = evidence.location.split(": ", 1)[1]
                assert evidence.excerpt in by_page[page]
                checked += 1
    assert checked


def test_without_pypdf_pdf_is_unsupported_not_reviewed(monkeypatch) -> None:
    monkeypatch.setattr("studymate.research.pdftext.pypdf", None)
    outcome = extract_pdf_text(_minimal_pdf([PAGE_TEXT]))
    assert outcome.status == "unsupported"
    assert outcome.pages == ()
