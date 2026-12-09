"""Phase 7 Stage 2B tests: six-subject fundamental knowledge maps.

Deterministic, offline tests. No live Groq calls, no network, no .env access.
"""

from __future__ import annotations

import copy

import pytest

from studymate.knowledge import (
    KnowledgeMapValidationError,
    find_concept,
    get_concept,
    load_all_knowledge_maps,
    load_knowledge_map,
    validate_knowledge_map,
)


EXPECTED_SUBJECT_IDS = (
    "programming_for_ai",
    "software_engineering",
    "computer_assembly",
    "professional_practices",
    "civics_and_economy",
    "data_structures",
)


@pytest.fixture(scope="module")
def maps():
    return load_all_knowledge_maps()


@pytest.fixture(scope="module")
def by_subject(maps):
    return {m.subject_id: m for m in maps}


def _concept(by_subject, subject_id, concept_id):
    subject = by_subject[subject_id]
    return next(c for c in subject.concepts if c.concept_id == concept_id)


def test_all_six_subject_maps_load_and_validate(maps):
    assert [m.subject_id for m in maps] == list(EXPECTED_SUBJECT_IDS)
    assert all(m.schema_version == "1.0.0" for m in maps)
    assert all(m.concepts for m in maps)


def test_each_subject_map_has_required_coverage_entries(by_subject):
    assert "ds_recursion" in {c.concept_id for c in by_subject["data_structures"].concepts}
    assert "pfai_list_comprehension" in {c.concept_id for c in by_subject["programming_for_ai"].concepts}
    assert len(by_subject["programming_for_ai"].concepts) >= 8
    assert len(by_subject["software_engineering"].concepts) >= 6
    assert len(by_subject["computer_assembly"].concepts) >= 6
    assert len(by_subject["professional_practices"].concepts) >= 6
    assert len(by_subject["civics_and_economy"].concepts) >= 6
    assert len(by_subject["data_structures"].concepts) >= 8


def test_concept_ids_are_globally_unique(maps):
    ids = [c.concept_id for m in maps for c in m.concepts]
    assert len(ids) == len(set(ids))


def test_every_concept_has_evidence_confidence_and_visual_relationships(maps):
    allowed = {
        "confirmed_project_content",
        "supported_by_multiple_sources",
        "inferred_relationship",
        "proposed_additional_coverage",
        "insufficient_evidence",
    }
    for m in maps:
        for c in m.concepts:
            assert c.subject_id == m.subject_id
            assert c.name.strip()
            assert c.definition.strip()
            assert c.alternative_names
            assert c.fundamental_principles
            assert c.examples
            assert c.common_misconceptions
            assert c.teaching_approaches
            assert c.evidence
            assert c.confidence in allowed
            assert c.visual_relationships
            for ev in c.evidence:
                assert ev.source.strip()
                assert ev.kind.strip()
                assert ev.status in allowed
            for vr in c.visual_relationships:
                assert vr.family.strip()
                assert vr.purpose.strip()
                assert vr.entities
                assert vr.relationship.strip()
                assert vr.sequence_or_direction.strip()
                assert vr.accuracy_requirements
                assert vr.misleading_when
                assert vr.evidence_status in allowed


def test_relationship_references_resolve_across_maps(maps):
    known = {c.concept_id for m in maps for c in m.concepts}
    for m in maps:
        for c in m.concepts:
            for ref in [c.parent_concept, *c.sub_concepts, *c.prerequisites, *c.dependents]:
                if ref:
                    assert ref in known
            for rel in c.related_concepts:
                assert rel.target_id in known
                assert rel.target_id != c.concept_id
                assert rel.note.strip()


def test_parent_child_links_are_consistent(by_subject):
    ds = by_subject["data_structures"]
    ids = {c.concept_id: c for c in ds.concepts}
    recursion = ids["ds_recursion"]
    factorial = ids["ds_factorial_recursion"]
    assert "ds_factorial_recursion" in recursion.sub_concepts
    assert factorial.parent_concept == "ds_recursion"


