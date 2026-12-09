"""Tests for the explicit live-testing guard (Issue C).

These tests prove that dry-run mode of every live script returns before any
network access: ``requests.post`` is patched to fail loudly and must never run.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
import requests

from studymate.utils.live_guard import LIVE_FLAG, live_requested, print_mode_banner, scenario_arguments

ROOT = Path(__file__).resolve().parents[1]
LIVE_SCRIPTS = [
    "live_smoke.py",
    "phase3_structured_probe.py",
    "phase3_live_acceptance.py",
]


def _load_script(name: str):
    path = ROOT / "scripts" / name
    spec = importlib.util.spec_from_file_location(f"live_script_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_live_flag_parsing() -> None:
    assert live_requested([]) is False
    assert live_requested(["out_of_scope"]) is False
    assert live_requested([LIVE_FLAG]) is True
    assert live_requested(["out_of_scope", LIVE_FLAG]) is True


def test_scenario_arguments_ignore_flags() -> None:
    assert scenario_arguments([LIVE_FLAG, "out_of_scope", "ambiguous_tree"]) == [
        "out_of_scope",
        "ambiguous_tree",
    ]


def test_dry_run_banner_is_unambiguous(capsys) -> None:
    print_mode_banner(
        script="scripts/example.py",
        live=False,
        provider="groq",
        model="openai/gpt-oss-20b",
        purpose="example",
        scenarios=["scenario_a"],
    )
    output = capsys.readouterr().out
    assert "mode=DRY RUN" in output
    assert "provider=groq" in output
    assert "model=openai/gpt-oss-20b" in output
    assert "purpose=example" in output
    assert "scenario=scenario_a" in output
    assert "No network requests will be made" in output


@pytest.mark.parametrize("script_name", LIVE_SCRIPTS)
def test_dry_run_scripts_never_touch_the_network(script_name, monkeypatch, capsys) -> None:
    def _forbidden_post(*_args, **_kwargs):
        raise AssertionError("A dry run must never send an HTTP request.")

    monkeypatch.setattr(requests, "post", _forbidden_post)
    monkeypatch.setattr(sys, "argv", [script_name])

    module = _load_script(script_name)
    result = module.main()

    assert result == 0
    output = capsys.readouterr().out
    assert "mode=DRY RUN" in output
    assert "No network requests will be made" in output
