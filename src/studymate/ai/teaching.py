"""Adaptive teaching strategy for conversational tutoring (Phase 7 Stage 2).

The module is deliberately deterministic and side-effect free.  It inspects the
student's current question (and recent conversation shape) and returns a
teaching plan that the AI service can add to the system prompt.  It never calls
a provider and never generates academic content itself.

The design goal is *proportionate* teaching: a definition stays short, while a
step-by-step algorithm question receives a structured walkthrough.  A single
fixed template is explicitly avoided.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

from studymate.config.subjects import Subject

# ---------------------------------------------------------------------------
# Intent and depth vocabulary
# ---------------------------------------------------------------------------

INTENT_DEFINITION = "definition"
INTENT_BEGINNER = "beginner"
INTENT_DETAILED = "detailed"
INTENT_ADVANCED = "advanced"
INTENT_STEP_BY_STEP = "step_by_step"
INTENT_CODE = "code_explanation"
INTENT_DEBUGGING = "debugging"
INTENT_MATH = "mathematical"
INTENT_COMPARISON = "comparison"
INTENT_REAL_WORLD = "real_world"
INTENT_SUMMARY = "summary"
INTENT_FOLLOW_UP = "follow_up"
INTENT_EXAM = "exam_preparation"
INTENT_CONCEPTUAL = "conceptual_reasoning"

INTENTS: tuple[str, ...] = (
    INTENT_DEFINITION,
    INTENT_BEGINNER,
    INTENT_DETAILED,
    INTENT_ADVANCED,
    INTENT_STEP_BY_STEP,
    INTENT_CODE,
    INTENT_DEBUGGING,
    INTENT_MATH,
    INTENT_COMPARISON,
    INTENT_REAL_WORLD,
    INTENT_SUMMARY,
    INTENT_FOLLOW_UP,
    INTENT_EXAM,
    INTENT_CONCEPTUAL,
)

DEPTH_BEGINNER = "beginner"
DEPTH_INTERMEDIATE = "intermediate"
DEPTH_ADVANCED = "advanced"

DEPTHS: tuple[str, ...] = (DEPTH_BEGINNER, DEPTH_INTERMEDIATE, DEPTH_ADVANCED)

INTENT_LABELS: dict[str, str] = {
    INTENT_DEFINITION: "Definition or meaning",
    INTENT_BEGINNER: "Beginner-friendly explanation",
    INTENT_DETAILED: "Detailed explanation",
    INTENT_ADVANCED: "Advanced technical explanation",
    INTENT_STEP_BY_STEP: "Step-by-step solution",
    INTENT_CODE: "Code explanation",
    INTENT_DEBUGGING: "Code debugging",
    INTENT_MATH: "Mathematical or numerical explanation",
    INTENT_COMPARISON: "Comparison between concepts",
    INTENT_REAL_WORLD: "Real-world application",
    INTENT_SUMMARY: "Summary or revision",
    INTENT_FOLLOW_UP: "Follow-up clarification",
    INTENT_EXAM: "Exam preparation",
    INTENT_CONCEPTUAL: "Conceptual why/how reasoning",
}

# ---------------------------------------------------------------------------
# Deterministic cue sets
# ---------------------------------------------------------------------------

_DEBUG_CUES: tuple[str, ...] = (
    "debug",
    "traceback",
    "stack trace",
    "error message",
    "error:",
    "exception",
    "not working",
    "doesn't work",
    "does not work",
    "fails",
    "failing",
    "wrong output",
    "incorrect output",
    "fix this code",
    "why does this code",
    "bug in",
    "syntax error",
)

_COMPARISON_CUES: tuple[str, ...] = (
    "difference between",
    "differences between",
    "compare",
    "comparison",
    " versus ",
    " vs ",
    "contrast",
    "advantages and disadvantages",
    "pros and cons",
    "which is better",
    "when should i use",
)

_CODE_CUES: tuple[str, ...] = (
    "this code",
    "the code",
    "code snippet",
    "line by line",
    "what does this function",
    "what does this program",
    "explain the function",
    "explain this function",
    "write code",
    "pseudocode",
    "python code",
    "programming code",
    "syntax",
)

_MATH_CUES: tuple[str, ...] = (
    "calculate",
    "calculation",
    "solve",
    "solve for",
    "equation",
    "derive",
    "derivation",
    "integral",
    "derivative",
    "probability",
    "matrix",
    "numeric",
    "numerical",
    "big-o",
    "big o",
    "time complexity",
    "space complexity",
    "recurrence relation",
    "proof",
    "prove",
)

_EXAM_CUES: tuple[str, ...] = (
    r"\bexam\b",
    "midterm",
    "final test",
    r"\bquiz\b",
    r"\bviva\b",
    "interview question",
    "past paper",
    r"\bmarks\b",
    "marking scheme",
    "test question",
)

_SUMMARY_CUES: tuple[str, ...] = (
    "summarize",
    "summarise",
    "summary",
    "recap",
    "revise",
    "revision",
    "key points",
    "cheat sheet",
    "tl;dr",
    "quick overview",
    "in one paragraph",
)

_REAL_WORLD_CUES: tuple[str, ...] = (
    "real world",
    "real-world",
    "real life",
    "real-life",
    "in practice",
    "practical application",
    "practical use",
    "used in industry",
    "industry example",
    "why do we use",
    "where is it used",
    "application of",
)

_ADVANCED_CUES: tuple[str, ...] = (
    "advanced",
    "advanced explanation",
    "formal definition",
    "formally",
    "rigorous",
    "rigorously",
    "trade-off",
    "tradeoff",
    "trade-offs",
    "assumptions",
    "limitations",
    "optimize",
    "optimise",
    "optimization",
    "deep dive",
    "mathematically",
)

_DETAILED_CUES: tuple[str, ...] = (
    "in detail",
    "detailed",
    "comprehensive",
    "thorough",
    "everything about",
    "full explanation",
    "explain fully",
    "deep explanation",
)

_STEP_CUES: tuple[str, ...] = (
    "step by step",
    "step-by-step",
    "steps",
    "walk me through",
    "walk through",
    "show the steps",
    "how do i",
    "how to",
    "how does .* work",
    "how it works",
    "trace the",
    "execution",
    "insertion",
    "deletion",
    "traversal",
    "rotation",
    "algorithm",
    "procedure",
)

_BEGINNER_CUES: tuple[str, ...] = (
    "simple",
    "simply",
    "simpler",
    "beginner",
    "layman",
    "easy",
    "easier",
    "eli5",
    "like i'm 5",
    "like im 5",
    "in plain english",
    "basic explanation",
    "explain it to me like",
)

_EXAMPLE_CUES: tuple[str, ...] = (
    "with an example",
    "with a worked example",
    "give me an example",
    "show an example",
    "show me an example",
    "for example",
    "worked example",
    "example of",
)

_CONCEPTUAL_CUES: tuple[str, ...] = (
    "why",
    "how does",
    "how do",
    "what happens",
    "explain how",
    "reason",
    "because",
    "mechanism",
    "purpose",
    "role of",
    "work together",
)

_FOLLOW_UP_CUES: tuple[str, ...] = (
    "explain that again",
    "explain this again",
    "say that again",
    "another example",
    "one more example",
    "give me an example",
    "make it simpler",
    "make this simpler",
    "explain the diagram",
    "explain that diagram",
    "explain this diagram",
    "what happens if we change",
    "what happens if i change",
    "tell me more",
    "go deeper",
    "clarify that",
    "clarify this",
    "can you repeat",
    "continue",
    "go on",
    "why does that happen",
    "why does this happen",
    "how does that work",
    "how does this work",
    "can you solve another",
    "solve another example",
)

_DEFINITION_RE = re.compile(
    r"^(what\s+(is|are|does|do)\b|define\b|definition of\b|meaning of\b|"
    r"what\s+.*\s+mean\b|explain what\b)",
    re.IGNORECASE,
)


def _norm(text: str) -> str:
    return " ".join(str(text or "").casefold().split())


def _has_any(text: str, cues: Sequence[str]) -> bool:
    for cue in cues:
        # A leading \b (or an explicit .*) marks a regex cue; everything else is
        # a plain substring.  This stops "example" from matching "exam".
        if cue.startswith(r"\b") or ".*" in cue:
            if re.search(cue, text):
                return True
        elif cue in text:
            return True
    return False


def looks_like_follow_up(question: str) -> bool:
    """Return True when the wording clearly refers back to earlier turns."""
    q = _norm(question)
    if not q:
        return False
    if _has_any(q, _FOLLOW_UP_CUES):
        return True
    # Short pronoun-led questions ("Why does it happen?", "How does this work?")
    words = q.split()
    if len(words) <= 10 and re.match(r"^(why|how|what|can you|could you|please)\b", q):
        if re.search(r"\b(that|this|it|those|these)\b", q):
            return True
    return False


def _definition_match(question: str) -> bool:
    return bool(_DEFINITION_RE.search(_norm(question)))


def detect_intent(question: str) -> str:
    """Classify the dominant teaching intent behind one student question.

    The order is intentional: an explicit task (debug, compare, solve) outranks
    a broad "explain" phrasing, while definitions remain the default for short
    "what is ..." questions.
    """
    q = _norm(question)
    if not q:
        return INTENT_DETAILED

    if _has_any(q, _DEBUG_CUES):
        return INTENT_DEBUGGING
    if _has_any(q, _COMPARISON_CUES):
        return INTENT_COMPARISON
    if _has_any(q, _CODE_CUES):
        return INTENT_CODE
    if _has_any(q, _MATH_CUES):
        return INTENT_MATH
    if _has_any(q, _EXAM_CUES):
        return INTENT_EXAM
    if _has_any(q, _SUMMARY_CUES):
        return INTENT_SUMMARY
    if _has_any(q, _REAL_WORLD_CUES):
        return INTENT_REAL_WORLD
    if _definition_match(q):
        return INTENT_DEFINITION
    if _has_any(q, _ADVANCED_CUES):
        return INTENT_ADVANCED
    if _has_any(q, _DETAILED_CUES):
        return INTENT_DETAILED
    if _has_any(q, _STEP_CUES):
        return INTENT_STEP_BY_STEP
    # Backward references ("make it simpler", "explain the diagram again") are
    # continuity requests even when the wording also contains a level cue.
    if looks_like_follow_up(q):
        return INTENT_FOLLOW_UP
    if _has_any(q, _BEGINNER_CUES):
        return INTENT_BEGINNER
    if _has_any(q, _CONCEPTUAL_CUES):
        return INTENT_CONCEPTUAL
    return INTENT_DETAILED


def detect_depth(question: str, intent: str) -> str:
    """Choose the teaching depth, honouring explicit student instructions."""
    q = _norm(question)
    if _has_any(q, _BEGINNER_CUES):
        return DEPTH_BEGINNER
    if _has_any(q, _ADVANCED_CUES):
        return DEPTH_ADVANCED
    if intent == INTENT_BEGINNER:
        return DEPTH_BEGINNER
    if intent == INTENT_ADVANCED:
        return DEPTH_ADVANCED
    if intent in {INTENT_DEFINITION, INTENT_SUMMARY}:
        # A definition can be accurate without being long.
        return DEPTH_BEGINNER
    return DEPTH_INTERMEDIATE


# ---------------------------------------------------------------------------
# Response structures
# ---------------------------------------------------------------------------

_STRUCTURES: dict[str, tuple[str, ...]] = {
    INTENT_DEFINITION: (
        "Direct definition first",
        "One concrete example",
        "Why it matters in this subject",
    ),
    INTENT_BEGINNER: (
        "Plain-language idea",
        "Familiar analogy",
        "Simple worked example",
        "One quick understanding check",
    ),
    INTENT_DETAILED: (
        "Overview",
        "How it works",
        "Worked example",
        "Common mistake or misconception",
        "Key takeaway",
    ),
    INTENT_ADVANCED: (
        "Precise statement or formal idea",
        "Mechanism and assumptions",
        "Trade-offs and limitations",
        "Technical example or derivation",
    ),
    INTENT_STEP_BY_STEP: (
        "Goal",
        "Numbered steps",
        "Worked trace with state changes",
        "Result check",
    ),
    INTENT_CODE: (
        "What the code is trying to do",
        "Line-by-line or block-by-block walkthrough",
        "State/output produced",
        "Common pitfall",
    ),
    INTENT_DEBUGGING: (
        "Observed symptom",
        "Likely cause",
        "Concrete fix",
        "How to verify the fix",
    ),
    INTENT_MATH: (
        "Given information",
        "Method or formula",
        "Step-by-step working",
        "Answer with interpretation",
    ),
    INTENT_COMPARISON: (
        "Shared purpose",
        "Comparison table of the key differences",
        "When to use each one",
        "One-line distinction",
    ),
    INTENT_REAL_WORLD: (
        "Concept in practice",
        "Concrete scenario",
        "Why it matters",
        "Limits of the analogy",
    ),
    INTENT_SUMMARY: (
        "Key points",
        "Must-remember facts",
        "Quick self-check",
    ),
    INTENT_FOLLOW_UP: (
        "Direct answer to the follow-up",
        "Connection to the previous explanation",
        "Clarifying example or restatement",
    ),
    INTENT_EXAM: (
        "Likely exam focus",
        "Model answer structure",
        "Common marking points",
        "Quick check",
    ),
    INTENT_CONCEPTUAL: (
        "Core idea",
        "Why or how it works",
        "Cause-and-effect example",
        "Misconception check",
    ),
}

_LENGTH_HINTS: dict[str, str] = {
    INTENT_DEFINITION: "short: about 60-140 words unless the student asks for more",
    INTENT_BEGINNER: "medium-short: about 120-220 words, plain language",
    INTENT_DETAILED: "medium: about 180-350 words, proportionate to the question",
    INTENT_ADVANCED: "medium-to-long: use the depth the question genuinely needs",
    INTENT_STEP_BY_STEP: "medium: complete steps and a worked state trace",
    INTENT_CODE: "medium: focus on the code, not a general essay",
    INTENT_DEBUGGING: "short-to-medium: cause and fix before background theory",
    INTENT_MATH: "medium: show every necessary working step",
    INTENT_COMPARISON: "medium: prefer a compact table over long prose",
    INTENT_REAL_WORLD: "medium-short: one strong scenario, not a list of vague uses",
    INTENT_SUMMARY: "short: revision-ready bullets",
    INTENT_FOLLOW_UP: "short: answer the follow-up directly, then connect to the prior answer",
    INTENT_EXAM: "medium: exam-focused and mark-scheme aware",
    INTENT_CONCEPTUAL: "medium: explain the mechanism, not just the label",
}

_TEACHING_QUALITY_RULES = (
    "Introduce the concept before technical detail, and explain why it matters when that is genuinely useful.",
    "Use headings only when they help navigation; simple answers should stay simple.",
    "Include terminology only when you explain it in the same answer.",
    "Where relevant, name one common mistake or misconception and correct it.",
    "Never pad, repeat the same idea in different words, or add an unrelated example.",
    "Do not invent citations, research findings, code execution results, or numerical results.",
)


@dataclass(frozen=True, slots=True)
class TeachingPlan:
    """Deterministic teaching strategy for one conversational turn."""

    subject: str
    question: str
    intent: str
    depth: str
    struct: tuple[str, ...]
    is_follow_up: bool
    example_requested: bool = False
    visual_expected: bool = False
    visual_title: str = ""

    @property
    def intent_label(self) -> str:
        return INTENT_LABELS.get(self.intent, self.intent)

    @property
    def length_hint(self) -> str:
        return _LENGTH_HINTS.get(self.intent, "proportionate to the question")

    def to_dict(self) -> dict[str, object]:
        return {
            "subject": self.subject,
            "question": self.question,
            "intent": self.intent,
            "depth": self.depth,
            "structure": list(self.struct),
            "is_follow_up": self.is_follow_up,
            "example_requested": self.example_requested,
            "visual_expected": self.visual_expected,
            "visual_title": self.visual_title,
        }


def latest_student_question(history: Sequence[dict[str, str]]) -> str:
    """Return the most recent user message, or an empty string."""
    for item in reversed(list(history or [])):
        if isinstance(item, dict) and item.get("role") == "user":
            return str(item.get("content", "")).strip()
    return ""


def build_teaching_plan(subject: Subject, history: Sequence[dict[str, str]]) -> TeachingPlan:
    """Build the teaching plan for the latest user question in ``history``."""
    question = latest_student_question(history)
    if not question:
        raise ValueError("history must contain at least one user question")
    intent = detect_intent(question)
    depth = detect_depth(question, intent)
    return TeachingPlan(
        subject=subject.name,
        question=question,
        intent=intent,
        depth=depth,
        struct=_STRUCTURES[intent],
        is_follow_up=looks_like_follow_up(question),
        example_requested=_has_any(_norm(question), _EXAMPLE_CUES),
    )


def build_adaptive_teaching_block(plan: TeachingPlan) -> str:
    """Render the adaptive strategy as an additional system-prompt block."""
    structure = "\n".join(f"  {index}. {item}" for index, item in enumerate(plan.struct, start=1))
    follow_up_rule = (
        "This is a follow-up. Resolve pronouns such as 'it', 'that', and 'this' against the recent "
        "conversation, and do not restart the explanation from scratch."
        if plan.is_follow_up
        else "This is a new question; do not assume the student remembers an earlier topic unless the history shows it."
    )
    visual_rule = (
        f"A deterministic visual titled '{plan.visual_title}' will appear immediately after your written "
        "answer. Refer to it in one short sentence and tell the student what to notice. Do not claim it "
        "was independently verified, and do not describe every label."
        if plan.visual_expected
        else "No diagram will be shown for this turn. Do not promise or imply that one is attached."
    )
    example_rule = (
        "- The student explicitly asked for an example: include one concrete worked example rather than a "
        "generic statement.\n"
        if plan.example_requested
        else ""
    )
    quality = "\n".join(f"- {rule}" for rule in _TEACHING_QUALITY_RULES)
    return f"""Adaptive teaching guidance for this turn:
