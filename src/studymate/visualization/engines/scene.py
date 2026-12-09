"""Deterministic SVG/HTML scene primitives for subject visual engines.

Everything here is plain Python string composition using the standard library.
No external JavaScript libraries and no CDN assets are required.
"""

from __future__ import annotations

import math

from studymate.visualization.engines.common import esc

# Shared palette (matches the Data Structures player).
BG = "#141312"
PANEL = "#1e1c1a"
PANEL_2 = "#232220"
INK = "#f0ede8"
MUTED = "#a09890"
LINE = "#2e2b28"
EDGE = "#8a857f"
LIME = "#c5ff41"
SKY = "#7dd3fc"
AMBER = "#fbbf24"
ROSE = "#fb7185"
VIOLET = "#c4b5fd"
TEAL = "#5eead4"
GREEN_DARK = "#2a3320"
BLUE_DARK = "#1e3a4a"
AMBER_DARK = "#3f3418"

_CSS_WIDTH = 760


def svg(width: int, height: int, body: str, label: str) -> str:
    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(label)}" '
        'preserveAspectRatio="xMidYMin meet">'
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="10" fill="{BG}"/>'
        f"{body}</svg>"
    )


def text(
    x: float,
    y: float,
    value: object,
    *,
    size: int = 13,
    fill: str = INK,
    anchor: str = "middle",
    weight: int = 500,
    family: str = "ui-sans-serif,system-ui,Segoe UI,Roboto,Arial,sans-serif",
) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}" font-family="{family}">{esc(value)}</text>'
    )


def wrap(value: str, max_chars: int) -> list[str]:
    words = str(value).split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def multiline(
    x: float,
    y: float,
    value: str,
    *,
    max_chars: int = 22,
    size: int = 12,
    fill: str = INK,
    weight: int = 500,
    anchor: str = "middle",
    line_h: int | None = None,
) -> tuple[str, float]:
    line_h = line_h or size + 4
    parts = []
    for i, line_text in enumerate(wrap(value, max_chars)):
        parts.append(
            text(x, y + i * line_h, line_text, size=size, fill=fill, anchor=anchor, weight=weight)
        )
    return "".join(parts), y + len(wrap(value, max_chars)) * line_h


def box(
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fill: str = PANEL,
    stroke: str = "#5a5754",
    rx: int = 12,
    width: float = 1.5,
) -> str:
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'
    )


def arrow(x1: float, y1: float, x2: float, y2: float, *, color: str = EDGE, width: float = 2.0) -> str:
    angle = math.atan2(y2 - y1, x2 - x1)
    head = 9.0
    base_x = x2 - head * math.cos(angle)
    base_y = y2 - head * math.sin(angle)
    perp_x, perp_y = -math.sin(angle), math.cos(angle)
    p1 = (base_x + perp_x * 5, base_y + perp_y * 5)
    p2 = (base_x - perp_x * 5, base_y - perp_y * 5)
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{base_x:.1f}" y2="{base_y:.1f}" '
        f'stroke="{color}" stroke-width="{width}"/>'
        f'<polygon points="{x2:.1f},{y2:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{color}"/>'
    )


def chip(
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str = "",
    *,
    active: bool = False,
    accent: str = LIME,
    max_chars: int = 20,
) -> tuple[str, str]:
    """Draw a labelled card. Returns (markup, accent color used)."""
    fill = GREEN_DARK if active else PANEL_2
    stroke = accent if active else "#5a5754"
    parts = [box(x, y, w, h, fill=fill, stroke=stroke, width=2.4 if active else 1.4)]
    title_lines = wrap(title, max_chars)
    subtitle_lines = wrap(subtitle, max_chars + 4) if subtitle else []
    total = len(title_lines) * 16 + len(subtitle_lines) * 13
    start = y + (h - total) / 2 + 12
    cursor = start
    for line_text in title_lines:
        parts.append(text(x + w / 2, cursor, line_text, size=12.5, weight=700))
        cursor += 16
    for line_text in subtitle_lines:
        parts.append(text(x + w / 2, cursor, line_text, size=10.5, fill=MUTED, weight=500))
        cursor += 13
    return "".join(parts), stroke


