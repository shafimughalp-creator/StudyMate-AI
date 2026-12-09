"""HTML rendering helpers for the StudyMate UI."""

from __future__ import annotations

import html

from studymate.config.subjects import Subject
from studymate.ui.content import FEATURES, SAMPLES


def esc(value: object) -> str:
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


def render_subject_cards(subjects: list[Subject] | tuple[Subject, ...]) -> str:
    return "".join(
        f"""
        <article class="subject-card">
          <div class="subject-top">
            <span class="subject-code">{esc(subject.short_name)}</span>
            <span class="subject-index">{subject.order:02d}</span>
          </div>
          <h3>{esc(subject.name)}</h3>
          <p>{esc(subject.description)}</p>
        </article>
        """
        for subject in subjects
    )


def render_feature_cards() -> str:
    return "".join(
        f"""
        <article class="feature-card">
          <div class="feature-icon">{icon}</div>
          <h3>{title}</h3>
          <p>{description}</p>
        </article>
        """
        for title, description, icon in FEATURES
    )


def render_demo_result(submitted: dict[str, str]) -> str:
    sample = SAMPLES.get(submitted["subject"], SAMPLES["Data Structures"])
    points_html = "".join(f"<li>{esc(point)}</li>" for point in sample["points"])
    return f"""
    <div class="result-wrap" aria-live="polite">
      <div class="request-strip">
        <div class="request-item">
          <span class="request-label">Subject</span>
          <span class="request-value">{esc(submitted["subject"])}</span>
        </div>
        <div class="request-item">
          <span class="request-label">Your topic</span>
          <span class="request-value">{esc(submitted["topic"])}</span>
        </div>
        <span class="request-status">Demonstration only</span>
      </div>

      <div class="result-head">
        <span class="result-badge"><span class="pulse"></span> Sample preview</span>
        <span class="result-meta">Static demonstration content · no live AI</span>
      </div>

      <div class="result-card">
        <div class="result-kicker">Representative output for {esc(submitted["subject"])}</div>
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
          This is sample content for design review only. No AI model, research
          service, or citation generator is connected. In a later phase,
          StudyMate AI will generate real study material for your topic:
          <strong>{esc(submitted["topic"])}</strong>.
        </div>
      </div>
    </div>
    """
