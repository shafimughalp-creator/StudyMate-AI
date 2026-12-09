"""Self-contained player for deterministic subject scenes (Phase 6).

Renders an experience whose steps carry server-generated, already-escaped HTML
for the canvas. No external libraries or CDN assets are used.
"""

from __future__ import annotations

import json

import streamlit as st

_PLAYER_HEIGHT = 660


def _player_html(exp) -> str:
    data = {
        "title": exp.title,
        "steps": [s.to_dict() for s in exp.steps],
        "payload": exp.payload,
    }
    data_json = json.dumps(data, ensure_ascii=True).replace("</", "<\\/")
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  :root{{--bg:#151413;--panel:#1e1c1a;--panel2:#232220;--ink:#f0ede8;--muted:#a09890;--line:#2e2b28;--accent:#c5ff41;--accent2:#7dd3fc;--warn:#fbbf24;--bad:#fb7185;}}
  *{{box-sizing:border-box}}
  body{{margin:0;font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:transparent;color:var(--ink);}}
  .wrap{{border:1px solid var(--line);border-radius:14px;background:var(--bg);overflow:hidden}}
  .bar{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 12px;border-bottom:1px solid var(--line);background:#1a1918}}
  button{{background:#232220;color:var(--ink);border:1px solid #3a3734;border-radius:8px;padding:7px 12px;font-size:13px;cursor:pointer}}
  button:hover{{border-color:#666}}
  button:disabled{{opacity:.4;cursor:default}}
  button.primary{{background:#2a3320;border-color:#4a5a2a;color:#eaffb0}}
  .meta{{margin-left:auto;color:var(--muted);font-size:12px}}
  .main{{display:grid;grid-template-columns:1.7fr 1fr;gap:0}}
  .canvas{{padding:14px;border-right:1px solid var(--line);min-width:0;max-height:470px;overflow:auto}}
  .side{{padding:14px;min-width:0}}
  .step-title{{font-size:15px;font-weight:700;margin:0 0 8px 0}}
  .step-exp{{font-size:13px;line-height:1.55;color:#ddd8d0;margin:0 0 10px 0}}
  .note{{display:inline-block;font-size:11px;color:#111;background:var(--accent);padding:3px 8px;border-radius:999px;font-weight:700;margin-bottom:10px}}
  .legend{{font-size:12px;color:var(--muted);line-height:1.5}}
  .kv{{font-size:12px;color:var(--muted);margin-top:8px;white-space:pre-wrap}}
  svg{{width:100%;height:auto;display:block;background:#141312;border-radius:10px}}
  .tablewrap{{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:#161514}}
  table.sm-table{{border-collapse:collapse;width:100%;min-width:340px}}
  table.sm-table th{{text-align:left;padding:9px 10px;background:#232220;color:#e9ffb2;font-size:11.5px;border-bottom:1px solid var(--line);white-space:nowrap}}
  table.sm-table td{{padding:8px 10px;border-bottom:1px solid #242120;color:#e6e1da;vertical-align:top}}
  table.sm-table tr.hl td{{background:#26301a;color:#f4ffd6}}
  .pillrow{{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 10px}}
  .pill{{font-size:11px;border:1px solid var(--accent2);border-radius:999px;padding:3px 9px;color:var(--accent2)}}
  .callout{{border:1px solid var(--accent2);border-left-width:4px;border-radius:10px;padding:10px 12px;background:#181b1e;margin:10px 0}}
  .callout-title{{font-size:12px;font-weight:700;margin-bottom:4px}}
  .callout-body{{font-size:12px;color:#d9d4cc;line-height:1.5}}
  .scene-grid{{display:grid;grid-template-columns:1.15fr .85fr;gap:10px;align-items:start}}
  .codebox{{background:#11100f;border:1px solid var(--line);border-radius:10px;overflow:auto}}
  .codebox .codetitle{{font-size:11px;color:var(--muted);padding:7px 10px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between}}
  .codebox pre{{margin:0;padding:8px 0;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12.5px;line-height:1.55;color:#e6e1da}}
  .codeline{{display:block;padding:1px 10px 1px 0;white-space:pre}}
  .codeline .ln{{display:inline-block;width:26px;text-align:right;color:#6f6a64;margin-right:10px;user-select:none}}
  .codeline.cur{{background:#2b3516;border-left:3px solid var(--accent);padding-left:7px;color:#f4ffd6}}
  .sidecol{{display:flex;flex-direction:column;gap:8px;min-width:0}}
  .panel2{{background:#181716;border:1px solid var(--line);border-radius:10px;padding:9px 10px;min-width:0}}
  .panel2 h4{{margin:0 0 6px 0;font-size:11px;letter-spacing:.04em;text-transform:uppercase;color:var(--accent2);font-weight:700}}
  .varlist{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;line-height:1.7;color:#e6e1da;white-space:pre-wrap;word-break:break-word}}
  .varlist .chg{{color:#111;background:var(--accent);border-radius:4px;padding:0 4px;font-weight:700}}
  .stacklist{{font-size:12px;color:#e6e1da;line-height:1.6;white-space:pre-wrap}}
  .outbox{{margin:0;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;color:#d8f5c8;white-space:pre-wrap}}
  .muted{{color:var(--muted);font-size:12px}}
  .diagram-note{{font-size:11px;color:var(--muted);margin-top:8px;line-height:1.45}}
  @media (max-width:820px){{
    .main{{grid-template-columns:1fr}}
    .canvas{{border-right:none;border-bottom:1px solid var(--line);max-height:none}}
    .scene-grid{{grid-template-columns:1fr}}
    svg{{max-height:360px}}
  }}
</style></head>
<body>
<div class="wrap">
  <div class="bar">
    <button id="prev" aria-label="Previous step">Prev</button>
    <button id="play" class="primary" aria-label="Play or pause">Play</button>
    <button id="next" aria-label="Next step">Next</button>
    <button id="reset" aria-label="Reset to first step">Reset</button>
    <span class="meta" id="counter"></span>
  </div>
  <div class="main">
    <div class="canvas" id="canvas"></div>
    <div class="side">
      <div class="step-title" id="title"></div>
      <div class="step-exp" id="exp"></div>
      <div id="note"></div>
      <div class="legend" id="legend"></div>
      <div class="kv" id="kv"></div>
    </div>
  </div>
</div>
<script>
const DATA = {data_json};
let idx = 0; let timer = null;
const steps = DATA.steps || [];
const speed = (DATA.payload && DATA.payload.default_speed_ms) || 1200;
function render(){{
  const s = steps[idx]; if(!s) return;
  const state = s.state || {{}};
  document.getElementById('title').textContent = s.title || '';
  document.getElementById('exp').textContent = s.explanation || '';
  document.getElementById('counter').textContent = steps.length ? ('Step ' + (idx+1) + ' / ' + steps.length) : 'No steps';
  document.getElementById('note').innerHTML = state.note ? ('<span class="note">' + state.note + '</span>') : '';
  document.getElementById('legend').textContent = state.legend || '';
  document.getElementById('canvas').innerHTML = state.html || '<div class="muted">No visual state for this step.</div>';
  const kv = [];
  if(state.stack && state.stack.length) kv.push('Call stack: ' + state.stack.join(' -> '));
  if(state.path && state.path.length) kv.push('Path: ' + state.path.join(' -> '));
  document.getElementById('kv').textContent = kv.join('\\n');
  document.getElementById('prev').disabled = idx <= 0;
  document.getElementById('next').disabled = idx >= steps.length - 1;
}}
function stop(){{ if(timer){{ clearInterval(timer); timer=null; document.getElementById('play').textContent='Play'; }} }}
function go(n){{ idx = Math.max(0, Math.min(steps.length-1, n)); render(); if(idx === steps.length-1) stop(); }}
document.getElementById('prev').onclick = () => {{ stop(); go(idx-1); }};
document.getElementById('next').onclick = () => {{ stop(); go(idx+1); }};
document.getElementById('reset').onclick = () => {{ stop(); go(0); }};
document.getElementById('play').onclick = () => {{
  if(timer){{ stop(); return; }}
  if(idx >= steps.length-1) idx = 0;
  document.getElementById('play').textContent = 'Pause';
  timer = setInterval(() => {{ if(idx >= steps.length-1){{ stop(); return; }} go(idx+1); }}, speed);
}};
render();
</script></body></html>"""


def render_scene_experience(exp, *, height: int = _PLAYER_HEIGHT) -> None:
    """Render a scene experience; the canvas HTML is generated server-side."""
    st.components.v1.html(_player_html(exp), height=height, scrolling=False)