def chain(
    items: list[dict],
    active: int,
    *,
    vertical: bool = True,
    width: int = _CSS_WIDTH,
    box_h: int = 72,
    gap: int = 26,
    accent: str = LIME,
) -> str:
    """Vertical or horizontal process chain with the active item highlighted."""
    n = len(items)
    if n == 0:
        return svg(width, 80, text(width / 2, 44, "No steps"), "empty process")
    if vertical:
        margin = 56
        bw = width - margin * 2
        height = 20 + n * box_h + (n - 1) * gap
        parts = []
        for i, item in enumerate(items):
            x = margin
            y = 16 + i * (box_h + gap)
            draw, _ = chip(
                x,
                y,
                bw,
                box_h,
                item.get("title", ""),
                item.get("subtitle", ""),
                active=(i == active),
                accent=accent,
                max_chars=64,
            )
            parts.append(draw)
            if i < n - 1:
                parts.append(
                    arrow(
                        width / 2,
                        y + box_h,
                        width / 2,
                        y + box_h + gap,
                        color=LIME if i < active else EDGE,
                    )
                )
        return svg(width, height, "".join(parts), "process flow")
    # horizontal
    margin = 20
    gap_x = 22
    bw = (width - margin * 2 - gap_x * (n - 1)) / n
    height = box_h + 32
    parts = []
    for i, item in enumerate(items):
        x = margin + i * (bw + gap_x)
        y = 16
        draw, _ = chip(
            x,
            y,
            bw,
            box_h,
            item.get("title", ""),
            item.get("subtitle", ""),
            active=(i == active),
            accent=accent,
            max_chars=max(8, int(bw / 7)),
        )
        parts.append(draw)
        if i < n - 1:
            parts.append(
                arrow(x + bw, y + box_h / 2, x + bw + gap_x, y + box_h / 2, color=LIME if i < active else EDGE)
            )
    return svg(width, height, "".join(parts), "process flow")


def hub(center: str, spokes: list[str], *, active: int = -1, width: int = _CSS_WIDTH, height: int = 360) -> str:
    """Hub-and-spoke diagram used for stakeholder / relationship maps."""
    cx, cy = width / 2, height / 2
    r = 52
    parts = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{GREEN_DARK}" stroke="{LIME}" stroke-width="2.5"/>']
    parts.append(text(cx, cy + 5, center, size=13, weight=700))
    positions = []
    for i, label in enumerate(spokes):
        angle = -math.pi / 2 + (2 * math.pi * i / max(1, len(spokes)))
        px = cx + (width * 0.34) * math.cos(angle)
        py = cy + (height * 0.36) * math.sin(angle)
        positions.append((px, py))
    for i, (label, (px, py)) in enumerate(zip(spokes, positions)):
        is_active = i == active
        parts.append(
            f'<line x1="{cx}" y1="{cy}" x2="{px:.1f}" y2="{py:.1f}" '
            f'stroke="{LIME if is_active else EDGE}" stroke-width="{3 if is_active else 1.6}"/>'
        )
        w, h = 150, 52
        parts.append(
            box(px - w / 2, py - h / 2, w, h, fill=GREEN_DARK if is_active else PANEL_2,
                stroke=LIME if is_active else "#5a5754", width=2.2 if is_active else 1.3)
        )
        body, _ = multiline(px, py + 4, label, max_chars=20, size=11.5, weight=650)
        parts.append(body)
    return svg(width, height, "".join(parts), "relationship map")


def timeline(items: list[dict], active: int, *, width: int = _CSS_WIDTH, accent: str = SKY) -> str:
    n = len(items)
    row = 74
    height = 24 + n * row
    parts = [f'<line x1="42" y1="26" x2="42" y2="{height - 22}" stroke="{EDGE}" stroke-width="3"/>']
    for i, item in enumerate(items):
        y = 34 + i * row
        is_active = i == active
        color = accent if is_active else "#5a5754"
        parts.append(
            f'<circle cx="42" cy="{y}" r="{10 if is_active else 7}" fill="{color}" stroke="{BG}" stroke-width="3"/>'
        )
        parts.append(text(68, y - 2, item.get("title", ""), size=13, fill=INK, anchor="start", weight=700 if is_active else 500))
        if item.get("subtitle"):
            parts.append(text(68, y + 15, item.get("subtitle", ""), size=11, fill=MUTED, anchor="start"))
    return svg(width, height, "".join(parts), "timeline")


