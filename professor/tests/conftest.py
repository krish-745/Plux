from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from professor.config import Settings
from professor.store import Store

MODEL_A = "openrouter/test/model-a"
MODEL_B = "openrouter/test/model-b"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(llm_model=MODEL_A, llm_models=[MODEL_B], llm_max_retries=2, llm_daily_cap=3,
                    openrouter_data_collection="deny", data_dir=tmp_path)


@pytest.fixture
def store(settings: Settings):
    s = Store(settings.data_dir)
    yield s
    s.close()


def fake_response(text: str = "hello", prompt_tokens: int = 10, completion_tokens: int = 5,
                  cost: float | None = 0.0012):
    """Shaped like a LiteLLM ModelResponse, as far as the door reads it."""
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens),
        _hidden_params={"response_cost": cost},
    )


class Recorder:
    """A stand-in for litellm.completion: replays scripted replies or exceptions and records each call."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls: list[dict] = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        reply = self.replies.pop(0) if self.replies else fake_response()
        if isinstance(reply, Exception):
            raise reply
        return reply
