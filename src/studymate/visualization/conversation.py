"""Conversational visual selection (Phase 7 Stage 2).

Ask StudyMate AI must be able to show a Phase 6 subject visual inside a normal
conversation, without sending the student to the standalone Analyze Topic or
Visual Learning sections.

This module is the bridge.  It builds a small, deterministic blueprint from the
student's question, routes it through the existing subject engine registry and
the existing :class:`VisualLearningService`, and returns only validated,
server-generated experiences.  Model-generated HTML, SVG, JavaScript, or
diagram source is never accepted.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Iterable, Sequence

from studymate.ai.teaching import (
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
    detect_intent,
    looks_like_follow_up,
)
from studymate.analysis.models import (
    DEPTH_INTERMEDIATE,
    SCHEMA_VERSION,
    SCOPE_IN_SCOPE,
    AcademicDepth,
    Ambiguity,
    TechnicalContent,
    TopicAnalysis,
)
from studymate.visualization.models import VisualExperienceSpec
from studymate.visualization.service import VisualLearningService
from studymate.visualization.visual_planner import plan_concept_aware_visuals

LOGGER = logging.getLogger("studymate.visualization.conversation")

MAX_CONVERSATION_VISUALS = 3

MODE_NONE = "none"
MODE_DIAGRAM = "diagram"
MODE_UNSUPPORTED = "unsupported"

_ALLOWED_KINDS = frozenset({"html_svg", "graphviz"})
_ALLOWED_RENDERERS = frozenset({"scene_player", "ds_step_player", "graphviz"})

# Tags and attributes that must never appear in anything rendered from a visual
# output.  The Phase 6 engines are trusted, but the boundary is validated so a
# future engine bug or injected model data cannot become executable content.
_FORBIDDEN_MARKUP = re.compile(
    r"<\s*/?\s*(script|iframe|object|embed|form|base|link|meta)\b"
    r"|\bjavascript\s*:"
    r"|\bdata\s*:\s*text/html"
    r"|\bsrcdoc\s*="
    r"|\bon[a-z]{3,}\s*=",
    re.IGNORECASE,
)

_EXPLICIT_VISUAL = re.compile(
    r"\b(diagram|visuali[sz]e|visual|draw|sketch|chart|graph|picture|illustrate|flowchart)\b",
    re.IGNORECASE,
)
_DIAGRAM_REFERENCE = re.compile(
    r"\b(diagram|visual|picture|chart|graphic|flowchart|drawing)\b",
    re.IGNORECASE,
)
_REUSE_REFERENCE = re.compile(
    r"\b(again|repeat|simpler|simplify|explain that|explain this|why does (that|this)|"
    r"how does (that|this)|what happens if|tell me more|go deeper|clarify)\b",
    re.IGNORECASE,
)

_TEXT_FIRST_INTENTS = frozenset(
    {INTENT_DEFINITION, INTENT_SUMMARY, INTENT_EXAM}
)

# Distinctive vocabulary per approved subject.  The Phase 6 engines match broad
# keywords, so a Data Structures question containing "binary search tree" could
# otherwise trigger the Programming engine's "binary search" trace or the
# Computer Assembly engine's physical "insertion" steps.  A visual is suppressed
# when the question clearly belongs to a different subject and contains none of
# the selected subject's own distinctive terms.
_SUBJECT_TERMS: dict[str, tuple[str, ...]] = {
    "Data Structures": (
        "binary search tree",
        "binary tree",
        "bst",
        "avl",
        "linked list",
        "stack",
        "queue",
        "heap",
        "hash table",
        "hash map",
        "red-black",
        "tree traversal",
        "graph traversal",
        "insertion sort",
        "merge sort",
        "quick sort",
        "breadth-first",
        "depth-first",
    ),
    "Programming for AI": (
        "python",
        "for loop",
        "while loop",
        "function",
        "variable",
        "recursion",
        "class",
        "object-oriented",
        "exception",
        "dictionary",
        "linear search",
        "pseudocode",
    ),
    "Software Engineering": (
        "software development life cycle",
        "sdlc",
        "waterfall",
        "agile",
        "scrum",
        "requirements",
        "uml",
        "unit testing",
        "version control",
        "design pattern",
        "ci/cd",
    ),
    "Computer Assembly": (
        "cpu",
        "ram",
        "motherboard",
        "psu",
        "gpu",
        "ssd",
        "hdd",
        "thermal paste",
        "heatsink",
        "esd",
        "bios",
        "atx",
        "sata",
    ),
    "Professional Practices": (
        "code of conduct",
        "code of ethics",
        "intellectual property",
        "copyright",
        "plagiarism",
        "gdpr",
        "confidentiality",
        "whistleblowing",
        "professional body",
        "ethical decision",
    ),
    "Civics and Economy": (
        "supply",
        "demand",
        "inflation",
        "gdp",
        "market",
        "government",
        "legislation",
        "election",
        "judiciary",
        "parliament",
        "fiscal",
        "monetary",
    ),
}


def _mentions_term(text: str, term: str) -> bool:
    return re.search(rf"\b{re.escape(term)}\b", text, re.IGNORECASE) is not None


def question_belongs_to_another_subject(subject: str, question: str) -> bool:
    """True when the question's distinctive vocabulary belongs to another subject."""
    text = str(question or "")
    if any(_mentions_term(text, term) for term in _SUBJECT_TERMS.get(subject, ())):
        return False
    for other, terms in _SUBJECT_TERMS.items():
        if other == subject:
            continue
        if any(_mentions_term(text, term) for term in terms):
            return True
    return False

