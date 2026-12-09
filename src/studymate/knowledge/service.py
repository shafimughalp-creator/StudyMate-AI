"""Load and validate Phase 7 Stage 2B knowledge maps."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from studymate.config.subjects import load_subjects
from studymate.knowledge.models import (
    EVIDENCE_STATUSES,
    RELATION_TYPES,
    SCHEMA_VERSION,
    VISUAL_FAMILIES,
    Concept,
    KnowledgeMap,
)
from studymate.utils.paths import PROJECT_ROOT

KNOWLEDGE_MAPS_DIR = PROJECT_ROOT / "config" / "knowledge_maps"

REQUIRED_MAP_FIELDS = {
    "schema_version",
    "subject_id",
    "subject_name",
    "description",
    "coverage_notes",
    "concepts",
}

REQUIRED_CONCEPT_FIELDS = {
    "concept_id",
    "subject_id",
    "name",
    "definition",
    "alternative_names",
    "fundamental_principles",
    "parent_concept",
    "sub_concepts",
    "related_concepts",
    "prerequisites",
    "dependents",
    "internal_components",
    "key_relationships",
    "processes",
    "inputs",
    "outputs",
    "examples",
    "common_misconceptions",
    "teaching_approaches",
    "visual_relationships",
    "evidence",
    "confidence",
    "coverage_limitations",
}

REQUIRED_VISUAL_FIELDS = {
    "family",
    "purpose",
    "entities",
    "relationship",
    "sequence_or_direction",
    "accuracy_requirements",
    "misleading_when",
    "evidence_status",
}


class KnowledgeMapError(ValueError):
    """Base error for knowledge-map loading/validation."""


class KnowledgeMapValidationError(KnowledgeMapError):
    """Raised when a knowledge map fails validation."""

    def __init__(self, issues: list[str]):
        self.issues = issues
        message = "Knowledge map validation failed:\n- " + "\n- ".join(issues)
        super().__init__(message)


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_str_list(value: Any, *, allow_empty: bool = True) -> bool:
    return isinstance(value, list) and (
        allow_empty or len(value) > 0
    ) and all(isinstance(item, str) and item.strip() for item in value)


def _load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise KnowledgeMapError(f"Knowledge map not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise KnowledgeMapError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise KnowledgeMapError(f"Knowledge map must be a JSON object: {path}")
    return data


def _index_maps(maps: list[KnowledgeMap]) -> dict[str, Concept]:
    index: dict[str, Concept] = {}
    for km in maps:
        for concept in km.concepts:
            index[concept.concept_id] = concept
    return index


def _check_cycle_prereqs(concepts: dict[str, Concept]) -> list[str]:
    issues: list[str] = []
    temp: set[str] = set()
    perm: set[str] = set()
    stack: list[str] = []

    def visit(node: str) -> None:
        if node in perm or node not in concepts:
            return
        if node in temp:
            cycle = " -> ".join(stack + [node])
            issues.append(f"Circular prerequisite dependency: {cycle}")
            return
        temp.add(node)
        stack.append(node)
        for prereq in concepts[node].prerequisites:
            if prereq in concepts:
                visit(prereq)
        stack.pop()
        temp.remove(node)
        perm.add(node)

    for concept_id in concepts:
        visit(concept_id)
    # de-duplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for issue in issues:
        if issue not in seen:
            seen.add(issue)
            unique.append(issue)
    return unique


def validate_knowledge_map(
    data: dict[str, Any],
    *,
    expected_subject_id: str | None = None,
    expected_subject_name: str | None = None,
    all_maps: list[KnowledgeMap] | None = None,
) -> list[str]:
    issues: list[str] = []
    missing = REQUIRED_MAP_FIELDS - set(data.keys())
    if missing:
        issues.append(f"Missing map fields: {sorted(missing)}")
        return issues

    schema_version = data.get("schema_version")
    if schema_version != SCHEMA_VERSION:
        issues.append(f"schema_version must be {SCHEMA_VERSION!r}, got {schema_version!r}")

    subject_id = str(data.get("subject_id", ""))
    subject_name = str(data.get("subject_name", ""))
    if not _is_non_empty_str(subject_id):
        issues.append("subject_id must be a non-empty string")
    if not _is_non_empty_str(subject_name):
        issues.append("subject_name must be a non-empty string")
    if expected_subject_id and subject_id != expected_subject_id:
        issues.append(f"subject_id must be {expected_subject_id!r}, got {subject_id!r}")
    if expected_subject_name and subject_name != expected_subject_name:
        issues.append(f"subject_name must be {expected_subject_name!r}, got {subject_name!r}")
    if not _is_non_empty_str(data.get("description")):
        issues.append("description must be a non-empty string")
    if not _is_str_list(data.get("coverage_notes"), allow_empty=False):
        issues.append("coverage_notes must be a non-empty list of strings")

    concepts_raw = data.get("concepts")
    if not isinstance(concepts_raw, list) or not concepts_raw:
        issues.append("concepts must be a non-empty list")
        return issues

    seen_ids: set[str] = set()
    seen_names: set[str] = set()
    local_ids: set[str] = set()
    parsed_concepts: list[Concept] = []

    for i, item in enumerate(concepts_raw):
        if not isinstance(item, dict):
            issues.append(f"concept[{i}] must be an object")
            continue
        missing_c = REQUIRED_CONCEPT_FIELDS - set(item.keys())
        if missing_c:
            issues.append(f"concept[{i}] missing fields: {sorted(missing_c)}")
            continue
        cid = str(item.get("concept_id", ""))
        name = str(item.get("name", ""))
        label = cid or f"index-{i}"
        if not _is_non_empty_str(cid):
            issues.append(f"concept[{i}] concept_id must be non-empty")
        elif cid in seen_ids:
            issues.append(f"Duplicate concept_id: {cid}")
        else:
            seen_ids.add(cid)
            local_ids.add(cid)
        if not _is_non_empty_str(name):
            issues.append(f"{label}: name must be non-empty")
        else:
            norm = " ".join(name.casefold().split())
            if norm in seen_names:
                issues.append(f"Duplicate concept name: {name}")
            seen_names.add(norm)
        if item.get("subject_id") != subject_id:
            issues.append(f"{label}: concept.subject_id must match map subject_id {subject_id!r}")
        if not _is_non_empty_str(item.get("definition")):
            issues.append(f"{label}: definition must be non-empty")
        if not _is_str_list(item.get("alternative_names"), allow_empty=False):
            issues.append(f"{label}: alternative_names must be a non-empty list")
        if not _is_str_list(item.get("fundamental_principles"), allow_empty=False):
            issues.append(f"{label}: fundamental_principles must be a non-empty list")
        for field in [
            "sub_concepts", "prerequisites", "dependents", "internal_components",
            "key_relationships", "processes", "inputs", "outputs", "examples",
            "common_misconceptions", "teaching_approaches", "coverage_limitations",
        ]:
            if not _is_str_list(item.get(field), allow_empty=True):
                issues.append(f"{label}: {field} must be a list of strings")
        if not isinstance(item.get("parent_concept"), str):
            issues.append(f"{label}: parent_concept must be a string")
        confidence = item.get("confidence")
        if confidence not in EVIDENCE_STATUSES:
            issues.append(f"{label}: confidence must be one of {list(EVIDENCE_STATUSES)}")

        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            issues.append(f"{label}: evidence must be a non-empty list")
        else:
            for j, ev in enumerate(evidence):
                if not isinstance(ev, dict):
                    issues.append(f"{label}: evidence[{j}] must be an object")
                    continue
                if not _is_non_empty_str(ev.get("source")):
                    issues.append(f"{label}: evidence[{j}].source must be non-empty")
                if not _is_non_empty_str(ev.get("kind")):
                    issues.append(f"{label}: evidence[{j}].kind must be non-empty")
                if ev.get("status") not in EVIDENCE_STATUSES:
                    issues.append(f"{label}: evidence[{j}].status invalid")

        rels = item.get("related_concepts")
        if not isinstance(rels, list):
            issues.append(f"{label}: related_concepts must be a list")
        else:
            for j, rel in enumerate(rels):
                if not isinstance(rel, dict):
                    issues.append(f"{label}: related_concepts[{j}] must be an object")
                    continue
                if not _is_non_empty_str(rel.get("target_id")):
                    issues.append(f"{label}: related_concepts[{j}].target_id must be non-empty")
                if rel.get("relation_type") not in RELATION_TYPES:
                    issues.append(f"{label}: related_concepts[{j}].relation_type invalid")
                if not _is_non_empty_str(rel.get("note")):
                    issues.append(f"{label}: related_concepts[{j}].note must be non-empty")
                if rel.get("evidence_status") not in EVIDENCE_STATUSES:
                    issues.append(f"{label}: related_concepts[{j}].evidence_status invalid")

        visuals = item.get("visual_relationships")
        if not isinstance(visuals, list) or not visuals:
            issues.append(f"{label}: visual_relationships must be a non-empty list")
        else:
            for j, vis in enumerate(visuals):
                if not isinstance(vis, dict):
                    issues.append(f"{label}: visual_relationships[{j}] must be an object")
                    continue
                missing_v = REQUIRED_VISUAL_FIELDS - set(vis.keys())
                if missing_v:
                    issues.append(f"{label}: visual_relationships[{j}] missing {sorted(missing_v)}")
                    continue
                if vis.get("family") not in VISUAL_FAMILIES:
                    issues.append(f"{label}: visual_relationships[{j}].family invalid")
                if not _is_non_empty_str(vis.get("purpose")):
                    issues.append(f"{label}: visual_relationships[{j}].purpose must be non-empty")
                if not _is_str_list(vis.get("entities"), allow_empty=False):
                    issues.append(f"{label}: visual_relationships[{j}].entities must be non-empty")
                if not _is_non_empty_str(vis.get("relationship")):
                    issues.append(f"{label}: visual_relationships[{j}].relationship must be non-empty")
                if not _is_non_empty_str(vis.get("sequence_or_direction")):
                    issues.append(f"{label}: visual_relationships[{j}].sequence_or_direction must be non-empty")
                if not _is_str_list(vis.get("accuracy_requirements"), allow_empty=False):
                    issues.append(f"{label}: visual_relationships[{j}].accuracy_requirements must be non-empty")
                if not _is_str_list(vis.get("misleading_when"), allow_empty=False):
                    issues.append(f"{label}: visual_relationships[{j}].misleading_when must be non-empty")
                if vis.get("evidence_status") not in EVIDENCE_STATUSES:
                    issues.append(f"{label}: visual_relationships[{j}].evidence_status invalid")

        try:
            parsed_concepts.append(Concept.from_dict(item))
        except Exception as exc:  # pragma: no cover - defensive
            issues.append(f"{label}: could not parse concept: {exc}")

    known_ids = set(local_ids)
    if all_maps:
        known_ids = {c.concept_id for km in all_maps for c in km.concepts}
        known_ids.update(local_ids)

    concept_map = {c.concept_id: c for c in parsed_concepts}
    for concept in parsed_concepts:
        cid = concept.concept_id
        for ref in concept.sub_concepts:
            if ref not in known_ids:
                issues.append(f"{cid}: sub_concept reference not found: {ref}")
        for ref in concept.prerequisites:
            if ref not in known_ids:
                issues.append(f"{cid}: prerequisite reference not found: {ref}")
        for ref in concept.dependents:
            if ref not in known_ids:
                issues.append(f"{cid}: dependent reference not found: {ref}")
        if concept.parent_concept and concept.parent_concept not in known_ids:
            issues.append(f"{cid}: parent_concept reference not found: {concept.parent_concept}")
        for rel in concept.related_concepts:
            if rel.target_id not in known_ids:
                issues.append(f"{cid}: related_concepts target not found: {rel.target_id}")
            if rel.target_id == cid:
                issues.append(f"{cid}: related_concepts cannot reference itself")

        # lightweight contradiction/consistency checks
        if concept.parent_concept == cid:
            issues.append(f"{cid}: parent_concept cannot be self")
        if cid in concept.sub_concepts:
            issues.append(f"{cid}: sub_concepts cannot contain self")
        if cid in concept.prerequisites:
            issues.append(f"{cid}: prerequisites cannot contain self")
        if cid in concept.dependents:
            issues.append(f"{cid}: dependents cannot contain self")

    issues.extend(_check_cycle_prereqs(concept_map))

    # Check that parent/subconcept relationships are not contradictory when both local
    for concept in parsed_concepts:
        if concept.parent_concept and concept.parent_concept in concept_map:
            parent = concept_map[concept.parent_concept]
            if concept.concept_id not in parent.sub_concepts:
                issues.append(
                    f"{concept.concept_id}: parent_concept {concept.parent_concept} does not list it as sub_concept"
                )
        for child_id in concept.sub_concepts:
            if child_id in concept_map:
                child = concept_map[child_id]
                if child.parent_concept and child.parent_concept != concept.concept_id:
                    issues.append(
                        f"{concept.concept_id}: sub_concept {child_id} declares different parent_concept {child.parent_concept!r}"
                    )

    return issues


def _load_all_maps_raw(maps_dir: Path) -> list[KnowledgeMap]:
    maps: list[KnowledgeMap] = []
    for path in sorted(maps_dir.glob("*.json")):
        if path.name == "knowledge_map.schema.json":
            continue
        data = _load_json(path)
        maps.append(KnowledgeMap.from_dict(data))
    return maps


def load_knowledge_map(
    subject_id: str,
    *,
    maps_dir: Path | None = None,
    validate: bool = True,
    all_maps: list[KnowledgeMap] | None = None,
) -> KnowledgeMap:
    maps_dir = maps_dir or KNOWLEDGE_MAPS_DIR
    path = maps_dir / f"{subject_id}.json"
    data = _load_json(path)
    if validate:
        context_maps = all_maps
        if context_maps is None:
            # Cross-subject references are allowed; load other maps for ID resolution.
            context_maps = _load_all_maps_raw(maps_dir)
        issues = validate_knowledge_map(data, expected_subject_id=subject_id, all_maps=context_maps)
        if issues:
            raise KnowledgeMapValidationError(issues)
    return KnowledgeMap.from_dict(data)


def load_all_knowledge_maps(
    *,
    maps_dir: Path | None = None,
    validate: bool = True,
) -> list[KnowledgeMap]:
    subjects = load_subjects()
    maps_dir = maps_dir or KNOWLEDGE_MAPS_DIR
    loaded: list[KnowledgeMap] = []
    raw_by_id: dict[str, dict[str, Any]] = {}
    for subject in subjects:
        path = maps_dir / f"{subject.id}.json"
        data = _load_json(path)
        raw_by_id[subject.id] = data
        loaded.append(KnowledgeMap.from_dict(data))

    if validate:
        # Global reference index includes all maps.
        issues: list[str] = []
        global_ids: set[str] = set()
        for km in loaded:
            for concept in km.concepts:
                if concept.concept_id in global_ids:
                    issues.append(f"Duplicate concept_id across maps: {concept.concept_id}")
                global_ids.add(concept.concept_id)
        # validate each with global context
        for subject in subjects:
            data = raw_by_id[subject.id]
            issues.extend(
                validate_knowledge_map(
                    data,
                    expected_subject_id=subject.id,
                    expected_subject_name=subject.name,
                    all_maps=loaded,
                )
            )
        # de-duplicate
        deduped: list[str] = []
        seen: set[str] = set()
        for issue in issues:
            if issue not in seen:
                seen.add(issue)
                deduped.append(issue)
        if deduped:
            raise KnowledgeMapValidationError(deduped)
    return loaded


def find_concept(query: str, *, maps: list[KnowledgeMap] | None = None) -> list[Concept]:
    """Find concepts by exact/normalized name or alternative name.

    This is a convenience lookup for tests and future reasoning. It is not a
    topic-to-diagram router and absence does not imply invalidity.
    """
    maps = maps or load_all_knowledge_maps()
    needle = " ".join(str(query).casefold().split())
    matches: list[Concept] = []
    for km in maps:
        for concept in km.concepts:
            names = [concept.name, *concept.alternative_names, concept.concept_id]
            if any(" ".join(name.casefold().split()) == needle for name in names):
                matches.append(concept)
    return matches


def get_concept(concept_id: str, *, maps: list[KnowledgeMap] | None = None) -> Concept | None:
    maps = maps or load_all_knowledge_maps()
    return _index_maps(maps).get(concept_id)
