"""Phase 7 Stage 2 tests: adaptive teaching intent, depth, and prompt guidance.

All tests are deterministic and provider-free. They exercise the pure planning
module and the prompt/service integration introduced in Stage 2.
"""

from __future__ import annotations

import pytest

from studymate.ai.base import ChatMessage, ProviderResponse
from studymate.ai.prompts import build_system_prompt
from studymate.ai.service import AIService
from studymate.ai.teaching import (
    DEPTH_ADVANCED,
    DEPTH_BEGINNER,
    DEPTH_INTERMEDIATE,
    INTENT_ADVANCED,
    INTENT_BEGINNER,
    INTENT_CODE,
    INTENT_COMPARISON,
    INTENT_CONCEPTUAL,
    INTENT_DEBUGGING,
    INTENT_DEFINITION,
    INTENT_DETAILED,
    INTENT_EXAM,
    INTENT_FOLLOW_UP,
    INTENT_MATH,
    INTENT_REAL_WORLD,
    INTENT_STEP_BY_STEP,
    INTENT_SUMMARY,
    INTENTS,
    TeachingPlan,
    build_adaptive_teaching_block,
    build_teaching_plan,
    detect_depth,
    detect_intent,
    latest_student_question,
    looks_like_follow_up,
)
from studymate.config.settings import AISettings
from studymate.config.subjects import load_subjects

SUBJECTS = load_subjects()
DS = [s for s in SUBJECTS if s.name == "Data Structures"][0]


# ---------------------------------------------------------------------------
# Intent coverage: all fourteen Stage 2 intents
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What is an array?", INTENT_DEFINITION),
        ("Explain simply what a linked list is.", INTENT_BEGINNER),
        ("Give me a detailed explanation of hash tables.", INTENT_DETAILED),
        ("Give an advanced explanation of AVL rotations.", INTENT_ADVANCED),
        ("Explain step by step how binary search insertion works.", INTENT_STEP_BY_STEP),
        ("Explain this Python function line by line.", INTENT_CODE),
        ("Debug this code: my loop prints the wrong output.", INTENT_DEBUGGING),
        ("Solve the recurrence relation for merge sort.", INTENT_MATH),
        ("What is the difference between a stack and a queue?", INTENT_COMPARISON),
        ("Where is a linked list used in the real world?", INTENT_REAL_WORLD),
        ("Summarize the SDLC key points.", INTENT_SUMMARY),
        ("Explain that again in simpler words.", INTENT_FOLLOW_UP),
        ("Prepare me for the exam on AVL trees.", INTENT_EXAM),
        ("Why does a linked list need a head pointer?", INTENT_CONCEPTUAL),
    ],
)
def test_detect_intent_covers_all_stage_two_intents(question: str, expected: str) -> None:
    assert detect_intent(question) == expected
    assert expected in INTENTS


def test_every_intent_has_a_label_and_structure() -> None:
    for intent in INTENTS:
        plan = TeachingPlan(subject="Data Structures", question="q", intent=intent, depth=DEPTH_INTERMEDIATE, struct=(), is_follow_up=False)
        assert plan.intent_label.strip()
        assert plan.length_hint.strip()


def test_exam_word_does_not_match_the_word_example() -> None:
    # A prior bug let "example" match the "exam" cue.  This is the regression.
    assert detect_intent("Explain with an example how a queue works.") != INTENT_EXAM


# ---------------------------------------------------------------------------
# Depth selection and explicit instructions
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "expected_depth"),
    [
        ("What is a stack?", DEPTH_BEGINNER),
        ("Explain simply how recursion works.", DEPTH_BEGINNER),
        ("Explain in detail how a hash map resolves collisions.", DEPTH_INTERMEDIATE),
        ("Explain step by step how insertion sort works.", DEPTH_INTERMEDIATE),
        ("Give an advanced explanation of time complexity proofs.", DEPTH_ADVANCED),
        ("Explain formally why AVL trees stay balanced.", DEPTH_ADVANCED),
    ],
)
def test_detect_depth_honours_automatic_and_explicit_instructions(
    question: str, expected_depth: str
) -> None:
    intent = detect_intent(question)
    assert detect_depth(question, intent) == expected_depth