_ELIGIBLE_INTENTS = frozenset(
    {
        INTENT_BEGINNER,
        INTENT_DETAILED,
        INTENT_ADVANCED,
        INTENT_STEP_BY_STEP,
        INTENT_CODE,
        INTENT_DEBUGGING,
        INTENT_MATH,
        INTENT_REAL_WORLD,
        INTENT_CONCEPTUAL,
    }
)


@dataclass(frozen=True, slots=True)
class ConversationVisualPlan:
    """One deterministic decision about a conversational visual."""

    subject: str
    question: str
    intent: str
    mode: str = MODE_NONE
    reason: str = ""
    source_question: str = ""
    explicit_request: bool = False
    family: str = ""
    experiences: tuple[VisualExperienceSpec, ...] = field(default_factory=tuple)

    @property
    def title(self) -> str:
        return self.experiences[0].title if self.experiences else ""

    @property
    def has_diagram(self) -> bool:
        return self.mode == MODE_DIAGRAM and bool(self.experiences)

    def to_dict(self) -> dict[str, object]:
        return {
            "subject": self.subject,
            "question": self.question,
            "intent": self.intent,
            "mode": self.mode,
            "reason": self.reason,
            "source_question": self.source_question,
            "explicit_request": self.explicit_request,
            "family": self.family,
            "experiences": [experience.to_dict() for experience in self.experiences],
        }


def has_explicit_visual_request(question: str) -> bool:
    return bool(_EXPLICIT_VISUAL.search(str(question or "")))


def _looks_like_reuse(question: str) -> bool:
    return bool(_REUSE_REFERENCE.search(str(question or "")))


def _mentions_diagram(question: str) -> bool:
    return bool(_DIAGRAM_REFERENCE.search(str(question or "")))


def conversation_blueprint(subject_name: str, question: str) -> TopicAnalysis:
    """Build the minimal, honest blueprint used only for visual routing.

    The Phase 6 engines classify from ``original_topic`` and
    ``interpreted_topic``.  They do not invent relationships from missing
    blueprint fields, so this minimal object is sufficient and cannot claim an
    analysis that was never performed.
    """
    text = str(question or "").strip()
    return TopicAnalysis(
        schema_version=SCHEMA_VERSION,
        subject=subject_name,
        original_topic=text,
        interpreted_topic=text,
        scope_status=SCOPE_IN_SCOPE,
        scope_notes=(
            "Conversational visual routing only: the question is treated as in-scope "
            "for the selected subject. No full topic analysis was requested."
        ),
        topic_summary=text[:400],
        academic_scope=f"Conversational explanation in {subject_name}.",
        learning_objectives=(),
        core_concepts=(),
        learning_sequence=(),
        academic_depth=AcademicDepth(
            level=DEPTH_INTERMEDIATE,
            rationale="Selected from a live conversational question, not a full topic analysis.",
        ),
        boundaries=(),
        assumptions=(
            "Visual selection uses deterministic keyword matching over the student's question.",
            "Only a supported Phase 6 subject visual can be shown; no diagram is invented.",
        ),
        ambiguity=Ambiguity(False, "", ()),
        subtopics=(),
        prerequisites=(),
        relevant_examples=(),
        recommended_visualisations=(),
        technical_content=TechnicalContent(),
        exam_focus=(),
    )


