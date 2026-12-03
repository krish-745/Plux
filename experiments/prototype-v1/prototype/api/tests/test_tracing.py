"""D015 for prototype 1: with tracing on, each request is one trace and the buddy's model calls nest under it as
generations, with no prompt text by default. With it off, langfuse is never touched. No database needed."""

from __future__ import annotations

import json
import uuid
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import tracing

SECRET = "the student's own words about Kruskal"


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(tracing, "_client", None)
    monkeypatch.setattr(tracing, "_span_exporter", None)
    monkeypatch.setattr(tracing, "_state", {"checked": False, "on": False, "why": ""})
    monkeypatch.setenv("LLM_MODEL", "test/model")
    litellm = pytest.importorskip("litellm")
    usage = SimpleNamespace(prompt_tokens=12, completion_tokens=3, total_tokens=15)
    monkeypatch.setattr(litellm, "completion", lambda **kw: SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Start with the lightest edge."),
                                 finish_reason="stop")], usage=usage))


def _app() -> FastAPI:
    from prototype.api.llm import P1LLM
    from prototype.api.main import trace_requests

    a = FastAPI()
    a.middleware("http")(trace_requests)

    @a.post("/api/items/{item_id}/hint")
    def hint(item_id: str) -> dict:  # sync, like the real routes: runs in the threadpool
        return {"text": P1LLM().text("hint", system="sys", user=SECRET)}

    return a


def test_off_by_default_sends_nothing(monkeypatch):
    monkeypatch.setenv("FUNDA_TRACING", "off")
    assert TestClient(_app()).post("/api/items/Q1/hint").status_code == 200
    assert tracing.status() == (False, "FUNDA_TRACING=off")
    assert tracing._client is None


def test_model_call_nests_under_request_without_prompt_text(monkeypatch):
    pytest.importorskip("langfuse")
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter = InMemorySpanExporter()
    monkeypatch.setattr(tracing, "_span_exporter", exporter)
    monkeypatch.setattr(tracing, "_reachable", lambda url, timeout=2.0: True)
    monkeypatch.setenv("FUNDA_TRACING", "on")
    monkeypatch.delenv("FUNDA_TRACE_CONTENT", raising=False)
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", f"pk-lf-test-{uuid.uuid4().hex[:8]}")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")

    assert TestClient(_app()).post("/api/items/Q1/hint").json() == {"text": "Start with the lightest edge."}
    tracing.flush()
    spans = {s.name: s for s in exporter.get_finished_spans()}
    req, gen = spans["POST /api/items/{item_id}/hint"], spans["llm.hint"]  # the door names each generation by its call type
    assert gen.parent is not None and gen.parent.span_id == req.context.span_id
    assert gen.context.trace_id == req.context.trace_id
    sent = json.dumps([dict(s.attributes or {}) for s in spans.values()], default=str)
    assert SECRET not in sent and "Q1" not in sent
