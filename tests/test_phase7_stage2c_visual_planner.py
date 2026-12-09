"""Phase 7 Stage 2C tests: concept-aware visual planning.

Deterministic, offline tests. No live Groq calls, no browser required.
"""

from __future__ import annotations

from studymate.config.subjects import load_subjects
from studymate.state.session import (
    MESSAGES_KEY,
    SUBJECT_KEY,
    VISUALS_KEY,
    get_visual_plans,
    init_state,
    reset_workspace,
    set_assistant_visual,
)
from studymate.visualization.conversation import (
    MAX_CONVERSATION_VISUALS,
    MODE_DIAGRAM,
    MODE_NONE,
    MODE_UNSUPPORTED,
    plan_conversation_visual,
    sanitize_experiences,
)
from studymate.visualization.models import VisualControl, VisualExperienceSpec
from studymate.visualization.visual_planner import (
    build_factorial_call_stack,
    build_factorial_call_tree,
    build_factorial_unwinding,
    build_list_comprehension_transform,
)


def _subjects():
    return load_subjects()


def _all_text(plan) -> str:
    parts = [plan.reason, plan.family, plan.title]
    for exp in plan.experiences:
        parts.extend([exp.title, exp.caption, exp.alt_text, exp.textual_outline])
        for st in exp.steps:
            parts.append(st.title)
            parts.append(st.explanation)
            for v in (st.state or {}).values():
                if isinstance(v, str):
                    parts.append(v)
    return "\n".join(p for p in parts if p)


# 1. DS recursion vs generic stack

def test_ds_recursion_does_not_use_generic_stack_visual():
    plan = plan_conversation_visual(
        "Data Structures",
        "Explain recursion in Data Structures and show how a recursive factorial algorithm works.",
    )
    assert plan.mode == MODE_DIAGRAM
    assert plan.has_diagram
    # reason may mention avoiding generic stack; the visuals themselves must not be a generic stack.
    visual_blob = "\n".join(
        [plan.family, plan.title]
        + [e.title + "\n" + e.caption + "\n" + e.textual_outline + "\n" + "\n".join(s.explanation for s in e.steps) for e in plan.experiences]
    ).lower()
    assert "push(" not in visual_blob
    assert "pop(" not in visual_blob
    assert "stack operations (lifo)" not in visual_blob
    assert plan.family == "recursion_factorial"
    assert "call tree" in visual_blob or "recursive call" in visual_blob
    assert "call stack" in visual_blob or "frame" in visual_blob
    assert "factorial(3)" in visual_blob
    assert "base case" in visual_blob


def test_generic_stack_question_still_uses_stack_visual():
    plan = plan_conversation_visual("Data Structures", "Explain stack push and pop operations step by step.")
    assert plan.mode == MODE_DIAGRAM
    blob = _all_text(plan).lower()
    assert "stack" in blob
    assert "push" in blob or "pop" in blob
    assert "factorial" not in blob


# 2. Factorial call tree / frames / base case / unwinding

def test_factorial_visual_contains_required_structures_and_values():
    question = "Explain step by step how recursion works for factorial."
    plan = plan_conversation_visual("Data Structures", question)
    assert plan.mode == MODE_DIAGRAM
    assert 1 <= len(plan.experiences) <= 3
    blob = _all_text(plan)
    lower = blob.lower()
    assert "call tree" in lower
    assert "call stack" in lower or "frame" in lower
    assert "unwind" in lower or "return value" in lower
    assert "factorial(1)" in blob
    assert "base case" in lower
    assert ("factorial(1) = 1" in blob or "factorial(1)=1" in blob or "returns 1" in lower)
    assert ("factorial(2) = 2" in blob or "factorial(2)=2" in blob or "2 * 1 = 2" in blob)
    assert ("factorial(3) = 6" in blob or "factorial(3)=6" in blob or "3 * 2 = 6" in blob)
    assert "push(10)" not in lower


def test_factorial_planner_direct_builders_have_consistent_math():
    tree = build_factorial_call_tree("Data Structures", "factorial(3)", 3)
    stack = build_factorial_call_stack("Data Structures", "factorial(3)", 3)
    unwind = build_factorial_unwinding("Data Structures", "factorial(3)", 3)
    for exp in (tree, stack, unwind):
        assert exp.status == "generated"
        assert exp.kind == "html_svg"
        assert exp.renderer == "scene_player"
        assert exp.steps
    unwind_blob = "\n".join([unwind.textual_outline] + [s.explanation for s in unwind.steps])
    assert "factorial(1) = 1" in unwind_blob
    assert "factorial(2) = 2 * factorial(1) = 2" in unwind_blob
    assert "factorial(3) = 3 * factorial(2) = 6" in unwind_blob


# 3. PFAI list vs list comprehension

def test_list_comprehension_not_generic_collections_diagram():
    plan = plan_conversation_visual(
        "Programming for AI",
        "Explain how list comprehensions transform and filter data in Python.",
    )
    assert plan.mode == MODE_DIAGRAM
    blob = _all_text(plan).lower()
    assert "list comprehension" in blob
    assert "filter" in blob
    assert ("transform" in blob or "expression" in blob)
    assert "output" in blob
    assert "lists and dictionaries" not in blob
    assert "dictionary" not in blob


