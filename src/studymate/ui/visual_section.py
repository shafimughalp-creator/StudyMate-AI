"""Standalone Visual Learning section (Phase 6).

Separate from Phase 5 generated notes: it renders from the Phase 3 blueprint
alone. Every diagram is deterministic, validated against the blueprint, and
accompanied by a caption, alt text, and a textual outline.
"""

from __future__ import annotations

import json
import logging

import streamlit as st

from studymate.analysis.state import get_analysis
from studymate.config.subjects import Subject
from studymate.state.session import TOPIC_KEY
from studymate.ui.components import esc
from studymate.visualization.errors import VisualizationError
from studymate.visualization.renderer import outline_for
from studymate.visualization.service import VisualLearningService
from studymate.ui.scene_player import render_scene_experience

LOGGER = logging.getLogger("studymate.visualization")


def _header_html(subject: str, topic: str, kinds: list[str]) -> str:
    tags = "".join(f'<span class="visual-tag">{esc(kind)}</span>' for kind in kinds)
    return (
        '<div class="visual-card" aria-live="polite">'
        '<div class="visual-head">'
        '<span class="visual-badge">Visual learning</span>'
        f'<span class="visual-meta">{esc(subject)} &middot; {esc(topic)}</span>'
        "</div>"
        '<p class="visual-note">Visuals are generated from your topic blueprint. '
        "They show only relationships the blueprint states.</p>"
        f'<div class="visual-tags">{tags}</div>'
        "</div>"
    )


