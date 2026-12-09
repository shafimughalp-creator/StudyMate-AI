"""Unit tests for research query planning."""

from __future__ import annotations

from _research_data import blueprint
from studymate.research.query_planner import plan_queries


def test_first_query_is_the_student_topic() -> None:
    queries = plan_queries(blueprint())
    assert queries[0].text == blueprint().original_topic
    assert queries[0].kind == "topic"
    assert queries[0].blueprint_ref == "Topic scope"


def test_query_count_is_bounded() -> None:
    assert len(plan_queries(blueprint(), max_queries=1)) == 1
    assert len(plan_queries(blueprint(), max_queries=2)) == 2
    assert plan_queries(blueprint(), max_queries=0) == ()


def test_core_concepts_are_planned_before_subtopics() -> None:
    queries = plan_queries(blueprint(), max_queries=3)
    kinds = [query.kind for query in queries]
    assert kinds[0] == "topic"
    assert kinds.count("core_concept") >= 1
    first_subtopic = kinds.index("subtopic") if "subtopic" in kinds else len(kinds)
    assert all(kind != "subtopic" for kind in kinds[:first_subtopic])


def test_queries_are_deduplicated() -> None:
    texts = [query.text.casefold() for query in plan_queries(blueprint(), max_queries=10)]
    assert len(texts) == len(set(texts))


def test_queries_carry_blueprint_references() -> None:
    for query in plan_queries(blueprint()):
        assert query.blueprint_ref
        assert query.text
