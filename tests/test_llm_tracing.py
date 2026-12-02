"""Gateway tracing (D015, T016): each model call is a generation nested under its API request, with no prompt
text by default; with tracing off the gateway behaves exactly as before."""

from __future__ import annotations

import uuid
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main, tracing
from app.config import get_settings
from app.llm.client import LiteLLMClient

SECRET_PROMPT = "page 4 of an exam paper"


@pytest.fixture(autouse=True)
def fresh(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in list(__import__("os").environ):
        if k.startswith("LANGFUSE_") or k.startswith("FUNDA_TRAC"):
            monkeypatch.delenv(k)
    monkeypatch.setattr(tracing, "_client", None)
    monkeypatch.setattr(tracing, "_span_exporter", None)
    monkeypatch.setattr(tracing, "_state", {"checked": False, "on": False, "why": ""})
    monkeypatch.setenv("LLM_MODEL", "test/model")
    monkeypatch.setenv("EMBEDDING_MODEL", "test/embedder")


@pytest.fixture
def fake_litellm(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    litellm = pytest.importorskip("litellm")
    sent: list[dict[str, Any]] = []
    usage = SimpleNamespace(prompt_tokens=12, completion_tokens=3, total_tokens=15)

    def completion(**kw: Any) -> Any:
        sent.append(kw)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))], usage=usage)

    def embedding(**kw: Any) -> Any:
        return SimpleNamespace(data=[{"embedding": [0.1, 0.2]} for _ in kw["input"]], usage=usage)

    monkeypatch.setattr(litellm, "completion", completion)
    monkeypatch.setattr(litellm, "embedding", embedding)
    return sent


def _on(monkeypatch: pytest.MonkeyPatch) -> Any:
    pytest.importorskip("langfuse")
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter = InMemorySpanExporter()
    monkeypatch.setattr(tracing, "_span_exporter", exporter)
    monkeypatch.setattr(tracing, "_reachable", lambda url, timeout=2.0: True)
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", f"pk-lf-test-{uuid.uuid4().hex[:8]}")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")
    return exporter


def _app() -> FastAPI:
    a = FastAPI()
    a.middleware("http")(main.trace_requests)

    @a.post("/ask")
    def ask() -> dict[str, Any]:  # sync: runs in the threadpool, the case most likely to lose the trace context
        llm = LiteLLMClient(get_settings())
        reply = llm.complete_json(system="sys", user=SECRET_PROMPT, schema={"type": "object"}, name="goal")
        vectors = llm.embed(["recursion", "base case"])
        return {"reply": reply, "n": len(vectors)}

    return a


def test_generation_nests_under_the_request(monkeypatch: pytest.MonkeyPatch, fake_litellm: list) -> None:
    exporter = _on(monkeypatch)
    assert TestClient(_app()).post("/ask").json() == {"reply": '{"ok": true}', "n": 2}
    tracing.flush()
    spans = {s.name: s for s in exporter.get_finished_spans()}
    req, gen, emb = spans["POST /ask"], spans["llm.goal"], spans["llm.embed"]
    assert gen.context.trace_id == req.context.trace_id == emb.context.trace_id
    assert gen.parent.span_id == req.context.span_id and emb.parent.span_id == req.context.span_id
    attrs = str(dict(gen.attributes))
    assert "test/model" in attrs and "15" in attrs  # model and token usage
    assert SECRET_PROMPT not in attrs and '"ok"' not in attrs  # no prompt or reply text by default
    assert "recursion" not in str(dict(emb.attributes))


def test_content_only_when_asked(monkeypatch: pytest.MonkeyPatch, fake_litellm: list) -> None:
    exporter = _on(monkeypatch)
    monkeypatch.setenv("FUNDA_TRACE_CONTENT", "1")
    TestClient(_app()).post("/ask")
    tracing.flush()
    gen = next(s for s in exporter.get_finished_spans() if s.name == "llm.goal")
    assert SECRET_PROMPT in str(dict(gen.attributes))


def test_off_gateway_unchanged(monkeypatch: pytest.MonkeyPatch, fake_litellm: list) -> None:
    llm = LiteLLMClient(get_settings())
    assert llm.complete_text(system="s", user="u") == '{"ok": true}'
    assert llm.embed(["a"]) == [[0.1, 0.2]]
    assert len(fake_litellm) == 1 and tracing.status()[0] is False


def test_model_error_passes_through_and_marks_generation(monkeypatch: pytest.MonkeyPatch) -> None:
    litellm = pytest.importorskip("litellm")
    exporter = _on(monkeypatch)

    def down(**_: Any) -> Any:
        raise TimeoutError("provider timeout")

    monkeypatch.setattr(litellm, "completion", down)
    with pytest.raises(TimeoutError):
        LiteLLMClient(get_settings()).complete_text(system="s", user="u")
    tracing.flush()
    (gen,) = exporter.get_finished_spans()
    assert "ERROR" in str(dict(gen.attributes)) and "provider timeout" in str(dict(gen.attributes))