def test_recursion_call_stack_and_stack_are_distinct_concepts(by_subject):
    recursion = _concept(by_subject, "data_structures", "ds_recursion")
    call_stack = _concept(by_subject, "data_structures", "ds_call_stack")
    stack = _concept(by_subject, "data_structures", "ds_stack")

    assert recursion.concept_id != call_stack.concept_id != stack.concept_id
    assert "call stack" in call_stack.name.casefold() or "call stack" in call_stack.definition.casefold()
    assert "lifo" in stack.definition.casefold()
    assert "base case" in " ".join(recursion.fundamental_principles).casefold()

    related_ids = {r.target_id for r in recursion.related_concepts}
    assert "ds_call_stack" in related_ids
    assert "ds_stack" in related_ids

    stack_misleading = " ".join(" ".join(v.misleading_when) for v in stack.visual_relationships).casefold()
    assert "recursion" in stack_misleading
    assert "generic stack" in stack_misleading or "push/pop" in stack_misleading


def test_recursion_has_call_tree_and_call_stack_frame_visual_requirements(by_subject):
    recursion = _concept(by_subject, "data_structures", "ds_recursion")
    families = {v.family for v in recursion.visual_relationships}
    assert "call_tree" in families
    assert "call_stack_frames" in families
    assert "step_trace" in families

    call_tree = next(v for v in recursion.visual_relationships if v.family == "call_tree")
    text = " ".join(call_tree.accuracy_requirements).casefold()
    assert "base case" in text
    assert "return" in text


def test_factorial_recursion_maps_correct_values_and_frames(by_subject):
    factorial = _concept(by_subject, "data_structures", "ds_factorial_recursion")
    families = {v.family for v in factorial.visual_relationships}
    assert {"call_tree", "call_stack_frames", "step_trace"}.issubset(families)

    examples = " ".join(factorial.examples)
    assert "factorial(3)" in examples
    assert "6" in examples
    assert "factorial(1)=1" in examples.replace(" ", "")

    call_tree = next(v for v in factorial.visual_relationships if v.family == "call_tree")
    reqs = " ".join(call_tree.accuracy_requirements)
    assert "factorial(1)=1" in reqs.replace(" ", "")
    assert "factorial(2)=2" in reqs.replace(" ", "")
    assert "factorial(3)=6" in reqs.replace(" ", "")


def test_recursion_cross_subject_relationship_is_explicit(by_subject):
    ds_rec = _concept(by_subject, "data_structures", "ds_recursion")
    pf_rec = _concept(by_subject, "programming_for_ai", "pfai_recursion")
    ds_targets = {(r.target_id, r.relation_type) for r in ds_rec.related_concepts}
    pf_targets = {(r.target_id, r.relation_type) for r in pf_rec.related_concepts}
    assert ("pfai_recursion", "cross_subject_equivalent") in ds_targets
    assert ("ds_recursion", "cross_subject_equivalent") in pf_targets

    # Shared fundamentals are present in both, but subject-specific context is preserved.
    assert any("python" in e for e in [pf_rec.definition.casefold(), *[x.casefold() for x in pf_rec.examples]])
    assert any("algorithm" in e or "data" in e for e in [ds_rec.definition.casefold(), *[x.casefold() for x in ds_rec.key_relationships]])


def test_list_and_list_comprehension_are_distinct(by_subject):
    py_list = _concept(by_subject, "programming_for_ai", "pfai_list")
    comp = _concept(by_subject, "programming_for_ai", "pfai_list_comprehension")

    assert py_list.concept_id != comp.concept_id
    assert "comprehension" not in py_list.name.casefold()
    comp_families = {v.family for v in comp.visual_relationships}
    assert "input_output_transform" in comp_families
    assert "step_trace" in comp_families

    comp_text = " ".join([" ".join(v.accuracy_requirements) for v in comp.visual_relationships]).casefold()
    assert "filter" in comp_text
    assert "transform" in comp_text or "expression" in comp_text

    list_misleading = " ".join(" ".join(v.misleading_when) for v in py_list.visual_relationships).casefold()
    assert "list comprehension" in list_misleading
    assert "generic list" in list_misleading or "word list" in list_misleading


