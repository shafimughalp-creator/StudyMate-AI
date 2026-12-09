"""Path helpers for StudyMate AI."""

from __future__ import annotations

from pathlib import Path


def find_project_root(start: Path | None = None) -> Path:
    """Return the project root by walking upward from *start*.

    The root is identified by the presence of ``config/subjects.json`` and
    ``AGENTS.md``. This keeps path resolution stable regardless of the current
    working directory used to launch Streamlit.
    """
    origin = (start or Path(__file__).resolve()).resolve()
    for candidate in (origin, *origin.parents):
        if (candidate / "config" / "subjects.json").is_file() and (
            candidate / "AGENTS.md"
        ).is_file():
            return candidate
    # Fallback: .../src/studymate/utils/paths.py -> project root is parents[3]
    return Path(__file__).resolve().parents[4]


PROJECT_ROOT = find_project_root()
CONFIG_PATH = PROJECT_ROOT / "config" / "subjects.json"
ASSETS_DIR = PROJECT_ROOT / "assets"
STYLES_PATH = ASSETS_DIR / "styles" / "main.css"