def test_explicit_advanced_wins_over_default_intermediate() -> None:
    question = "Explain how B-trees work, advanced level."
    assert detect_intent(question) == INTENT_ADVANCED
    assert detect_depth(question, INTENT_ADVANCED) == DEPTH_ADVANCED


def test_explicit_simple_instruction_lowers_depth_for_a_hard_question() -> None:
    question = "Explain simply how red-black tree rotations work."
    assert detect_depth(question, detect_intent(question)) == DEPTH_BEGINNER


# ---------------------------------------------------------------------------
# Follow-up detection and continuity
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "question",
    [
        "Explain that again.",
        "Give me another example.",
        "Why does this happen?",
        "Make it simpler.",
        "Explain the diagram again.",
        "Tell me more.",
        "Can you solve another example?",
        "How does this work?",
    ],
)
def test_follow_up_wording_is_detected(question: str) -> None:
    assert looks_like_follow_up(question) is True


@pytest.mark.parametrize(
    "question",
    [
        "What is a binary search tree?",
        "Explain how a CPU executes an instruction.",
        "Compare TCP and UDP.",
    ],
)
def test_new_questions_are_not_treated_as_follow_ups(question: str) -> None:
    assert looks_like_follow_up(question) is False


def test_plan_marks_follow_up_and_uses_latest_question() -> None:
    history = [
        {"role": "user", "content": "What is a binary search tree?"},
        {"role": "assistant", "content": "A BST is an ordered binary tree."},
        {"role": "user", "content": "Give me another example."},
    ]
    plan = build_teaching_plan(DS, history)
    assert plan.question == "Give me another example."
    assert plan.is_follow_up is True
    assert plan.intent == INTENT_FOLLOW_UP


def test_latest_student_question_ignores_assistant_turns() -> None:
    history = [
        {"role": "user", "content": "First question"},
        {"role": "assistant", "content": "Answer"},
    ]
    assert latest_student_question(history) == "First question"
    assert latest_student_question([{"role": "assistant", "content": "only"}]) == ""


def test_build_teaching_plan_requires_a_student_question() -> None:
    with pytest.raises(ValueError):
        build_teaching_plan(DS, [{"role": "assistant", "content": "no question"}])


def test_plan_records_explicit_example_request() -> None:
    plan = build_teaching_plan(DS, [{"role": "user", "content": "Explain step by step with an example how a stack push works."}])
    assert plan.example_requested is True
    assert "explicitly asked for an example" in build_adaptive_teaching_block(plan)


# ---------------------------------------------------------------------------
# Prompt guidance quality and safety
# ---------------------------------------------------------------------------


def test_adaptive_block_names_intent_depth_and_structure() -> None:
    plan = build_teaching_plan(DS, [{"role": "user", "content": "Explain step by step how insertion works."}])
    block = build_adaptive_teaching_block(plan)
    assert "step_by_step" in block
    assert "step_by_step" not in plan.intent_label.lower() or "Step-by-step" in block
    assert "Teaching depth: intermediate" in block
    assert "Numbered steps" in block
    assert "Never pad" in block
    assert "Do not output HTML, JavaScript, SVG, Mermaid" in block


def test_definition_guidance_stays_short() -> None:
    plan = build_teaching_plan(DS, [{"role": "user", "content": "What is an array?"}])
    block = build_adaptive_teaching_block(plan)
    assert "Teaching depth: beginner" in block
    assert "short" in block.lower()
    assert "No diagram will be shown" in block


