"""StudyMate AI — visual website prototype.

Design-first prototype only. No AI provider, research API, diagram engine,
document export, database, authentication, or deployment is connected.

All generated-looking content is clearly labelled static demonstration content.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
CONFIG_PATH = PROJECT_ROOT / "config" / "subjects.json"

FALLBACK_SUBJECTS: list[dict] = [
    {
        "id": "programming_for_ai",
        "name": "Programming for AI",
        "short_name": "PFAI",
        "order": 1,
        "description": (
            "Python programming foundations, data handling, and the core coding "
            "skills used to build AI systems."
        ),
    },
    {
        "id": "software_engineering",
        "name": "Software Engineering",
        "short_name": "SE",
        "order": 2,
        "description": (
            "Requirements, design, development lifecycle, testing, and "
            "maintenance of software systems."
        ),
    },
    {
        "id": "computer_assembly",
        "name": "Computer Assembly",
        "short_name": "CA",
        "order": 3,
        "description": (
            "Hardware components, assembly, troubleshooting, and safe handling "
            "of computer systems."
        ),
    },
    {
        "id": "professional_practices",
        "name": "Professional Practices",
        "short_name": "PP",
        "order": 4,
        "description": (
            "Professional ethics, communication, teamwork, and workplace conduct "
            "for computing graduates."
        ),
    },
    {
        "id": "civics_and_economy",
        "name": "Civics and Economy",
        "short_name": "CE",
        "order": 5,
        "description": (
            "Citizenship, governance, and economic principles relevant to "
            "society and technology."
        ),
    },
    {
        "id": "data_structures",
        "name": "Data Structures",
        "short_name": "DS",
        "order": 6,
        "description": (
            "Fundamental data structures, algorithms, complexity, and their "
            "practical implementation."
        ),
    },
]


def load_subjects() -> list[dict]:
    """Load the six subjects from the shared Phase 0 config.

    Falls back to the built-in list if the config is unavailable, so the
    prototype still runs when moved. The fallback mirrors the config exactly.
    """
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        subjects = sorted(data["subjects"], key=lambda item: item["order"])
        if len(subjects) != 6:
            raise ValueError("Expected exactly six subjects")
        return subjects
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        return FALLBACK_SUBJECTS


SUBJECTS = load_subjects()
SUBJECT_NAMES = [subject["name"] for subject in SUBJECTS]
SUBJECT_BY_NAME = {subject["name"]: subject for subject in SUBJECTS}


# ---------------------------------------------------------------------------
# Static demonstration content
# ---------------------------------------------------------------------------

SAMPLES: dict[str, dict[str, object]] = {
    "Programming for AI": {
        "topic": "Python Functions",
        "summary": (
            "A function is a reusable block of code that performs a specific "
            "task. Functions let you name a piece of logic, pass data into it, "
            "and return a result without repeating yourself."
        ),
        "points": [
            "Define a function with def and call it by name.",
            "Parameters pass data in; return sends a result back out.",
            "Default and keyword arguments make calls flexible and readable.",
        ],
        "example": (
            "def average(values):\n"
            "    return sum(values) / len(values)\n\n"
            "scores = [70, 82, 91]\n"
            "print(average(scores))  # 81.0"
        ),
        "exam": (
            "Be ready to explain parameters vs arguments, local vs global "
            "scope, and how return differs from print."
        ),
    },
    "Software Engineering": {
        "topic": "Software Development Life Cycle",
        "summary": (
            "The software development life cycle (SDLC) is the structured "
            "process of planning, building, testing, deploying, and maintaining "
            "a software system."
        ),
        "points": [
            "Core phases: requirements, design, implementation, testing, deployment, maintenance.",
            "Iterative models repeat phases in short cycles with feedback.",
            "Each phase should produce a reviewable artifact.",
        ],
        "example": (
            "Requirements: users need secure login.\n"
            "Design: authentication flow and data model.\n"
            "Build -> Test -> Deploy -> Monitor."
        ),
        "exam": (
            "Compare waterfall and agile, and justify a model for a project "
            "with changing requirements."
        ),
    },
    "Computer Assembly": {
        "topic": "Motherboard and CPU Installation",
        "summary": (
            "The motherboard is the central circuit board that connects the "
            "components. The CPU is seated in its socket with careful alignment "
            "and a correctly mounted cooler."
        ),
        "points": [
            "Match the CPU socket and chipset before installation.",
            "Lift the socket lever, align the triangle marker, and seat the CPU gently.",
            "Apply thermal paste and mount the cooler evenly.",
        ],
        "example": (
            "1. Power off and ground yourself.\n"
            "2. Align the CPU notch with the socket.\n"
            "3. Lock the lever, add paste, mount the cooler."
        ),
        "exam": (
            "Know common socket types, alignment markers, thermal paste "
            "application, and anti-static precautions."
        ),
    },
    "Professional Practices": {
        "topic": "Professional Ethics",
        "summary": (
            "Professional ethics is the set of principles that guide responsible "
            "conduct in a profession, especially when technical decisions affect "
            "other people."
        ),
        "points": [
            "Act with integrity and honesty.",
            "Protect confidentiality and avoid conflicts of interest.",
            "Respect users, colleagues, and the wider society.",
        ],
        "example": (
            "A developer finds a privacy bug before release.\n"
            "Ethical response: report it, limit data exposure,\n"
            "and fix it before shipping."
        ),
        "exam": (
            "Use a short scenario, name the principle at stake, and explain the "
            "responsible action."
        ),
    },
    "Civics and Economy": {
        "topic": "Basic Economic Principles",
        "summary": (
            "Economics studies how people and societies allocate scarce "
            "resources among competing wants. The core ideas explain everyday "
            "choices as well as national policy."
        ),
        "points": [
            "Scarcity forces choices and trade-offs.",
            "Opportunity cost is the value of the next best alternative.",
            "Supply and demand shape prices in markets.",
        ],
        "example": (
            "A student chooses university over a full-time job.\n"
            "Opportunity cost: the salary and experience given up."
        ),
        "exam": (
            "Define scarcity, opportunity cost, and demand, then apply them to "
            "a short real-world scenario."
        ),
    },
    "Data Structures": {
        "topic": "Binary Search Tree",
        "summary": (
            "A binary search tree (BST) is a binary tree where every node in the "
            "left subtree is smaller and every node in the right subtree is "
            "larger than its parent. This ordering makes search efficient."
        ),
        "points": [
            "Search, insert and delete run in O(h) time, where h is the height.",
            "In-order traversal visits nodes in sorted order.",
            "A skewed tree degrades to O(n); balanced trees keep operations fast.",
        ],
        "example": (
            "          8\n"
            "        /   \\\n"
            "       3     10\n"
            "      / \\      \\\n"
            "     1   6      14\n\n"
            "In-order: 1, 3, 6, 8, 10, 14"
        ),
        "exam": (
            "Expect questions on insertion order, traversal output, and the "
            "worst-case complexity of an unbalanced tree."
        ),
    },
}


# ---------------------------------------------------------------------------
# Small HTML helpers
# ---------------------------------------------------------------------------

def esc(value: object) -> str:
    """Escape user-provided text before inserting it into HTML."""
    return html.escape(str(value))


def section_head(eyebrow: str, title: str, subtitle: str | None = None) -> str:
    sub = f'<p class="section-sub">{subtitle}</p>' if subtitle else ""
    return (
        '<div class="section-head">'
        '<div class="copy">'
        f'<div class="eyebrow">{eyebrow}</div>'
        f'<h2 class="section-title">{title}</h2>'
        f"{sub}"
        "</div>"
        "</div>"
    )


def brand_html() -> str:
    return (
        '<a class="brand" href="#home" aria-label="StudyMate AI home">'
        '<span class="brand-mark" aria-hidden="true">S</span>'
        '<span class="brand-text">StudyMate <span>AI</span></span>'
        "</a>"
    )


# Lightweight typographic icons (inline SVG is stripped by st.html sanitising).
ICON_BOOK = '<span class="glyph">≡</span>'
ICON_SEARCH = '<span class="glyph">◎</span>'
ICON_DIAGRAM = '<span class="glyph">◇</span>'
ICON_CODE = '<span class="glyph glyph-code">&lt;/&gt;</span>'
ICON_SIGMA = '<span class="glyph">Σ</span>'
ICON_EXAM = '<span class="glyph">✓</span>'
ICON_QUESTION = '<span class="glyph">?</span>'
ICON_DOWNLOAD = '<span class="glyph">↓</span>'

FEATURES = [
    (
        "Comprehensive Study Notes",
        "Structured notes that move from first principles to exam-ready summaries.",
        ICON_BOOK,
    ),
    (
        "Automatic Academic Research",
        "Grounded references gathered from free scholarly sources.",
        ICON_SEARCH,
    ),
    (
        "Original Academic Diagrams",
        "Flowcharts, trees and concept maps built for the topic.",
        ICON_DIAGRAM,
    ),
    (
        "Practical Examples",
        "Worked examples that show how the concept is used.",
        ICON_CODE,
    ),
    (
        "Mathematical Explanations",
        "Step-by-step derivations and clear formula breakdowns.",
        ICON_SIGMA,
    ),
    (
        "Examination Preparation",
        "Key points, likely questions and focused revision notes.",
        ICON_EXAM,
    ),
    (
        "FAQs and Viva Questions",
        "Anticipate common oral-exam and viva questions.",
        ICON_QUESTION,
    ),
    (
        "Downloadable PDF and DOCX",
        "Export complete notes for offline study and printing.",
        ICON_DOWNLOAD,
    ),
]


# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="StudyMate AI — University-Level Academic Tutor",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CSS_PATH = APP_DIR / "styles.css"
st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

# Session state -------------------------------------------------------------
if "sm_subject" not in st.session_state:
    st.session_state.sm_subject = SUBJECT_NAMES[0]
if "sm_topic" not in st.session_state:
    st.session_state.sm_topic = ""
if "sm_submitted" not in st.session_state:
    st.session_state.sm_submitted = None
if "sm_error" not in st.session_state:
    st.session_state.sm_error = None


def reset_session() -> None:
    """Clear the topic and the demonstration result, keeping the subject."""
    st.session_state.sm_topic = ""
    st.session_state.sm_submitted = None
    st.session_state.sm_error = None


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.html('<div id="home" class="anchor"></div>')
st.html(
    f"""
    <header class="sm-header">
      {brand_html()}
      <nav class="nav-links" aria-label="Primary navigation">
        <a href="#home">Home</a>
        <a href="#subjects">Subjects</a>
        <a href="#about">About</a>
      </nav>
      <div class="nav-actions">
        <a class="btn btn-primary" href="#workspace">Start Studying</a>
      </div>
    </header>
    """
)

# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------

st.html(
    """
    <section class="hero" aria-labelledby="hero-title">
      <div class="hero-inner">
        <div class="hero-copy">
          <span class="eyebrow-badge"><span class="pulse"></span> University-level AI tutor</span>
          <h1 id="hero-title">Understand Any Topic.<br><span class="accent">Learn Without Limits.</span></h1>
          <p class="hero-sub">
            Your personal AI-powered academic tutor for comprehensive study notes,
            clear explanations, visual diagrams and university examination preparation.
          </p>
          <div class="hero-ctas">
            <a class="btn btn-primary" href="#workspace">Start Studying</a>
            <a class="btn btn-secondary" href="#subjects">Explore Subjects</a>
          </div>
          <div class="hero-stats">
            <div class="hero-stat"><div class="num">6</div><div class="lbl">Subjects</div></div>
            <div class="hero-stat"><div class="num">3</div><div class="lbl">Simple steps</div></div>
            <div class="hero-stat"><div class="num">PKR 0</div><div class="lbl">Cost to use</div></div>
          </div>
        </div>

        <aside class="hero-card" aria-label="Sample study note preview">
          <div class="hero-card-top">
            <span class="hero-card-label">Sample study note</span>
            <span class="hero-card-chip">Data Structures</span>
          </div>
          <div class="hero-card-title">Binary Search Tree</div>
          <p>Left subtree smaller, right subtree larger. Search, insert and delete in O(h).</p>
          <div class="skeleton w90"></div>
          <div class="skeleton w75"></div>
          <div class="skeleton w60"></div>
          <div class="hero-card-row">
            <span class="mini-tag">Definition</span>
            <span class="mini-tag">Operations</span>
            <span class="mini-tag">Complexity</span>
            <span class="mini-tag">Exam tips</span>
          </div>
          <div class="hero-card-foot"><span>Demonstration preview</span><span>O(log n)</span></div>
        </aside>
      </div>
    </section>
    """
)

# ---------------------------------------------------------------------------
# Study workspace
# ---------------------------------------------------------------------------

st.html('<div id="workspace" class="anchor"></div>')
st.html(
    section_head(
        "Study workspace",
        "Generate notes for any topic.",
        "Choose one of the six subjects, enter any topic, and preview the study "
        "experience. No predefined topic list — type whatever you are studying.",
    )
)

with st.container(border=True, key="workspace_card"):
    st.html(
        '<div class="demo-note"><span class="demo-dot"></span><div>'
        "<strong>Prototype mode.</strong> The AI engine is not connected yet; it "
        "will be integrated in a later phase. Everything below is static sample "
        "content for design review."
        "</div></div>"
    )

    selected_subject = st.selectbox(
        "Subject",
        options=SUBJECT_NAMES,
        key="sm_subject",
    )
    selected_description = SUBJECT_BY_NAME[selected_subject]["description"]
    st.html(
        '<div class="selected-subject"><span class="dot"></span><div>'
        f"<strong>{esc(selected_subject)}</strong> &nbsp;·&nbsp; {esc(selected_description)}"
        "</div></div>"
    )

    st.text_area(
        "Topic",
        key="sm_topic",
        height=120,
        placeholder=(
            "Enter your academic topic, such as Binary Search Tree, Python "
            "Functions or Software Development Life Cycle..."
        ),
    )

    button_col, reset_col = st.columns([2, 1], gap="small")
    with button_col:
        generate_clicked = st.button(
            "Generate Study Notes",
            type="primary",
            key="generate_btn",
            width="stretch",
        )
    with reset_col:
        st.button(
            "Reset",
            key="reset_btn",
            on_click=reset_session,
            width="stretch",
        )

    if generate_clicked:
        topic_value = st.session_state.sm_topic.strip()
        if not topic_value:
            st.session_state.sm_error = "Please enter a topic before generating study notes."
            st.session_state.sm_submitted = None
        else:
            st.session_state.sm_error = None
            st.session_state.sm_submitted = {
                "subject": selected_subject,
                "topic": topic_value,
            }

    # Clear a stale validation message as soon as the user starts typing.
    if st.session_state.sm_error and st.session_state.sm_topic.strip():
        st.session_state.sm_error = None

    if st.session_state.sm_error:
        st.html(
            '<div class="sm-alert" role="alert">'
            '<span class="alert-mark">!</span>'
            f'<div>{esc(st.session_state.sm_error)}</div>'
            "</div>"
        )

    if st.session_state.sm_submitted:
        request = st.session_state.sm_submitted
        sample = SAMPLES.get(request["subject"], SAMPLES["Data Structures"])
        points_html = "".join(f"<li>{esc(point)}</li>" for point in sample["points"])

        st.html(
            f"""
            <div class="result-wrap" aria-live="polite">
              <div class="request-strip">
                <div class="request-item">
                  <span class="request-label">Subject</span>
                  <span class="request-value">{esc(request["subject"])}</span>
                </div>
                <div class="request-item">
                  <span class="request-label">Your topic</span>
                  <span class="request-value">{esc(request["topic"])}</span>
                </div>
                <span class="request-status">Demonstration only</span>
              </div>

              <div class="result-head">
                <span class="result-badge"><span class="pulse"></span> Sample preview</span>
                <span class="result-meta">Static demonstration content · no live AI</span>
              </div>

              <div class="result-card">
                <div class="result-kicker">Representative output for {esc(request["subject"])}</div>
                <h3>{esc(sample["topic"])}</h3>
                <p class="result-summary">{esc(sample["summary"])}</p>

                <div class="result-section">
                  <h4>Key points</h4>
                  <ul>{points_html}</ul>
                </div>

                <div class="result-section">
                  <h4>Example</h4>
                  <pre class="result-code">{esc(sample["example"])}</pre>
                </div>

                <div class="exam-box">
                  <h4>Exam focus</h4>
                  <p>{esc(sample["exam"])}</p>
                </div>

                <div class="result-foot">
                  This is sample content for design review only. No AI model,
                  research service or citation generator is connected. In the full
                  version, StudyMate AI will generate notes for your topic:
                  <strong>{esc(request["topic"])}</strong>.
                </div>
              </div>
            </div>
            """
        )

# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------

subject_cards = "".join(
    f"""
    <article class="subject-card">
      <div class="subject-top">
        <span class="subject-code">{esc(subject["short_name"])}</span>
        <span class="subject-index">{subject["order"]:02d}</span>
      </div>
      <h3>{esc(subject["name"])}</h3>
      <p>{esc(subject["description"])}</p>
    </article>
    """
    for subject in SUBJECTS
)

st.html('<div id="subjects" class="anchor"></div>')
st.html(
    f"""
    <section class="sm-section" aria-labelledby="subjects-title">
      {section_head(
          "Subjects",
          "Six focused subjects.",
          "Every subject is supported end-to-end. No course catalogue, no "
          "distractions — just the six courses you actually study.",
      ).replace('<h2 class="section-title">', '<h2 class="section-title" id="subjects-title">')}
      <div class="subject-grid">{subject_cards}</div>
    </section>
    """
)

# ---------------------------------------------------------------------------
# About
# ---------------------------------------------------------------------------

st.html('<div id="about" class="anchor"></div>')
st.html(
    """
    <section class="sm-section" aria-labelledby="about-title">
      <div class="about-grid">
        <div>
          <div class="eyebrow">About StudyMate AI</div>
          <h2 class="section-title" id="about-title">A calmer way to study.</h2>
        </div>
        <div>
          <p class="section-sub">
            StudyMate AI turns a topic into structured, university-level study
            material: clear explanations, worked examples, diagrams, exam focus
            and references. It is built for students who want depth without noise.
          </p>
          <ul class="about-list">
            <li>Exactly six subjects, each treated as a first-class course.</li>
            <li>Clear explanations from first principles to exam readiness.</li>
            <li>Designed to stay free: no billing, no paywalls, no paid fallback.</li>
          </ul>
        </div>
      </div>
    </section>
    """
)

# ---------------------------------------------------------------------------
# Features
# ---------------------------------------------------------------------------

feature_cards = "".join(
    f"""
    <article class="feature-card">
      <div class="feature-icon">{icon}</div>
      <h3>{title}</h3>
      <p>{description}</p>
    </article>
    """
    for title, description, icon in FEATURES
)

st.html('<div id="features" class="anchor"></div>')
st.html(
    f"""
    <section class="sm-section" aria-labelledby="features-title">
      {section_head(
          "Planned capabilities",
          "Everything you need to study deeply.",
          "These are the capabilities the full application is being built to "
          "deliver. The current prototype demonstrates the flow only.",
      ).replace('<h2 class="section-title">', '<h2 class="section-title" id="features-title">')}
      <div class="feature-grid">{feature_cards}</div>
    </section>
    """
)

# ---------------------------------------------------------------------------
# How it works
# ---------------------------------------------------------------------------

steps = [
    (
        "01",
        "Select your subject",
        "Pick one of the six supported subjects so the notes stay aligned with your course.",
    ),
    (
        "02",
        "Enter your academic topic",
        "Type any topic — from a single concept to a full chapter. There is no fixed topic list.",
    ),
    (
        "03",
        "Receive comprehensive material",
        "Get structured notes, examples, diagrams and exam preparation in one place.",
    ),
]
step_cards = "".join(
    f"""
    <article class="step-card">
      <div class="step-num">{number}</div>
      <h3>{title}</h3>
      <p>{description}</p>
    </article>
    """
    for number, title, description in steps
)

st.html('<div id="how-it-works" class="anchor"></div>')
st.html(
    f"""
    <section class="sm-section" aria-labelledby="how-title">
      {section_head(
          "How it works",
          "Three steps. No clutter.",
          "A short, predictable flow from a subject and a topic to study material.",
      ).replace('<h2 class="section-title">', '<h2 class="section-title" id="how-title">')}
      <div class="steps-grid">{step_cards}</div>
    </section>
    """
)

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------

footer_subjects = "".join(f"<span>{esc(name)}</span>" for name in SUBJECT_NAMES)

st.html(
    f"""
    <footer class="sm-footer">
      <div class="footer-top">
        <div class="footer-brand">
          {brand_html()}
          <p>
            Your personal university-level academic tutor. Built as a zero-cost,
            subject-focused study companion.
          </p>
        </div>
        <div>
          <div class="footer-heading">Supported subjects</div>
          <div class="footer-subjects">{footer_subjects}</div>
        </div>
      </div>
      <div class="footer-bottom">
        <span>© 2026 StudyMate AI. All rights reserved.</span>
        <span>Design prototype · AI engine not connected</span>
      </div>
    </footer>
    """
)
