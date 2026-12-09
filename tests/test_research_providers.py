"""Unit tests for research source providers (mocked HTTP, no network)."""

from __future__ import annotations

import pytest
import requests

from studymate.research.errors import ResearchProviderError
from studymate.research.providers.arxiv import ArxivProvider
from studymate.research.providers.crossref import CrossrefProvider
from studymate.research.providers.openalex import OpenAlexProvider


class FakeResponse:
    def __init__(self, status_code: int = 200, payload=None, text: str = "") -> None:
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def _patch_get(monkeypatch, response):
    captured: dict = {}

    def fake_get(url, params=None, timeout=None, headers=None):
        captured.update(url=url, params=params, timeout=timeout, headers=headers)
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr("studymate.research.providers.base.requests.get", fake_get)
    return captured


# ---------------------------------------------------------------------------
# OpenAlex
# ---------------------------------------------------------------------------


def test_openalex_parses_a_work(monkeypatch) -> None:
    payload = {
        "results": [
            {
                "display_name": "Binary search trees",
                "doi": "https://doi.org/10.1000/abc",
                "publication_date": "2021-03-04",
                "type": "article",
                "primary_location": {
                    "source": {"display_name": "Journal of Trees", "host_organization_name": "Tree University"},
                    "landing_page_url": "https://example.org/bst",
                },
                "authorships": [{"author": {"display_name": "Ada Lovelace"}}],
                "abstract_inverted_index": {"Ordering": [0], "matters": [1]},
            }
        ]
    }
    captured = _patch_get(monkeypatch, FakeResponse(200, payload))
    sources = OpenAlexProvider().search("bst", limit=2, timeout=3)

    assert captured["url"] == "https://api.openalex.org/works"
    assert captured["params"] == {"search": "bst", "per-page": 2}
    assert captured["timeout"] == 3
    assert captured["headers"]["Accept"] == "application/json"
    source = sources[0]
    assert source.doi == "10.1000/abc"
    assert source.title == "Binary search trees"
    assert source.abstract == "Ordering matters"
    assert source.institution == "Tree University"
    assert source.authors == ("Ada Lovelace",)
    assert source.source_type == "academic_paper"
    assert source.publication_date == "2021-03-04"


def test_openalex_skips_entries_without_title(monkeypatch) -> None:
    _patch_get(monkeypatch, FakeResponse(200, {"results": [{"display_name": ""}]}))
    assert OpenAlexProvider().search("x", limit=1, timeout=1) == []


def test_openalex_http_error_is_a_provider_error(monkeypatch) -> None:
    _patch_get(monkeypatch, FakeResponse(503))
    with pytest.raises(ResearchProviderError):
        OpenAlexProvider().search("x", limit=1, timeout=1)


def test_openalex_timeout_is_a_provider_error(monkeypatch) -> None:
    _patch_get(monkeypatch, requests.Timeout())
    with pytest.raises(ResearchProviderError):
        OpenAlexProvider().search("x", limit=1, timeout=1)


def test_openalex_bad_shape_is_a_provider_error(monkeypatch) -> None:
    _patch_get(monkeypatch, FakeResponse(200, {"unexpected": []}))
    with pytest.raises(ResearchProviderError):
        OpenAlexProvider().search("x", limit=1, timeout=1)


# ---------------------------------------------------------------------------
# Crossref
# ---------------------------------------------------------------------------


def test_crossref_parses_an_item(monkeypatch) -> None:
    payload = {
        "message": {
            "items": [
                {
                    "title": ["A study of trees"],
                    "author": [{"given": "Grace", "family": "Hopper"}],
                    "publisher": "ACM",
                    "issued": {"date-parts": [[2019, 7, 2]]},
                    "DOI": "10.1145/xyz",
                    "URL": "https://doi.org/10.1145/xyz",
                    "abstract": "<jats:p>Tree abstract.</jats:p>",
                    "type": "journal-article",
                }
            ]
        }
    }
    captured = _patch_get(monkeypatch, FakeResponse(200, payload))
    sources = CrossrefProvider().search("trees", limit=3, timeout=2)
    assert captured["params"] == {"query": "trees", "rows": 3}
    source = sources[0]
    assert source.title == "A study of trees"
    assert source.authors == ("Grace Hopper",)
    assert source.institution == "ACM"
    assert source.publication_date == "2019-07-02"
    assert source.doi == "10.1145/xyz"
    assert source.abstract == "Tree abstract."
    assert source.peer_review_status == "published_unverified"


def test_crossref_posted_content_is_a_preprint(monkeypatch) -> None:
    payload = {"message": {"items": [{"title": ["Preprint"], "DOI": "10.1/p", "type": "posted-content"}]}}
    _patch_get(monkeypatch, FakeResponse(200, payload))
    source = CrossrefProvider().search("x", limit=1, timeout=1)[0]
    assert source.peer_review_status == "preprint"
    assert source.source_type == "preprint"


def test_crossref_non_json_is_a_provider_error(monkeypatch) -> None:
    _patch_get(monkeypatch, FakeResponse(200, ValueError("bad json")))
    with pytest.raises(ResearchProviderError):
        CrossrefProvider().search("x", limit=1, timeout=1)


# ---------------------------------------------------------------------------
# arXiv
# ---------------------------------------------------------------------------

ARXIV_XML = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2401.00001v1</id>
    <published>2024-01-02T00:00:00Z</published>
    <title>Ordering in trees</title>
    <summary>An abstract about tree ordering.</summary>
    <author><name>Alan Turing</name></author>
    <arxiv:doi>10.1000/arxiv.1</arxiv:doi>
  </entry>
</feed>"""


def test_arxiv_parses_an_entry(monkeypatch) -> None:
    captured = _patch_get(monkeypatch, FakeResponse(200, text=ARXIV_XML))
    sources = ArxivProvider().search("trees", limit=2, timeout=3)
    assert captured["params"] == {"search_query": "all:trees", "max_results": 2}
    source = sources[0]
    assert source.title == "Ordering in trees"
    assert source.authors == ("Alan Turing",)
    assert source.doi == ""
    assert source.published_version_doi == "10.1000/arxiv.1"
    assert source.source_type == "preprint"
    assert source.peer_review_status == "preprint"
    assert source.publication_date == "2024-01-02"


def test_arxiv_invalid_xml_is_a_provider_error(monkeypatch) -> None:
    _patch_get(monkeypatch, FakeResponse(200, text="<not-xml"))
    with pytest.raises(ResearchProviderError):
        ArxivProvider().search("x", limit=1, timeout=1)
