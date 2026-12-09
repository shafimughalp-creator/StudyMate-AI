"""StudyMate AI package.

Phase 1 exposes the approved six-subject scope as a package constant for
convenience. The authoritative runtime source remains config/subjects.json.
"""

from __future__ import annotations

APPROVED_SUBJECTS: tuple[str, ...] = (
    "Programming for AI",
    "Software Engineering",
    "Computer Assembly",
    "Professional Practices",
    "Civics and Economy",
    "Data Structures",
)

__all__ = ["APPROVED_SUBJECTS"]