def bar_chart(
    labels: list[str],
    values: list[float],
    *,
    active: int = -1,
    width: int = _CSS_WIDTH,
    height: int = 300,
    unit: str = "",
    accent: str = SKY,
    value_labels: list[str] | None = None,
) -> str:
    if not values:
        return svg(width, 120, text(width / 2, 60, "No data", fill=MUTED), "empty chart")
    left, right, top, bottom = 58, 24, 30, 52
    plot_w = width - left - right
    plot_h = height - top - bottom
    max_v = max(values) or 1
    n = len(values)
    slot = plot_w / n
    bar_w = min(66.0, slot * 0.58)
    parts = []
    for g in range(5):
        gy = top + plot_h * g / 4
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width - right}" y2="{gy:.1f}" stroke="{LINE}" stroke-width="1"/>')
        parts.append(text(left - 8, gy + 4, f"{max_v * (4 - g) / 4:.0f}", size=10, fill=MUTED, anchor="end"))
    for i, (label, value) in enumerate(zip(labels, values)):
        bh = (value / max_v) * plot_h if max_v else 0
        x = left + i * slot + (slot - bar_w) / 2
        y = top + plot_h - bh
        is_active = i == active
        parts.append(
            box(x, y, bar_w, bh, fill=GREEN_DARK if is_active else PANEL_2,
                stroke=accent if is_active else "#5a5754", width=2.2 if is_active else 1.2, rx=6)
        )
        shown = (value_labels or [f"{v:g}{unit}" for v in values])[i]
        parts.append(text(x + bar_w / 2, y - 6, shown, size=11, weight=650))
        for j, line_text in enumerate(wrap(label, 12)):
            parts.append(text(x + bar_w / 2, top + plot_h + 18 + j * 12, line_text, size=10, fill=MUTED))
    parts.append(f'<line x1="{left}" y1="{top + plot_h}" x2="{width - right}" y2="{top + plot_h}" stroke="{EDGE}" stroke-width="2"/>')
    return svg(width, height, "".join(parts), "bar chart")


def line_chart(
    labels: list[str],
    series: list[dict],
    *,
    width: int = _CSS_WIDTH,
    height: int = 300,
    unit: str = "",
    active: int = -1,
) -> str:
    if not labels or not series:
        return svg(width, 120, text(width / 2, 60, "No data", fill=MUTED), "empty chart")
    left, right, top, bottom = 58, 26, 34, 52
    plot_w = width - left - right
    plot_h = height - top - bottom
    all_values = [float(v) for s in series for v in s.get("values", [])]
    max_v = max(all_values) or 1
    min_v = min(0.0, min(all_values))
    span = (max_v - min_v) or 1
    n = len(labels)
    parts = []
    for g in range(5):
        gy = top + plot_h * g / 4
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width - right}" y2="{gy:.1f}" stroke="{LINE}" stroke-width="1"/>')
        parts.append(text(left - 8, gy + 4, f"{max_v - span * g / 4:.0f}{unit}", size=10, fill=MUTED, anchor="end"))
    for i, label in enumerate(labels):
        x = left + (plot_w * i / max(1, n - 1))
        parts.append(text(x, top + plot_h + 20, label, size=10, fill=MUTED))
    for s in series:
        pts = []
        for i, value in enumerate(s.get("values", [])):
            x = left + (plot_w * i / max(1, n - 1))
            y = top + plot_h - ((float(value) - min_v) / span) * plot_h
            pts.append((x, y))
        color = s.get("color", SKY)
        if len(pts) > 1:
            d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            parts.append(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round"/>')
        for i, (x, y) in enumerate(pts):
            is_active = i == active
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{6 if is_active else 4}" fill="{BG}" stroke="{color}" stroke-width="3"/>'
            )
    legend_x = left
    for s in series:
        color = s.get("color", SKY)
        parts.append(f'<line x1="{legend_x}" y1="{height - 16}" x2="{legend_x + 18}" y2="{height - 16}" stroke="{color}" stroke-width="3"/>')
        parts.append(text(legend_x + 24, height - 12, s.get("name", ""), size=10, fill=MUTED, anchor="start"))
        legend_x += 24 + max(60, len(s.get("name", "")) * 6)
    return svg(width, height, "".join(parts), "line chart")


