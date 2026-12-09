"""Unit tests for the per-section research digest."""

from __future__ import annotations

from dataclasses import replace

from _notes_data import blueprint, research
from studymate.notes.digest import build_digest
from studymate.notes.outline import build_outline


def test_digest_uses_only_existing_findings() -> None:
    topic = blueprint()
    result = research()
    outline = build_outline(topic)
    digests = build_digest(topic, result, outline)
    known = {finding.finding_id for finding in result.findings}
    for digest in digests.values():
        assert set(digest.finding_ids) <= known
        assert len(digest.finding_ids) == len(digest.statements)


def test_digest_statements_are_verbatim() -> None:
    topic = blueprint()
    result = research()
    outline = build_outline(topic)
    digests = build_digest(topic, result, outline)
    by_id = {finding.finding_id: finding.statement for finding in result.findings}
    for digest in digests.values():
        for finding_id, statement in zip(digest.finding_ids, digest.statements):
            assert statement == by_id[finding_id]


def test_digest_source_ids_come_from_findings() -> None:
    topic = blueprint()
    result = research()
    outline = build_outline(topic)
    digests = build_digest(topic, result, outline)
    finding_sources = {finding.finding_id: set(finding.source_ids) for finding in result.findings}
    for digest in digests.values():
        expected = set()
        for finding_id in digest.finding_ids:
            expected |= finding_sources[finding_id]
        assert set(digest.source_ids) == expected


def test_digest_without_findings_is_marked_limited() -> None:
    topic = blueprint()
    result = research()
    outline = build_outline(topic)
    digests = build_digest(topic, result, outline)
    limited = [digest for digest in digests.values() if digest.limited_coverage]
    for digest in limited:
        assert digest.finding_ids == ()


def test_digest_is_bounded() -> None:
    topic = blueprint()
    result = research()
    outline = build_outline(topic)
    digests = build_digest(topic, result, outline, max_findings=1)
    assert all(len(digest.finding_ids) <= 1 for digest in digests.values())