def _render_html_experience(exp, *, height: int = 520) -> None:
    # self-contained step player; no external libs
    data = {
        "title": exp.title,
        "steps": [s.to_dict() for s in exp.steps],
        "payload": exp.payload,
    }
    data_json = json.dumps(data).replace("</", "<\\/")
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  :root{{--bg:#151413;--panel:#1e1c1a;--ink:#f0ede8;--muted:#a09890;--line:#2e2b28;--accent:#c5ff41;--accent2:#7dd3fc;--warn:#fbbf24;--bad:#fb7185;}}
  *{{box-sizing:border-box}} body{{margin:0;font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:transparent;color:var(--ink);}}
  .wrap{{border:1px solid var(--line);border-radius:14px;background:var(--bg);overflow:hidden}}
  .bar{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 12px;border-bottom:1px solid var(--line);background:#1a1918}}
  button{{background:#232220;color:var(--ink);border:1px solid #3a3734;border-radius:8px;padding:7px 12px;font-size:13px;cursor:pointer}}
  button:hover{{border-color:#666}} button.primary{{background:#2a3320;border-color:#4a5a2a;color:#eaffb0}}
  .meta{{margin-left:auto;color:var(--muted);font-size:12px}}
  .main{{display:grid;grid-template-columns:1.6fr 1fr;gap:0;min-height:340px}}
  .canvas{{padding:14px;border-right:1px solid var(--line);min-width:0}}
  .side{{padding:14px;min-width:0}}
  .step-title{{font-size:15px;font-weight:700;margin:0 0 8px 0}}
  .step-exp{{font-size:13px;line-height:1.55;color:#ddd8d0;margin:0 0 10px 0}}
  .note{{display:inline-block;font-size:11px;color:#111;background:var(--accent);padding:3px 8px;border-radius:999px;font-weight:700;margin-bottom:10px}}
  .legend{{font-size:12px;color:var(--muted);line-height:1.5}}
  .kv{{font-size:12px;color:var(--muted);margin-top:8px;white-space:pre-wrap}}
  svg{{width:100%;height:320px;display:block;background:#141312;border-radius:10px}}
  .array{{display:flex;gap:8px;align-items:flex-end;min-height:260px;padding:16px;background:#141312;border-radius:10px;overflow:auto}}
  .baritem{{min-width:44px;flex:1;background:#3a3836;border:1px solid #55514d;border-radius:8px 8px 0 0;display:flex;align-items:flex-end;justify-content:center;padding-bottom:8px;font-weight:700;color:#f0ede8;position:relative}}
  .baritem.active{{background:#5a5a22;border-color:#c5ff41;color:#fff}}
  .baritem .idx{{position:absolute;top:-18px;font-size:10px;color:var(--muted)}}
  .list{{display:flex;gap:10px;align-items:center;min-height:180px;padding:16px;background:#141312;border-radius:10px;overflow:auto;flex-wrap:wrap}}
  .node{{min-width:56px;padding:10px 12px;border:2px solid #5a5754;border-radius:10px;background:#232220;text-align:center;font-weight:700;position:relative}}
  .node.active{{border-color:var(--accent);box-shadow:0 0 0 2px rgba(197,255,65,.15)}}
  .arrow{{color:var(--accent);font-size:22px;font-weight:700}}
  .ptr{{font-size:10px;color:var(--accent2);margin-top:4px}}
  .stack{{display:flex;flex-direction:column-reverse;gap:8px;min-height:260px;justify-content:flex-start;padding:16px;background:#141312;border-radius:10px;max-width:280px}}
  .queue{{display:flex;gap:8px;align-items:center;min-height:120px;padding:16px;background:#141312;border-radius:10px;overflow:auto}}
  .cell{{min-width:64px;padding:12px;border:2px solid #5a5754;border-radius:10px;background:#232220;text-align:center;font-weight:700}}
  .cell.active{{border-color:var(--accent);background:#2a3320}}
  .labelrow{{display:flex;justify-content:space-between;font-size:11px;color:var(--muted);margin-top:6px}}
  @media (max-width:800px){{.main{{grid-template-columns:1fr}}.canvas{{border-right:none;border-bottom:1px solid var(--line)}}svg{{height:280px}}}}
</style></head>
<body>
<div class="wrap">
  <div class="bar">
    <button id="prev">Prev</button>
    <button id="play" class="primary">Play</button>
    <button id="next">Next</button>
    <button id="reset">Reset</button>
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
const speed = (DATA.payload && DATA.payload.default_speed_ms) || 1000;
function esc(s){{return String(s).replace(/[&<>"']/g, m=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[m]));}}
function nodeColor(active, key){{return active.includes(key)?'#556b1f':'#2a2826';}}
function strokeColor(active, key){{return active.includes(key)?'#c5ff41':'#8a857f';}}
function layoutTree(root, width, levelH, x0, x1, y0, out){{
  if(!root) return;
  const x=(x0+x1)/2, y=y0;
  out.push({{id:root.id,key:root.key,label:root.label,bf:root.bf,height:root.height,x,y}});
  const mid=(x0+x1)/2;
  if(root.left){{ out.push({{edge:true,x1:x,y1:y+18,x2:(x0+mid)/2,y2:y+levelH-18}}); layoutTree(root.left,width,levelH,x0,mid,y+levelH,out); }}
  if(root.right){{ out.push({{edge:true,x1:x,y1:y+18,x2:(mid+x1)/2,y2:y+levelH-18}}); layoutTree(root.right,width,levelH,mid,x1,y+levelH,out); }}
}}
function renderTree(state){{
  const w=760,h=320, levelH=72; const items=[]; layoutTree(state.tree,w,levelH,20,w-20,40,items);
  let svg=`<svg viewBox="0 0 ${{w}} ${{h}}" role="img" aria-label="Tree visualization">`;
  svg+=`<defs><marker id="ah" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6 Z" fill="#777"/></marker></defs>`;
  for(const it of items){{ if(it.edge) svg+=`<line x1="${{it.x1}}" y1="${{it.y1}}" x2="${{it.x2}}" y2="${{it.y2}}" stroke="#777" stroke-width="2"/>`; }}
  const active=(state.active||[]).map(String);
  for(const it of items){{ if(it.edge) continue;
    const isA=active.includes(String(it.key));
    svg+=`<circle cx="${{it.x}}" cy="${{it.y}}" r="20" fill="${{isA?'#445a16':'#232220'}}" stroke="${{isA?'#c5ff41':'#9a9590'}}" stroke-width="2"/>`;
    svg+=`<text x="${{it.x}}" y="${{it.y+5}}" text-anchor="middle" font-size="13" font-weight="700" fill="#f0ede8">${{esc(it.label)}}</text>`;
    svg+=`<text x="${{it.x}}" y="${{it.y-26}}" text-anchor="middle" font-size="10" fill="#a7d7ff">bf:${{it.bf}} h:${{it.height}}</text>`;
  }}
  if(!state.tree) svg+=`<text x="${{w/2}}" y="${{h/2}}" text-anchor="middle" font-size="16" fill="#a09890">Empty tree</text>`;
  svg+=`</svg>`; return svg;
}}
function renderArray(state){{
  const vals=state.values||[]; const active=new Set((state.active||[]).map(String)); const max=Math.max(1,...vals);
  let html='<div class="array">';
  vals.forEach((v,i)=>{{const h=40+Math.round((v/max)*170); const isA=active.has(String(i))||active.has(String(v));
    html+=`<div class="baritem ${{isA?'active':''}}" style="height:${{h}}px"><span class="idx">${{i}}</span>${{esc(v)}}</div>`;}});
  html+='</div>'; return html;
}}
function renderList(state){{
  const vals=state.values||[]; const active=new Set((state.active||[]).map(String)); const ptrs=state.pointers||{{}};
  let html='<div class="list">';
  vals.forEach((v,i)=>{{const labels=[]; for(const [k,val] of Object.entries(ptrs)) if(String(val)===String(v)) labels.push(k);
    html+=`<div><div class="node ${{active.has(String(v))?'active':''}}">${{esc(v)}}</div>${{labels.length?`<div class="ptr">${{esc(labels.join(', '))}}</div>`:''}}</div>`;
    if(i<vals.length-1) html+='<div class="arrow">→</div>';
  }});
  html+='<div class="arrow">→</div><div style="color:#a09890;font-size:13px">NULL</div></div>'; return html;
}}
function renderStack(state){{
  const vals=state.values||[]; const active=new Set((state.active||[]).map(String));
  let html='<div><div class="stack">';
  vals.forEach((v,i)=>{{const isTop=i===vals.length-1; html+=`<div class="cell ${{active.has(String(v))?'active':''}}">${{esc(v)}} ${{isTop?'<span style="color:#a7d7ff;font-size:10px">(top)</span>':''}}</div>`;}});
  if(!vals.length) html+='<div style="color:#a09890">Empty stack</div>';
  html+='</div><div class="labelrow"><span>bottom</span><span>top</span></div></div>'; return html;
}}
function renderQueue(state){{
  const vals=state.values||[]; const active=new Set((state.active||[]).map(String));
  let html='<div><div class="queue">';
  vals.forEach((v,i)=>{{const isF=i===0; const isR=i===vals.length-1; html+=`<div class="cell ${{active.has(String(v))?'active':''}}">${{esc(v)}}<div style="font-size:10px;color:#a7d7ff">${{isF?'front':''}}${{isF&&isR?'/':''}}${{isR?'rear':''}}</div></div>`;}});
  if(!vals.length) html+='<div style="color:#a09890">Empty queue</div>';
  html+='</div><div class="labelrow"><span>front</span><span>rear</span></div></div>'; return html;
}}
function renderGraph(state){{
  const w=760,h=320; const pos=state.positions||{{}}; const adj=state.adj||{{}}; const active=new Set(state.active||[]); const visited=new Set(state.visited||[]); const frontier=new Set(state.frontier||[]);
  let svg=`<svg viewBox="0 0 ${{w}} ${{h}}" role="img" aria-label="Graph visualization">`;
  for(const [u,nbs] of Object.entries(adj)){{ const p1=pos[u]; if(!p1) continue; for(const v of nbs){{ const p2=pos[v]; if(!p2) continue; svg+=`<line x1="${{p1[0]}}" y1="${{p1[1]}}" x2="${{p2[0]}}" y2="${{p2[1]}}" stroke="#777" stroke-width="2"/>`; }} }}
  for(const n of (state.nodes||[])){{ const p=pos[n]; if(!p) continue; const fill=active.has(n)?'#556b1f':visited.has(n)?'#28404f':frontier.has(n)?'#4a3f1f':'#232220'; const stroke=active.has(n)?'#c5ff41':visited.has(n)?'#7dd3fc':'#9a9590';
    svg+=`<circle cx="${{p[0]}}" cy="${{p[1]}}" r="24" fill="${{fill}}" stroke="${{stroke}}" stroke-width="2.5"/>`;
    svg+=`<text x="${{p[0]}}" y="${{p[1]+5}}" text-anchor="middle" font-size="14" font-weight="700" fill="#f0ede8">${{esc(n)}}</text>`; }}
  svg+=`</svg>`; return svg;
}}
function render(){{
  const s=steps[idx]; if(!s) return;
  document.getElementById('title').textContent=s.title||'';
  document.getElementById('exp').textContent=s.explanation||'';
  document.getElementById('counter').textContent=`Step ${{idx+1}} / ${{steps.length}}`;
  const state=s.state||{{}};
  const note=state.note||'';
  document.getElementById('note').innerHTML = note ? `<span class="note">${{esc(note)}}</span>` : '';
  let canvas='';
  if(state.kind==='avl' || state.kind==='bst') canvas=renderTree(state);
  else if(state.kind==='array') canvas=renderArray(state);
  else if(state.kind==='linked_list') canvas=renderList(state);
  else if(state.kind==='stack') canvas=renderStack(state);
  else if(state.kind==='queue') canvas=renderQueue(state);
  else if(state.kind==='graph') canvas=renderGraph(state);
  else canvas='<div class="legend">No visual state for this step.</div>';
  document.getElementById('canvas').innerHTML=canvas;
  let legend='Use Prev/Next to move step by step. Play animates the sequence.';
  if(state.kind==='avl') legend='Each node shows value, with bf (balance factor) and h (height). BF must stay in [-1, 1].';
  if(state.kind==='bst') legend='BST property: left subtree values < node < right subtree values.';
  if(state.kind==='graph') legend=`Visited: ${{(state.visited||[]).join(', ')||'none'}} | Frontier: ${{(state.frontier||[]).join(', ')||'empty'}} | Order: ${{(state.order||[]).join(', ')||'-'}}`;
  if(state.kind==='array') legend='Bars show values. Highlighted bars are the active comparison/swap/insert positions.';
  document.getElementById('legend').textContent=legend;
  const kv=[]; if(state.path) kv.push('Path: '+state.path.join(' -> ')); if(state.meta) kv.push('Case: '+(state.meta.case||''));
  document.getElementById('kv').textContent=kv.join('\\n');
}}
function stop(){{ if(timer){{clearInterval(timer); timer=null; document.getElementById('play').textContent='Play';}} }}
function go(n){{ idx=Math.max(0,Math.min(steps.length-1,n)); render(); if(idx===steps.length-1) stop(); }}
document.getElementById('prev').onclick=()=>{{stop(); go(idx-1);}};
document.getElementById('next').onclick=()=>{{stop(); go(idx+1);}};
document.getElementById('reset').onclick=()=>{{stop(); go(0);}};
document.getElementById('play').onclick=()=>{{
  if(timer){{stop(); return;}}
  if(idx>=steps.length-1) idx=0;
  document.getElementById('play').textContent='Pause';
  timer=setInterval(()=>{{ if(idx>=steps.length-1){{stop(); return;}} go(idx+1); }}, speed);
}};
render();
</script></body></html>"""
    st.components.v1.html(html, height=height, scrolling=False)


def render_html_experience(exp, *, height: int = 520) -> None:
    """Public wrapper used by the conversational chat renderer.

    The Data Structures engine uses the ``ds_step_player`` renderer, whose
    state fields differ from the generic scene player.  Keeping the renderer in
    one place prevents two copies of the player from drifting apart.
    """
    _render_html_experience(exp, height=height)


def visuals_are_current(analysis, selected_subject: Subject | None, current_topic: str) -> bool:
    """Return True only when the blueprint matches the live subject and topic.

    Guards against showing a previous topic's visuals during the moment between a
    new title being entered and a new analysis being stored.
    """
    if analysis is None or not analysis.is_in_scope or selected_subject is None:
        return False
    if analysis.subject != selected_subject.name:
        return False
    topic = str(current_topic or "").strip()
    return not topic or topic == analysis.original_topic


def render_visual_learning(*, selected_subject: Subject | None) -> None:
    """Render validated blueprint-derived diagrams for the current analysis."""
    analysis = get_analysis(st.session_state)
    current_topic = str(st.session_state.get(TOPIC_KEY) or "").strip()
    if not visuals_are_current(analysis, selected_subject, current_topic):
        return

    try:
        result = VisualLearningService().run(analysis)
    except VisualizationError as exc:
        LOGGER.warning("Visual learning failed safely: %s", type(exc).__name__)
        st.html(
            '<div class="sm-alert" role="alert"><span class="alert-mark">!</span>'
            f"<div>{esc(exc.user_message)}</div></div>"
        )
        return
    except Exception:
        LOGGER.exception("Unexpected visual learning failure")
        st.html(
            '<div class="sm-alert" role="alert"><span class="alert-mark">!</span>'
            "<div>Visual explanations could not be generated right now. "
            "The rest of the page is unaffected.</div></div>"
        )
        return

    if not result.specs and not result.experiences:
        return

    kinds = [exp.kind for exp in result.experiences] + [spec.kind for spec in result.specs if not result.experiences]
    st.html(_header_html(result.subject, result.topic, kinds))

    with st.expander("Why these visuals", expanded=False):
        for reason in result.selection_reasons:
            st.write(reason)

    # Primary: subject-specific interactive experiences
    for exp in result.experiences:
        if exp.status == "failed":
            st.caption(f"Visual unavailable: {exp.title} ({exp.error})")
            continue
        st.markdown(f"**{exp.title}**")
        if exp.kind == "html_svg":
            try:
                if exp.renderer == "scene_player":
                    render_scene_experience(exp)
                else:
                    _render_html_experience(exp)
            except Exception:
                LOGGER.exception("HTML visual rendering failed for %s", exp.experience_id)
                st.caption("The interactive visual could not be rendered; the textual outline below describes it.")
        elif exp.kind == "graphviz" and exp.dot_source:
            try:
                st.graphviz_chart(exp.dot_source, use_container_width=True, alt=exp.alt_text)
            except Exception:
                st.caption("The diagram could not be rendered; the textual outline below describes it.")
        elif exp.kind == "fallback_text":
            st.info(exp.caption)
        st.caption(exp.caption)
        with st.expander(f"Textual outline: {exp.title}", expanded=False):
            st.code(exp.textual_outline, language="text")

    # Fallback / supplementary Graphviz specs (kept for transparency/fallback)
    if result.experiences:
        with st.expander("Blueprint structure diagrams (fallback/reference)", expanded=False):
            for spec in result.specs:
                if spec.status == "failed":
                    st.caption(f"Diagram unavailable: {spec.title} ({spec.error})")
                    continue
                st.markdown(f"**{spec.title}**")
                try:
                    st.graphviz_chart(spec.dot_source, use_container_width=True, alt=spec.alt_text)
                except Exception:
                    LOGGER.exception("Graphviz rendering failed for %s", spec.diagram_id)
                    st.caption("The diagram could not be rendered; the textual outline below describes it.")
                st.caption(spec.caption)
                st.code(outline_for(spec), language="text")
    else:
        for spec in result.specs:
            if spec.status == "failed":
                st.caption(f"Diagram unavailable: {spec.title} ({spec.error})")
                continue
            st.markdown(f"**{spec.title}**")
            try:
                st.graphviz_chart(spec.dot_source, use_container_width=True, alt=spec.alt_text)
            except Exception:
                LOGGER.exception("Graphviz rendering failed for %s", spec.diagram_id)
                st.caption("The diagram could not be rendered; the textual outline below describes it.")
            st.caption(spec.caption)
            with st.expander(f"Textual outline: {spec.title}", expanded=False):
                st.code(outline_for(spec), language="text")
