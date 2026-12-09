"""One controlled live Groq smoke check for the existing Phase 2 service.

This script is NOT part of pytest and is a DRY RUN unless ``--live`` is passed.
In live mode it makes exactly one small request through ``AIService`` so the
configured key, model, and response path can be verified without printing
secrets or raw model content.

Usage:
    python scripts/live_smoke.py            # dry run: no network
    python scripts/live_smoke.py --live     # exactly one live request
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from studymate.ai.errors import StudyMateAIError  # noqa: E402
from studymate.ai.service import AIService  # noqa: E402
from studymate.config.settings import load_ai_settings, masked_secret_status  # noqa: E402
from studymate.config.subjects import get_subject_by_name, load_subjects  # noqa: E402
from studymate.utils.live_guard import live_requested, print_mode_banner  # noqa: E402


def main() -> int:
    settings = load_ai_settings()
    print(f"provider={settings.provider}")
    print(f"model={settings.groq_model}")
    print(f"key_status={masked_secret_status(settings.groq_api_key)}")

    if not live_requested():
        print_mode_banner(
            script="scripts/live_smoke.py",
            live=False,
            provider=settings.provider,
            model=settings.groq_model,
            purpose="One controlled conversational smoke request through AIService.",
            scenarios=["Data Structures: In one short sentence, what is a stack in data structures?"],
        )
        return 0

    if not settings.has_groq_key:
        print("RESULT=BLOCKED no_api_key_configured")
        return 0

    subject = get_subject_by_name("Data Structures", load_subjects())
    if subject is None:
        print("RESULT=FAIL subject_lookup_failed")
        return 1

    service = AIService(settings=settings)
    print(f"service_provider={service.provider_name}")
    print(f"service_model={service.model_name}")

    try:
        response = service.generate_reply(
            subject=subject,
            history=[
                {
                    "role": "user",
                    "content": "In one short sentence, what is a stack in data structures?",
                }
            ],
        )
    except StudyMateAIError as exc:
        print(f"RESULT=FAIL {type(exc).__name__}")
        print("LIVE_REQUESTS_MADE=1")
        print(f"user_message={exc.user_message}")
        return 1
    except Exception as exc:  # never expose a traceback or secret
        print(f"RESULT=FAIL {type(exc).__name__}")
        print("LIVE_REQUESTS_MADE=1")
        return 1

    usage = response.usage or {}
    print("RESULT=SUCCESS")
    print("LIVE_REQUESTS_MADE=1")
    print(f"response_provider={response.provider}")
    print(f"response_model={response.model}")
    print(f"finish_reason={response.finish_reason}")
    print(f"prompt_tokens={usage.get('prompt_tokens', 'unknown')}")
    print(f"completion_tokens={usage.get('completion_tokens', 'unknown')}")
    print(f"total_tokens={usage.get('total_tokens', 'unknown')}")
    print(f"response_chars={len(response.text)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