def test_find_concept_supports_alternative_names_without_being_a_router(maps):
    matches = find_concept("Recursion", maps=maps)
    assert {c.concept_id for c in matches} == {"ds_recursion", "pfai_recursion"}
    matches2 = find_concept("list comprehensions", maps=maps)
    assert [c.concept_id for c in matches2] == ["pfai_list_comprehension"]


def test_unregistered_concept_absence_does_not_raise(maps):
    # Absence means "not in this evidence-backed map", not "invalid concept".
    assert find_concept("Quantum Fourier Transform", maps=maps) == []
    assert get_concept("nonexistent_concept_123", maps=maps) is None


def test_validation_rejects_missing_reference(by_subject):
    data = copy.deepcopy(by_subject["data_structures"].to_dict())
    data["concepts"][0]["prerequisites"] = ["ds_missing_concept"]
    issues = validate_knowledge_map(data, expected_subject_id="data_structures", expected_subject_name="Data Structures", all_maps=list(by_subject.values()))
    assert any("prerequisite reference not found" in issue for issue in issues)


def test_validation_rejects_circular_prerequisite(by_subject):
    data = copy.deepcopy(by_subject["data_structures"].to_dict())
    concepts = {c["concept_id"]: c for c in data["concepts"]}
    concepts["ds_array"]["prerequisites"] = ["ds_linked_list"]
    concepts["ds_linked_list"]["prerequisites"] = ["ds_array"]
    issues = validate_knowledge_map(data, expected_subject_id="data_structures", expected_subject_name="Data Structures", all_maps=list(by_subject.values()))
    assert any("Circular prerequisite dependency" in issue for issue in issues)


def test_validation_rejects_duplicate_ids(by_subject):
    data = copy.deepcopy(by_subject["programming_for_ai"].to_dict())
    dup = copy.deepcopy(data["concepts"][0])
    data["concepts"].append(dup)
    issues = validate_knowledge_map(data, expected_subject_id="programming_for_ai", expected_subject_name="Programming for AI", all_maps=list(by_subject.values()))
    assert any("Duplicate concept_id" in issue for issue in issues)


def test_validation_rejects_subject_mismatch(by_subject):
    data = copy.deepcopy(by_subject["computer_assembly"].to_dict())
    data["concepts"][0]["subject_id"] = "data_structures"
    issues = validate_knowledge_map(data, expected_subject_id="computer_assembly", expected_subject_name="Computer Assembly", all_maps=list(by_subject.values()))
    assert any("must match map subject_id" in issue for issue in issues)


def test_load_all_knowledge_maps_raises_for_invalid_file(tmp_path, by_subject):
    for sid in EXPECTED_SUBJECT_IDS:
        (tmp_path / f"{sid}.json").write_text(__import__("json").dumps(by_subject[sid].to_dict(), indent=2), encoding="utf-8")
    bad = __import__("json").loads((tmp_path / "data_structures.json").read_text(encoding="utf-8"))
    bad["concepts"][0]["evidence"] = []
    (tmp_path / "data_structures.json").write_text(__import__("json").dumps(bad, indent=2), encoding="utf-8")
    with pytest.raises(KnowledgeMapValidationError):
        load_all_knowledge_maps(maps_dir=tmp_path)


def test_invalid_confidence_and_visual_family_are_rejected(by_subject):
    data = copy.deepcopy(by_subject["civics_and_economy"].to_dict())
    data["concepts"][0]["confidence"] = "made_up"
    issues = validate_knowledge_map(data, expected_subject_id="civics_and_economy", expected_subject_name="Civics and Economy", all_maps=list(by_subject.values()))
    assert any("confidence must be one of" in issue for issue in issues)

    data2 = copy.deepcopy(by_subject["civics_and_economy"].to_dict())
    data2["concepts"][0]["visual_relationships"][0]["family"] = "not_a_real_family"
    issues2 = validate_knowledge_map(data2, expected_subject_id="civics_and_economy", expected_subject_name="Civics and Economy", all_maps=list(by_subject.values()))
    assert any("visual_relationships[0].family invalid" in issue for issue in issues2)
