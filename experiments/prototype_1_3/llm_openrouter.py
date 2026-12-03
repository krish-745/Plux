"""The prototype's LLM client for explanations: OpenRouter through the app's own client, plus a timeout, a call cap and counts.

It subclasses `app.llm.client.LiteLLMClient` (stream 6's) and changes only the request settings, so the app's
call recording and the LiteLLM-only rule still apply. The key comes from `experiments/prototype_1_3/.env`
(git-ignored; copy `.env.example`) or the environment. Nothing here prints or logs the key.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from app.config import Settings, get_settings
from app.llm.client import LiteLLMClient
from experiments.prototype_1_3 import settings

ENV_FILE = Path(__file__).with_name(".env")
DEFAULT_MODEL = "openrouter/anthropic/claude-haiku-4.5"  # LiteLLM's openrouter/<vendor>/<model>; check the slug on openrouter.ai


def load_env(path: Path = ENV_FILE) -> None:
    """Put KEY=value lines of the file into os.environ, without overriding what is already set."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            v = v.strip().strip("'\"")
            if v and not os.environ.get(k.strip()):
                os.environ[k.strip()] = v


class OpenRouterClient(LiteLLMClient):
    def __init__(self, timeout: float = settings.LLM_TIMEOUT_S, max_calls: int = settings.LLM_MAX_CALLS):
        load_env()
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError(f"OPENROUTER_API_KEY is not set: put it in {ENV_FILE}")
        base: Settings = get_settings()
        model = os.environ.get("OPENROUTER_MODEL") or DEFAULT_MODEL
        super().__init__(Settings(**{**base.__dict__, "llm_model": model, "llm_api_key": key, "llm_api_base": None}))
        self.timeout, self.max_calls, self.calls, self.errors = timeout, max_calls, 0, 0

    def _kw(self) -> dict[str, Any]:
        return {**super()._kw(), "timeout": self.timeout, "max_tokens": 300}

    def complete_text(self, *, system: str, user: str) -> str:
        if self.calls >= self.max_calls:
            raise RuntimeError("LLM call cap reached")  # narrate() falls back to the template
        self.calls += 1
        try:
            return super().complete_text(system=system, user=user)
        except Exception:
            self.errors += 1
            raise

    def preflight(self) -> str:
        """One tiny call. Returns 'ok' or the exception class, so a wrong slug or key shows before a long run."""
        try:
            self.complete_text(system="Reply with the single word ok.", user="ok")
            return "ok"
        except Exception as e:  # noqa: BLE001
            return type(e).__name__
        finally:
            self.calls = 0
            self.errors = 0
