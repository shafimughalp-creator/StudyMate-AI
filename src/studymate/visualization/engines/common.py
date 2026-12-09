"""Shared helpers for Phase 6 subject visual engines.

These helpers are presentation/classification utilities only. They never invent
academic relationships: engines pass in content they can justify from the topic
and the Phase 3 blueprint, and every visual is accompanied by a caption, alt
text, and a textual outline.
"""

from __future__ import annotations

import html as _html
from typing import Iterable

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.models import (
    VisualControl,
    VisualExperienceSpec,
    VisualStep,
)

CONTROLS_PLAY: tuple[VisualControl, ...] = (
    VisualControl("prev", "Prev"),
    VisualControl("play", "Play"),
    VisualControl("next", "Next"),
    VisualControl("reset", "Reset"),
)
CONTROLS_STEP: tuple[VisualControl, ...] = (
    VisualControl("prev", "Prev"),
    VisualControl("next", "Next"),
    VisualControl("reset", "Reset"),
)


def esc(value: object) -> str:
    """Escape untrusted text for safe HTML/SVG embedding."""
    return _html.escape(str(value), quote=True)


def norm(text: str) -> str:
    """Case-fold and collapse whitespace for deterministic matching."""
    return " ".join(str(text).casefold().split())


def contains_any(text: str, *needles: str) -> bool:
    t = norm(text)
    return any(n in t for n in needles)


def has_token(text: str, *tokens: str) -> bool:
    """Whole-token match (avoids ``bfs`` matching ``subfs``)."""
    t = f" {norm(text)} "
    return any(f" {norm(tok)} " in t for tok in tokens)


def outline(lines: Iterable[str]) -> str:
    return "\n".join(f"- {line}" for line in lines)


def detect_unsupported(text: str, families: tuple[tuple[str, tuple[str, ...]], ...]) -> str | None:
    """Return the first known-but-unsupported family name, if any."""
    t = norm(text)
    for name, needles in families:
        if any(needle in t for needle in needles):
            return name
    return None


def unsupported_family(text: str, families: tuple[tuple[str, tuple[str, ...]], ...]) -> str | None:
    name = detect_unsupported(text, families)
    return f"unsupported:{name}" if name else None


def step(
    step_id: str,
    title: str,
    explanation: str,
    *,
    html: str = "",
    note: str = "",
    legend: str = "",
    extra: dict | None = None,
) -> VisualStep:
    """Build a scene step whose canvas is a server-rendered HTML fragment."""
    state: dict = {"kind": "scene", "html": html, "note": note, "legend": legend}
    if extra:
        state.update(extra)
    return VisualStep(step_id=step_id, title=title, explanation=explanation, state=state)


def scene_experience(
    blueprint: TopicAnalysis,
    *,
    experience_id: str,
    title: str,
    caption: str,
    alt_text: str,
    outline_text: str,
    steps: list[VisualStep],
    family: str,
    renderer: str = "scene_player",
    include_play: bool = True,
    speed_ms: int = 1200,
) -> VisualExperienceSpec:
    return VisualExperienceSpec(
        experience_id=experience_id,
        subject=blueprint.subject,
        topic=blueprint.original_topic,
        kind="html_svg",
        title=title,
        caption=caption,
        alt_text=alt_text,
        textual_outline=outline_text,
        interaction_mode="step",
        controls=CONTROLS_PLAY if include_play else CONTROLS_STEP,
        steps=tuple(steps),
        payload={
            "family": family,
            "default_speed_ms": speed_ms,
            "subject": blueprint.subject,
            "scope": "deterministic teaching visual",
        },
        renderer=renderer,
        status="generated",
    )


def unsupported_experience(
    blueprint: TopicAnalysis,
    *,
    family: str,
    guidance: str,
) -> VisualExperienceSpec:
    """Honest fallback: name the unsupported family and never show a wrong animation."""
    return VisualExperienceSpec(
        experience_id=f"unsupported-{norm(family).replace(' ', '-')}",
        subject=blueprint.subject,
        topic=blueprint.original_topic,
        kind="fallback_text",
        title=f"Specialized {family} visual not available yet",
        caption=(
            f"This topic was recognized as {family}, but StudyMate does not have a dedicated "
            f"{family} visual for this subject yet. An unrelated visualization is not shown, so the "
            "page cannot imply a misleading relationship."
        ),
        alt_text=f"No specialized {family} visualization is available for this topic.",
        textual_outline=outline(
            [
                f"Detected topic family: {family}.",
                guidance,
                "Use the blueprint structure diagrams and textual outline below for a safe overview.",
                "No unrelated subject visual is shown for this topic.",
            ]
        ),
        interaction_mode="none",
        controls=(),
        steps=(),
        payload={"family": "unsupported", "detected": family},
        renderer="fallback_text",
        fallback_reason=f"unsupported_specialized_family:{family}",
        status="generated",
    )
