"""Phase 0 foundation tests for StudyMate AI.

These 17 checks validate the Phase 0 foundation only:

1.  Project root exists.
2.  Required root files exist.
3.  ``config/subjects.json`` is valid JSON.
4.  Exactly six subjects are defined.
5.  Subject names match the approved six exactly.
6.  Every subject has required fields.
7.  Subject ``order`` values are unique and cover 1-6.
8.  ``APPROVED_SUBJECTS`` in the package matches the config.
9.  ``AGENTS.md`` exists and is non-trivial.
10. ``README.md`` exists and is non-trivial.
11. ``requirements.txt`` lists required dependencies.
12. ``.gitignore`` excludes secret files.
13. ``.env.example`` contains only empty placeholders.
14. Secret files, when present, are protected by ``.gitignore`` (never required
    to be absent; a local ``.env`` is expected during development).
15. All 19 docs files exist and are non-empty.
16. ``PHASE_0_REPORT.md`` contains sections A-V.
17. No obvious secret patterns appear in text files.

Run with::

    python -m pytest tests/ -v
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Paths and constants
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "subjects.json"
SRC_PATH = ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

APPROVED_SUBJECTS = (
    "Programming for AI",
    "Software Engineering",
    "Computer Assembly",
    "Professional Practices",
    "Civics and Economy",
    "Data Structures",
)

REQUIRED_ROOT_FILES = (
    "AGENTS.md",
    "README.md",
    "requirements.txt",
    ".gitignore",
    ".env.example",
    "config/subjects.json",
    "src/studymate/__init__.py",
    "tests/test_phase0_foundation.py",
)

REQUIRED_DOCS = (
    "00_PROJECT_OVERVIEW.md",
    "01_REQUIREMENTS.md",
    "02_SUBJECTS.md",
    "03_ARCHITECTURE.md",
    "04_TECH_STACK.md",
    "05_AI_PROVIDER_STRATEGY.md",
    "06_RESEARCH_APIS.md",
    "07_DIAGRAM_STRATEGY.md",
    "08_DOCUMENT_EXPORT.md",
    "09_UI_UX_DESIGN.md",
    "10_DATA_MODEL.md",
    "11_SECURITY_AND_SECRETS.md",
    "12_GITHUB_WORKFLOW.md",
    "13_DEPLOYMENT_PLAN.md",
    "14_RATE_LIMITS_AND_QUOTAS.md",
    "15_RISK_REGISTER.md",
    "16_TESTING_STRATEGY.md",
    "17_ROADMAP.md",
    "PHASE_0_REPORT.md",
)

REQUIRED_SUBJECT_FIELDS = (
    "id",
    "name",
    "short_name",
    "order",
    "description",
    "default_topics",
)

SECRET_GITIGNORE_RULES = (
    ".env",
    ".env.*",
    "!.env.example",
    "secrets.toml",
    ".streamlit/secrets.toml",
)

SKIP_DIR_NAMES = {
    ".git",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "outputs",
    "generated",
    "exports",
}

TEXT_SUFFIXES = {
    ".md",
    ".txt",
    ".py",
    ".json",
    ".toml",
    ".example",
    ".cfg",
    ".ini",
    ".yml",
    ".yaml",
}


def _load_subjects() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _iter_text_files():
    """Yield text files under ROOT, skipping build/secret noise."""
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        # Include dotfiles like .gitignore / .env.example
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {
            ".gitignore",
            ".env.example",
        }:
            # Never scan secret files for patterns; they are ignored by Git.
            if _is_secret_path(path):
                continue
            yield path


# ---------------------------------------------------------------------------
# 1-8: Structure and subject configuration
# ---------------------------------------------------------------------------


def test_01_project_root_exists() -> None:
    assert ROOT.is_dir(), f"Project root missing: {ROOT}"


def test_02_required_root_files_exist() -> None:
    missing = [rel for rel in REQUIRED_ROOT_FILES if not (ROOT / rel).is_file()]
    assert not missing, f"Missing required root files: {missing}"


def test_03_subjects_config_is_valid_json() -> None:
    assert CONFIG_PATH.is_file(), f"Missing config: {CONFIG_PATH}"
    data = _load_subjects()
    assert isinstance(data, dict), "subjects.json must be a JSON object"
    assert "subjects" in data, "subjects.json must contain a 'subjects' key"
    assert isinstance(data["subjects"], list), "'subjects' must be a list"


def test_04_exactly_six_subjects() -> None:
    data = _load_subjects()
    assert len(data["subjects"]) == 6, (
        f"Expected exactly 6 subjects, found {len(data['subjects'])}"
    )


def test_05_subject_names_match_approved() -> None:
    data = _load_subjects()
    names = {s["name"] for s in data["subjects"]}
    assert names == set(APPROVED_SUBJECTS), (
        f"Subject names mismatch. Missing={set(APPROVED_SUBJECTS) - names}, "
        f"Unexpected={names - set(APPROVED_SUBJECTS)}"
    )


def test_06_subjects_have_required_fields() -> None:
    data = _load_subjects()
    for subject in data["subjects"]:
        missing = [f for f in REQUIRED_SUBJECT_FIELDS if f not in subject]
        assert not missing, f"Subject {subject.get('name')!r} missing fields: {missing}"
        assert subject["default_topics"], (
            f"Subject {subject['name']!r} must have at least one default topic"
        )


def test_07_subject_order_values() -> None:
    data = _load_subjects()
    orders = [s["order"] for s in data["subjects"]]
    assert sorted(orders) == [1, 2, 3, 4, 5, 6], f"Orders must be 1-6: {orders}"
    assert len(set(orders)) == 6, f"Orders must be unique: {orders}"


def test_08_package_approved_subjects_match_config() -> None:
    from studymate import APPROVED_SUBJECTS as PKG_SUBJECTS

    data = _load_subjects()
    config_names = tuple(
        s["name"] for s in sorted(data["subjects"], key=lambda s: s["order"])
    )
    assert tuple(PKG_SUBJECTS) == config_names, (
        f"Package APPROVED_SUBJECTS mismatch.\n"
        f"Package={PKG_SUBJECTS}\nConfig={config_names}"
    )
    assert tuple(PKG_SUBJECTS) == APPROVED_SUBJECTS


# ---------------------------------------------------------------------------
# 9-14: Project hygiene
# ---------------------------------------------------------------------------


def test_09_agents_md_is_non_trivial() -> None:
    path = ROOT / "AGENTS.md"
    text = path.read_text(encoding="utf-8")
    assert len(text) > 500, "AGENTS.md is too short to be useful"
    assert "six" in text.lower(), "AGENTS.md must mention the six-subject scope"


def test_10_readme_is_non_trivial() -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert len(text) > 500, "README.md is too short to be useful"
    assert "StudyMate AI" in text, "README.md must name the project"


def test_11_requirements_lists_dependencies() -> None:
    text = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    required = [
        "streamlit",
        "requests",
        "python-docx",
        "sympy",
        "matplotlib",
        "graphviz",
        "pytest",
    ]
    missing = [pkg for pkg in required if pkg not in text]
    assert not missing, f"requirements.txt missing: {missing}"


def test_12_gitignore_excludes_secrets() -> None:
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in (".env", "secrets.toml", "__pycache__"):
        assert pattern in text, f".gitignore must exclude {pattern!r}"
    assert "!.env.example" in text, ".env.example must be explicitly re-included"


def test_13_env_example_has_empty_placeholders_only() -> None:
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    assignments = 0
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        assert "=" in line, f"Malformed env line: {raw_line!r}"
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        assert key, f"Missing key in env line: {raw_line!r}"
        assert value == "", (
            f".env.example must not store real values; {key!r} has a value"
        )
        assignments += 1
    assert assignments >= 1, ".env.example must declare at least one placeholder"


def _is_secret_path(path: Path) -> bool:
    """Return True for files that must never be committed.

    ``.env.example`` is an intentional, non-secret template.
    """
    name = path.name
    if name == ".env.example":
        return False
    return name == ".env" or name.startswith(".env.") or name == "secrets.toml"


def _secret_is_protected_by_rules(path: Path, rules: list[str]) -> bool:
    """Check a secret path against the protective ``.gitignore`` rules."""
    rel = path.relative_to(ROOT).as_posix()
    name = path.name

    if name == ".env.example":
        return False
    if name == ".env":
        return ".env" in rules
    if name.startswith(".env."):
        return ".env.*" in rules and "!.env.example" in rules
    if name == "secrets.toml":
        if rel.endswith(".streamlit/secrets.toml"):
            return "secrets.toml" in rules and ".streamlit/secrets.toml" in rules
        return "secrets.toml" in rules
    return False


def test_14_secret_files_are_protected_by_gitignore() -> None:
    """Verify secret protection, not the absence of a legitimate local file."""
    rules = [
        line.strip()
        for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    missing_rules = [rule for rule in SECRET_GITIGNORE_RULES if rule not in rules]
    assert not missing_rules, f".gitignore is missing secret rules: {missing_rules}"

    present = [
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and not any(part in SKIP_DIR_NAMES for part in path.parts)
        and _is_secret_path(path)
    ]
    unprotected = [
        str(path.relative_to(ROOT))
        for path in present
        if not _secret_is_protected_by_rules(path, rules)
    ]
    assert not unprotected, f"Secret files are not protected by .gitignore: {unprotected}"

    # The template must remain intentionally allowed.
    assert _secret_is_protected_by_rules(ROOT / ".env.example", rules) is False

    # When Git is initialised, also prove that no secret file is tracked.
    if (ROOT / ".git").exists():
        import subprocess

        for path in present:
            rel = path.relative_to(ROOT).as_posix()
            result = subprocess.run(
                ["git", "-C", str(ROOT), "ls-files", "--error-unmatch", rel],
                capture_output=True,
                text=True,
            )
            assert result.returncode != 0, f"Secret file is tracked by Git: {rel}"


# ---------------------------------------------------------------------------
# 15-17: Documentation and secret scanning
# ---------------------------------------------------------------------------


def test_15_all_docs_exist_and_are_non_empty() -> None:
    docs_dir = ROOT / "docs"
    missing = [name for name in REQUIRED_DOCS if not (docs_dir / name).is_file()]
    assert not missing, f"Missing docs files: {missing}"
    empty = [
        name
        for name in REQUIRED_DOCS
        if len((docs_dir / name).read_text(encoding="utf-8").strip()) < 50
    ]
    assert not empty, f"Docs files with no meaningful content: {empty}"


def test_16_phase0_report_contains_sections_a_to_v() -> None:
    report = (ROOT / "docs" / "PHASE_0_REPORT.md").read_text(encoding="utf-8")
    missing = [
        letter
        for letter in "ABCDEFGHIJKLMNOPQRSTUV"
        if not re.search(rf"(?m)^##\s*{letter}\.", report)
    ]
    assert not missing, f"PHASE_0_REPORT.md missing sections: {missing}"


SECRET_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),          # Google API key
    re.compile(r"sk-[A-Za-z0-9]{20,}"),             # OpenAI-style key
    re.compile(r"ghp_[A-Za-z0-9]{36}"),             # GitHub PAT
    re.compile(r"gsk_[A-Za-z0-9]{20,}"),            # Groq key
    re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"),   # Slack token
)


def test_17_no_obvious_secret_patterns() -> None:
    this_file = Path(__file__).resolve()
    hits = []
    for path in _iter_text_files():
        if path.resolve() == this_file:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pattern in SECRET_PATTERNS:
            match = pattern.search(text)
            if match:
                hits.append(f"{path.relative_to(ROOT)}: {match.group(0)[:8]}...")
    assert not hits, f"Possible secrets detected: {hits}"


def test_secret_files_are_excluded_from_the_secret_scan(tmp_path, monkeypatch) -> None:
    """Secret files must never be scanned for key patterns, even if present."""
    import sys as _sys

    module = _sys.modules[__name__]
    monkeypatch.setattr(module, "ROOT", tmp_path)
    (tmp_path / ".env").write_text(f"GROQ_API_KEY=gsk_{'A' * 38}", encoding="utf-8")
    (tmp_path / ".streamlit").mkdir(exist_ok=True)
    (tmp_path / ".streamlit" / "secrets.toml").write_text('GROQ_API_KEY = "gsk_' + "A" * 38 + '"', encoding="utf-8")
    (tmp_path / "docs").mkdir(exist_ok=True)
    (tmp_path / "docs" / "README.md").write_text("safe content", encoding="utf-8")

    found_names = [path.name for path in _iter_text_files()]
    assert found_names == ["README.md"]


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