def test_plain_list_question_not_forced_to_comprehension_visual():
    plan = plan_conversation_visual("Programming for AI", "Explain how Python lists work.")
    blob = _all_text(plan).lower()
    assert "list comprehension" not in blob
    if plan.mode == MODE_DIAGRAM:
        assert plan.family != "list_comprehension_transform"


# 4. List comprehension transformation details

def test_list_comprehension_visual_contains_input_filter_expression_output():
    exp = build_list_comprehension_transform("Programming for AI", "list comprehension example")
    blob = "\n".join([exp.title, exp.caption, exp.textual_outline] + [s.explanation for s in exp.steps]).lower()
    assert "[1, 2, 3, 4, 5]" in blob or "[1,2,3,4,5]" in blob
    assert "even" in blob or "n % 2" in blob
    assert "square" in blob or "n*n" in blob or "n * n" in blob
    assert "[4, 16]" in blob or "[4,16]" in blob
    assert "new list" in blob
    assert "input" in blob
    assert "filter" in blob
    assert "output" in blob


# 5-8. Representative six-subject coverage

def test_representative_software_engineering_visual_is_safe():
    plan = plan_conversation_visual("Software Engineering", "Explain the software development life cycle phases.")
    assert plan.mode == MODE_DIAGRAM
    assert all(e.subject == "Software Engineering" for e in plan.experiences)
    assert any("software development life cycle" in e.title.lower() or (e.payload or {}).get("family") == "sdlc" for e in plan.experiences)


def test_representative_computer_assembly_visual_is_safe():
    plan = plan_conversation_visual("Computer Assembly", "Explain how the CPU, RAM, and motherboard work together.")
    assert plan.mode == MODE_DIAGRAM
    assert all(e.subject == "Computer Assembly" for e in plan.experiences)
    blob = _all_text(plan).lower()
    assert "cpu" in blob or "motherboard" in blob or "component" in blob


def test_representative_professional_practices_visual_is_safe():
    plan = plan_conversation_visual("Professional Practices", "Explain the ethical decision-making process for a professional dilemma.")
    assert plan.mode == MODE_DIAGRAM
    assert all(e.subject == "Professional Practices" for e in plan.experiences)
    blob = _all_text(plan).lower()
    assert "ethical" in blob or "decision" in blob


def test_representative_civics_economy_visual_is_safe():
    plan = plan_conversation_visual("Civics and Economy", "Explain supply and demand equilibrium with a graph.")
    assert plan.mode == MODE_DIAGRAM
    assert all(e.subject == "Civics and Economy" for e in plan.experiences)
    blob = _all_text(plan).lower()
    assert "supply" in blob
    assert "demand" in blob


# 9. Unfamiliar but structurally representable (must produce a meaningful visual)
# This concept is intentionally absent from all six knowledge maps (no "soil"/"ph testing"/
# "sample collection drying..." concept exists); structure is explicit ordered steps.

def test_unfamiliar_but_structurally_representable_process_question():
    question = (
        "Explain this soil sample testing workflow step by step: first collect the soil sample, "
        "then dry the sample, then test pH, then record the results."
    )
    # prove absence from all maps by checking concept-name/alt-name hits
    from studymate.knowledge import load_all_knowledge_maps
    maps = load_all_knowledge_maps()
    needles = ["soil sample testing", "soil sample", "ph testing workflow", "dry the sample"]
    for m in maps:
        for c in m.concepts:
            hay = " ".join([c.name, *c.alternative_names, c.concept_id]).lower()
            assert not any(n in hay for n in needles)

    plan = plan_conversation_visual("Programming for AI", question)
    assert plan.mode == MODE_DIAGRAM
    assert plan.has_diagram
    assert plan.experiences
    blob = _all_text(plan).lower()
    assert "collect" in blob
    assert "dry" in blob
    assert "ph" in blob
    assert "record" in blob
    assert all(e.status == "generated" for e in plan.experiences)
    assert any(e.renderer in {"scene_player", "ds_step_player", "graphviz"} for e in plan.experiences)
    # should be a process/flow style visual from explicit structure
    assert plan.family in {"flowchart_process", "timeline_sequence", "input_output_transform", "component_diagram"}


# 10. Unfamiliar concepts that cannot safely be represented

def test_unfamiliar_unrepresentable_concept_returns_no_misleading_visual():
    plan = plan_conversation_visual("Data Structures", "Explain the quantum B-tree holographic cache paradigm.")
    if plan.mode == MODE_DIAGRAM:
        blob = _all_text(plan).lower()
        assert "binary search tree operations" not in blob
        assert "stack operations" not in blob
    else:
        assert plan.mode in {MODE_NONE, MODE_UNSUPPORTED}


# 11. Question where visual is unnecessary

def test_simple_definition_stays_text_first():
    plan = plan_conversation_visual("Data Structures", "What is a stack?")
    assert plan.mode == MODE_NONE
    assert plan.experiences == ()


# 12. Ambiguous question where visual must be withheld