def test_visual_guidance_mentions_title_only_when_a_visual_is_expected() -> None:
    plan = build_teaching_plan(DS, [{"role": "user", "content": "Explain insertion in a BST."}])
    with_visual = TeachingPlan(
        subject=plan.subject,
        question=plan.question,
        intent=plan.intent,
        depth=plan.depth,
        struct=plan.struct,
        is_follow_up=plan.is_follow_up,
        visual_expected=True,
        visual_title="Binary Search Tree operations",
    )
    block = build_adaptive_teaching_block(with_visual)
    assert "Binary Search Tree operations" in block
    assert "Refer to it in one short sentence" in block


def test_follow_up_guidance_asks_for_pronoun_resolution() -> None:
    plan = build_teaching_plan(DS, [{"role": "user", "content": "Explain that again."}])
    block = build_adaptive_teaching_block(plan)
    assert "follow-up" in block.lower()
    assert "Resolve pronouns" in block


# ---------------------------------------------------------------------------
# Prompt and service integration
# ---------------------------------------------------------------------------


def test_system_prompt_without_plan_is_unchanged() -> None:
    prompt = build_system_prompt(DS)
    assert "Data Structures" in prompt
    assert "Adaptive teaching guidance" not in prompt
    assert "Do not output HTML, JavaScript, SVG, Mermaid" in prompt


def test_system_prompt_with_plan_appends_adaptive_block() -> None:
    plan = build_teaching_plan(DS, [{"role": "user", "content": "Explain a stack."}])
    prompt = build_system_prompt(DS, teaching_plan=plan)
    assert "Adaptive teaching guidance for this turn" in prompt
    assert prompt.index("Data Structures") < prompt.index("Adaptive teaching guidance")


def test_service_passes_teaching_plan_into_system_message() -> None:
    class FakeProvider:
        last_messages: list[ChatMessage] | None = None

        def is_configured(self) -> bool:
            return True

        def generate(self, messages, *, response_format=None, max_completion_tokens=None):
            self.last_messages = list(messages)
            return ProviderResponse(text="ok", model="fake", provider="fake")

    provider = FakeProvider()
    service = AIService(
        provider=provider,
        settings=AISettings(
            provider="groq",
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-20b",
            request_timeout_seconds=5,
            max_input_chars=2000,
            max_history_messages=12,
            max_context_chars=18000,
            max_completion_tokens=512,
            app_request_limit=20,
        ),
    )
    plan = build_teaching_plan(DS, [{"role": "user", "content": "Explain a stack."}])
    service.generate_reply(
        subject=DS,
        history=[{"role": "user", "content": "Explain a stack."}],
        teaching_plan=plan,
    )
    assert provider.last_messages is not None
    system = provider.last_messages[0]
    assert system.role == "system"
    assert "Adaptive teaching guidance for this turn" in system.content


def test_service_without_plan_keeps_the_original_system_prompt() -> None:
    class FakeProvider:
        last_messages: list[ChatMessage] | None = None

        def is_configured(self) -> bool:
            return True

        def generate(self, messages, *, response_format=None, max_completion_tokens=None):
            self.last_messages = list(messages)
            return ProviderResponse(text="ok", model="fake", provider="fake")

    provider = FakeProvider()
    service = AIService(
        provider=provider,
        settings=AISettings(
            provider="groq",
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-20b",
            request_timeout_seconds=5,
            max_input_chars=2000,
            max_history_messages=12,
            max_context_chars=18000,
            max_completion_tokens=512,
            app_request_limit=20,
        ),
    )
    service.generate_reply(subject=DS, history=[{"role": "user", "content": "Hello"}])
    assert provider.last_messages is not None
    assert "Adaptive teaching guidance" not in provider.last_messages[0].content


def test_history_trimming_and_bounded_context_are_unchanged() -> None:
    from studymate.ai.service import _trim_history

    messages = [ChatMessage("system", "sys")] + [ChatMessage("user", f"m{i}") for i in range(20)]
    trimmed = _trim_history(messages, max_messages=4, max_chars=9999)
    assert trimmed[0].role == "system"
    assert trimmed[-1].content == "m19"
    assert len(trimmed) == 5