def table(headers: list[str], rows: list[list[str]], *, highlight: int = -1, dense: bool = False) -> str:
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body_rows = []
    for i, row in enumerate(rows):
        cls = ' class="hl"' if i == highlight else ""
        cells = "".join(f"<td>{esc(cell)}</td>" for cell in row)
        body_rows.append(f"<tr{cls}>{cells}</tr>")
    size = "font-size:12px" if dense else "font-size:13px"
    return (
        f'<div class="tablewrap"><table class="sm-table" style="{size}">'
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(body_rows)}</tbody></table></div>"
    )


def pills(items: list[tuple[str, str]]) -> str:
    return '<div class="pillrow">' + "".join(
        f'<span class="pill" style="border-color:{color};color:{color}">{esc(label)}</span>'
        for label, color in items
    ) + "</div>"


def callout(title: str, body: str, *, tone: str = "info") -> str:
    color = {"info": SKY, "warn": AMBER, "good": LIME, "bad": ROSE}.get(tone, SKY)
    return (
        f'<div class="callout" style="border-color:{color}">'
        f'<div class="callout-title" style="color:{color}">{esc(title)}</div>'
        f'<div class="callout-body">{esc(body)}</div></div>'
    )


def uml_class(
    x: float,
    y: float,
    w: float,
    title: str,
    attributes: list[str],
    methods: list[str],
    *,
    active: bool = False,
    accent: str = LIME,
) -> tuple[str, float]:
    """Draw a UML class box with attributes and methods. Returns (markup, height)."""
    head_h = 30
    row_h = 17
    body_h = 8 + len(attributes) * row_h
    method_h = (8 + len(methods) * row_h) if methods else 0
    h = head_h + body_h + method_h + 8
    parts = [box(x, y, w, h, fill=PANEL_2, stroke=accent if active else "#5a5754",
                 width=2.2 if active else 1.3, rx=8)]
    parts.append(
        f'<line x1="{x:.1f}" y1="{y + head_h:.1f}" x2="{x + w:.1f}" y2="{y + head_h:.1f}" stroke="{LINE}"/>'
    )
    parts.append(text(x + w / 2, y + 20, title, size=12.5, weight=700))
    cursor = y + head_h + 15
    for attribute in attributes:
        parts.append(text(x + 10, cursor, attribute, size=10.5, fill="#d9d4cc", anchor="start"))
        cursor += row_h
    if methods:
        parts.append(
            f'<line x1="{x:.1f}" y1="{cursor - 6:.1f}" x2="{x + w:.1f}" y2="{cursor - 6:.1f}" stroke="{LINE}"/>'
        )
        cursor += 8
        for method in methods:
            parts.append(text(x + 10, cursor, method, size=10.5, fill="#a7d7ff", anchor="start"))
            cursor += row_h
    return "".join(parts), h


def sequence_diagram(
    participants: list[str],
    messages: list[dict],
    *,
    active: int = -1,
    width: int = _CSS_WIDTH,
    height: int = 330,
) -> str:
    """Simple UML sequence diagram: lifelines plus ordered messages."""
    n = max(1, len(participants))
    header_w = min(160.0, (width - 80) / n - 16)
    top = 14
    header_h = 36
    xs = [width * (i + 0.5) / n for i in range(n)]
    parts = []
    for i, name in enumerate(participants):
        x = xs[i]
        parts.append(
            box(x - header_w / 2, top, header_w, header_h, fill=GREEN_DARK, stroke=LIME, width=1.8, rx=8)
        )
        parts.append(text(x, top + 23, name, size=12, weight=700))
        parts.append(
            f'<line x1="{x:.1f}" y1="{top + header_h}" x2="{x:.1f}" y2="{height - 18}" '
            f'stroke="#5a5754" stroke-width="1.6" stroke-dasharray="5 5"/>'
        )
    y = top + header_h + 34
    for index, message in enumerate(messages):
        source = message.get("from", 0)
        target = message.get("to", 0)
        label = message.get("label", "")
        if source >= n or target >= n:
            continue
        color = LIME if index == active else EDGE
        parts.append(arrow(xs[source], y, xs[target], y, color=color, width=2.6 if index == active else 1.8))
        parts.append(text((xs[source] + xs[target]) / 2, y - 8, label, size=11, weight=650 if index == active else 500))
        y += 42
    return svg(width, height, "".join(parts), "sequence diagram")


