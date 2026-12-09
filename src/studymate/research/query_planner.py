"""Research query planning from a Phase 3 blueprint."""

from __future__ import annotations

from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis


@dataclass(frozen=True, slots=True)
class ResearchQuery:
    text: str
    blueprint_ref: str
    kind: str  # "topic" | "core_concept" | "subtopic"


def plan_queries(blueprint: TopicAnalysis, *, max_queries: int = 3) -> tuple[ResearchQuery, ...]:
    """Build a bounded, de-duplicated query set from the blueprint.

    The topic query comes first, then core concepts, then subtopics. No topic
    whitelist is used: the blueprint's own text drives every query.
    """
    if max_queries <= 0:
        return ()

    candidates: list[ResearchQuery] = [
        ResearchQuery(text=blueprint.original_topic, blueprint_ref="Topic scope", kind="topic")
    ]
    for concept in blueprint.core_concepts:
        candidates.append(
            ResearchQuery(
                text=f"{blueprint.original_topic} {concept.name}",
                blueprint_ref=concept.name,
                kind="core_concept",
            )
        )
    for subtopic in blueprint.subtopics:
        candidates.append(
            ResearchQuery(
                text=f"{blueprint.original_topic} {subtopic.title}",
                blueprint_ref=subtopic.title,
                kind="subtopic",
            )
        )

    queries: list[ResearchQuery] = []
    seen: set[str] = set()
    for query in candidates:
        key = " ".join(query.text.casefold().split())
        if key in seen or not key:
            continue
        seen.add(key)
        queries.append(query)
        if len(queries) >= max_queries:
            break
    return tuple(queries)
