"""Strict parser tests for Phase 3 topic analysis output."""

from __future__ import annotations

import json

import pytest

from studymate.analysis.errors import TopicAnalysisParseError
from studymate.analysis.parser import parse_topic_analysis_json


def test_valid_object_parses() -> None:
    assert parse_topic_analysis_json('{"scope_status": "in_scope"}') == {
        "scope_status": "in_scope"
    }


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "   \n\t ",
        None,
        123,
        ["not", "an", "object"],
    ],
)
def test_empty_or_non_object_inputs_are_rejected(payload) -> None:
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json(payload)


def test_markdown_fenced_json_is_rejected() -> None:
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json('```json\n{"a": 1}\n```')


def test_prose_around_json_is_rejected() -> None:
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json('Here is the analysis: {"a": 1}')


def test_invalid_json_is_rejected() -> None:
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json('{"a": 1,,}')


def test_top_level_array_is_rejected() -> None:
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json("[1, 2, 3]")


def test_top_level_scalar_is_rejected() -> None:
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json('"just a string"')


def test_nan_and_infinity_are_rejected() -> None:
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json('{"value": NaN}')
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json('{"value": Infinity}')


def test_truncated_json_is_rejected() -> None:
    with pytest.raises(TopicAnalysisParseError):
        parse_topic_analysis_json('{"scope_status": "in_scope", "topic_summary": "cut')


def test_parse_error_has_a_safe_user_message() -> None:
    with pytest.raises(TopicAnalysisParseError) as excinfo:
        parse_topic_analysis_json("not json")
    assert "AI returned an unreadable analysis" in excinfo.value.user_message
    # Raw model output must never leak into the user message.
    assert "not json" not in excinfo.value.user_message


def test_valid_multiline_object_parses() -> None:
    payload = {"scope_status": "ambiguous", "notes": "line one\nline two"}
    assert parse_topic_analysis_json(json.dumps(payload)) == payload
