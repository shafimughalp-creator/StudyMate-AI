"""Phase 7 Stage 1 regression tests for Ask StudyMate AI rendering.

These tests are hermetic: they use the real Streamlit page wiring with a fake
settings object, never call Groq, and never require a real key. AppTest can
verify that canned assistant content reaches Streamlit's native Markdown
element; browser acceptance separately verifies the rendered DOM and security.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import studymate.ui.layout as layout
from studymate.config.settings import AISettings

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"


def _settings() -> AISettings:
    return AISettings(
        provider="groq",
        groq_api_key="",
        groq_model="openai/gpt-oss-20b",
        request_timeout_seconds=5.0,
        max_input_chars=2000,
        max_history_messages=12,
        max_context_chars=18000,
        max_completion_tokens=1024,
        app_request_limit=40,
    )


@pytest.fixture
def app(monkeypatch) -> AppTest:
    monkeypatch.setattr("studymate.ui.layout.load_ai_settings", lambda: _settings())
    at = AppTest.from_file(str(APP), default_timeout=30)
    at.run()
    assert not at.exception
    return at


def _render(at: AppTest, messages: list[dict[str, str]]) -> AppTest:
    at.session_state["sm_messages"] = messages
    at.run()
    assert not at.exception
    return at


def _markdown_values(at: AppTest) -> list[str]:
    return [str(element.value) for element in at.markdown]


def _markdown_contains(at: AppTest, needle: str) -> bool:
    return any(needle in value for value in _markdown_values(at))


def _assistant(body: str) -> dict[str, str]:
    return {"role": "assistant", "content": body}


# ---------------------------------------------------------------------------
# Markdown feature coverage
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "body", "expected"),
    [
        ("heading hierarchy", "### Understanding NumPy\n\n#### Array basics", "### Understanding NumPy"),
        ("bold and italic", "**Important:** arrays are *fast*.", "**Important:**"),
        ("paragraph separation", "First paragraph.\n\nSecond paragraph.", "First paragraph.\n\nSecond paragraph."),
        ("bulleted list", "- First point\n- Second point", "- First point\n- Second point"),
        ("numbered list", "1. Install\n2. Import\n3. Run", "1. Install\n2. Import"),
        ("nested list", "- Parent\n  - Child\n    - Grandchild", "  - Child"),
        ("table", "| Concept | Meaning |\n|---|---|\n| Array | Indexed collection |", "| Concept | Meaning |"),
        ("inline code", "Use `np.array()` to create an array.", "`np.array()`"),
        ("fenced Python code", "```python\nprint('hello')\n```", "```python\nprint('hello')\n```"),
        ("math", r"$E = mc^2$ and $$\frac{a}{b}$$", r"\frac{a}{b}"),
        ("backslashes", r"Literal path C:\temp and \sqrt{x}", r"C:\temp and \sqrt{x}"),
        ("pipes", "The bitwise OR operator is `a | b`.", "a | b"),
        ("unicode", "E = mc², ∑ xᵢ, ✓ and —", "E = mc²"),
    ],
)
def test_assistant_markdown_features_reach_native_renderer(
    app: AppTest, label: str, body: str, expected: str
) -> None:
    _render(app, [_assistant(body)])
    assert _markdown_contains(app, expected), f"{label} was not passed to native Markdown"


# ---------------------------------------------------------------------------
# Robustness: malformed Markdown, long responses, empty messages
# ---------------------------------------------------------------------------


def test_malformed_markdown_does_not_break_the_chat(app: AppTest) -> None:
    body = "### Unclosed fence\n\n| A | B\n|---|---\n| 1 | 2\n\n```python\nprint('never closed')"
    _render(app, [_assistant(body)])
    assert _markdown_contains(app, "Unclosed fence")
    assert _markdown_contains(app, "never closed")


def test_long_response_is_passed_to_native_renderer(app: AppTest) -> None:
    body = "Long answer paragraph.\n\n" * 400 + "Final line."
    _render(app, [_assistant(body)])
    assert _markdown_contains(app, "Final line.")
    assert len(body) > 8000


def test_empty_or_whitespace_only_message_renders_no_chat_body(app: AppTest) -> None:
    _render(app, [_assistant("   \n\t  ")])
    role_bodies = [element.body for element in app.html if 'class="chat-role"' in element.body]
    assert role_bodies == []


# ---------------------------------------------------------------------------
# Security contract: raw HTML/script must be handed to safe Markdown only
# ---------------------------------------------------------------------------


def test_unsupported_math_source_is_passed_unchanged(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_markdown(body: str, **kwargs) -> None:
        captured["body"] = body

    monkeypatch.setattr(layout.st, "markdown", fake_markdown)
    payload = r"$\notarealcommand{x}$ and $\begin{unknown} x \end{unknown}$"
    layout._render_chat_markdown(payload)

    assert captured["body"] == payload


def test_chat_markdown_never_enables_unsafe_html(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_markdown(body: str, **kwargs) -> None:
        captured["body"] = body
        captured.update(kwargs)

    monkeypatch.setattr(layout.st, "markdown", fake_markdown)
    payload = "<script>alert('test')</script>"
    layout._render_chat_markdown(payload)

    assert captured["body"] == payload
    assert captured["unsafe_allow_html"] is False


@pytest.mark.parametrize(
    "payload",
    [
        "<script>alert('test')</script>",
        "<img src=x onerror=alert(1)>",
        '<iframe src="javascript:alert(1)"></iframe>',
        "[click me](javascript:alert(1))",
        '<a href="javascript:alert(1)">click</a>',
    ],
)
def test_adversarial_markdown_is_passed_unchanged_to_safe_renderer(
    app: AppTest, payload: str
) -> None:
    _render(app, [_assistant(payload)])
    assert _markdown_contains(app, payload)
    assert not app.exception


# ---------------------------------------------------------------------------
# Conversation history and role rendering
# ---------------------------------------------------------------------------


def test_multiple_user_and_assistant_messages_remain_distinct(app: AppTest) -> None:
    _render(
        app,
        [
            {"role": "user", "content": "What is an array?"},
            _assistant("### Array\n\nAn **array** stores items by index."),
            {"role": "user", "content": "Give a Python example."},
            _assistant("```python\nitems = [1, 2, 3]\n```"),
        ],
    )

    html_bodies = [element.body for element in app.html]
    assert any("What is an array?" in body for body in html_bodies)
    assert any("Give a Python example." in body for body in html_bodies)
    assert _markdown_contains(app, "An **array** stores items by index.")
    assert _markdown_contains(app, "items = [1, 2, 3]")

    role_bodies = [element.body for element in app.html if 'class="chat-role"' in element.body]
    assert sum("You" in body for body in role_bodies) == 2
    assert sum("StudyMate AI" in body for body in role_bodies) == 2


def test_user_message_is_escaped_plain_text_not_markdown(app: AppTest) -> None:
    payload = "### not a heading <script>alert('user')</script> **not bold**"
    _render(app, [{"role": "user", "content": payload}])

    assert _markdown_contains(app, payload) is False
    html_bodies = [element.body for element in app.html]
    assert any("&lt;script&gt;" in body for body in html_bodies)
    assert any("### not a heading" in body for body in html_bodies)
