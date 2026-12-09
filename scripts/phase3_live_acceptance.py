"""Phase 3 live functional acceptance through the real application service.

This controlled script is NOT part of pytest and is a DRY RUN unless ``--live``
is passed. In live mode it exercises
``TopicAnalysisService -> AIService -> GroqProvider -> Groq API`` with genuine
requests, using the existing free provider and model. It prints safe metadata
only and writes full structured results to a local JSON file for review.

Request budget: one analyze action per scenario, no retries, paced to respect
the free-tier tokens-per-minute limit. The service may make at most one
corrective attempt per scenario; actual HTTP requests are counted and reported.

Usage:
    python scripts/phase3_live_acceptance.py                 # dry run
    python scripts/phase3_live_acceptance.py --live          # all scenarios
    python scripts/phase3_live_acceptance.py --live out_of_scope
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from studymate.ai.errors import (  # noqa: E402
    AIAuthenticationError,
    AINetworkError,
    AIRateLimitError,
    StudyMateAIError,
)
from studymate.ai.service import AIService  # noqa: E402
from studymate.analysis.service import TopicAnalysisService  # noqa: E402
from studymate.config.settings import load_ai_settings, masked_secret_status  # noqa: E402
from studymate.config.subjects import get_subject_by_name, load_subjects  # noqa: E402
from studymate.utils.live_guard import live_requested, print_mode_banner, scenario_arguments  # noqa: E402

OUTPUT = Path(r"C:\Users\shafi\AppData\Local\Temp\opencode\phase3_live_acceptance_results.json")
DELAY_SECONDS = 45

SCENARIOS: list[tuple[str, str, str, str | None]] = [
    ("subject_programming_for_ai_retest", "Programming for AI", "Attention mechanisms in transformer models", None),
    ("subject_computer_assembly_retest", "Computer Assembly", "CPU thermal throttling and cooling solutions", None),
    ("subject_professional_practices", "Professional Practices", "Intellectual property rights in software development", None),
    ("subject_civics_and_economy", "Civics and Economy", "Inflation and its effect on purchasing power", None),
    ("subject_data_structures", "Data Structures", "AVL tree rotations and balancing", None),
    ("out_of_scope", "Data Structures", "World War II", None),
    ("ambiguous_tree", "Programming for AI", "Explain Trees", None),
    (
        "clarification_tree",
        "Programming for AI",
        "Explain Trees",
        "I mean tree data structures used in computer science",
    ),
    ("ambiguous_tree_ds", "Data Structures", "Explain Trees", None),
]


def _metadata(analysis: Any) -> dict[str, Any]:
    return {
        "scope_status": analysis.scope_status,
        "subject": analysis.subject,
        "depth": analysis.academic_depth.level if analysis.academic_depth else None,
        "objectives": len(analysis.learning_objectives),
        "core_concepts": len(analysis.core_concepts),
        "subtopics": len(analysis.subtopics),
        "prerequisites": len(analysis.prerequisites),
        "sequence_steps": len(analysis.learning_sequence),
        "boundaries": len(analysis.boundaries),
        "examples": len(analysis.relevant_examples),
        "ambiguity": analysis.ambiguity.is_ambiguous,
        "interpretations": len(analysis.ambiguity.alternative_interpretations),
    }


def main() -> int:
    settings = load_ai_settings()
    print(f"provider={settings.provider}")
    print(f"model={settings.groq_model}")
    print(f"key_status={masked_secret_status(settings.groq_api_key)}")
    print(f"analysis_max_completion_tokens={settings.analysis_max_completion_tokens}")

    requested = {argument.strip().lower() for argument in scenario_arguments()}
    scenarios = [item for item in SCENARIOS if not requested or item[0].lower() in requested]

    if not live_requested():
        print_mode_banner(
            script="scripts/phase3_live_acceptance.py",
            live=False,
            provider=settings.provider,
            model=settings.groq_model,
            purpose="Phase 3 live functional acceptance through TopicAnalysisService.",
            scenarios=[item[0] for item in scenarios],
        )
        return 0

    if not settings.has_groq_key:
        print("RESULT=BLOCKED no_api_key_configured")
        return 0

    # Count actual HTTP requests (a corrective attempt is a second request).
    import requests

    http_counter = {"count": 0}
    real_post = requests.post

    def counting_post(*args, **kwargs):
        http_counter["count"] += 1
        return real_post(*args, **kwargs)

    requests.post = counting_post

    subjects = load_subjects()
    service = TopicAnalysisService(ai_service=AIService(settings=settings))

    results: list[dict[str, Any]] = []
    request_count = 0
    stopped = False

    for index, (name, subject_name, topic, clarification) in enumerate(scenarios):
        if index > 0:
            time.sleep(DELAY_SECONDS)
        subject = get_subject_by_name(subject_name, subjects)
        if subject is None:
            print(f"[{name}] RESULT=FAIL subject_lookup_failed")
            results.append({"scenario": name, "outcome": "FAIL", "reason": "subject_lookup_failed"})
            continue

        request_count += 1
        print(f"[{name}] REQUEST #{request_count} subject={subject_name} topic_chars={len(topic)}")
        entry: dict[str, Any] = {
            "scenario": name,
            "subject": subject_name,
            "topic": topic,
            "clarification": clarification,
        }
        try:
            analysis = service.analyze(subject, topic, clarification=clarification)
        except (AIRateLimitError, AIAuthenticationError, AINetworkError) as exc:
            entry.update({"outcome": "ERROR", "error_type": type(exc).__name__})
            print(f"[{name}] RESULT=FAIL {type(exc).__name__} (stopping remaining live requests)")
            results.append(entry)
            stopped = True
            break
        except StudyMateAIError as exc:
            entry.update(
                {
                    "outcome": "ERROR",
                    "error_type": type(exc).__name__,
                    "safe_reason": str(exc)[:400],
                }
            )
            print(f"[{name}] RESULT=FAIL {type(exc).__name__} reason={str(exc)[:200]}")
            results.append(entry)
            continue

        entry.update({"outcome": "SUCCESS", "analysis": analysis.to_dict(), "metadata": _metadata(analysis)})
        meta = entry["metadata"]
        print(
            f"[{name}] RESULT=SUCCESS status={meta['scope_status']} depth={meta['depth']} "
            f"concepts={meta['core_concepts']} steps={meta['sequence_steps']} "
            f"objectives={meta['objectives']} prerequisites={meta['prerequisites']} "
            f"ambiguity={meta['ambiguity']} interpretations={meta['interpretations']}"
        )
        results.append(entry)

    OUTPUT.write_text(
        json.dumps(
            {
                "request_count": request_count,
                "http_requests": http_counter["count"],
                "stopped_early": stopped,
                "scenarios": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"TOTAL_LIVE_REQUESTS={request_count}")
    print(f"HTTP_REQUESTS={http_counter['count']}")
    print(f"RESULTS_FILE={OUTPUT}")
    return 0 if not stopped else 1


if __name__ == "__main__":
    raise SystemExit(main())
