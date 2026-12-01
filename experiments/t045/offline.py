from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from importlib.abc import MetaPathFinder

API_KEYS = ("OPENAI_API_KEY", "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "LLM_API_KEY")
PROVIDERS = {"litellm", "openai", "anthropic", "openrouter"}
NETWORK = {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto", "socket.sendmsg"}
_active = 0
_audit_installed = False


class OfflineViolation(BaseException):
    """Escape fallback handlers that catch provider exceptions."""


def clear_credentials():
    for key in tuple(os.environ):
        if key.upper() in API_KEYS or key.upper().startswith("LITELLM_"):
            del os.environ[key]


class _BlockProviders(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in PROVIDERS:
            raise OfflineViolation(f"provider import in offline simulation: {fullname}")


def _audit(event, args):
    if _active and event in NETWORK:
        raise OfflineViolation(f"network call in offline simulation: {event}")


@contextmanager
def offline():
    global _active, _audit_installed
    if PROVIDERS.intersection(sys.modules):
        raise OfflineViolation("an LLM provider is already loaded")
    clear_credentials()
    blocker = _BlockProviders()
    if not _audit_installed:
        sys.addaudithook(_audit)
        _audit_installed = True
    _active += 1
    sys.meta_path.insert(0, blocker)
    try:
        yield
    finally:
        _active -= 1
        sys.meta_path.remove(blocker)
