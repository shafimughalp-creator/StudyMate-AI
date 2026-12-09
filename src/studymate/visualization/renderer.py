"""DOT rendering with strict escaping plus a textual outline."""

from __future__ import annotations

from studymate.visualization.builders import DiagramPlan
from studymate.visualization.models import VisualizationSpec
from studymate.visualization.profiles import SubjectVisualProfile, shape_for_role

MAX_LABEL_LINE_CHARS = 40


def escape_label(label: str) -> str:
    return (
        str(label)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", " ")
        .replace("\n", " ")
    )


def wrap_label(label: str, max_chars: int = MAX_LABEL_LINE_CHARS) -> str:
    """Wrap a label at word boundaries using DOT line breaks."""
    words = escape_label(label).split()
    lines: list[str] = []
    current = ""
    for word in words:
        if current and len(current) + 1 + len(word) > max_chars:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return "\\n".join(lines)


def render_dot(plan: DiagramPlan, profile: SubjectVisualProfile) -> str:
    lines = [
        f"digraph {plan.kind} {{",
        f"  rankdir={plan.layout};",
        '  graph [bgcolor="transparent"];',
        '  node [fontname="Helvetica", fontsize=11, style="rounded,filled", '
        'fillcolor="#1e1c1a", color="#2e2b28", fontcolor="#f0ede8"];',
        '  edge [color="#c5ff41", fontcolor="#a09890", fontsize=9];',
    ]
    for node in plan.nodes:
        shape = shape_for_role(node.role, profile)
        lines.append(f'  "{node.node_id}" [label="{wrap_label(node.label)}", shape={shape}];')
    for edge in plan.edges:
        lines.append(f'  "{edge.source_id}" -> "{edge.target_id}" [label="{edge.relation}"];')
    lines.append("}")
    return "\n".join(lines)


def outline_for(spec: VisualizationSpec) -> str:
    """Accessible text alternative for one diagram."""
    labels = {node.node_id: node.label for node in spec.nodes}
    lines = [f"{spec.title}: {spec.caption}"]
    for node in spec.nodes:
        lines.append(f"- {node.role}: {node.label}")
    for edge in spec.edges:
        lines.append(
            f"- {edge.relation}: {labels.get(edge.source_id, edge.source_id)} "
            f"to {labels.get(edge.target_id, edge.target_id)}"
        )
    if not spec.edges:
        lines.append("- No relationships beyond containment are asserted.")
    return "\n".join(lines)