def pyramid(label: str, levels: list[dict], *, active: int = -1, width: int = _CSS_WIDTH, height: int = 300, accent: str = SKY) -> str:
    """Stacked pyramid used for test levels / priority models."""
    n = max(1, len(levels))
    top = 22
    tier_h = (height - top - 30) / n
    min_w = width * 0.30
    max_w = width * 0.82
    parts = []
    for i, level in enumerate(levels):
        w = min_w + (max_w - min_w) * (i / max(1, n - 1)) if n > 1 else max_w
        x = (width - w) / 2
        y = top + i * tier_h
        is_active = i == active
        parts.append(
            box(x + 3, y + 3, w, tier_h - 10, fill=GREEN_DARK if is_active else PANEL_2,
                stroke=accent if is_active else "#5a5754", width=2.2 if is_active else 1.3, rx=8)
        )
        title_lines = wrap(level.get("title", ""), 26)
        start = y + (tier_h - 10) / 2 - (len(title_lines) - 1) * 8
        for j, line_text in enumerate(title_lines):
            parts.append(text(width / 2, start + j * 16 + 4, line_text, size=12.5, weight=700))
        if level.get("subtitle"):
            parts.append(text(width / 2, start + len(title_lines) * 16 + 2, level["subtitle"], size=10.5, fill=MUTED))
    return svg(width, height, "".join(parts), label)


def git_branch(active: int, *, width: int = _CSS_WIDTH, height: int = 280) -> str:
    """Fixed teaching graph: branch from main, commit, merge back."""
    main_y, feature_y = 92, 186
    parts = [
        text(24, main_y + 4, "main", size=11, fill=MUTED, anchor="start"),
        text(24, feature_y + 4, "feature", size=11, fill=MUTED, anchor="start"),
        f'<line x1="74" y1="{main_y}" x2="{width - 34}" y2="{main_y}" stroke="#5a5754" stroke-width="2"/>',
        f'<line x1="270" y1="{feature_y}" x2="560" y2="{feature_y}" stroke="#5a5754" stroke-width="2"/>',
        f'<path d="M 240 {main_y} C 275 {main_y}, 275 {feature_y}, 310 {feature_y}" fill="none" stroke="{EDGE}" stroke-width="2"/>',
        f'<path d="M 540 {feature_y} C 570 {feature_y}, 570 {main_y}, 600 {main_y}" fill="none" stroke="{EDGE}" stroke-width="2"/>',
    ]
    main_commits = [(110, "C1"), (240, "C2"), (600, "C5"), (690, "C6")]
    feature_commits = [(310, "C3"), (540, "C4")]
    active_set = {
        0: {"C1", "C2"},
        1: {"C3"},
        2: {"C4"},
        3: {"C4"},
        4: {"C5", "C6"},
    }.get(active, set())
    for x, label in main_commits:
        on = label in active_set
        parts.append(f'<circle cx="{x}" cy="{main_y}" r="16" fill="{GREEN_DARK if on else PANEL_2}" stroke="{LIME if on else "#9a9590"}" stroke-width="2.4"/>')
        parts.append(text(x, main_y + 4, label, size=10.5, weight=700))
    for x, label in feature_commits:
        on = label in active_set
        parts.append(f'<circle cx="{x}" cy="{feature_y}" r="16" fill="{GREEN_DARK if on else PANEL_2}" stroke="{LIME if on else "#9a9590"}" stroke-width="2.4"/>')
        parts.append(text(x, feature_y + 4, label, size=10.5, weight=700))
    labels = {
        0: ("Start from main", 110, main_y - 34),
        1: ("Create a feature branch", 310, feature_y + 36),
        2: ("Commit changes", 540, feature_y + 36),
        3: ("Open for review", 540, feature_y + 58),
        4: ("Merge back to main", 645, main_y - 34),
    }
    if active in labels:
        caption, x, y = labels[active]
        parts.append(text(x, y, caption, size=11.5, fill=LIME, weight=700))
    return svg(width, height, "".join(parts), "git branch graph")
