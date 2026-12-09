"""Pytest configuration for StudyMate AI tests.

Every test is hermetic by default:

- the real ``GROQ_API_KEY`` is never visible to application code, even when a
  local ``.env`` or ``secrets.toml`` exists;
- outbound network access is blocked, so an accidental live provider call fails
  loudly instead of consuming free-tier quota or depending on the internet.

Tests that need a configured provider must pass an explicit fake key through a
settings object or monkeypatch the service layer. Live checks live outside
pytest (see ``scripts/``).
"""

from __future__ import annotations

import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _blocked_network(*_args, **_kwargs):
    raise RuntimeError(
        "Outbound network access is blocked during the automated test suite. "
        "Use a fake provider or mock the HTTP layer instead."
    )


@pytest.fixture(autouse=True)
def _isolate_ai_credentials(monkeypatch):
    """Prevent real credentials from leaking into any test.

    ``settings.py`` loads ``.env`` at import time and can also read Streamlit
    secrets. Scrubbing the environment alone is not enough, so ``get_secret`` is
    wrapped to refuse the Groq key for the duration of each test. Production
    behavior is untouched because the patch exists only inside pytest.
    """
    from studymate.config import settings as settings_module

    # Importing settings above may have populated ``os.environ`` from ``.env``.
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    # A future reload must not re-read ``.env`` and reintroduce the key.
    monkeypatch.setattr(settings_module, "load_dotenv", None)

    real_get_secret = settings_module.get_secret

    def isolated_get_secret(name: str) -> str:
        if name == "GROQ_API_KEY":
            return ""
        return real_get_secret(name)

    monkeypatch.setattr(settings_module, "get_secret", isolated_get_secret)
    yield


@pytest.fixture(autouse=True)
def _block_outbound_network(monkeypatch):
    """Fail outbound network connections made during automated tests.

    Blocks all remote addresses (loopback is permitted only for in-process
    Streamlit/asyncio plumbing). Blocking is enforced at the socket layer so it
    applies even to raw sockets, not just the requests adapter.
    """

    def _make_blocked(method_name: str):
        original = getattr(socket.socket, method_name)

        def wrapper(self, address, *args, **kwargs):
            host = address[0] if isinstance(address, tuple) and address else ""
            host = str(host).strip().strip("[]")
            if host in {"127.0.0.1", "localhost", "0.0.0.0", "::1", "127.0.0.2"}:
                return original(self, address, *args, **kwargs)
            raise RuntimeError(
                "Outbound network access is blocked during the automated test suite. "
                "Use a fake provider or mock the HTTP layer instead."
            )

        return wrapper

    monkeypatch.setattr("requests.adapters.HTTPAdapter.send", _blocked_network)
    monkeypatch.setattr(socket, "create_connection", _blocked_network)
    monkeypatch.setattr(socket.socket, "connect", _make_blocked("connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", _make_blocked("connect_ex"))
    yield
