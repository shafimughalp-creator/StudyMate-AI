"""Deterministic evidence and finding extraction from retrieved content.

Evidence comes from reviewed full text when available, otherwise from the
abstract. Every statement is a verbatim retrieved sentence, and each evidence
item records whether it came from the abstract or from a named full-text
section. No AI synthesis is used, so nothing is invented.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.research.models import EvidenceExcerpt, ResearchFinding, ResearchSource, make_finding_id
from studymate.research.relevance import terms

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
MIN_SENTENCE_CHARS = 40
MAX_STATEMENT_CHARS = 400
MAX_FINDINGS_PER_ABSTRACT = 2
MAX_FINDINGS_PER_FULL_TEXT = 3
MAX_FINDINGS_PER_REF = 3


@dataclass(frozen=True, slots=True)
class BlueprintRef:
    name: str
    kind: str
    term_set: frozenset[str]


def blueprint_refs(blueprint: TopicAnalysis) -> tuple[BlueprintRef, ...]:
    """Blueprint anchors that research findings can attach to."""
    refs: list[BlueprintRef] = [
        BlueprintRef(
            "Topic scope",
            "topic",
            frozenset(terms(f"{blueprint.original_topic} {blueprint.topic_summary}")),
        )
    ]
    for concept in blueprint.core_concepts:
        refs.append(
            BlueprintRef(
                concept.name,
                "core_concept",
                frozenset(terms(f"{concept.name} {concept.description}")),
            )
        )
    for subtopic in blueprint.subtopics:
        refs.append(
            BlueprintRef(
                subtopic.title,
                "subtopic",
                frozenset(terms(f"{subtopic.title} {subtopic.description}")),
            )
        )
    return tuple(refs)


def split_sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_SPLIT.split(str(text)) if part.strip()]


def _evidence_units(source: ResearchSource) -> list[tuple[str, str]]:
    """Return (location, sentence) pairs: full text when reviewed, else abstract."""
    units: list[tuple[str, str]] = []
    if source.has_full_text:
        prefix = f"full_text_{source.full_text_format or 'html'}"
        for section in source.full_text_sections:
            for sentence in split_sentences(section.text):
                if len(sentence) >= MIN_SENTENCE_CHARS:
                    units.append((f"{prefix}: {section.heading}", sentence))
        if units:
            return units
    for sentence in split_sentences(source.abstract):
        if len(sentence) >= MIN_SENTENCE_CHARS:
            units.append(("abstract", sentence))
    return units


def extract_findings(
    sources: tuple[ResearchSource, ...],
    blueprint: TopicAnalysis,
) -> tuple[ResearchFinding, ...]:
    """Extract attributed findings from verbatim retrieved sentences.

    Each sentence of a source supports at most one blueprint reference (its
    best match), preventing the same statement from being duplicated under
    several concepts.
    """
    refs = blueprint_refs(blueprint)
    grouped: dict[tuple[str, str], dict] = {}
    per_ref_count: dict[str, int] = {}

    for source in sources:
        units = _evidence_units(source)
        if not units:
            continue
        cap = MAX_FINDINGS_PER_FULL_TEXT if source.has_full_text else MAX_FINDINGS_PER_ABSTRACT

        candidates: list[tuple[int, str, str, int]] = []
        for ref in refs:
            required = 1 if len(ref.term_set) <= 3 else 2
            for position, (_location, sentence) in enumerate(units):
                shared = len(terms(sentence) & ref.term_set)
                if shared >= required:
                    candidates.append((shared, ref.name, ref.kind, position))
        candidates.sort(key=lambda item: (-item[0], item[1], item[3]))

        used_positions: set[int] = set()
        emitted = 0
        for _shared, ref_name, ref_kind, position in candidates:
            if emitted >= cap:
                break
            if position in used_positions:
                continue
            if per_ref_count.get(ref_name, 0) >= MAX_FINDINGS_PER_REF:
                continue
            used_positions.add(position)
            location, sentence = units[position]
            statement = sentence[:MAX_STATEMENT_CHARS]
            key = (ref_name, " ".join(statement.casefold().split())[:160])
            entry = grouped.setdefault(
                key,
                {
                    "statement": statement,
                    "ref": ref_name,
                    "kind": ref_kind,
                    "source_ids": [],
                    "evidence": [],
                },
            )
            if source.source_id not in entry["source_ids"]:
                entry["source_ids"].append(source.source_id)
                entry["evidence"].append(
                    EvidenceExcerpt(
                        source_id=source.source_id,
                        excerpt=statement,
                        location=location,
                        direct_quote=True,
                    )
                )
            per_ref_count[ref_name] = per_ref_count.get(ref_name, 0) + 1
            emitted += 1

    return tuple(
        ResearchFinding(
            finding_id=make_finding_id(entry["statement"], entry["ref"]),
            statement=entry["statement"],
            blueprint_ref=entry["ref"],
            blueprint_ref_kind=entry["kind"],
            source_ids=tuple(entry["source_ids"]),
            support_status="directly_supported",
            evidence=tuple(entry["evidence"]),
        )
        for entry in grouped.values()
    )
