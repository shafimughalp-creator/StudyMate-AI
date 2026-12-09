"""Strict JSON Schema tests for Phase 3 structured output."""

from __future__ import annotations

from typing import Any

from studymate.analysis.schema import (
    RESPONSE_FORMAT_NAME,
    TOPIC_ANALYSIS_FIELDS,
    build_response_format,
    build_topic_analysis_schema,
)
from studymate.config.subjects import EXPECTED_SUBJECT_NAMES


def _walk_objects(node: Any):
    if isinstance(node, dict):
        if node.get("type") == "object":
            yield node
        for value in node.values():
            yield from _walk_objects(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_objects(item)


def test_response_format_is_the_approved_wrapper() -> None:
    wrapper = build_response_format()
    assert set(wrapper) == {"type", "json_schema"}
    assert wrapper["type"] == "json_schema"
    assert wrapper["json_schema"]["name"] == RESPONSE_FORMAT_NAME == "topic_analysis"
    assert wrapper["json_schema"]["strict"] is True
    assert wrapper["json_schema"]["schema"] == build_topic_analysis_schema()


def test_schema_root_declares_all_required_fields() -> None:
    schema = build_topic_analysis_schema()
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert tuple(schema["required"]) == TOPIC_ANALYSIS_FIELDS
    assert set(schema["properties"]) == set(TOPIC_ANALYSIS_FIELDS)


def test_every_nested_object_is_strict() -> None:
    objects = list(_walk_objects(build_topic_analysis_schema()))
    assert len(objects) > 1
    for obj in objects:
        assert obj.get("additionalProperties") is False
        assert set(obj["required"]) == set(obj["properties"])


def test_enums_match_approved_values() -> None:
    schema = build_topic_analysis_schema()
    props = schema["properties"]
    assert props["subject"]["enum"] == list(EXPECTED_SUBJECT_NAMES)
    assert props["scope_status"]["enum"] == ["in_scope", "ambiguous", "out_of_scope"]
    assert props["academic_depth"]["properties"]["level"]["enum"] == [
        "foundational",
        "intermediate",
        "advanced",
    ]
    assert props["schema_version"]["enum"] == ["1.0.0"]


def test_non_streaming_is_not_part_of_the_schema_wrapper() -> None:
    # The provider controls stream=False; the wrapper must contain only the contract.
    wrapper = build_response_format()
    assert "stream" not in wrapper
    assert "model" not in wrapper
