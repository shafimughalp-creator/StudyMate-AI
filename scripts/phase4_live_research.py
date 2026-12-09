"""Phase 4 controlled live research verification.

DRY RUN by default. With ``--live`` it performs exactly one search per free
provider (OpenAlex, Crossref, arXiv) for a single query, printing safe metadata
only (no raw source content, no credentials).

Usage:
    python scripts/phase4_live_research.py           # dry run: no network
    python scripts/phase4_live_research.py --live    # 3 controlled requests
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from studymate.config.settings import load_research_settings  # noqa: E402
from studymate.research.errors import ResearchProviderError  # noqa: E402
from studymate.research.providers import ArxivProvider, CrossrefProvider, OpenAlexProvider  # noqa: E402
from studymate.utils.live_guard import live_requested, print_mode_banner  # noqa: E402

QUERY = "binary search tree ordering"


def main() -> int:
    settings = load_research_settings()
    if not live_requested():
        print_mode_banner(
            script="scripts/phase4_live_research.py",
            live=False,
            provider="openalex,crossref,arxiv",
            model="n/a (free academic APIs, no key)",
            purpose="One metadata search per free provider to verify discovery and normalization.",
            scenarios=[QUERY],
        )
        return 0

    import requests

    counter = {"count": 0}
    real_get = requests.get

    def counting_get(*args, **kwargs):
        counter["count"] += 1
        return real_get(*args, **kwargs)

    requests.get = counting_get

    providers = [OpenAlexProvider(), CrossrefProvider(), ArxivProvider()]
    results: dict[str, dict] = {}
    for provider in providers:
        try:
            sources = provider.search(QUERY, limit=3, timeout=settings.request_timeout_seconds)
        except ResearchProviderError as exc:
            results[provider.name] = {"outcome": "FAIL", "error": str(exc)[:200]}
            continue
        results[provider.name] = {
            "outcome": "SUCCESS",
            "count": len(sources),
            "titles_present": all(source.title for source in sources),
            "with_doi": sum(1 for source in sources if source.doi),
            "with_abstract": sum(1 for source in sources if source.abstract),
            "http_urls": sum(1 for source in sources if source.url.startswith(("http://", "https://"))),
        }

    print(json.dumps({"http_requests": counter["count"], "query": QUERY, "providers": results}, indent=2))
    return 0 if all(item.get("outcome") == "SUCCESS" for item in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
