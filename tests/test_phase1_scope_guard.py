"""Unit tests for the Phase 1 scope guard."""

from __future__ import annotations

from studymate.config.subjects import load_subjects
from studymate.validation.scope_guard import (
    MAX_TOPIC_LENGTH,
    normalize_topic,
    validate_study_request,
    validate_subject_selection,
    validate_topic,
)


SUBJECTS = load_subjects()


def test_accepts_all_six_approved_subjects() -> None:
    for subject in SUBJECTS:
        result = validate_subject_selection(subject.name, SUBJECTS)
        assert result.ok is True
        assert result.subject.name == subject.name


def test_rejects_unknown_subject() -> None:
    result = validate_subject_selection("Mathematics", SUBJECTS)
    assert result.ok is False
    assert result.field == "subject"


def test_rejects_missing_or_invalid_subject_type() -> None:
    assert validate_subject_selection("", SUBJECTS).ok is False
    assert validate_subject_selection("   ", SUBJECTS).ok is False
    assert validate_subject_selection(None, SUBJECTS).ok is False
    assert validate_subject_selection(123, SUBJECTS).ok is False


def test_rejects_empty_and_whitespace_topic() -> None:
    assert validate_topic("").ok is False
    assert validate_topic("   ").ok is False
    assert validate_topic("\n\t").ok is False
    assert validate_topic(None).ok is False


def test_accepts_previously_unseen_relevant_topics() -> None:
    # No topic whitelist: unseen but properly entered topics must be accepted.
    cases = [
        ("Data Structures", "Red-Black Tree"),
        ("Data Structures", "B-Tree"),
        ("Programming for AI", "Neural Networks"),
        ("Software Engineering", "Software Testing"),
        ("Computer Assembly", "CPU Architecture"),
        ("Professional Practices", "Conflict Resolution in Teams"),
        ("Civics and Economy", "Inflation"),
    ]
    for subject_name, topic in cases:
        result = validate_study_request(subject_name, topic, SUBJECTS)
        assert result.ok is True, (subject_name, topic, result.message)
        assert result.normalized_topic == topic
        assert result.subject.name == subject_name


def test_normalizes_topic_whitespace() -> None:
    result = validate_study_request("Data Structures", "  Binary Search Tree  ", SUBJECTS)
    assert result.ok is True
    assert result.normalized_topic == "Binary Search Tree"


def test_rejects_too_long_topic() -> None:
    long_topic = "A" * (MAX_TOPIC_LENGTH + 1)
    result = validate_topic(long_topic)
    assert result.ok is False
    assert result.field == "topic"
    assert "200" in (result.message or "")


def test_accepts_topic_at_limit() -> None:
    topic = "B" * MAX_TOPIC_LENGTH
    result = validate_topic(topic)
    assert result.ok is True
    assert result.normalized_topic == topic


def test_invalid_topic_type_is_handled_safely() -> None:
    result = validate_topic(12345)
    assert result.ok is True
    assert result.normalized_topic == "12345"


def test_subject_change_still_validates_subject() -> None:
    ok = validate_study_request("Data Structures", "Graphs", SUBJECTS)
    assert ok.ok is True
    bad = validate_study_request("History", "Graphs", SUBJECTS)
    assert bad.ok is False
    assert bad.field == "subject"
