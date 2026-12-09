"""Validation tests for Phase 3 topic analysis output."""

from __future__ import annotations

import copy

import pytest

from _phase3_data import SUBJECT, TOPIC, valid_ambiguous_payload, valid_in_scope_payload, valid_out_of_scope_payload
from studymate.analysis.errors import TopicAnalysisValidationError
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.subjects import get_subject_by_name, load_subjects

SUBJECTS = load_subjects()
DS = get_subject_by_name(SUBJECT, SUBJECTS)
assert DS is not None


def _validate(payload: object, *, subject=DS, topic: str = TOPIC):
    return validate_topic_analysis(payload, subject=subject, original_topic=topic)


def _expect_invalid(payload: object, *, subject=DS) -> None:
    with pytest.raises(TopicAnalysisValidationError):
        _validate(payload, subject=subject)


def test_valid_in_scope_payload_is_accepted() -> None:
    analysis = _validate(valid_in_scope_payload())
    assert analysis.scope_status == "in_scope"
    assert analysis.subject == SUBJECT
    assert analysis.learning_objectives
    assert analysis.core_concepts[0].name == "Ordering invariant"
    assert analysis.academic_depth is not None
    assert analysis.academic_depth.level == "intermediate"


def test_original_topic_is_always_taken_from_student_input() -> None:
    payload = valid_in_scope_payload()
    payload["original_topic"] = "A different topic the model invented"
    analysis = _validate(payload, topic="  The real student topic  ")
    assert analysis.original_topic == "The real student topic"


def test_subject_mismatch_is_rejected() -> None:
    payload = valid_in_scope_payload(subject="Civics and Economy")
    _expect_invalid(payload)


def test_missing_required_field_is_rejected() -> None:
    payload = valid_in_scope_payload()
    del payload["topic_summary"]
    _expect_invalid(payload)


def test_unexpected_top_level_field_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["extra_field"] = "unexpected"
    _expect_invalid(payload)


def test_unexpected_nested_field_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["core_concepts"][0]["extra"] = "unexpected"
    _expect_invalid(payload)


def test_invalid_scope_status_enum_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["scope_status"] = "probably_relevant"
    _expect_invalid(payload)


def test_invalid_depth_level_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["academic_depth"]["level"] = "expert"
    _expect_invalid(payload)


def test_wrong_field_type_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["learning_objectives"] = "not a list"
    _expect_invalid(payload)


def test_non_boolean_ambiguity_flag_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["ambiguity"]["is_ambiguous"] = "false"
    _expect_invalid(payload)


def test_placeholder_in_required_narrative_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["topic_summary"] = "N/A"
    _expect_invalid(payload)


def test_duplicate_core_concepts_are_rejected_after_normalisation() -> None:
    payload = valid_in_scope_payload()
    payload["core_concepts"][1]["name"] = "  ORDERING   Invariant "
    _expect_invalid(payload)


def test_duplicate_learning_steps_are_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["learning_sequence"][1]["concept"] = "node structure"
    _expect_invalid(payload)


def test_list_bounds_are_enforced() -> None:
    payload = valid_in_scope_payload()
    payload["boundaries"] = [f"Boundary {index}" for index in range(13)]
    _expect_invalid(payload)


def test_string_length_bounds_are_enforced() -> None:
    payload = valid_in_scope_payload()
    payload["topic_summary"] = "x" * 2001
    _expect_invalid(payload)


def test_ambiguous_without_ambiguity_record_is_rejected() -> None:
    payload = valid_ambiguous_payload()
    payload["ambiguity"]["is_ambiguous"] = False
    _expect_invalid(payload, subject=get_subject_by_name("Programming for AI", SUBJECTS))


def test_ambiguous_without_notes_is_rejected() -> None:
    payload = valid_ambiguous_payload()
    payload["ambiguity"]["notes"] = ""
    _expect_invalid(payload, subject=get_subject_by_name("Programming for AI", SUBJECTS))


def test_ambiguous_with_blueprint_content_is_rejected() -> None:
    payload = valid_ambiguous_payload()
    payload["learning_objectives"] = ["A definitive objective"]
    _expect_invalid(payload, subject=get_subject_by_name("Programming for AI", SUBJECTS))


def test_out_of_scope_with_fabricated_blueprint_is_rejected() -> None:
    payload = valid_out_of_scope_payload()
    payload["core_concepts"] = copy.deepcopy(valid_in_scope_payload()["core_concepts"])
    _expect_invalid(payload)


def test_in_scope_without_objectives_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["learning_objectives"] = []
    _expect_invalid(payload)


def test_in_scope_without_boundaries_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["boundaries"] = []
    _expect_invalid(payload)


def test_in_scope_marked_ambiguous_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["ambiguity"]["is_ambiguous"] = True
    _expect_invalid(payload)


def test_valid_ambiguous_payload_is_accepted() -> None:
    analysis = _validate(
        valid_ambiguous_payload(),
        subject=get_subject_by_name("Programming for AI", SUBJECTS),
    )
    assert analysis.is_ambiguous is True
    assert analysis.ambiguity.is_ambiguous is True
    assert analysis.ambiguity.alternative_interpretations
    assert analysis.learning_sequence == ()


def test_valid_out_of_scope_payload_is_accepted() -> None:
    analysis = _validate(valid_out_of_scope_payload())
    assert analysis.is_out_of_scope is True
    assert analysis.core_concepts == ()
    assert analysis.learning_sequence == ()


def test_examples_may_share_a_kind_when_descriptions_differ() -> None:
    payload = valid_in_scope_payload()
    payload["relevant_examples"] = [
        {"kind": "Example", "description": "Insert keys 8, 3, 10 into an empty BST."},
        {"kind": "Example", "description": "Search for 3 and observe the left branch."},
    ]
    analysis = _validate(payload)
    assert len(analysis.relevant_examples) == 2


def test_duplicate_example_descriptions_are_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["relevant_examples"] = [
        {"kind": "Example", "description": "Insert keys 8, 3, 10."},
        {"kind": "Code", "description": "  insert KEYS 8, 3, 10.  "},
    ]
    _expect_invalid(payload)


def test_wrong_schema_version_is_rejected() -> None:
    payload = valid_in_scope_payload()
    payload["schema_version"] = "2.0.0"
    _expect_invalid(payload)


def test_too_many_alternative_interpretations_are_rejected() -> None:
    payload = valid_ambiguous_payload()
    payload["ambiguity"]["alternative_interpretations"] = ["a", "b", "c", "d"]
    _expect_invalid(payload, subject=get_subject_by_name("Programming for AI", SUBJECTS))


@pytest.mark.parametrize(
    "subject_name",
    [
        "Programming for AI",
        "Software Engineering",
        "Computer Assembly",
        "Professional Practices",
        "Civics and Economy",
        "Data Structures",
    ],
)
def test_all_six_subjects_validate_offline(subject_name: str) -> None:
    subject = get_subject_by_name(subject_name, SUBJECTS)
    assert subject is not None
    topic = f"Foundational topic in {subject_name}"
    analysis = validate_topic_analysis(
        valid_in_scope_payload(subject=subject_name, topic=topic),
        subject=subject,
        original_topic=topic,
    )
    assert analysis.subject == subject_name
    assert analysis.original_topic == topic
