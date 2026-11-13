"""Backend tracing (D015, T017): off means no network; request traces hold no request content; tracing never
breaks a request."""

from __future__ import annotations

import socket
import sys
import uuid

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app import main, tracing


@pytest.fixture(autouse=True)
def fresh(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in list(__import__("os").environ):
        if k.startswith("LANGFUSE_") or k.startswith("FUNDA_TRAC"):
            monkeypatch.delenv(k)
    monkeypatch.setattr(tracing, "_client", None)
    monkeypatch.setattr(tracing, "_span_exporter", None)
    monkeypatch.setattr(tracing, "_state", {"checked": False, "on": False, "why": ""})


def _app() -> FastAPI:
    a = FastAPI()
    a.middleware("http")(main.trace_requests)

    @a.get("/plans/{plan_id}")
    def get_plan(plan_id: str) -> dict[str, str]:
        return {"plan": plan_id}

    @a.get("/boom")
    def boom() -> None:
        raise HTTPException(status_code=503, detail="down")

    return a


def _on(monkeypatch: pytest.MonkeyPatch) -> object:
    pytest.importorskip("langfuse")
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter = InMemorySpanExporter()
    monkeypatch.setattr(tracing, "_span_exporter", exporter)
    monkeypatch.setattr(tracing, "_reachable", lambda url, timeout=2.0: True)
    # The SDK keeps one exporter per public key per process, so each test gets its own key.
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", f"pk-lf-test-{uuid.uuid4().hex[:8]}")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test-backend")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")
    return exporter


def test_off_without_keys_no_network_no_import(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []
    real_connect = socket.socket.connect

    def refuse(self: socket.socket, addr: object, *a: object) -> None:
        # asyncio's self-pipe on Windows is a loopback socketpair; let only that through.
        if isinstance(addr, tuple) and addr[0] in ("127.0.0.1", "::1") and addr[1] != 9:
            return real_connect(self, addr, *a)
        calls.append(addr)
        raise OSError("network blocked in test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.delitem(sys.modules, "langfuse", raising=False)
    r = TestClient(_app()).get("/plans/p1?student=someone")
    assert r.json() == {"plan": "p1"}
    assert calls == [] and "langfuse" not in sys.modules
    assert tracing.status() == (False, "no Langfuse keys")


def test_request_trace_has_route_template_and_no_content(monkeypatch: pytest.MonkeyPatch) -> None:
    exporter = _on(monkeypatch)
    r = TestClient(_app()).get("/plans/p1?student=someone", headers={"cookie": "secret"})
    assert r.status_code == 200
    tracing.flush()
    spans = exporter.get_finished_spans()
    assert [s.name for s in spans] == ["GET /plans/{plan_id}"]
    blob = str(dict(spans[0].attributes))
    assert "/plans/{plan_id}" in blob and "latency_ms" in blob
    assert "someone" not in blob and "secret" not in blob and "p1" not in blob


def test_error_route_keeps_its_response_and_marks_trace(monkeypatch: pytest.MonkeyPatch) -> None:
    exporter = _on(monkeypatch)
    r = TestClient(_app()).get("/boom")
    assert r.status_code == 503 and r.json() == {"detail": "down"}
    tracing.flush()
    (span,) = exporter.get_finished_spans()
    assert span.name == "GET /boom"
    assert "503" in str(dict(span.attributes))


def test_health_is_not_traced(monkeypatch: pytest.MonkeyPatch) -> None:
    exporter = _on(monkeypatch)
    assert TestClient(main.app).get("/health").json() == {"status": "ok"}
    tracing.flush()
    assert exporter.get_finished_spans() == ()


def test_broken_tracing_never_fails_a_request(monkeypatch: pytest.MonkeyPatch) -> None:
    _on(monkeypatch)

    class Broken:
        def start_as_current_observation(self, **_: object) -> None:
            raise RuntimeError("tracing exploded")

    monkeypatch.setattr(tracing, "client", lambda: Broken())
    assert TestClient(_app()).get("/plans/p2").json() == {"plan": "p2"}


def test_unreachable_host_turns_tracing_off(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("langfuse")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")
    on, why = tracing.status()
    assert not on and "not reachable" in why


def test_mask_withholds_pages_media_and_student_fields() -> None:
    media = "data:image/png;base64," + "A" * 80
    m = tracing.mask(data={"q": "recursion", "page_text": "x", "image_hash": "3f", "n": [media]})
    assert m == {"q": "recursion", "page_text": "[withheld]", "image_hash": "3f", "n": ["[media withheld]"]}
