"""Controlled live Groq check across all six subjects.

NOT part of pytest and a DRY RUN unless ``--live`` is passed. In live mode it
makes exactly one small request per subject (six total) through ``AIService``
and prints only safe metadata: subject, pass/fail, finish reason, and the
error type on failure (never the key or raw model content).

Usage:
    python scripts/live_subject_check.py          # dry run: no network
    python scripts/live_subject_check.py --live   # one request per subject
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from studymate.ai.errors import StudyMateAIError  # noqa: E402
from studymate.ai.service import AIService  # noqa: E402
from studymate.config.settings import load_ai_settings, masked_secret_status  # noqa: E402
from studymate.config.subjects import load_subjects  # noqa: E402
from studymate.utils.live_guard import live_requested, print_mode_banner  # noqa: E402

# Small pause between requests to stay well inside the free-tier rate limit.
PAUSE_SECONDS = 2.0


def main() -> int:
    settings = load_ai_settings()
    subjects = load_subjects()
    print(f"provider={settings.provider}")
    print(f"model={settings.groq_model}")
    print(f"key_status={masked_secret_status(settings.groq_api_key)}")

    if not live_requested():
        print_mode_banner(
            script="scripts/live_subject_check.py",
            live=False,
            provider=settings.provider,
            model=settings.groq_model,
            purpose="One controlled conversational request per subject through AIService.",
            scenarios=[
                f"{subject.name}: In one short sentence, what is one core concept of this course?"
                for subject in subjects
            ],
        )
        return 0

    if not settings.has_groq_key:
        print("RESULT=BLOCKED no_api_key_configured")
        return 0

    service = AIService(settings=settings)
    failures = 0
    requests_made = 0

    for index, subject in enumerate(subjects):
        if index:
            time.sleep(PAUSE_SECONDS)
        requests_made += 1
        try:
            response = service.generate_reply(
                subject=subject,
                history=[
                    {
                        "role": "user",
                        "content": "In one short sentence, what is one core concept of this course?",
                    }
                ],
            )
        except StudyMateAIError as exc:
            failures += 1
            print(f"[FAIL] {subject.name}: {type(exc).__name__} user_message={exc.user_message[:80]}")
        except Exception as exc:  # never expose a traceback or secret
            failures += 1
            print(f"[FAIL] {subject.name}: {type(exc).__name__}")
        else:
            print(
                f"[PASS] {subject.name}: finish_reason={response.finish_reason} "
                f"chars={len(response.text)}"
            )

    print(f"LIVE_REQUESTS_MADE={requests_made}")
    print(f"RESULT={'SUCCESS' if failures == 0 else 'FAIL'} subjects={len(subjects)} failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
