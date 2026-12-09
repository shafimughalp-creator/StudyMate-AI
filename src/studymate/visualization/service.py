"""Visual learning orchestration: blueprint -> selected, validated diagrams."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.builders import (
    DiagramPlan,
    plan_hierarchy,
    plan_prerequisite_map,
    plan_sequence_flow,
)
from studymate.visualization.errors import VisualizationInputError, VisualizationValidationError
from studymate.visualization.models import (
    VISUAL_SCHEMA_VERSION,
    VisualizationSpec,
    VisualizationValidationSummary,
    VisualExperienceSpec,
    VisualLearningResult,
)
from studymate.visualization.profiles import profile_for
from studymate.visualization.registry import engine_for_subject
from studymate.visualization.renderer import render_dot
from studymate.visualization.selection import select_views
from studymate.visualization.validation import validate_spec

_PLANNERS: dict[str, Callable] = {
    "hierarchy": plan_hierarchy,
    "sequence_flow": plan_sequence_flow,
    "prerequisite_map": plan_prerequisite_map,
}


class VisualLearningService:
    """Builds deterministic, blueprint-validated visual explanations."""

    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def _build_graphviz_specs(self, blueprint: TopicAnalysis) -> tuple[list[VisualizationSpec], list, tuple[str, ...]]:
        profile = profile_for(blueprint.subject)
        selection = select_views(blueprint, profile)
        specs: list[VisualizationSpec] = []
        checks = []
        for kind in selection.kinds:
            plan: DiagramPlan | None = _PLANNERS[kind](blueprint, profile)
            if plan is None:
                continue
            try:
                dot = render_dot(plan, profile)
                spec = VisualizationSpec(
                    diagram_id=kind,
                    kind=kind,
                    title=plan.title,
                    caption=plan.caption,
                    alt_text=plan.alt_text,
                    layout=plan.layout,
                    nodes=plan.nodes,
                    edges=plan.edges,
                    dot_source=dot,
                    status="generated",
                )
                checks.extend(validate_spec(spec, blueprint))
                specs.append(spec)
            except VisualizationValidationError as exc:
                specs.append(
                    VisualizationSpec(
                        diagram_id=kind,
                        kind=kind,
                        title=plan.title,
                        caption=plan.caption,
                        alt_text=plan.alt_text,
                        layout=plan.layout,
                        nodes=plan.nodes,
                        edges=plan.edges,
                        dot_source="",
                        status="failed",
                        error=str(exc)[:300],
                    )
                )
        return specs, checks, selection.reasons

    def run(self, blueprint: TopicAnalysis) -> VisualLearningResult:
        if not isinstance(blueprint, TopicAnalysis) or not blueprint.is_in_scope:
            raise VisualizationInputError()

        specs, checks, reasons = self._build_graphviz_specs(blueprint)
        experiences: list[VisualExperienceSpec] = []
        selection_reasons = list(reasons)

        engine = engine_for_subject(blueprint.subject)
        if engine is not None:
            try:
                if engine.supports(blueprint):
                    planned = engine.plan(blueprint)
                    for exp in planned:
                        # basic safety/structure validation
                        if exp.kind not in {"graphviz", "html_svg", "fallback_text"}:
                            continue
                        if not exp.title or not exp.caption or not exp.textual_outline:
                            continue
                        experiences.append(exp)
                    if experiences:
                        unsupported = [e for e in experiences if str(e.payload.get('family')) == 'unsupported' or e.kind == 'fallback_text']
                        if unsupported:
                            name = unsupported[0].payload.get('detected', 'specialized')
                            selection_reasons.insert(0, f"Detected {name} (unsupported specialized family). No unrelated visualization selected; showing honest fallback + blueprint diagrams.")
                        else:
                            selection_reasons.insert(0, f"Interactive {blueprint.subject} engine selected a supported visual experience for this topic.")
                    else:
                        selection_reasons.append("Subject engine did not produce a supported experience; Graphviz fallback used.")
                else:
                    selection_reasons.append("No specialized interactive visual matched this topic; Graphviz fallback used.")
            except Exception as exc:
                selection_reasons.append(f"Subject engine failed safely ({type(exc).__name__}); Graphviz fallback used.")

        summary = VisualizationValidationSummary(
            checks=tuple(checks),
            passed=bool(checks) and all(check.passed for check in checks),
        )
        return VisualLearningResult(
            schema_version=VISUAL_SCHEMA_VERSION,
            subject=blueprint.subject,
            topic=blueprint.original_topic,
            generated_at=self._clock().isoformat(timespec="seconds"),
            specs=tuple(specs),
            selection_reasons=tuple(selection_reasons),
            validation=summary,
            experiences=tuple(experiences),
        )
