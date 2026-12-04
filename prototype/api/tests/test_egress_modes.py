"""T112 part a: the egress contract in both modes, for every call type that has an entry point today, with no database.

Fake mode (LLM_FAKE=1, no LLM_API_BASE): chat, embeddings and the course-change draft touch no host outside the
compose names, and LiteLLM is never reached. Configured mode (a key, a model and LLM_API_BASE): LiteLLM is reached,
every call names the provider host from the environment and no other host is touched. Tracing is off in both (D015).
The browser journey and the Compose services are T112 part b. The guard is the one in test_egress.py."""

from __future__ import annotations

import json
from types import SimpleNamespace
from urllib.parse import urlsplit

import pytest

from prototype.api.tests.test_egress import ALLOWED, egress_guard

PROVIDER_BASE = "https://llm.provider.test/v1"
PROVIDER_HOST = "llm.provider.test"
TREE = {"course": {"id": "C1", "name": "Test course", "semester": 1}, "topics": []}


def _env(monkeypatch, tmp_path, mode):
    for var in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_HOST", "FUNDA_TRACING", "LLM_API_BASE",
                "LLM_API_KEY", "LLM_MODEL", "EMBEDDING_MODEL", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_STORE", "sqlite")  # the door's call log in a file, so this test needs no Postgres
    monkeypatch.setenv("LLM_CACHE", "0")
    monkeypatch.setenv("LLM_DAILY_CAP", "100")
    monkeypatch.setenv("LITELLM_TELEMETRY", "False")
    monkeypatch.setenv("LITELLM_TELEMETRY_GROUPS", "")
    monkeypatch.setenv("LLM_MODEL", "openrouter/test-only")
    monkeypatch.setenv("EMBEDDING_MODEL", "openrouter/embed-test")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "64")
    if mode == "fake":
        monkeypatch.setenv("LLM_FAKE", "1")
    else:
        monkeypatch.setenv("LLM_FAKE", "0")
        monkeypatch.setenv("LLM_API_KEY", "test-key")
        monkeypatch.setenv("LLM_API_BASE", PROVIDER_BASE)


@pytest.mark.parametrize("mode", ["fake", "configured"])
def test_every_call_type_egress(monkeypatch, tmp_path, mode):
    from prototype.api import config  # noqa: F401  (pins offline defaults before importing LiteLLM)

    _env(monkeypatch, tmp_path, mode)
    import litellm

    from app import tracing
    from prototype.api import course_changes, llm

    monkeypatch.setattr(tracing, "_client", None)  # no cached tracing state from an earlier test
    monkeypatch.setattr(tracing, "_span_exporter", None)
    monkeypatch.setattr(tracing, "_state", {"checked": False, "on": False, "why": ""})

    chat_calls, embed_calls = [], []

    def fake_completion(**kw):
        chat_calls.append(kw)
        name = (kw.get("response_format") or {}).get("json_schema", {}).get("name")
        content = json.dumps(TREE) if name == "course_tree" else json.dumps({"word": "ok"}) if name == "probe" else "Start with what you already know."
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content), finish_reason="stop")],
                               usage=SimpleNamespace(cost=0))

    def fake_embedding(**kw):
        embed_calls.append(kw)
        data = [{"embedding": [1.0] + [0.0] * 63} for _ in kw["input"]]
        return SimpleNamespace(data=data, usage=SimpleNamespace(prompt_tokens=1))

    monkeypatch.setattr(litellm, "completion", fake_completion)
    monkeypatch.setattr(litellm, "embedding", fake_embedding)
    monkeypatch.setattr(llm, "_llm", None)
    monkeypatch.setattr(llm, "_preflight", None)

    with egress_guard(monkeypatch) as seen:
        door = llm.get_llm()
        assert door is not None
        try:
            assert door.text("hint", system="s", user="u")  # chat
            embedded = door.door.embed(["what is a hash table"], "embed_query")  # embeddings, the message vector
            assert embedded is not None and len(embedded.vectors) == 1
            rows = door.door.embed(["a memory row"], "embed_rows")  # embeddings, the background job's call
            assert rows is not None
            tree = json.loads(course_changes._draft_call("sys", "syllabus text"))  # course-change draft
            assert tree == TREE or mode == "fake"  # fake mode answers with its own canned tree
            logged = {row["call_type"] for row in door.door.store.report_rows()}
        finally:
            door.door.store.close()

    assert {"hint", "embed_query", "embed_rows", "course_draft"} <= logged
    outside = {host for host in seen if host not in ALLOWED}
    if mode == "fake":
        assert not chat_calls and not embed_calls, "fake mode must not reach LiteLLM"
        assert not outside, f"fake mode touched {sorted(outside)}"
    else:
        assert len(chat_calls) == 2 and len(embed_calls) == 2
        for kw in chat_calls + embed_calls:
            assert urlsplit(kw["api_base"]).hostname == PROVIDER_HOST
        assert outside <= {PROVIDER_HOST}, f"only the provider host is allowed, saw {sorted(outside)}"

    # D015: tracing stays off with no keys and no FUNDA_TRACING, and no Langfuse hook sits on LiteLLM.
    assert tracing.status()[0] is False
    assert tracing._client is None
    for hook in (*litellm.callbacks, *litellm.success_callback, *litellm.failure_callback):
        assert "langfuse" not in str(hook).lower()


_COUNT = """
import socket, sys, litellm
def blocked(host, *a, **k):
    raise RuntimeError("egress " + str(host))
socket.getaddrinfo = blocked
print(litellm.token_counter(model=sys.argv[1], text="hello world"))
"""


def _count_in_fresh_process(model):
    """token_counter in a new process (tiktoken keeps encodings in memory) with the image's env and no cache override."""
    import os
    import subprocess
    import sys

    env = {k: v for k, v in os.environ.items() if k not in ("TIKTOKEN_CACHE_DIR", "CUSTOM_TIKTOKEN_CACHE_DIR")}
    env.update(LITELLM_LOCAL_MODEL_COST_MAP="True", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", LITELLM_TELEMETRY_GROUPS="")
    return subprocess.run([sys.executable, "-c", _COUNT, model], capture_output=True, text=True, env=env, timeout=100)


def test_token_counter_for_the_providers_model_fetches_nothing():
    """04g section 4. The app does not call token_counter today (grep, 2 Dec); this guards the day it does, with the
    default tokenizer a provider model such as openrouter/... gets."""
    done = _count_in_fresh_process("openrouter/test-only")
    assert done.returncode == 0 and "egress" not in done.stderr, done.stderr[-300:]


@pytest.mark.parametrize("model", ["gpt-4o", "gpt-5", "openai/gpt-5.1", "azure/gpt-5-mini"])
def test_token_counter_for_an_openai_named_model_fetches_nothing(model):
    """The judged family is GPT 5.x. LiteLLM points TIKTOKEN_CACHE_DIR at its own bundled folder (unless
    CUSTOM_TIKTOKEN_CACHE_DIR is set), and the pinned wheel bundles o200k_base and cl100k_base, so no encoding is
    fetched. Checked in the built image with `docker run --network none` on 3 Dec (T112)."""
    done = _count_in_fresh_process(model)
    assert done.returncode == 0 and "egress" not in done.stderr, done.stderr[-300:]