def _markup_is_safe(value: object) -> bool:
    return not _FORBIDDEN_MARKUP.search(str(value or ""))


def experience_is_safe(experience: object) -> bool:
    """Return True only for a complete, server-generated, non-executable visual."""
    if not isinstance(experience, VisualExperienceSpec):
        return False
    if experience.status != "generated":
        return False
    if experience.kind not in _ALLOWED_KINDS:
        return False
    if experience.renderer not in _ALLOWED_RENDERERS:
        return False
    if experience.kind == "graphviz" and not str(experience.dot_source or "").strip():
        return False
    if not (experience.title.strip() and experience.caption.strip() and experience.textual_outline.strip()):
        return False
    if not _markup_is_safe(experience.title) or not _markup_is_safe(experience.caption):
        return False
    for step in experience.steps:
        state = step.state or {}
        for value in state.values():
            if isinstance(value, str) and not _markup_is_safe(value):
                return False
            if isinstance(value, dict):
                if any(isinstance(item, str) and not _markup_is_safe(item) for item in value.values()):
                    return False
    return True


def sanitize_experiences(
    experiences: Iterable[object],
    *,
    max_visuals: int = MAX_CONVERSATION_VISUALS,
) -> tuple[VisualExperienceSpec, ...]:
    """Deduplicate, validate, and cap visual outputs for one answer."""
    if max_visuals <= 0:
        return ()
    accepted: list[VisualExperienceSpec] = []
    seen: set[str] = set()
    for experience in experiences:
        if len(accepted) >= max_visuals:
            break
        if not experience_is_safe(experience):
            continue
        assert isinstance(experience, VisualExperienceSpec)
        key = experience.experience_id or experience.title
        if key in seen:
            continue
        seen.add(key)
        accepted.append(experience)
    return tuple(accepted)


def _none(subject: str, question: str, intent: str, reason: str, *, explicit: bool) -> ConversationVisualPlan:
    return ConversationVisualPlan(
        subject=subject,
        question=question,
        intent=intent,
        mode=MODE_NONE,
        reason=reason,
        explicit_request=explicit,
    )


def _unsupported(
    subject: str,
    question: str,
    intent: str,
    reason: str,
    *,
    explicit: bool,
    source_question: str = "",
    family: str = "",
) -> ConversationVisualPlan:
    return ConversationVisualPlan(
        subject=subject,
        question=question,
        intent=intent,
        mode=MODE_UNSUPPORTED,
        reason=reason,
        source_question=source_question or question,
        explicit_request=explicit,
        family=family,
    )


