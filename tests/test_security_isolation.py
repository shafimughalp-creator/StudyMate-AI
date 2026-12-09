"""Security regression tests for the hermetic pytest environment.

These tests prove that the autouse fixtures in ``conftest.py`` actually prevent
real credentials and outbound network access from entering the automated suite.
They do not test production behavior.
"""

from __future__ import annotations

import os
import socket

import pytest
import requests

from studymate.config.settings import load_ai_settings


def test_real_groq_key_is_not_visible_to_tests() -> None:
    """A local .env must not expose the real key to automated tests."""
    assert not os.getenv("GROQ_API_KEY")


def test_local_env_cannot_configure_the_ai_during_tests() -> None:
    """Even with a real .env on disk, tests see an unconfigured provider."""
    assert load_ai_settings().has_groq_key is False


def test_requests_network_calls_are_blocked() -> None:
    """Any accidental HTTP call fails loudly instead of reaching the internet."""
    with pytest.raises(RuntimeError, match="blocked during the automated test suite"):
        requests.get("https://example.com", timeout=1)


def test_raw_socket_connections_are_blocked() -> None:
    """Raw socket access is blocked too, not just the requests library."""
    with pytest.raises(RuntimeError, match="blocked during the automated test suite"):
        socket.create_connection(("example.com", 80), timeout=1)


def test_direct_socket_connect_is_blocked() -> None:
    """A raw ``socket.socket.connect`` to a remote host must fail during tests."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        with pytest.raises(RuntimeError, match="blocked during the automated test suite"):
            sock.connect(("8.8.8.8", 53))
