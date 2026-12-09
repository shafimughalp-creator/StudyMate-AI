"""Explainable, multi-dimensional relevance filtering for research sources.

A source qualifies only when it shows *topic-specific* evidence: a phrase from
the student topic, the interpreted topic, or a core-concept name; or agreement
with at least two distinct blueprint concepts. Generic vocabulary overlap
("array", "analysis", "structure", "method") alone never qualifies.

Dimensions recorded for every source: topic alignment, concept alignment,
objective alignment, technical alignment, and evidence availability.

The heuristic never filters by age: older foundational sources are not
penalised.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.research.models import ResearchSource

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")

STOPWORDS: frozenset[str] = frozenset(
    """
    the and for with that this from into their they them its then than when where which while
    what how why who whose are was were will would can could should may might must not
    but also such using use used uses between through during before after above below
    more most less least other others each every both any all some few many much very
    only own same so too just about over under again further once here there
    explain describe understand identify apply analyze evaluate introduction
    basic basics fundamentals fundamental concepts concept topic topics study learning
    student students academic scope structure structures
    """.split()
)

_RAW_GENERIC_PHRASE_WORDS: frozenset[str] = frozenset(
    {
        "analysis",
        "method",
        "technique",
        "approach",
        "system",
        "data",
        "structure",
        "implementation",
        "practical",
        "application",
        "model",
        "framework",
        "algorithm",
        "theory",
        "introduction",
        "overview",
        "basic",
        "general",
        "other",
        "extend",
        "operation",
        "cost",
        "process",
        "result",
        "study",
    }
)

_SUFFIXES: tuple[str, ...] = (
    "ization",
    "isation",
    "izing",
    "ising",
    "ized",
    "ised",
    "ation",
    "ating",
    "ated",
    "ing",
    "ed",
)


def _stem(token: str) -> str:
    """Light suffix normalization so 'amortized'/'amortization' match."""
    if len(token) <= 4:
        return token
    if token.endswith("s") and not token.endswith(("ss", "us", "is")):
        token = token[:-1]
    for suffix in _SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)]
    return token


_GENERIC_PHRASE_TERMS: frozenset[str] = frozenset(_stem(word) for word in _RAW_GENERIC_PHRASE_WORDS)


def _token_sequence(text: str) -> list[str]:
    return [
        _stem(token)
        for token in _TOKEN_PATTERN.findall(str(text).casefold())
        if len(token) >= 3 and token not in STOPWORDS
    ]


def terms(text: str, *, min_length: int = 3) -> set[str]:
    """Lowercase content terms (stopwords and short tokens removed)."""
    return {
        token
        for token in _TOKEN_PATTERN.findall(str(text).casefold())
        if len(token) >= min_length and token not in STOPWORDS
    }


def _bigrams(tokens: list[str]) -> set[tuple[str, str]]:
    return {(first, second) for first, second in zip(tokens, tokens[1:])}


@dataclass(frozen=True, slots=True)
class ConceptProfile:
    name_terms: frozenset[str]
    expansion_terms: frozenset[str]


@dataclass(frozen=True, slots=True)
class RelevanceIndex:
    term_weights: dict[str, int]
    strong_bigrams: frozenset[tuple[str, str]]
    weak_bigrams: frozenset[tuple[str, str]]
    concepts: dict[str, ConceptProfile]
    objective_terms: dict[str, frozenset[str]]
    technical_terms: frozenset[str]


def _keep_bigram(bigram: tuple[str, str]) -> bool:
    return not all(token in _GENERIC_PHRASE_TERMS for token in bigram)


def _phrase_bigrams(text: str) -> set[tuple[str, str]]:
    return {bigram for bigram in _bigrams(_token_sequence(text)) if _keep_bigram(bigram)}


def build_relevance_index(blueprint: TopicAnalysis) -> RelevanceIndex:
    """Build weighted terms, phrase sets, concept terms, and objective terms."""
    weights: dict[str, int] = {}

    def add(text: str, weight: int) -> None:
        for term in terms(text):
            weights[term] = max(weights.get(term, 0), weight)

    add(blueprint.original_topic, 3)
    add(blueprint.interpreted_topic, 3)
    add(blueprint.topic_summary, 1)
    add(blueprint.academic_scope, 1)
    add(blueprint.subject, 1)
    for objective in blueprint.learning_objectives:
        add(objective, 1)
    for concept in blueprint.core_concepts:
        add(concept.name, 3)
        add(concept.description, 1)
    for subtopic in blueprint.subtopics:
        add(subtopic.title, 2)
        add(subtopic.description, 1)

    strong: set[tuple[str, str]] = set()
    strong |= _phrase_bigrams(blueprint.original_topic)
    strong |= _phrase_bigrams(blueprint.interpreted_topic)
    weak: set[tuple[str, str]] = set()
    for concept in blueprint.core_concepts:
        strong |= _phrase_bigrams(concept.name)
    for subtopic in blueprint.subtopics:
        weak |= _phrase_bigrams(subtopic.title)

    concept_name_terms: dict[str, frozenset[str]] = {}
    for concept in blueprint.core_concepts:
        concept_name_terms[concept.name] = frozenset(terms(concept.name))
    for subtopic in blueprint.subtopics:
        concept_name_terms[subtopic.title] = frozenset(terms(subtopic.title))

    objective_map: dict[str, frozenset[str]] = {
        objective: frozenset(terms(objective)) for objective in blueprint.learning_objectives
    }

    technical: set[str] = set()
    technical |= terms(" ".join(blueprint.technical_content.mathematical))
    technical |= terms(" ".join(blueprint.technical_content.algorithmic))
    technical |= terms(" ".join(blueprint.technical_content.programming))

    # Context-sensitive concept expansion: only terms that the blueprint itself
    # associates with the concept (its description, related objectives, matching
    # subtopics). Terms that belong to ANY concept name are excluded so evidence
    # cannot leak from one concept to another.
    all_name_terms: set[str] = set()
    for name_terms in concept_name_terms.values():
        all_name_terms |= name_terms
    all_name_stems = {_stem(term) for term in all_name_terms}

    concepts: dict[str, ConceptProfile] = {}
    for concept in blueprint.core_concepts:
        base = concept_name_terms[concept.name]
        expanded: set[str] = set(terms(concept.description))
        for objective, objective_terms in objective_map.items():
            if objective_terms & base:
                expanded |= objective_terms
        for subtopic in blueprint.subtopics:
            subtopic_terms = terms(subtopic.title) | terms(subtopic.description)
            if subtopic_terms & base:
                expanded |= subtopic_terms
        expanded = {
            term
            for term in expanded
            if term not in _GENERIC_PHRASE_TERMS and _stem(term) not in all_name_stems
        }
        concepts[concept.name] = ConceptProfile(
            name_terms=base, expansion_terms=frozenset(expanded)
        )
    for subtopic in blueprint.subtopics:
        base = concept_name_terms[subtopic.title]
        expanded = {
            term
            for term in set(terms(subtopic.description)) - set(_GENERIC_PHRASE_TERMS)
            if _stem(term) not in all_name_stems
        }
        concepts[subtopic.title] = ConceptProfile(name_terms=base, expansion_terms=frozenset(expanded))

    return RelevanceIndex(
        term_weights=weights,
        strong_bigrams=frozenset(strong),
        weak_bigrams=frozenset(weak),
        concepts=concepts,
        objective_terms=objective_map,
        technical_terms=frozenset(technical),
    )


@dataclass(frozen=True, slots=True)
class RelevanceAssessment:
    score: int
    matched_terms: tuple[str, ...]
    matched_phrases: tuple[str, ...]
    matched_concepts: tuple[str, ...]
    objectives_addressed: tuple[str, ...]
    concept_support: dict[str, int]
    dimensions: dict[str, int]
    kept: bool
    reason: str
    limitations: tuple[str, ...] = ()


def assess_relevance(source: ResearchSource, index: RelevanceIndex) -> RelevanceAssessment:
    source_text = f"{source.title} {source.abstract}"
    source_terms = terms(source_text)
    matched_terms = tuple(sorted(source_terms & set(index.term_weights)))
    score = sum(index.term_weights[term] for term in matched_terms)

    source_bigrams = _bigrams(_token_sequence(source_text))
    strong_matches = tuple(sorted(f"{a} {b}" for a, b in source_bigrams & set(index.strong_bigrams)))
    weak_matches = tuple(sorted(f"{a} {b}" for a, b in source_bigrams & set(index.weak_bigrams)))
    matched_phrases = tuple(sorted(set(strong_matches) | set(weak_matches)))

    concept_support: dict[str, int] = {}
    expansion_supported = 0
    for name, profile in index.concepts.items():
        name_hits = source_terms & profile.name_terms
        expansion_hits = (source_terms & profile.expansion_terms) - profile.name_terms
        if len(expansion_hits) >= 2 and name_hits:
            expansion_supported += 1
        if len(profile.name_terms) == 1 and name_hits:
            concept_support[name] = 2 + min(len(expansion_hits), 3)
        elif len(name_hits) >= 2:
            concept_support[name] = 2 * len(name_hits) + min(len(expansion_hits), 3)
        elif len(name_hits) >= 1 and len(expansion_hits) >= 2:
            concept_support[name] = 2 + min(len(expansion_hits), 3)

    matched_concepts = tuple(
        sorted(concept_support, key=lambda name: (-concept_support[name], name))
    )
    objectives_addressed = tuple(
        objective
        for objective, objective_terms in index.objective_terms.items()
        if len(source_terms & objective_terms) >= 2
    )

    dimensions = {
        "topic_alignment": len(strong_matches),
        "concept_alignment": len(matched_concepts),
        "objective_alignment": len(objectives_addressed),
        "technical_alignment": len(source_terms & index.technical_terms),
        "expansion_alignment": expansion_supported,
        "evidence_available": 1 if source.abstract else 0,
    }

    core = bool(strong_matches) or len(matched_concepts) >= 1
    corroborated = (
        len(strong_matches) >= 2
        or len(matched_concepts) >= 2
        or dimensions["technical_alignment"] >= 1
        or expansion_supported >= 1
    )
    kept = core and corroborated

    limitations: list[str] = [
        "Lexical and concept-expansion assessment only; true semantic understanding is not claimed.",
    ]
    if not source.abstract:
        limitations.append("No abstract was available, so relevance rests on the title alone.")

    if strong_matches and corroborated:
        reason = f"Matched topic/concept phrase(s): {', '.join(strong_matches)}."
    elif len(matched_concepts) >= 2 and corroborated:
        reason = f"Matched multiple blueprint concepts: {', '.join(matched_concepts)}."
    elif kept:
        reason = (
            f"Matched {', '.join(matched_concepts) or ', '.join(strong_matches)} with "
            "blueprint-derived expansion or technical evidence."
        )
    elif core:
        reason = (
            "A single blueprint signal matched, but no second phrase, concept, technical "
            "term, or blueprint-derived expansion term corroborated it; filtered as "
            "uncorroborated."
        )
    elif matched_terms:
        reason = f"Only generic term matches ({', '.join(matched_terms)}); filtered as low relevance."
    else:
        reason = "No blueprint terms matched."

    return RelevanceAssessment(
        score=score,
        matched_terms=matched_terms,
        matched_phrases=matched_phrases,
        matched_concepts=matched_concepts,
        objectives_addressed=objectives_addressed,
        concept_support=concept_support,
        dimensions=dimensions,
        kept=kept,
        reason=reason,
        limitations=tuple(limitations),
    )


def filter_sources(
    sources: tuple[ResearchSource, ...],
    blueprint: TopicAnalysis,
) -> tuple[tuple[ResearchSource, ...], tuple[ResearchSource, ...], dict[str, RelevanceAssessment]]:
    """Return (kept, rejected, assessment-by-source-id), preserving order."""
    index = build_relevance_index(blueprint)
    assessments: dict[str, RelevanceAssessment] = {}
    kept: list[ResearchSource] = []
    rejected: list[ResearchSource] = []
    for source in sources:
        assessment = assess_relevance(source, index)
        assessments[source.source_id] = assessment
        (kept if assessment.kept else rejected).append(source)
    return tuple(kept), tuple(rejected), assessments
