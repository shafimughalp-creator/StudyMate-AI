"""Concept-aware visual planning for Ask StudyMate AI (Phase 7 Stage 2C).

This module decides whether a chat answer should include a visual, using Step 2B
knowledge maps as academic context and existing safe Phase 6/scene primitives as
the only rendering substrate. It never executes model-generated code and never
returns a misleading visual when the concept/structure is uncertain.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Sequence

from studymate.knowledge import load_all_knowledge_maps
from studymate.knowledge.models import Concept, KnowledgeMap
from studymate.visualization.engines.common import norm, outline, step
from studymate.visualization.engines.scene import (
    AMBER,
    BLUE_DARK,
    GREEN_DARK,
    INK,
    LIME,
    MUTED,
    PANEL_2,
    SKY,
    arrow,
    box,
    svg,
    text,
)
from studymate.visualization.models import VisualControl, VisualExperienceSpec

MAX_VISUALS = 3

DECISION_VISUAL_SUPPORTED = "visual_supported"
DECISION_NO_VISUAL_NEEDED = "no_visual_needed"
DECISION_UNSUPPORTED_REPRESENTATION = "unsupported_representation"
DECISION_INSUFFICIENT_INFORMATION = "insufficient_information"

CONTROLS = (
    VisualControl("prev", "Prev"),
    VisualControl("play", "Play"),
    VisualControl("next", "Next"),
    VisualControl("reset", "Reset"),
)


def _n(s: str) -> str:
    return norm(s)


def _mentions(text: str, *phrases: str) -> bool:
    t = _n(text)
    padded = f" {t} "
    for p in phrases:
        pn = _n(p)
        if not pn:
            continue
        if f" {pn} " in padded or pn in t:
            return True
    return False


def _has_phrase(text: str, phrase: str) -> bool:
    p = _n(phrase)
    if not p:
        return False
    return f" {p} " in f" {_n(text)} "


def _subject_map(maps: Sequence[KnowledgeMap], subject_name: str) -> KnowledgeMap | None:
    for m in maps:
        if m.subject_name == subject_name:
            return m
    needle = _n(subject_name).replace(" ", "_")
    for m in maps:
        if m.subject_id == needle:
            return m
    return None


def _score_concept(question: str, concept: Concept) -> int:
    q = _n(question)
    score = 0
    for name in (concept.name, *concept.alternative_names):
        nn = _n(name)
        if not nn:
            continue
        padded_q = f" {q} "
        padded_n = f" {nn} "
        if padded_n in padded_q:
            score = max(score, 100 + len(nn))
        elif nn in q:
            score = max(score, 65 + min(len(nn), 40))
        tokens = [t for t in re.findall(r"[a-z0-9]+", nn) if len(t) > 2]
        if len(tokens) >= 2 and all(t in q for t in tokens):
            score = max(score, 55 + len(tokens) * 3)
    return score


def _best_concepts(question: str, km: KnowledgeMap, *, limit: int = 5) -> list[Concept]:
    scored = []
    for c in km.concepts:
        s = _score_concept(question, c)
        if s > 0:
            scored.append((s, c))
    scored.sort(key=lambda x: (-x[0], x[1].concept_id))
    if not scored:
        return []
    top = scored[0][0]
    return [c for s, c in scored if s >= top - 15][:limit]


def _has_visual_relation(concept: Concept, family: str) -> bool:
    return any(v.family == family for v in concept.visual_relationships)


def _detect_factorial_n(question: str) -> int:
    q = _n(question)
    for pat in (r"factorial\s*\(\s*(\d+)\s*\)", r"factorial\s+of\s+(\d+)", r"\b(\d+)\s*!", r"\bfactorial\s+(\d+)\b"):
        m = re.search(pat, q)
        if m:
            return max(2, min(5, int(m.group(1))))
    return 3


def _scene_spec(
    *,
    subject: str,
    topic: str,
    experience_id: str,
    title: str,
    caption: str,
    alt_text: str,
    outline_text: str,
    steps: list,
    family: str,
    speed_ms: int = 1400,
) -> VisualExperienceSpec:
    return VisualExperienceSpec(
        experience_id=experience_id,
        subject=subject,
        topic=topic,
        kind="html_svg",
        title=title,
        caption=caption,
        alt_text=alt_text,
        textual_outline=outline_text,
        interaction_mode="step",
        controls=CONTROLS,
        steps=tuple(steps),
        payload={"family": family, "default_speed_ms": speed_ms, "subject": subject, "scope": "deterministic concept-aware visual"},
        renderer="scene_player",
        status="generated",
    )


def _factorial_returns(n: int) -> dict[int, int]:
    vals = {1: 1}
    for k in range(2, n + 1):
        vals[k] = k * vals[k - 1]
    return vals


def build_factorial_call_tree(subject: str, question: str, n: int) -> VisualExperienceSpec:
    returns = _factorial_returns(n)
    width, node_w, node_h = 760, 170, 54
    x = width / 2 - node_w / 2
    top = 24
    gap = 92
    height = top + n * gap + 44

    def draw(active_call: int | None = None, returned_up_to: int | None = None) -> str:
        parts: list[str] = []
        for i, k in enumerate(range(n, 0, -1)):
            y = top + i * gap
            is_base = k == 1
            is_active = active_call == k
            is_done = returned_up_to is not None and k <= returned_up_to
            fill = GREEN_DARK if is_base or is_done else (BLUE_DARK if is_active else PANEL_2)
            stroke = LIME if is_base or is_done else (SKY if is_active else "#5a5754")
            parts.append(box(x, y, node_w, node_h, fill=fill, stroke=stroke, width=2.4 if (is_active or is_done) else 1.4))
            parts.append(text(x + node_w / 2, y + 22, f"factorial({k})", size=15, weight=700, fill=INK))
            if k == 1:
                sub = "base case -> returns 1"
            elif is_done:
                prev = returns[k - 1]
                sub = f"returns {k} * {prev} = {returns[k]}"
            else:
                sub = f"calls factorial({k-1})"
            parts.append(text(x + node_w / 2, y + 41, sub, size=10, fill=MUTED))
            if i > 0:
                prev_y = top + (i - 1) * gap
                parts.append(arrow(x + node_w / 2 - 18, prev_y + node_h, x + node_w / 2 - 18, y, color=SKY))
                parts.append(text(x + node_w / 2 - 50, y - 10, f"call {k}", size=10, fill=SKY, anchor="end"))
                if returned_up_to is not None and k <= returned_up_to:
                    parts.append(arrow(x + node_w / 2 + 18, y, x + node_w / 2 + 18, prev_y + node_h, color=AMBER))
                    parts.append(text(x + node_w / 2 + 50, y - 10, f"return {returns[k]}", size=10, fill=AMBER, anchor="start"))
        parts.append(text(width / 2, height - 10, "Downward arrows = recursive calls. Upward arrows = return values (unwinding).", size=11, fill=MUTED))
        return svg(width, height, "".join(parts), f"Recursive call tree for factorial({n})")

    steps = []
    for k in range(n, 0, -1):
        if k == 1:
            msg = "factorial(1) hits the base case and returns 1. No further recursive call is made."
        else:
            msg = f"factorial({k}) is not a base case, so it calls factorial({k-1}) and waits for that result."
        steps.append(step(f"tree-call-{k}", f"Call factorial({k})", msg, html=draw(active_call=k, returned_up_to=None)))
    for k in range(2, n + 1):
        prev = returns[k - 1]
        msg = f"factorial({k-1}) returned {prev}. factorial({k}) computes {k} * {prev} = {returns[k]} and returns it."
        steps.append(step(f"tree-ret-{k}", f"Unwind to factorial({k})", msg, html=draw(active_call=k, returned_up_to=k)))
    return _scene_spec(
        subject=subject,
        topic=question,
        experience_id=f"rec-factorial-call-tree-{n}",
        title=f"Recursive call tree for factorial({n})",
        caption=f"Call tree for factorial({n}): each call depends on a smaller call until the base case, then results return upward.",
        alt_text=f"Recursive call tree for factorial {n} showing calls down to factorial 1 and returns unwinding upward.",
        outline_text=outline([
            f"factorial({n}) calls factorial({n-1}) until factorial(1)." if n > 1 else "factorial(1) is the base case.",
            "Base case: factorial(1) = 1.",
            "Unwinding returns values upward: factorial(1)=1, factorial(2)=2, factorial(3)=6 (as applicable).",
            "Shows call relationships (not generic stack push/pop values).",
        ]),
        steps=steps,
        family="recursion_call_tree",
        speed_ms=1500,
    )


def build_factorial_call_stack(subject: str, question: str, n: int) -> VisualExperienceSpec:
    returns = _factorial_returns(n)
    width, height = 760, 420
    stack_x, stack_y, stack_w, frame_h = 260, 70, 240, 52

    def draw(stack: list[int], note: str, mode: str = "call") -> str:
        parts: list[str] = []
        parts.append(text(width / 2, 28, "Call stack (active function frames)", size=15, weight=700, fill=INK))
        parts.append(box(stack_x, stack_y, stack_w, 280, fill=PANEL_2, stroke="#5a5754"))
        parts.append(text(stack_x + stack_w / 2, stack_y + 300, "top of stack", size=10, fill=MUTED))
        for i, k in enumerate(stack):
            y = stack_y + 280 - (i + 1) * frame_h - i * 6
            is_top = i == len(stack) - 1
            fill = GREEN_DARK if k == 1 and is_top else (BLUE_DARK if is_top else "#2a2725")
            stroke = LIME if k == 1 and is_top else (AMBER if mode == "return" and is_top else SKY)
            parts.append(box(stack_x + 12, y, stack_w - 24, frame_h, fill=fill, stroke=stroke, width=2.2 if is_top else 1.2))
            parts.append(text(stack_x + stack_w / 2, y + 20, f"factorial({k}) frame", size=13, weight=700, fill=INK))
            if k == 1:
                detail = "n=1, base case -> return 1"
            elif mode == "return" and is_top:
                detail = f"n={k}, return {k}*{returns[k-1]}={returns[k]}"
            else:
                detail = f"n={k}, waiting for factorial({k-1})"
            parts.append(text(stack_x + stack_w / 2, y + 39, detail, size=10, fill=MUTED))
        parts.append(text(width / 2, 392, note, size=11, fill=MUTED))
        return svg(width, height, "".join(parts), "Call stack frames for factorial recursion")

    steps = []
    stack: list[int] = []
    for k in range(n, 0, -1):
        stack.append(k)
        if k == 1:
            msg = "factorial(1) frame is pushed; base case is reached so it returns 1."
        else:
            msg = f"factorial({k}) frame is pushed and pauses while calling factorial({k-1})."
        steps.append(step(f"stack-push-{k}", f"Push factorial({k}) frame", msg, html=draw(stack[:], msg, mode="call")))

    while len(stack) > 1:
        k = stack[-1]
        ret = returns[k]
        msg = f"factorial({k}) returns {ret}; its frame is popped and control resumes in the caller."
        steps.append(step(f"stack-pop-{k}", f"Pop factorial({k}) frame", msg, html=draw(stack[:], msg, mode="return")))
        stack.pop()
        resumed = stack[-1]
        prev = returns[resumed - 1]
        msg2 = f"After pop, factorial({resumed}) resumes with factorial({resumed-1})={prev} and computes {resumed}*{prev}={returns[resumed]}."
        steps.append(step(f"stack-resume-{resumed}", f"Resume factorial({resumed})", msg2, html=draw(stack[:], msg2, mode="return")))

    msg = f"factorial({n}) returns {returns[n]}; final frame is popped and the stack becomes empty."
    steps.append(step("stack-pop-final", f"Pop factorial({n}) final result", msg, html=draw(stack[:], msg, mode="return")))
    steps.append(step("stack-empty", "Call stack empty", f"All frames have returned. Final answer: factorial({n}) = {returns[n]}.", html=draw([], f"All frames returned. Final answer: factorial({n}) = {returns[n]}.", mode="return")))

    return _scene_spec(
        subject=subject,
        topic=question,
        experience_id=f"rec-factorial-call-stack-{n}",
        title=f"Call stack frames for factorial({n})",
        caption=f"Call stack view: each recursive call creates a frame; frames pop in reverse order as results return.",
        alt_text=f"Call stack frames for factorial {n} showing push on calls and pop on returns.",
        outline_text=outline([
            "Each recursive call pushes a new frame with its own n.",
            "Base case stops further pushes.",
            "Returns pop frames (LIFO) and resume the waiting caller.",
            "This is runtime call-stack behavior, not a generic data-structure push/pop demo.",
        ]),
        steps=steps,
        family="recursion_call_stack",
        speed_ms=1500,
    )


def build_factorial_unwinding(subject: str, question: str, n: int) -> VisualExperienceSpec:
    returns = _factorial_returns(n)
    width, height = 760, 280

    def draw(up_to: int) -> str:
        parts: list[str] = []
        parts.append(text(width / 2, 28, f"Unwinding returns for factorial({n})", size=15, weight=700, fill=INK))
        y = 62
        rows = []
        for k in range(1, n + 1):
            if k == 1:
                expr = "factorial(1) = 1  (base case)"
            else:
                expr = f"factorial({k}) = {k} * factorial({k-1}) = {k} * {returns[k-1]} = {returns[k]}"
            rows.append((k, expr))
        for i, (k, expr) in enumerate(rows):
            yy = y + i * 44
            active = k == up_to
            done = k < up_to
            fill = GREEN_DARK if done or active else PANEL_2
            stroke = AMBER if active else (LIME if done else "#5a5754")
            parts.append(box(70, yy, 620, 36, fill=fill, stroke=stroke, width=2.0 if active else 1.2))
            parts.append(text(380, yy + 23, expr, size=13, weight=700 if active else 500, fill=INK))
        parts.append(text(width / 2, height - 12, "Each return uses the value produced by the smaller call.", size=11, fill=MUTED))
        return svg(width, height, "".join(parts), "Factorial unwinding values")

    steps = []
    for k in range(1, n + 1):
        if k == 1:
            msg = "Base case returns factorial(1) = 1."
        else:
            msg = f"factorial({k}) receives {returns[k-1]} from factorial({k-1}) and returns {returns[k]}."
        steps.append(step(f"unwind-{k}", f"Compute factorial({k})", msg, html=draw(k)))
    return _scene_spec(
        subject=subject,
        topic=question,
        experience_id=f"rec-factorial-unwinding-{n}",
        title=f"Factorial({n}) unwinding / return values",
        caption=f"Return-value unwinding for factorial({n}), showing how the final answer is built from the base case.",
        alt_text=f"Factorial {n} unwinding showing factorial(1)=1, factorial(2)=2, factorial(3)=6 as applicable.",
        outline_text=outline([
            "factorial(1) = 1 (base case).",
            "factorial(2) = 2 * factorial(1) = 2.",
            "factorial(3) = 3 * factorial(2) = 6." if n >= 3 else f"factorial({n}) uses factorial({n-1}).",
            "Values are returned upward through waiting calls.",
        ]),
        steps=steps,
        family="recursion_unwinding",
        speed_ms=1500,
    )


def build_list_comprehension_transform(subject: str, question: str) -> VisualExperienceSpec:
    width, height = 760, 320
    steps_data = [
        ("lc-input", "Start with input list", "A list comprehension begins with an existing iterable/list: [1, 2, 3, 4, 5].", "input"),
        ("lc-filter", "Apply filter condition", "The condition keeps only values where n % 2 == 0. Values 1,3,5 are skipped; 2 and 4 pass.", "filter"),
        ("lc-expr", "Apply expression/transform", "The expression squares each kept value: 2 -> 4, 4 -> 16.", "expr"),
        ("lc-output", "Build output list", "The transformed results are collected into a new list: [4, 16]. The original list is not changed by this comprehension.", "output"),
    ]

    def draw(active: str) -> str:
        parts: list[str] = []
        parts.append(text(width / 2, 28, "List comprehension: input -> filter -> expression -> output list", size=15, weight=700, fill=INK))
        boxes = [
            ("input", 40, 90, 150, 120, "Input list"),
            ("filter", 240, 90, 150, 120, "Filter (if)"),
            ("expr", 440, 90, 140, 120, "Expression"),
            ("output", 630, 90, 100, 120, "New list"),
        ]
        for key, x, y, w, h, label in boxes:
            is_active = key == active
            fill = BLUE_DARK if is_active else PANEL_2
            stroke = LIME if is_active else "#5a5754"
            parts.append(box(x, y, w, h, fill=fill, stroke=stroke, width=2.4 if is_active else 1.3))
            parts.append(text(x + w / 2, y + 28, label, size=13, weight=700, fill=INK))
            if key == "input":
                parts.append(text(x + w / 2, y + 62, "[1, 2, 3, 4, 5]", size=12, fill=SKY))
                parts.append(text(x + w / 2, y + 88, "5 items", size=10, fill=MUTED))
            elif key == "filter":
                parts.append(text(x + w / 2, y + 56, "2 passes", size=12, fill=SKY))
                parts.append(text(x + w / 2, y + 76, "4 passes", size=12, fill=SKY))
                parts.append(text(x + w / 2, y + 100, "1,3,5 skipped", size=10, fill=MUTED))
            elif key == "expr":
                parts.append(text(x + w / 2, y + 60, "2*2 = 4", size=12, fill=SKY))
                parts.append(text(x + w / 2, y + 84, "4*4 = 16", size=12, fill=SKY))
            else:
                parts.append(text(x + w / 2, y + 66, "[4, 16]", size=14, fill=LIME, weight=700))
                parts.append(text(x + w / 2, y + 92, "new list", size=10, fill=MUTED))
        parts.append(arrow(190, 150, 240, 150, color=SKY))
        parts.append(arrow(390, 150, 440, 150, color=SKY))
        parts.append(arrow(580, 150, 630, 150, color=AMBER))
        parts.append(text(width / 2, 250, "Comprehension meaning: [n*n for n in numbers if n % 2 == 0]", size=12, fill=INK))
        parts.append(text(width / 2, 275, "A list comprehension builds a new list; it is not the same as a plain list literal.", size=11, fill=MUTED))
        parts.append(text(width / 2, 298, "Only items that pass the filter are transformed and included.", size=11, fill=MUTED))
        return svg(width, height, "".join(parts), "Python list comprehension transformation flow")

    steps = [step(sid, title, msg, html=draw(active)) for sid, title, msg, active in steps_data]
    return _scene_spec(
        subject=subject,
        topic=question,
        experience_id="pfai-list-comprehension-transform",
        title="List comprehension: filter and transform into a new list",
        caption="A list comprehension takes input items, optionally filters them, applies an expression, and collects results into a new list.",
        alt_text="Diagram showing Python list comprehension input list filtered by even numbers then squared into output list 4 and 16.",
        outline_text=outline([
            "Input list: [1, 2, 3, 4, 5].",
            "Filter condition: keep values where n % 2 == 0 (2, 4).",
            "Expression: square kept values (2*2=4, 4*4=16).",
            "Output: new list [4, 16]; original input remains separate.",
            "This is a transformation/comprehension, not a generic list data-structure diagram.",
        ]),
        steps=steps,
        family="list_comprehension_transform",
        speed_ms=1600,
    )


def _build_process_flow(subject: str, question: str, concept: Concept) -> VisualExperienceSpec | None:
    items = [p for p in concept.processes if p and len(p.strip()) > 2][:6]
    if len(items) < 3:
        items = [p for p in concept.key_relationships if p][:6]
    if len(items) < 3:
        return None
    width = 760
    box_h = 56
    gap = 18
    height = 50 + len(items) * (box_h + gap)

    def draw(active_idx: int) -> str:
        parts: list[str] = []
        parts.append(text(width / 2, 24, f"{concept.name}: process / sequence", size=15, weight=700, fill=INK))
        for i, label in enumerate(items):
            y = 45 + i * (box_h + gap)
            is_active = i == active_idx
            fill = BLUE_DARK if is_active else (GREEN_DARK if i < active_idx else PANEL_2)
            stroke = LIME if is_active else ("#7ea36a" if i < active_idx else "#5a5754")
            parts.append(box(90, y, 580, box_h, fill=fill, stroke=stroke, width=2.2 if is_active else 1.2))
            parts.append(text(120, y + 33, str(i + 1), size=12, weight=700, fill=AMBER, anchor="start"))
            parts.append(text(400, y + 33, str(label)[:90], size=12, weight=600 if is_active else 500, fill=INK))
            if i < len(items) - 1:
                parts.append(arrow(380, y + box_h, 380, y + box_h + gap, color=SKY))
        return svg(width, height, "".join(parts), f"{concept.name} process flow")

    steps = [step(f"proc-{i}", f"Step {i+1}: {str(label)[:48]}", str(label), html=draw(i)) for i, label in enumerate(items)]
    return _scene_spec(
        subject=subject,
        topic=question,
        experience_id=f"concept-process-{concept.concept_id}",
        title=f"{concept.name}: process flow",
        caption=f"Sequence view of {concept.name} based on its key process steps.",
        alt_text=f"Process flow diagram for {concept.name}.",
        outline_text=outline([f"{i+1}. {it}" for i, it in enumerate(items)] + [f"Source concept: {concept.name} ({concept.confidence})."]),
        steps=steps,
        family="flowchart_process",
        speed_ms=1500,
    )


def _build_component_map(subject: str, question: str, concept: Concept) -> VisualExperienceSpec | None:
    parts_list = [p for p in concept.internal_components if p][:6]
    if len(parts_list) < 3:
        parts_list = [p for p in concept.sub_concepts if p][:6]
    pretty = [p.replace("_", " ").replace("-", " ").strip() for p in parts_list]
    if len(pretty) < 3:
        return None
    width, height = 760, 360
    cx, cy = 380, 175
    center_w, center_h = 180, 60

    def draw(active: int) -> str:
        parts: list[str] = []
        parts.append(text(width / 2, 28, f"{concept.name}: key components / relationships", size=15, weight=700, fill=INK))
        parts.append(box(cx - center_w / 2, cy - center_h / 2, center_w, center_h, fill=GREEN_DARK, stroke=LIME, width=2.2))
        parts.append(text(cx, cy + 5, concept.name[:28], size=13, weight=700, fill=INK))
        n = len(pretty)
        radius = 135
        for i, label in enumerate(pretty):
            ang = (-math.pi / 2) + i * (2 * math.pi / n)
            px = cx + radius * math.cos(ang) * 1.45
            py = cy + radius * math.sin(ang)
            bw, bh = 150, 46
            x = px - bw / 2
            y = py - bh / 2
            is_active = i == active
            parts.append(arrow(cx + (center_w / 2) * math.cos(ang), cy + (center_h / 2) * math.sin(ang), x + bw / 2 - (bw / 2) * math.cos(ang), y + bh / 2 - (bh / 2) * math.sin(ang), color=AMBER if is_active else SKY))
            parts.append(box(x, y, bw, bh, fill=BLUE_DARK if is_active else PANEL_2, stroke=LIME if is_active else "#5a5754", width=2.0 if is_active else 1.2))
            parts.append(text(px, py + 5, label[:24], size=11, weight=700 if is_active else 500, fill=INK))
        parts.append(text(width / 2, height - 14, "Component map shows related parts/roles; it does not claim a sequence unless stated.", size=10, fill=MUTED))
        return svg(width, height, "".join(parts), f"{concept.name} component map")

    steps = [step(f"comp-{i}", f"Component: {label[:40]}", f"{label} is a key part/related element of {concept.name}.", html=draw(i)) for i, label in enumerate(pretty)]
    return _scene_spec(
        subject=subject,
        topic=question,
        experience_id=f"concept-components-{concept.concept_id}",
        title=f"{concept.name}: components and relationships",
        caption=f"Component/relationship view of {concept.name}.",
        alt_text=f"Component relationship diagram for {concept.name}.",
        outline_text=outline([f"- {p}" for p in pretty] + [f"Central concept: {concept.name}."]),
        steps=steps,
        family="component_diagram",
        speed_ms=1400,
    )


def _build_input_output_transform(subject: str, question: str, concept: Concept) -> VisualExperienceSpec | None:
    inputs = [x for x in concept.inputs if x][:4]
    outputs = [x for x in concept.outputs if x][:4]
    processes = [x for x in concept.processes if x][:3]
    if not inputs or not outputs:
        return None
    width, height = 760, 300

    def draw(active: str) -> str:
        parts: list[str] = []
        parts.append(text(width / 2, 28, f"{concept.name}: input -> process -> output", size=15, weight=700, fill=INK))
        configs = [
            ("input", 50, 90, 180, 130, "Inputs", inputs),
            ("process", 290, 90, 180, 130, "Process / rules", processes or ["apply concept rules"]),
            ("output", 530, 90, 180, 130, "Outputs", outputs),
        ]
        for key, x, y, w, h, label, items in configs:
            is_active = active == key
            parts.append(box(x, y, w, h, fill=BLUE_DARK if is_active else PANEL_2, stroke=LIME if is_active else "#5a5754", width=2.2 if is_active else 1.2))
            parts.append(text(x + w / 2, y + 26, label, size=13, weight=700, fill=INK))
            for j, item in enumerate(items[:4]):
                parts.append(text(x + w / 2, y + 56 + j * 20, str(item)[:28], size=10, fill=SKY if is_active else MUTED))
        parts.append(arrow(230, 155, 290, 155, color=SKY))
        parts.append(arrow(470, 155, 530, 155, color=AMBER))
        parts.append(text(width / 2, 268, f"Transformation view for {concept.name}.", size=11, fill=MUTED))
        return svg(width, height, "".join(parts), f"{concept.name} input output diagram")

    steps = [
        step("io-in", "Inputs", "Inputs/feed into the concept.", html=draw("input")),
        step("io-proc", "Process", "The concept applies rules/process steps.", html=draw("process")),
        step("io-out", "Outputs", "The process produces outputs/results.", html=draw("output")),
    ]
    return _scene_spec(
        subject=subject,
        topic=question,
        experience_id=f"concept-io-{concept.concept_id}",
        title=f"{concept.name}: input/process/output view",
        caption=f"Input-process-output view of {concept.name}.",
        alt_text=f"Input process output diagram for {concept.name}.",
        outline_text=outline(["Inputs: " + ", ".join(inputs), "Process: " + ", ".join(processes or ["concept rules"]), "Outputs: " + ", ".join(outputs)]),
        steps=steps,
        family="input_output_transform",
        speed_ms=1500,
    )


@dataclass(frozen=True)
class ConceptPlanResult:
    mode: str  # none|diagram|unsupported
    family: str
    experiences: tuple[VisualExperienceSpec, ...]
    reason: str
    matched_concepts: tuple[str, ...] = ()
    decision: str = DECISION_NO_VISUAL_NEEDED


def _extract_explicit_process_steps(question: str) -> list[str]:
    q = str(question or "").strip()
    ql = _n(q)
    if not any(m in ql for m in ["first", "then", "next", "finally", "after that", "step 1", "step 2"]):
        return []
    if not ("then" in ql or "next" in ql or "step 1" in ql or "finally" in ql):
        return []
    parts = re.split(r"\b(?:first|then|next|after that|finally|second|third|fourth|fifth|lastly)\b|(?:step\s*\d+\s*[:.)-]?)", q, flags=re.IGNORECASE)
    steps: list[str] = []
    for part in parts:
        s_part = part.strip(" :;,.\n\t")
        s_part = re.sub(r"^(to|you|we|should|must|is|are|and|do|does)\s+", "", s_part, flags=re.IGNORECASE).strip()
        if len(s_part) < 3:
            continue
        if len(steps) == 0 and re.search(r"\b(explain|describe|show|what|how)\b", s_part, flags=re.IGNORECASE) and len(s_part) > 60:
            if ":" in s_part:
                s_part = s_part.split(":")[-1].strip()
            else:
                continue
        if s_part:
            steps.append(s_part[:90])
    out: list[str] = []
    for item in steps:
        if item.lower() not in {x.lower() for x in out}:
            out.append(item)
    return out[:6]


def _build_generic_process_flow(subject: str, question: str, items: list[str], *, title_hint: str = "Process") -> VisualExperienceSpec | None:
    if len(items) < 3:
        return None
    width = 760
    box_h = 56
    gap = 18
    height = 50 + len(items) * (box_h + gap)

    def draw(active_idx: int) -> str:
        parts: list[str] = []
        parts.append(text(width / 2, 24, f"{title_hint}: step-by-step flow", size=15, weight=700, fill=INK))
        for i, label in enumerate(items):
            y = 45 + i * (box_h + gap)
            is_active = i == active_idx
            fill = BLUE_DARK if is_active else (GREEN_DARK if i < active_idx else PANEL_2)
            stroke = LIME if is_active else ("#7ea36a" if i < active_idx else "#5a5754")
            parts.append(box(90, y, 580, box_h, fill=fill, stroke=stroke, width=2.2 if is_active else 1.2))
            parts.append(text(120, y + 33, str(i + 1), size=12, weight=700, fill=AMBER, anchor="start"))
            parts.append(text(400, y + 33, str(label)[:90], size=12, weight=600 if is_active else 500, fill=INK))
            if i < len(items) - 1:
                parts.append(arrow(380, y + box_h, 380, y + box_h + gap, color=SKY))
        return svg(width, height, "".join(parts), f"{title_hint} process flow")

    steps = [step(f"proc-{i}", f"Step {i+1}: {str(label)[:48]}", str(label), html=draw(i)) for i, label in enumerate(items)]
    return _scene_spec(
        subject=subject,
        topic=question,
        experience_id="general-process-flow-" + re.sub(r"[^a-z0-9]+", "-", _n(title_hint))[:40].strip('-'),
        title=f"{title_hint}: process flow",
        caption="Step-by-step process flow built from the explicit structure in the question.",
        alt_text=f"Process flow diagram showing {len(items)} steps.",
        outline_text=outline([f"{i+1}. {it}" for i, it in enumerate(items)] + ["Representation selected because the question gave an explicit ordered process."]),
        steps=steps,
        family="flowchart_process",
        speed_ms=1500,
    )


def plan_concept_aware_visuals(subject: str, question: str, *, intent: str = "", explicit: bool = False) -> ConceptPlanResult:
    """Return concept-aware visuals when a safe representation is justified.

    This is conservative: it only returns visuals for cases it can represent
    accurately with existing safe primitives.
    """
    q = (question or "").strip()
    if not q:
        return ConceptPlanResult("none", "", (), "empty question", decision=DECISION_INSUFFICIENT_INFORMATION)
    qn = _n(q)

    maps = load_all_knowledge_maps()
    km = _subject_map(maps, subject)
    matched: list[Concept] = _best_concepts(q, km) if km else []

    asks_recursion = "recursion" in qn or "recursive" in qn
    asks_call_stack = "call stack" in qn or "stack frame" in qn or "call frames" in qn
    asks_factorial = "factorial" in qn
    asks_stack_ds = _has_phrase(qn, "stack") and not asks_call_stack

    # Critical DS recursion/factorial case.
    if subject == "Data Structures" and asks_recursion and not _mentions(qn, "tree traversal", "binary tree traversal", "dfs traversal"):
        n = _detect_factorial_n(q) if asks_factorial else 3
        exps = [build_factorial_call_tree(subject, q, n), build_factorial_call_stack(subject, q, n)]
        if asks_factorial or explicit or _mentions(qn, "unwind", "unwinding", "return", "step by step", "trace"):
            exps.append(build_factorial_unwinding(subject, q, n))
        exps = exps[:MAX_VISUALS]
        return ConceptPlanResult(
            "diagram",
            "recursion_factorial",
            tuple(exps),
            "Matched DS recursion concept; used call tree/call-stack/return-unwinding visuals instead of generic stack.",
            tuple(c.concept_id for c in matched),
        )

    if subject == "Data Structures" and asks_call_stack and asks_factorial:
        n = _detect_factorial_n(q)
        exps = [build_factorial_call_tree(subject, q, n), build_factorial_call_stack(subject, q, n), build_factorial_unwinding(subject, q, n)][:MAX_VISUALS]
        return ConceptPlanResult("diagram", "recursion_factorial", tuple(exps), "Matched factorial call-stack question.", tuple(c.concept_id for c in matched))

    # Generic stack data structure should continue to existing DS engine.
    if subject == "Data Structures" and asks_stack_ds and not asks_recursion:
        return ConceptPlanResult("none", "", (), "Generic stack data-structure question should use existing DS engine.")

    # Critical PFAI list comprehension case.
    if subject == "Programming for AI" and ("list comprehension" in qn or ("comprehension" in qn and "list" in qn)):
        return ConceptPlanResult(
            "diagram",
            "list_comprehension_transform",
            (build_list_comprehension_transform(subject, q),),
            "Matched PFAI list comprehension concept; used input/filter/expression/output transformation visual.",
            tuple(c.concept_id for c in matched),
        )

    # PFAI recursion/factorial (safe specialized visual).
    if subject == "Programming for AI" and asks_recursion and asks_factorial:
        n = _detect_factorial_n(q)
        exps = [build_factorial_call_tree(subject, q, n), build_factorial_call_stack(subject, q, n), build_factorial_unwinding(subject, q, n)][:MAX_VISUALS]
        return ConceptPlanResult("diagram", "recursion_factorial", tuple(exps), "Matched PFAI recursion/factorial concept.", tuple(c.concept_id for c in matched), DECISION_VISUAL_SUPPORTED)

    # General fallback: unfamiliar but structurally representable explicit process.
    # Uses structure explicitly present in the question (not a keyword-to-topic whitelist).
    explicit_steps = _extract_explicit_process_steps(q)
    if len(explicit_steps) >= 3 and (explicit or _mentions(qn, "process", "steps", "step by step", "flow", "workflow", "pipeline", "sequence")):
        title_hint = "Process"
        m = re.search(r"explain\s+(?:this\s+)?([a-zA-Z0-9 \-]{3,40}?)(?:\s+step by step|\s*:|$)", q, flags=re.IGNORECASE)
        if m:
            cand = m.group(1).strip()
            if cand and len(cand.split()) <= 5 and _n(cand) not in {"this process", "process"}:
                title_hint = cand[:40]
        exp = _build_generic_process_flow(subject, q, explicit_steps, title_hint=title_hint)
        if exp:
            return ConceptPlanResult(
                "diagram",
                "flowchart_process",
                (exp,),
                "Built a safe process-flow visual from explicit ordered steps in the question (no map-name match required).",
                tuple(c.concept_id for c in matched),
                DECISION_VISUAL_SUPPORTED,
            )

    if not km or not matched:
        if explicit and _mentions(qn, "diagram", "visual", "draw", "flowchart", "chart", "graph"):
            return ConceptPlanResult("none", "", (), "The question asks for a visual, but there is not enough safe structure to generate an accurate diagram.", (), DECISION_INSUFFICIENT_INFORMATION)
        return ConceptPlanResult("none", "", (), "No confident subject concept match for concept-aware planner.", (), DECISION_NO_VISUAL_NEEDED)

    top = matched[0]
    wants_visual = explicit or _mentions(qn, "how", "works", "process", "steps", "step by step", "flow", "trace", "diagram", "visual", "show", "architecture", "components", "transform", "compare")
    if not wants_visual:
        return ConceptPlanResult("none", "", (), "Concept matched but question does not indicate a visual is needed.", (top.concept_id,), DECISION_NO_VISUAL_NEEDED)

    if _has_visual_relation(top, "input_output_transform") and top.inputs and top.outputs and _mentions(qn, "transform", "input", "output", "convert", "how"):
        exp = _build_input_output_transform(subject, q, top)
        if exp:
            return ConceptPlanResult("diagram", "input_output_transform", (exp,), f"Built safe input/output visual for {top.concept_id}.", (top.concept_id,), DECISION_VISUAL_SUPPORTED)

    if _has_visual_relation(top, "flowchart_process") and len(top.processes) >= 3:
        exp = _build_process_flow(subject, q, top)
        if exp:
            return ConceptPlanResult("diagram", "flowchart_process", (exp,), f"Built safe process-flow visual for {top.concept_id}.", (top.concept_id,), DECISION_VISUAL_SUPPORTED)

    if (_has_visual_relation(top, "component_diagram") or _has_visual_relation(top, "relationship_graph")) and (len(top.internal_components) >= 3 or len(top.sub_concepts) >= 3):
        exp = _build_component_map(subject, q, top)
        if exp:
            return ConceptPlanResult("diagram", "component_diagram", (exp,), f"Built safe component/relationship visual for {top.concept_id}.", (top.concept_id,), DECISION_VISUAL_SUPPORTED)

    if len(top.processes) >= 3 and _mentions(" ".join(top.processes).lower(), "phase", "step", "stage", "first", "then", "finally"):
        exp = _build_process_flow(subject, q, top)
        if exp:
            return ConceptPlanResult("diagram", "timeline_sequence", (exp,), f"Built safe sequence visual for {top.concept_id}.", (top.concept_id,), DECISION_VISUAL_SUPPORTED)

    return ConceptPlanResult("none", "", (), f"Concept {top.concept_id} matched but no safe supported representation was confident.", (top.concept_id,), DECISION_UNSUPPORTED_REPRESENTATION)
