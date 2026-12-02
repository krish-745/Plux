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

    chat_calls, embed_calls = [], []

    def fake_completion(**kw):
        chat_calls.append(kw)
        name = (kw.get("response_format") or {}).get("json_schema", {}).get("name")
        content = json.dumps(TREE) if name == "course_tree" else "Start with what you already know."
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


@pytest.mark.xfail(strict=True, reason=(
    "FOUND by T112a: token_counter on a cold cache fetches the tiktoken encoding from openaipublic.blob.core.windows.net. "
    "The prototype image sets no TIKTOKEN_CACHE_DIR and bakes no encoding (04g section 4 asks for both). Needs: tech-3, "
    "Dockerfile. Remove this mark when the encodings are baked in and the cache dir is set."))
def test_token_counter_fetches_nothing_from_a_cold_cache(monkeypatch, tmp_path):
    """04g section 4: litellm.token_counter may fetch a tiktoken encoding on first use. With an empty cache and the
    guard on, any such fetch fails this test, which is the signal to bake the encodings into the image."""
    from prototype.api import config  # noqa: F401

    monkeypatch.setenv("TIKTOKEN_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("LITELLM_TELEMETRY_GROUPS", "")
    import litellm

    with egress_guard(monkeypatch):
        assert litellm.token_counter(model="gpt-4o", text="hello world") > 0
