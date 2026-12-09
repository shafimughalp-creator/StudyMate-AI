"""Subject configuration loader and validator."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from studymate.utils.paths import CONFIG_PATH

EXPECTED_SUBJECT_NAMES: tuple[str, ...] = (
    "Programming for AI",
    "Software Engineering",
    "Computer Assembly",
    "Professional Practices",
    "Civics and Economy",
    "Data Structures",
)

REQUIRED_SUBJECT_FIELDS: tuple[str, ...] = (
    "id",
    "name",
    "short_name",
    "order",
    "description",
    "default_topics",
)


class SubjectConfigError(ValueError):
    """Raised when the subject configuration is missing or invalid."""


@dataclass(frozen=True, slots=True)
class Subject:
    """A single supported StudyMate subject."""

    id: str
    name: str
    short_name: str
    order: int
    description: str
    default_topics: tuple[str, ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Subject":
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            short_name=str(data["short_name"]),
            order=int(data["order"]),
            description=str(data["description"]),
            default_topics=tuple(str(item) for item in data["default_topics"]),
        )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise SubjectConfigError(message)


def validate_subject_config(data: Any) -> list[Subject]:
    """Validate raw config data and return the six subjects in order."""
    _require(isinstance(data, dict), "Subject config must be a JSON object.")
    _require("subjects" in data, "Subject config must contain a 'subjects' key.")
    raw_subjects = data["subjects"]
    _require(isinstance(raw_subjects, list), "'subjects' must be a list.")
    _require(
        len(raw_subjects) == 6,
        f"Subject config must contain exactly 6 subjects; found {len(raw_subjects)}.",
    )

    seen_ids: set[str] = set()
    seen_names: set[str] = set()
    seen_orders: set[int] = set()
    subjects: list[Subject] = []

    for index, item in enumerate(raw_subjects, start=1):
        _require(isinstance(item, dict), f"Subject entry {index} must be an object.")
        missing = [field for field in REQUIRED_SUBJECT_FIELDS if field not in item]
        _require(
            not missing,
            f"Subject entry {index} is missing required fields: {missing}.",
        )

        subject_id = item["id"]
        name = item["name"]
        short_name = item["short_name"]
        order = item["order"]
        description = item["description"]
        default_topics = item["default_topics"]

        _require(isinstance(subject_id, str) and subject_id.strip(), f"Subject entry {index} has an invalid id.")
        _require(isinstance(name, str) and name.strip(), f"Subject entry {index} has an invalid name.")
        _require(isinstance(short_name, str) and short_name.strip(), f"Subject {name!r} has an invalid short_name.")
        _require(isinstance(order, int) and not isinstance(order, bool), f"Subject {name!r} has an invalid order.")
        _require(isinstance(description, str) and description.strip(), f"Subject {name!r} has an invalid description.")
        _require(isinstance(default_topics, list) and len(default_topics) > 0, f"Subject {name!r} must have at least one default topic.")
        _require(all(isinstance(topic, str) and topic.strip() for topic in default_topics), f"Subject {name!r} has an invalid default topic.")

        _require(subject_id not in seen_ids, f"Duplicate subject id: {subject_id!r}.")
        _require(name not in seen_names, f"Duplicate subject name: {name!r}.")
        _require(order not in seen_orders, f"Duplicate subject order: {order!r}.")
        seen_ids.add(subject_id)
        seen_names.add(name)
        seen_orders.add(order)
        subjects.append(Subject.from_dict(item))

    subjects.sort(key=lambda subject: subject.order)
    names = tuple(subject.name for subject in subjects)
    _require(
        names == EXPECTED_SUBJECT_NAMES,
        "Subject names must match the approved six-subject list exactly: "
        f"{list(EXPECTED_SUBJECT_NAMES)}. Found: {list(names)}.",
    )
    orders = [subject.order for subject in subjects]
    _require(orders == [1, 2, 3, 4, 5, 6], f"Subject orders must be 1-6 in order; found {orders}.")
    return subjects


@lru_cache(maxsize=4)
def load_subjects(config_path: str | Path | None = None) -> tuple[Subject, ...]:
    """Load and validate subjects from the canonical config file."""
    path = Path(config_path) if config_path is not None else CONFIG_PATH
    if not path.is_file():
        raise SubjectConfigError(f"Subject config file was not found: {path}")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SubjectConfigError(
            f"Subject config is not valid JSON: {path} (line {exc.lineno}, column {exc.colno})."
        ) from exc
    except OSError as exc:
        raise SubjectConfigError(f"Subject config could not be read: {path}.") from exc

    return tuple(validate_subject_config(data))


def get_subject_by_name(name: str, subjects: tuple[Subject, ...] | list[Subject]) -> Subject | None:
    """Return the subject with the given exact name, or None."""
    for subject in subjects:
        if subject.name == name:
            return subject
    return None


def get_subject_by_id(subject_id: str, subjects: tuple[Subject, ...] | list[Subject]) -> Subject | None:
    """Return the subject with the given id, or None."""
    for subject in subjects:
        if subject.id == subject_id:
            return subject
    return None


def subject_names(subjects: tuple[Subject, ...] | list[Subject]) -> list[str]:
    """Return subject names in configured order."""
    return [subject.name for subject in subjects]


def clear_subject_cache() -> None:
    """Clear the cached config (useful for tests)."""
    load_subjects.cache_clear()