def _try_engine(
    subject: str,
    source_question: str,
    *,
    question: str,
    intent: str,
    explicit: bool,
) -> ConversationVisualPlan:
    # Step 2C: concept-aware planner first ONLY for known critical misroutes where
    # existing keyword routing can be misleading (DS recursion -> generic stack;
    # PFAI list comprehension -> generic collections). This preserves all other
    # existing Phase 6 engine behavior.
    try:
        concept_plan = plan_concept_aware_visuals(
            subject,
            source_question,
            intent=intent,
            explicit=explicit,
        )
    except Exception as exc:  # defensive: planner must never break chat
        LOGGER.warning("Concept-aware visual planning failed safely: %s", type(exc).__name__)
        concept_plan = None

    if concept_plan is not None and concept_plan.mode == MODE_DIAGRAM and concept_plan.family in {
        "recursion_factorial",
        "list_comprehension_transform",
    }:
        safe = sanitize_experiences(concept_plan.experiences)
        if safe:
            return ConversationVisualPlan(
                subject=subject,
                question=question,
                intent=intent,
                mode=MODE_DIAGRAM,
                reason=concept_plan.reason or "A concept-aware visual matched this question.",
                source_question=source_question,
                explicit_request=explicit,
                family=concept_plan.family,
                experiences=safe,
            )

    if question_belongs_to_another_subject(subject, source_question):
        return _none(
            subject,
            question,
            intent,
            "The question uses another subject's terminology, so this answer stays text-only rather "
            "than showing a visual from the wrong subject.",
            explicit=explicit,
        )

    blueprint = conversation_blueprint(subject, source_question)
    try:
        result = VisualLearningService().run(blueprint)
    except Exception as exc:  # defensive: a visual must never break the chat
        LOGGER.warning("Conversational visual selection failed safely: %s", type(exc).__name__)
        result = None

    engine_unsupported_reason = ""
    engine_unsupported_family = ""
    if result is not None:
        for experience in result.experiences:
            family = str((experience.payload or {}).get("family") or "")
            if experience.kind == "fallback_text" or family == "unsupported":
                engine_unsupported_reason = experience.caption or "No specialized visual is available for this topic."
                engine_unsupported_family = family
                break
        if not engine_unsupported_reason:
            safe = sanitize_experiences(result.experiences)
            if safe:
                family = str((safe[0].payload or {}).get("family") or "")
                return ConversationVisualPlan(
                    subject=subject,
                    question=question,
                    intent=intent,
                    mode=MODE_DIAGRAM,
                    reason=(
                        f"A supported {subject} visual matched the {intent.replace('_', ' ')} question."
                    ),
                    source_question=source_question,
                    explicit_request=explicit,
                    family=family,
                    experiences=safe,
                )

    # Fallback: concept-aware planner handles cases existing engines do not support,
    # including unfamiliar-but-structurally-representable concepts. This never
    # overrides a supported specialized engine result (returned above).
    if concept_plan is not None and concept_plan.mode == MODE_DIAGRAM:
        safe = sanitize_experiences(concept_plan.experiences)
        if safe:
            return ConversationVisualPlan(
                subject=subject,
                question=question,
                intent=intent,
                mode=MODE_DIAGRAM,
                reason=concept_plan.reason or "A concept-aware visual matched this question.",
                source_question=source_question,
                explicit_request=explicit,
                family=concept_plan.family,
                experiences=safe,
            )

    if engine_unsupported_reason:
        return _unsupported(
            subject,
            question,
            intent,
            engine_unsupported_reason,
            explicit=explicit,
            source_question=source_question,
            family=engine_unsupported_family,
        )

    if concept_plan is not None and concept_plan.mode == MODE_UNSUPPORTED:
        return _unsupported(
            subject,
            question,
            intent,
            concept_plan.reason or "This concept could not be represented safely with an available visual renderer.",
            explicit=explicit,
            source_question=source_question,
            family=concept_plan.family,
        )

    if explicit and concept_plan is not None and concept_plan.reason:
        return _none(subject, question, intent, concept_plan.reason, explicit=explicit)

    return _none(
        subject,
        question,
        intent,
        "No supported visual matched this question closely enough.",
        explicit=explicit,
    )


