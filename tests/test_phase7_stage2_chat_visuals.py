"""Phase 7 Stage 2 tests: conversational reuse of Phase 6 visuals.

The tests are deterministic and run entirely offline. They verify that:
- all six approved subject engines can be reached from a chat question;
- unsupported or unsafe visuals degrade to honest text;
- visuals are capped, de-duplicated, and never cross subject boundaries;
- follow-ups reuse the diagram the student is asking about;
- session state stores one plan per assistant message and clears on reset;
- the chat UI renders a stored plan exactly once and never enables unsafe HTML.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import studymate.ui.layout as layout
from studymate.config.settings import AISettings
from studymate.state.session import (
    MESSAGES_KEY,
    SUBJECT_KEY,
    VISUALS_KEY,
    get_assistant_visual,
    get_visual_plans,
    init_state,
    latest_visual_before,
    reset_workspace,
    set_assistant_visual,
)
from studymate.visualization.conversation import (
    MAX_CONVERSATION_VISUALS,
    MODE_DIAGRAM,
    MODE_NONE,
    MODE_UNSUPPORTED,
    conversation_blueprint,
    experience_is_safe,
    has_explicit_visual_request,
    plan_conversation_visual,
    plan_from_history,
    sanitize_experiences,
)
from studymate.visualization.models import VisualExperienceSpec, VisualStep

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"


# ---------------------------------------------------------------------------
# Six-subject routing
# ---------------------------------------------------------------------------


SUBJECT_CASES = [
    (
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
        "Binary Search Tree operations",
    ),
    (
        "Programming for AI",
        "Explain how a for loop executes in Python.",
        "Loop execution (for loop)",
    ),
    (
        "Software Engineering",
        "Explain the software development life cycle phases.",
        "Software development life cycle",
    ),
    (
        "Computer Assembly",
        "Explain how the CPU, RAM, and motherboard work together.",
        "PC components and their roles",
    ),
    (
        "Professional Practices",
        "Explain the ethical decision-making process for a professional dilemma.",
        "Ethical decision-making framework",
    ),
    (
        "Civics and Economy",
        "Explain supply and demand equilibrium with a graph.",
        "Supply, demand, and equilibrium",
    ),
]


@pytest.mark.parametrize(("subject", "question", "expected_title"), SUBJECT_CASES)
def test_each_subject_can_show_its_own_phase_six_visual(
    subject: str, question: str, expected_title: str
) -> None:
    plan = plan_conversation_visual(subject, question)
    assert plan.subject == subject
    assert plan.mode == MODE_DIAGRAM
    assert plan.has_diagram
    assert plan.experiences
    assert all(experience.subject == subject for experience in plan.experiences)
    assert expected_title in plan.title
    assert len(plan.experiences) <= MAX_CONVERSATION_VISUALS
    assert all(experience_is_safe(experience) for experience in plan.experiences)


def test_definition_question_stays_text_first() -> None:
    plan = plan_conversation_visual("Data Structures", "What is an array?")
    assert plan.mode == MODE_NONE
    assert plan.experiences == ()
    assert "concise" in plan.reason.lower()


def test_comparison_question_stays_text_first() -> None:
    plan = plan_conversation_visual(
        "Data Structures", "What is the difference between a stack and a queue?"
    )
    assert plan.mode == MODE_NONE
    assert "text-first" in plan.reason.lower()


def test_explicit_diagram_request_for_a_comparison_is_honestly_unsupported() -> None:
    plan = plan_conversation_visual(
        "Data Structures", "Compare a stack and a queue and show me a diagram."
    )
    assert plan.mode == MODE_UNSUPPORTED
    assert plan.experiences == ()
    assert "comparison" in plan.reason.lower()


# ---------------------------------------------------------------------------
# Subject boundaries
# ---------------------------------------------------------------------------


def test_a_data_structures_question_does_not_produce_a_data_structures_visual_for_another_subject() -> None:
    plan = plan_conversation_visual(
        "Programming for AI",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    assert plan.mode != MODE_DIAGRAM
    assert all(experience.subject != "Data Structures" for experience in plan.experiences)


def test_a_definition_in_one_subject_never_borrows_another_subjects_visual() -> None:
    plan = plan_conversation_visual("Civics and Economy", "What is an array?")
    assert plan.mode == MODE_NONE


# ---------------------------------------------------------------------------
# Unsupported families: honest fallbacks, never a misleading diagram
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("subject", "question"),
    [
        ("Data Structures", "Explain how red-black tree insertion works."),
        ("Programming for AI", "Explain how machine learning model training works."),
        ("Software Engineering", "Explain formal verification and model checking."),
        ("Computer Assembly", "Explain how overclocking and benchmarking work."),
        ("Professional Practices", "Explain the investment advice I should give a client."),
        ("Civics and Economy", "Explain econometric forecasting and regression analysis."),
    ],
)
def test_known_unsupported_families_return_an_honest_text_fallback(
    subject: str, question: str
) -> None:
    plan = plan_conversation_visual(subject, question)
    assert plan.mode == MODE_UNSUPPORTED
    assert plan.experiences == ()
    assert plan.reason.strip()
    assert plan.family == "unsupported"


def test_question_without_a_supported_match_is_text_only() -> None:
    plan = plan_conversation_visual("Data Structures", "Explain the history of computing in 1950.")
    assert plan.mode == MODE_NONE
    assert plan.experiences == ()


# ---------------------------------------------------------------------------
# Visual safety: untrusted or malformed experiences are rejected
# ---------------------------------------------------------------------------


def _experience(**overrides) -> VisualExperienceSpec:
    base = dict(
        experience_id="test-1",
        subject="Data Structures",
        topic="Array",
        kind="html_svg",
        title="Array indexing",
        caption="An array stores values by index.",
        alt_text="Array cells with indexes.",
        textual_outline="- Cells are contiguous.",
        renderer="scene_player",
        steps=(VisualStep(step_id="s1", title="Step", explanation="Go."),),
        payload={"family": "test"},
    )
    base.update(overrides)
    return VisualExperienceSpec(**base)


def test_valid_generated_experience_is_accepted() -> None:
    assert experience_is_safe(_experience()) is True
    assert len(sanitize_experiences([_experience()])) == 1


@pytest.mark.parametrize(
    "experience",
    [
        _experience(kind="fallback_text"),
        _experience(renderer=""),
        _experience(status="failed"),
        _experience(title=""),
        _experience(caption=""),
        _experience(textual_outline=""),
        _experience(kind="graphviz", dot_source=""),
        _experience(kind="html_svg", caption="<script>alert(1)</script>"),
        _experience(title='<img src=x onerror=alert(1)>'),
        _experience(
            steps=(
                VisualStep(
                    step_id="s1",
                    title="Step",
                    explanation="Go.",
                    state={"html": "<iframe srcdoc='alert(1)'></iframe>"},
                ),
            )
        ),
    ],
)
def test_unsafe_or_incomplete_experiences_are_rejected(experience: VisualExperienceSpec) -> None:
    assert experience_is_safe(experience) is False
    assert sanitize_experiences([experience]) == ()


def test_non_experience_objects_are_rejected() -> None:
    assert experience_is_safe("not a visual") is False
    assert sanitize_experiences([{"title": "fake"}]) == ()


def test_visuals_are_capped_and_deduplicated() -> None:
    unique = [
        _experience(experience_id=f"e{i}", title=f"Visual {i}") for i in range(5)
    ]
    accepted = sanitize_experiences(unique)
    assert len(accepted) == MAX_CONVERSATION_VISUALS
    assert [item.experience_id for item in accepted] == ["e0", "e1", "e2"]

    duplicated = [_experience(experience_id="same"), _experience(experience_id="same")]
    assert len(sanitize_experiences(duplicated)) == 1


def test_visual_limit_can_be_disabled() -> None:
    assert sanitize_experiences([_experience()], max_visuals=0) == ()


# ---------------------------------------------------------------------------
# Follow-ups and conversation continuity
# ---------------------------------------------------------------------------


def test_follow_up_reuses_the_diagram_the_student_is_referring_to() -> None:
    first = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    assert first.mode == MODE_DIAGRAM

    follow_up = plan_conversation_visual(
        "Data Structures",
        "Explain the diagram again.",
        previous_question="Explain step by step how insertion works in a binary search tree with an example.",
        previous_visual=first,
    )
    assert follow_up.mode == MODE_DIAGRAM
    assert follow_up.experiences == first.experiences
    assert follow_up.source_question == first.source_question


def test_follow_up_without_a_pronoun_or_diagram_reference_does_not_reuse_a_visual() -> None:
    first = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    follow_up = plan_conversation_visual(
        "Data Structures",
        "Explain the history of computing in 1950.",
        previous_question=first.question,
        previous_visual=first,
    )
    assert follow_up.mode == MODE_NONE
    assert follow_up.experiences == ()


def test_follow_up_that_does_not_refer_to_the_diagram_stays_text_first() -> None:
    first = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    follow_up = plan_conversation_visual(
        "Data Structures",
        "Give me another example.",
        previous_question=first.question,
        previous_visual=first,
    )
    assert follow_up.mode == MODE_NONE
    assert follow_up.experiences == ()


def test_simplify_follow_up_does_not_repeat_a_stale_diagram() -> None:
    first = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    follow_up = plan_conversation_visual(
        "Data Structures",
        "Make it simpler.",
        previous_question=first.question,
        previous_visual=first,
    )
    assert follow_up.mode == MODE_NONE
    assert follow_up.experiences == ()


def test_plan_from_history_uses_the_latest_two_user_turns() -> None:
    first = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    plan = plan_from_history(
        "Data Structures",
        [
            {"role": "user", "content": first.question},
            {"role": "assistant", "content": "Answer"},
            {"role": "user", "content": "Explain the diagram again."},
        ],
        previous_visual=first,
    )
    assert plan.mode == MODE_DIAGRAM


def test_blank_question_produces_no_visual() -> None:
    plan = plan_conversation_visual("Data Structures", "   ")
    assert plan.mode == MODE_NONE


def test_explicit_visual_request_detection() -> None:
    assert has_explicit_visual_request("Show me a diagram of a stack.") is True
    assert has_explicit_visual_request("Visualize how a queue works.") is True
    assert has_explicit_visual_request("Explain how a queue works.") is False


# ---------------------------------------------------------------------------
# Blueprint construction and serialized plans
# ---------------------------------------------------------------------------


def test_conversation_blueprint_is_minimal_and_honest() -> None:
    blueprint = conversation_blueprint("Data Structures", "What is a stack?")
    assert blueprint.subject == "Data Structures"
    assert blueprint.original_topic == "What is a stack?"
    assert blueprint.interpreted_topic == "What is a stack?"
    assert any("deterministic" in note for note in blueprint.assumptions)


def test_plan_serializes_without_experience_objects() -> None:
    plan = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    payload = plan.to_dict()
    assert payload["mode"] == MODE_DIAGRAM
    assert isinstance(payload["experiences"], list)
    assert payload["experiences"]
    assert isinstance(payload["experiences"][0], dict)


# ---------------------------------------------------------------------------
# Session-state lifecycle
# ---------------------------------------------------------------------------


def _subject_list():
    from studymate.config.subjects import load_subjects

    return load_subjects()


def test_visual_plans_are_stored_per_assistant_message() -> None:
    plan = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    state: dict = {MESSAGES_KEY: [{"role": "user", "content": plan.question}, {"role": "assistant", "content": "Answer"}]}
    init_state(state, _subject_list())
    set_assistant_visual(state, 1, plan)
    assert get_assistant_visual(state, 1) is plan
    assert get_visual_plans(state) == {1: plan}


def test_latest_visual_before_only_returns_earlier_diagrams() -> None:
    plan = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    state: dict = {
        MESSAGES_KEY: [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]
    }
    init_state(state, _subject_list())
    set_assistant_visual(state, 3, plan)
    assert latest_visual_before(state, 3) is None
    assert latest_visual_before(state, 4) is plan


def test_reset_clears_visual_plans() -> None:
    plan = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    state: dict = {MESSAGES_KEY: [{"role": "assistant", "content": "Answer"}]}
    init_state(state, _subject_list())
    set_assistant_visual(state, 0, plan)
    reset_workspace(state)
    assert get_visual_plans(state) == {}


def test_subject_switch_clears_messages_and_visuals() -> None:
    plan = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    state: dict = {
        SUBJECT_KEY: "Data Structures",
        MESSAGES_KEY: [
            {"role": "user", "content": plan.question},
            {"role": "assistant", "content": "Answer"},
        ],
    }
    init_state(state, _subject_list())
    set_assistant_visual(state, 1, plan)

    state[SUBJECT_KEY] = "Civics and Economy"
    init_state(state, _subject_list())
    assert state[VISUALS_KEY] == {}
    assert state[MESSAGES_KEY] == []


def test_orphaned_visual_keys_are_pruned_on_init() -> None:
    state: dict = {
        MESSAGES_KEY: [{"role": "assistant", "content": "Only message"}],
        VISUALS_KEY: {0: object(), 5: object(), "bad": object()},
    }
    init_state(state, _subject_list())
    assert set(get_visual_plans(state)) == {0}


def test_set_assistant_visual_rejects_negative_index() -> None:
    state: dict = {MESSAGES_KEY: []}
    init_state(state, _subject_list())
    set_assistant_visual(state, -1, object())
    assert get_visual_plans(state) == {}


# ---------------------------------------------------------------------------
# UI integration (AppTest, hermetic)
# ---------------------------------------------------------------------------


def _settings(*, key: str = "") -> AISettings:
    return AISettings(
        provider="groq",
        groq_api_key=key,
        groq_model="openai/gpt-oss-20b",
        request_timeout_seconds=5.0,
        max_input_chars=2000,
        max_history_messages=12,
        max_context_chars=18000,
        max_completion_tokens=1024,
        app_request_limit=40,
    )


@pytest.fixture
def app(monkeypatch) -> AppTest:
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: _settings())
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    assert not at.exception
    return at


def _render_chat(at: AppTest, messages: list[dict[str, str]], visuals: dict | None = None) -> AppTest:
    at.session_state["sm_subject"] = "Data Structures"
    at.session_state["sm_last_subject"] = "Data Structures"
    at.session_state[MESSAGES_KEY] = messages
    if visuals is not None:
        at.session_state[VISUALS_KEY] = visuals
    at.run()
    assert not at.exception
    return at


def test_chat_replays_a_stored_visual_once(app: AppTest) -> None:
    plan = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    messages = [
        {"role": "user", "content": plan.question},
        {"role": "assistant", "content": "Here is how insertion works."},
    ]
    _render_chat(app, messages, {1: plan})

    markdown_values = [str(element.value) for element in app.markdown]
    titles = [value for value in markdown_values if "Binary Search Tree operations" in value]
    assert len(titles) == 1, "the stored visual must render exactly once"
    captions = [str(element.value) for element in app.caption]
    assert any("Step through" in value or "BST" in value or "insert" in value.lower() for value in captions)


def test_chat_replays_an_unsupported_plan_as_honest_caption(app: AppTest) -> None:
    plan = plan_conversation_visual("Data Structures", "Explain how red-black tree insertion works.")
    assert plan.mode == MODE_UNSUPPORTED
    messages = [
        {"role": "user", "content": plan.question},
        {"role": "assistant", "content": "Here is an explanation without a diagram."},
    ]
    _render_chat(app, messages, {1: plan})
    captions = " ".join(str(element.value) for element in app.caption)
    assert "No specialized visual" in captions or "recognized" in captions


def test_chat_without_a_stored_visual_renders_only_the_answer(app: AppTest) -> None:
    _render_chat(
        app,
        [{"role": "user", "content": "What is an array?"}, {"role": "assistant", "content": "An array stores values."}],
        {},
    )
    markdown_values = [str(element.value) for element in app.markdown]
    assert not any("Textual outline" in value for value in markdown_values)


def test_generation_flow_stores_a_plan_and_passes_adaptive_guidance(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class FakeService:
        def __init__(self, *, settings=None) -> None:
            self.settings = settings

        def generate_reply(self, *, subject, history, teaching_plan=None):
            captured["subject"] = subject.name
            captured["history"] = list(history)
            captured["plan"] = teaching_plan
            from studymate.ai.base import ProviderResponse

            return ProviderResponse(text="Insertion works like this.", model="fake", provider="fake")

    monkeypatch.setattr(layout, "AIService", FakeService)
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: _settings(key="test-key"))

    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    at.session_state["sm_subject"] = "Data Structures"
    at.session_state["sm_last_subject"] = "Data Structures"
    at.run()

    question = "Explain step by step how insertion works in a binary search tree with an example."
    at.text_area(key="sm_topic").set_value(question)
    at.button(key="ask_btn").click().run()
    assert not at.exception

    assert captured["subject"] == "Data Structures"
    plan = captured["plan"]
    assert plan is not None
    assert plan.intent == "step_by_step"
    assert plan.visual_expected is True
    assert "Binary Search Tree operations" in plan.visual_title

    messages = at.session_state[MESSAGES_KEY]
    assert messages[-2]["content"] == question
    assert messages[-1]["content"] == "Insertion works like this."

    stored = at.session_state[VISUALS_KEY]
    assert isinstance(stored, dict)
    assert len(stored) == 1
    assistant_index = len(messages) - 1
    assert assistant_index in stored
    assert stored[assistant_index].mode == MODE_DIAGRAM


def test_generation_flow_does_not_store_a_visual_for_a_definition(monkeypatch) -> None:
    class FakeService:
        def __init__(self, *, settings=None) -> None:
            pass

        def generate_reply(self, *, subject, history, teaching_plan=None):
            from studymate.ai.base import ProviderResponse

            return ProviderResponse(text="An array stores values.", model="fake", provider="fake")

    monkeypatch.setattr(layout, "AIService", FakeService)
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: _settings(key="test-key"))

    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    at.session_state["sm_subject"] = "Data Structures"
    at.session_state["sm_last_subject"] = "Data Structures"
    at.run()
    at.text_area(key="sm_topic").set_value("What is an array?")
    at.button(key="ask_btn").click().run()
    assert not at.exception
    assert at.session_state[VISUALS_KEY] == {}


def test_reset_button_clears_stored_visuals(app: AppTest) -> None:
    plan = plan_conversation_visual(
        "Data Structures",
        "Explain step by step how insertion works in a binary search tree with an example.",
    )
    _render_chat(
        app,
        [
            {"role": "user", "content": plan.question},
            {"role": "assistant", "content": "Answer"},
        ],
        {1: plan},
    )
    app.button(key="reset_btn").click().run()
    assert not app.exception
    assert app.session_state[VISUALS_KEY] == {}
    assert app.session_state[MESSAGES_KEY] == []


def test_chat_still_uses_safe_markdown_only(app: AppTest) -> None:
    payload = "<script>alert('visual')</script> **bold**"
    _render_chat(
        app,
        [{"role": "user", "content": "Hello"}, {"role": "assistant", "content": payload}],
        {},
    )
    markdown_values = [str(element.value) for element in app.markdown]
    assert any(payload in value for value in markdown_values)
