"""PS section 5: LLM_MODEL, LLM_API_KEY, LLM_API_BASE and EMBEDDING_MODEL override every default at runtime.
Reads the settings objects and the arguments the door hands to LiteLLM. No network, no database."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from prototype.api import config
from prototype.api.modeldoor.door import ModelDoor
from prototype.api.modeldoor.store import Store

ALL = ("LLM_MODEL", "LLM_MODELS", "LLM_API_KEY", "LLM_API_BASE", "EMBEDDING_MODEL", "EMBEDDING_DIMENSIONS", "LLM_FAKE")


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ALL:
        monkeypatch.delenv(name, raising=False)


def test_llm_model_sets_the_model(monkeypatch):
    assert config.get_door_settings().llm_model == ""  # no hard-coded default
    assert config.get_p1_settings().llm_model is None
    monkeypatch.setenv("LLM_MODEL", "provider/some-model")
    assert config.get_door_settings().llm_model == "provider/some-model"
    assert config.get_door_settings().models == ["provider/some-model"]
    assert config.get_p1_settings().llm_model == "provider/some-model"


def test_embedding_model_sets_the_embedder(monkeypatch):
    assert config.get_memory_settings().embedding_model == ""  # empty means no vectors (the PS default)
    monkeypatch.setenv("EMBEDDING_MODEL", "provider/some-embedder")
    assert config.get_memory_settings().embedding_model == "provider/some-embedder"


def test_key_and_base_come_only_from_the_environment(monkeypatch):
    s = config.get_door_settings()
    assert s.llm_api_key == "" and s.llm_api_base == ""
    monkeypatch.setenv("LLM_API_KEY", "key-from-env")
    monkeypatch.setenv("LLM_API_BASE", "http://localhost:9999/v1")
    s = config.get_door_settings()
    assert (s.llm_api_key, s.llm_api_base) == ("key-from-env", "http://localhost:9999/v1")


def _door(tmp_path, monkeypatch, **env):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    settings = config.get_door_settings()
    calls: list[dict] = []

    def completion(**kw):
        calls.append(kw)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="ok", reasoning_content=None), finish_reason="stop")],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, completion_tokens_details=None),
            _hidden_params={"response_cost": 0.0})

    return ModelDoor(settings, Store(tmp_path), completion_fn=completion), calls


def test_the_door_hands_litellm_the_env_values(tmp_path, monkeypatch):
    door, calls = _door(tmp_path, monkeypatch, LLM_MODEL="provider/some-model", LLM_API_KEY="key-from-env",
                        LLM_API_BASE="http://localhost:9999/v1")
    door.complete_text(call_type="route", system="s", user="u")
    assert calls, "the door made no call"
    kw = calls[0]
    assert (kw["model"], kw["api_key"], kw["api_base"]) == ("provider/some-model", "key-from-env",
                                                            "http://localhost:9999/v1")


def test_the_embedding_call_uses_the_env_values(tmp_path, monkeypatch):
    seen: list[dict] = []

    def embedding(**kw):
        seen.append(kw)
        return SimpleNamespace(data=[{"embedding": [1.0, 0.0]}])

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(embedding=embedding))
    door, _ = _door(tmp_path, monkeypatch, LLM_MODEL="provider/some-model", EMBEDDING_MODEL="provider/some-embedder",
                    EMBEDDING_DIMENSIONS="128", LLM_API_KEY="key-from-env", LLM_API_BASE="http://localhost:9999/v1")
    door.embed(["hello"])
    assert seen, "the door made no embedding call"
    kw = seen[0]
    assert (kw["model"], kw["api_key"], kw["api_base"], kw["dimensions"]) == (
        "provider/some-embedder", "key-from-env", "http://localhost:9999/v1", 128)
