"""Unit tests for the Phase 1 subject configuration loader."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from studymate.config.subjects import (
    EXPECTED_SUBJECT_NAMES,
    SubjectConfigError,
    clear_subject_cache,
    get_subject_by_id,
    get_subject_by_name,
    load_subjects,
    subject_names,
    validate_subject_config,
)


def _write_config(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _valid_data() -> dict:
    return json.loads((Path(__file__).resolve().parents[1] / "config" / "subjects.json").read_text(encoding="utf-8"))


def test_loads_real_config() -> None:
    clear_subject_cache()
    subjects = load_subjects()
    assert len(subjects) == 6
    assert subject_names(subjects) == list(EXPECTED_SUBJECT_NAMES)


def test_finds_subject_by_name_and_id() -> None:
    subjects = load_subjects()
    assert get_subject_by_name("Data Structures", subjects).id == "data_structures"
    assert get_subject_by_id("software_engineering", subjects).name == "Software Engineering"
    assert get_subject_by_name("Unknown", subjects) is None
    assert get_subject_by_id("unknown", subjects) is None


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(SubjectConfigError, match="not found"):
        load_subjects(tmp_path / "missing.json")


def test_invalid_json_raises(tmp_path: Path) -> None:
    path = tmp_path / "subjects.json"
    path.write_text("{bad", encoding="utf-8")
    with pytest.raises(SubjectConfigError, match="not valid JSON"):
        load_subjects(path)


def test_wrong_count_raises(tmp_path: Path) -> None:
    data = _valid_data()
    data["subjects"] = data["subjects"][:5]
    with pytest.raises(SubjectConfigError, match="exactly 6"):
        load_subjects(_write_config(tmp_path / "subjects.json", data))


def test_duplicate_name_raises() -> None:
    data = _valid_data()
    data["subjects"][1]["name"] = data["subjects"][0]["name"]
    with pytest.raises(SubjectConfigError, match="Duplicate subject name"):
        validate_subject_config(data)


def test_duplicate_id_raises() -> None:
    data = _valid_data()
    data["subjects"][2]["id"] = data["subjects"][0]["id"]
    with pytest.raises(SubjectConfigError, match="Duplicate subject id"):
        validate_subject_config(data)


def test_wrong_names_raises() -> None:
    data = _valid_data()
    data["subjects"][0]["name"] = "Mathematics"
    data["subjects"][0]["id"] = "mathematics"
    with pytest.raises(SubjectConfigError, match="approved six-subject list"):
        validate_subject_config(data)


def test_missing_field_raises() -> None:
    data = _valid_data()
    del data["subjects"][3]["description"]
    with pytest.raises(SubjectConfigError, match="missing required fields"):
        validate_subject_config(data)


def test_invalid_schema_type_raises() -> None:
    with pytest.raises(SubjectConfigError, match="JSON object"):
        validate_subject_config([])