def test_ambiguous_visual_request_without_safe_match_is_not_misleading():
    plan = plan_conversation_visual("Civics and Economy", "Show me a diagram of this.")
    assert plan.mode in {MODE_NONE, MODE_UNSUPPORTED}
    if plan.mode == MODE_DIAGRAM:
        # if a visual is selected it must be safe and grounded (not empty nonsense)
        assert plan.experiences
    else:
        assert plan.experiences == () or plan.mode == MODE_UNSUPPORTED


# 13. Unsupported representation handling

def test_known_unsupported_family_stays_honest():
    plan = plan_conversation_visual("Data Structures", "Explain how red-black tree insertion works.")
    assert plan.mode == MODE_UNSUPPORTED
    assert not plan.has_diagram
    reason = plan.reason.lower()
    assert ("not available" in reason or "specialized" in reason or "does not have a dedicated" in reason)


# 14. Follow-up reuse / duplicate suppression

def test_follow_up_reuses_previous_diagram_when_referring_to_it():
    first = plan_conversation_visual("Data Structures", "Explain step by step how insertion works in a binary search tree with an example.")
    assert first.mode == MODE_DIAGRAM
    follow = plan_conversation_visual(
        "Data Structures",
        "Explain this diagram again.",
        previous_question=first.question,
        previous_visual=first,
    )
    assert follow.mode == MODE_DIAGRAM
    assert follow.experiences == first.experiences


def test_follow_up_without_diagram_reference_does_not_repeat_visual():
    first = plan_conversation_visual("Data Structures", "Explain step by step how insertion works in a binary search tree with an example.")
    follow = plan_conversation_visual(
        "Data Structures",
        "Give me another example.",
        previous_question=first.question,
        previous_visual=first,
    )
    assert follow.mode == MODE_NONE
    assert follow.experiences == ()


# 15. Subject switching and session reset

def test_subject_switch_and_reset_clear_visual_state():
    state = {}
    init_state(state, _subjects())
    state[SUBJECT_KEY] = "Data Structures"
    state[MESSAGES_KEY] = [{"role": "user", "content": "q"}, {"role": "assistant", "content": "a"}]
    plan = plan_conversation_visual("Data Structures", "Explain step by step how insertion works in a binary search tree with an example.")
    set_assistant_visual(state, 1, plan)
    assert get_visual_plans(state)

    state[SUBJECT_KEY] = "Civics and Economy"
    init_state(state, _subjects())
    assert state[VISUALS_KEY] == {}
    assert state[MESSAGES_KEY] == []

    state[MESSAGES_KEY] = [{"role": "assistant", "content": "a"}]
    set_assistant_visual(state, 0, plan)
    reset_workspace(state)
    assert get_visual_plans(state) == {}


# 16. Max 3 visuals

def test_visual_cap_is_enforced():
    exps = []
    for i in range(5):
        exps.append(VisualExperienceSpec(
            experience_id=f"exp-{i}",
            subject="Data Structures",
            topic="t",
            kind="html_svg",
            title=f"T{i}",
            caption="c",
            alt_text="a",
            textual_outline="- x",
            interaction_mode="step",
            controls=(VisualControl("next", "Next"),),
            steps=(),
            payload={"family": "x"},
            renderer="scene_player",
            status="generated",
        ))
    capped = sanitize_experiences(exps, max_visuals=MAX_CONVERSATION_VISUALS)
    assert len(capped) == 3
    assert [e.experience_id for e in capped] == ["exp-0", "exp-1", "exp-2"]


# 17. Academic consistency

def test_recursion_visuals_are_academically_consistent_with_factorial():
    plan = plan_conversation_visual("Data Structures", "Explain recursion and show how factorial(3) works.")
    blob = _all_text(plan)
    assert "factorial(3)" in blob
    assert "factorial(2)" in blob
    assert "factorial(1)" in blob
    assert "base case" in blob.lower()
    assert ("factorial(1) = 1" in blob or "returns 1" in blob.lower())
    assert ("factorial(2) = 2" in blob or "2 * 1 = 2" in blob)
    assert ("factorial(3) = 6" in blob or "3 * 2 = 6" in blob)
    assert "LIFO stack data structure" not in blob


# 18. Safe rendering / malformed spec rejection

def test_malformed_or_unsafe_visual_specs_are_rejected():
    bad_script = VisualExperienceSpec(
        experience_id="bad",
        subject="Data Structures",
        topic="t",
        kind="html_svg",
        title="Bad",
        caption="<script>alert(1)</script>",
        alt_text="a",
        textual_outline="- x",
        interaction_mode="step",
        controls=(VisualControl("next", "Next"),),
        steps=(),
        payload={"family": "x"},
        renderer="scene_player",
        status="generated",
    )
    bad_kind = VisualExperienceSpec(
        experience_id="bad2",
        subject="Data Structures",
        topic="t",
        kind="markdown",
        title="Bad",
        caption="c",
        alt_text="a",
        textual_outline="- x",
        interaction_mode="step",
        controls=(),
        steps=(),
        payload={"family": "x"},
        renderer="scene_player",
        status="generated",
    )
    assert sanitize_experiences([bad_script, bad_kind]) == ()
