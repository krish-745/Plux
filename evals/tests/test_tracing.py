"""Langfuse tracing in the eval harness: off means no network, a dead server never breaks a run, masking holds.

    python -m pytest -q evals/tests/test_tracing.py
"""
import socket
import sys

import pytest

from evals import __main__ as harness
from evals import tracing


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    """Each test decides tracing from scratch and never reads a teammate's real .env.local."""
    for k in list(__import__("os").environ):
        if k.startswith("LANGFUSE_") or k == "FUNDA_TRACING":
            monkeypatch.delenv(k)
    monkeypatch.setattr(tracing, "_env_local", lambda: {})
    monkeypatch.setattr(tracing, "_client", None)
    monkeypatch.setattr(tracing, "_span_exporter", None)
    monkeypatch.setattr(tracing, "_state", {"checked": False, "on": False, "why": ""})


def _run_harness():
    with pytest.raises(SystemExit) as e:
        harness.main()
    return e.value.code


def test_off_without_keys_makes_no_network_call(monkeypatch, capsys):
    calls = []

    def refuse(self, addr, *a, **k):
        calls.append(addr)
        raise OSError("network blocked in test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.delitem(sys.modules, "langfuse", raising=False)
    assert _run_harness() == 0
    assert calls == []
    assert "langfuse" not in sys.modules
    assert "Langfuse: off" in capsys.readouterr().out


def test_dead_server_still_passes_and_trace_has_every_check(monkeypatch):
    pytest.importorskip("langfuse")
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter = InMemorySpanExporter()
    monkeypatch.setattr(tracing, "_span_exporter", exporter)
    monkeypatch.setattr(tracing, "_reachable", lambda url, timeout=2.0: True)  # pretend it's up; export still fails
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-test-dead")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test-dead")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")  # nothing listens here
    scores = []
    real_score = tracing.score
    monkeypatch.setattr(tracing, "score", lambda obs, name, value, **k: (scores.append((name, value)), real_score(obs, name, value, **k)))
    assert _run_harness() == 0

    names = [n for n, v in scores if v is not None]
    assert names.count("pass") >= 4 + 9  # root, students, validity, events + one per simulator check
    assert "wired" in names and "wired_count" in names and "measured" in names
    assert all(isinstance(v, (bool, int, float)) for n, v in scores if n in ("pass", "wired", "measured") and v is not None)

    spans = exporter.get_finished_spans()
    names = {s.name for s in spans}
    assert {"evals", "students", "validity", "events", "measures", "validity.calibration", "measure.M-07"} <= names
    assert len({s.context.trace_id for s in spans}) == 1  # one trace per run
    root = next(s for s in spans if s.name == "evals")
    assert all(s.parent is not None for s in spans if s is not root)


def test_mask_withholds_pages_media_and_student_fields():
    data = {
        "query": "how many credits is IT workshop",
        "page_text": "the full OCR text of an exam page",
        "student_name": "someone",
        "nested": [{"image_png": "x"}, "see data:image/png;base64," + "A" * 80],
        "image_hash": "3f2a",
    }
    m = tracing.mask(data=data)
    assert m["query"] == data["query"]
    assert m["image_hash"] == "3f2a"  # references stay
    assert m["page_text"] == "[withheld]" and m["student_name"] == "[withheld]"
    assert m["nested"][0]["image_png"] == "[withheld]"
    assert "base64" not in m["nested"][1]


def test_unreachable_server_turns_tracing_off(monkeypatch):
    pytest.importorskip("langfuse")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")
    on, why = tracing.status()
    assert not on and "not reachable" in why


def test_litellm_hook_sends_no_prompt_text_by_default(monkeypatch):
    litellm = pytest.importorskip("litellm")
    pytest.importorskip("langfuse")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")
    monkeypatch.setattr(tracing, "_reachable", lambda url, timeout=2.0: True)
    monkeypatch.setattr(litellm, "success_callback", [])
    monkeypatch.setattr(litellm, "failure_callback", [])
    monkeypatch.setattr(litellm, "turn_off_message_logging", False)
    assert tracing.enable_litellm() is True
    assert litellm.turn_off_message_logging is True
    assert litellm.success_callback == ["langfuse"] and litellm.failure_callback == ["langfuse"]
    tracing.enable_litellm(content=True)
    assert litellm.turn_off_message_logging is False
    assert litellm.success_callback == ["langfuse"]  # not added twice


def test_funda_tracing_off_wins_over_keys(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk")
    monkeypatch.setenv("LANGFUSE_HOST", "http://127.0.0.1:9")
    monkeypatch.setenv("FUNDA_TRACING", "off")
    assert tracing.status() == (False, "FUNDA_TRACING=off")
    assert tracing.client() is None
    assert tracing.enable_litellm() is False
