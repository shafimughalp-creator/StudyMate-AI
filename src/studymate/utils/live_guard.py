"""Explicit opt-in guard for scripts that can contact the live AI provider.

Three clearly separated modes:

1. **Offline tests** (``pytest``): hermetic; real credentials are hidden and
   outbound network access is blocked by ``tests/conftest.py``.
2. **Dry run** (default for every live script): prints the provider, model,
   purpose, and scenarios that *would* run. It never sends a request.
3. **Live run**: requires the explicit ``--live`` flag. It is never implied by
   an ordinary test command and every script reports its actual request count.

Usage in a script's ``main``::

    if not live_requested():
        print_mode_banner(script=__file__, live=False, provider=..., model=..., purpose=..., scenarios=[...])
        return 0
"""

from __future__ import annotations

import sys
from typing import Sequence

LIVE_FLAG = "--live"


def live_requested(argv: Sequence[str] | None = None) -> bool:
    """Return True only when the explicit live flag is present."""
    args = list(sys.argv[1:] if argv is None else argv)
    return LIVE_FLAG in args


def scenario_arguments(argv: Sequence[str] | None = None) -> list[str]:
    """Return non-flag arguments (used to filter live scenarios)."""
    args = list(sys.argv[1:] if argv is None else argv)
    return [arg for arg in args if not arg.startswith("--")]


def print_mode_banner(
    *,
    script: str,
    live: bool,
    provider: str,
    model: str,
    purpose: str,
    scenarios: Sequence[str] = (),
) -> None:
    """Print an unambiguous description of the testing mode."""
    print(f"script={script}")
    print(f"mode={'LIVE' if live else 'DRY RUN'}")
    print(f"provider={provider}")
    print(f"model={model}")
    print(f"purpose={purpose}")
    for scenario in scenarios:
        print(f"scenario={scenario}")
    if live:
        print("Live mode is enabled: real API requests will be sent.")
    else:
        print("No network requests will be made. Re-run with --live to execute.")