- Detected student intent: {plan.intent_label} ({plan.intent})
- Teaching depth: {plan.depth}
- Length target: {plan.length_hint}
- Recommended response structure (adapt it, do not force every heading):
{structure}
- {follow_up_rule}
- {visual_rule}
Teaching quality rules:
{quality}{example_rule}
- Do not output HTML, JavaScript, SVG, Mermaid, or diagram source. The application supplies any visual.
- Do not claim that a visual or answer has passed independent academic verification."""


__all__ = [
    "DEPTH_ADVANCED",
    "DEPTH_BEGINNER",
    "DEPTH_INTERMEDIATE",
    "DEPTHS",
    "INTENTS",
    "INTENT_ADVANCED",
    "INTENT_BEGINNER",
    "INTENT_CODE",
    "INTENT_COMPARISON",
    "INTENT_CONCEPTUAL",
    "INTENT_DEBUGGING",
    "INTENT_DEFINITION",
    "INTENT_DETAILED",
    "INTENT_EXAM",
    "INTENT_FOLLOW_UP",
    "INTENT_MATH",
    "INTENT_REAL_WORLD",
    "INTENT_STEP_BY_STEP",
    "INTENT_SUMMARY",
    "TeachingPlan",
    "build_adaptive_teaching_block",
    "build_teaching_plan",
    "detect_depth",
    "detect_intent",
    "latest_student_question",
    "looks_like_follow_up",
]