def plan_conversation_visual(
    subject: str,
    question: str,
    *,
    previous_question: str | None = None,
    previous_visual: ConversationVisualPlan | None = None,
) -> ConversationVisualPlan:
    """Decide whether a conversational answer should include a visual.

    Rules, in order:
    1. Definitions, summaries, and exam prep stay text-first unless the student
       explicitly asks for a visual.
    2. Comparisons stay text-first; the Phase 6 engines visualize one concept at
       a time, so pretending to compare two would be misleading.
    3. A follow-up that refers back to an earlier diagram reuses that diagram.
    4. Other intents may use a visual when a subject engine recognizes the
       question.  Unsupported concepts return an honest text-only decision.
    """
    text = str(question or "").strip()
    if not text:
        return _none(subject, text, INTENT_DETAILED, "There is no question to visualize.", explicit=False)

    intent = detect_intent(text)
    explicit = has_explicit_visual_request(text)
    follow_up = looks_like_follow_up(text)

    # Reuse a diagram the student is explicitly referring back to.
    if (
        follow_up
        and previous_visual is not None
        and previous_visual.mode == MODE_DIAGRAM
        and previous_visual.experiences
        and _mentions_diagram(text)
    ):
        return ConversationVisualPlan(
            subject=subject,
            question=text,
            intent=intent,
            mode=MODE_DIAGRAM,
            reason="Reuses the diagram from the earlier answer the student is referring to.",
            source_question=previous_visual.source_question or previous_visual.question,
            explicit_request=explicit,
            family=previous_visual.family,
            experiences=previous_visual.experiences,
        )

    if intent == INTENT_COMPARISON:
        if explicit:
            return _unsupported(
                subject,
                text,
                intent,
                "A comparison would need two diagrams, and the approved subject engines visualize one "
                "concept at a time. The written comparison above is the reliable explanation.",
                explicit=True,
            )
        return _none(
            subject,
            text,
            intent,
            "Comparison answers are text-first so neither concept is misrepresented.",
            explicit=explicit,
        )

    if intent in _TEXT_FIRST_INTENTS and not explicit:
        return _none(
            subject,
            text,
            intent,
            "This answer is intentionally concise and does not need a diagram.",
            explicit=explicit,
        )

    if intent == INTENT_FOLLOW_UP and not explicit:
        # Continuity follow-ups (simplify, another example, why does this
        # happen) do not repeat an earlier diagram.  Repeating it would be a
        # stale visual; the diagram is reused only when the student explicitly
        # refers back to it, which is handled above.
        return _none(
            subject,
            text,
            intent,
            "Follow-up answers stay text-first unless they refer to an existing diagram.",
            explicit=explicit,
        )

    eligible = explicit or intent in _ELIGIBLE_INTENTS
    if not eligible:
        return _none(
            subject,
            text,
            intent,
            "No visual is needed for this kind of answer.",
            explicit=explicit,
        )

    current = _try_engine(subject, text, question=text, intent=intent, explicit=explicit)
    if current.mode != MODE_NONE or not follow_up:
        return current

    # Explicit visual requests on a follow-up may still inherit the previous
    # topic when the current wording has no keyword of its own.
    if previous_question and (_mentions_diagram(text) or _looks_like_reuse(text)):
        inherited = _try_engine(
            subject,
            str(previous_question),
            question=text,
            intent=intent,
            explicit=explicit,
        )
        if inherited.mode == MODE_DIAGRAM:
            return inherited

    if explicit:
        return _unsupported(
            subject,
            text,
            intent,
            "A diagram is not available for this specific question, so the explanation stays text-only.",
            explicit=True,
        )
    return current


def plan_from_history(
    subject: str,
    history: Sequence[dict[str, str]],
    *,
    previous_visual: ConversationVisualPlan | None = None,
) -> ConversationVisualPlan:
    """Convenience wrapper for tests and the UI: use the latest user message."""
    question = ""
    previous_question: str | None = None
    for item in reversed(list(history or [])):
        if not isinstance(item, dict) or item.get("role") != "user":
            continue
        if not question:
            question = str(item.get("content", "")).strip()
        else:
            previous_question = str(item.get("content", "")).strip()
            break
    return plan_conversation_visual(
        subject,
        question,
        previous_question=previous_question,
        previous_visual=previous_visual,
    )


__all__ = [
    "MAX_CONVERSATION_VISUALS",
    "MODE_DIAGRAM",
    "MODE_NONE",
    "MODE_UNSUPPORTED",
    "ConversationVisualPlan",
    "conversation_blueprint",
    "experience_is_safe",
    "has_explicit_visual_request",
    "plan_conversation_visual",
    "plan_from_history",
    "sanitize_experiences",
]
