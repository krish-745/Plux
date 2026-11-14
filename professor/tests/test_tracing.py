"""Langfuse tracing in the Professor server (D015, T016).

Off: nothing imported, nothing sent, the server behaves as before. On: one trace per request, with each model
call as a generation and each graph lookup as a retriever nested under it, and no prompt text unless
FUNDA_TRACE_CONTENT=1. Broken tracing never breaks a call.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import uuid
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from professor import tracing
from professor.graph import Graph
from professor.llm import ModelDoor
from professor.server import create_app
from professor.store import Store

from .conftest import MODEL_A, Recorder, fake_response
from .test_graph import TINY

SECRET = 'page 4 of an exam paper'


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    for k in list(os.environ):
        if k.startswith('LANGFUSE_') or k.startswith('FUNDA_TRAC'):
            monkeypatch.delenv(k)
    monkeypatch.setattr(tracing, '_client', None)
    monkeypatch.setattr(tracing, '_span_exporter', None)
    monkeypatch.setattr(tracing, '_state', {'checked': False, 'on': False, 'why': ''})


def _on(monkeypatch):
    pytest.importorskip('langfuse')
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter = InMemorySpanExporter()
    monkeypatch.setattr(tracing, '_span_exporter', exporter)
    monkeypatch.setattr(tracing, '_reachable', lambda url, timeout=2.0: True)
    monkeypatch.setenv('LANGFUSE_PUBLIC_KEY', f'pk-lf-test-{uuid.uuid4().hex[:8]}')  # one exporter per key
    monkeypatch.setenv('LANGFUSE_SECRET_KEY', 'sk-lf-test')
    monkeypatch.setenv('LANGFUSE_HOST', 'http://127.0.0.1:9')
    return exporter


@pytest.fixture
def client(settings, tmp_path):
    out = tmp_path / 'kg' / 'cse' / 'out'
    out.mkdir(parents=True)
    (out / 'graph.json').write_text(json.dumps(TINY), encoding='utf-8')
    g = Graph(tmp_path / 'kg')
    g.load()
    store = Store(settings.data_dir)
    rec = Recorder(fake_response('reply text', 11, 4, 0.0021))
    door = ModelDoor(settings, store, completion_fn=rec, sleep_fn=lambda s: None)
    return TestClient(create_app(settings=settings, store=store, door=door, graph=g))


def _attrs(span) -> str:
    return json.dumps({k: str(v) for k, v in dict(span.attributes).items()})


def _spans(exporter) -> dict:
    tracing.flush()
    return {s.name: s for s in exporter.get_finished_spans()}


def test_off_without_keys_no_import_no_network(monkeypatch, client):
    blocked: list[object] = []
    real_connect = socket.socket.connect

    def refuse(self, addr, *a):
        # Let only loopback through (asyncio's self-pipe on Windows); anything else is outbound.
        if isinstance(addr, tuple) and addr[0] in ('127.0.0.1', '::1') and addr[1] != 9:
            return real_connect(self, addr, *a)
        blocked.append(addr)
        raise OSError('network blocked in test')

    monkeypatch.setattr(socket.socket, 'connect', refuse)
    monkeypatch.delitem(sys.modules, 'langfuse', raising=False)
    r = client.post('/api/lab/llm', json={'user': SECRET, 'model': MODEL_A})
    assert r.json()['ok'] and r.json()['text'] == 'reply text'
    assert client.get('/api/lab/graph/cse/node/for_loop').status_code == 200
    assert blocked == [] and 'langfuse' not in sys.modules
    assert client.get('/api/lab/models').json()['tracing'] == {'on': False, 'why': 'no Langfuse keys'}


def test_model_call_is_a_generation_nested_under_its_request(monkeypatch, client):
    exporter = _on(monkeypatch)
    assert client.post('/api/lab/llm', json={'user': SECRET, 'model': MODEL_A}).json()['ok']
    spans = _spans(exporter)
    req, gen = spans['POST /api/lab/llm'], spans['llm.lab']
    assert gen.parent is not None and gen.parent.span_id == req.context.span_id
    assert gen.context.trace_id == req.context.trace_id
    blob = _attrs(gen)
    assert 'generation' in blob and MODEL_A in blob
    assert '0.0021' in blob  # OpenRouter's billed cost
    assert SECRET not in blob and 'reply text' not in blob  # sizes only by default


def test_prompt_text_only_with_content_on(monkeypatch, client):
    exporter = _on(monkeypatch)
    monkeypatch.setenv('FUNDA_TRACE_CONTENT', '1')
    client.post('/api/lab/llm', json={'user': 'a synthetic question', 'model': MODEL_A})
    blob = _attrs(_spans(exporter)['llm.lab'])
    assert 'a synthetic question' in blob and 'reply text' in blob


def test_graph_lookups_are_retrievers_under_the_request(monkeypatch, client):
    exporter = _on(monkeypatch)
    assert client.get('/api/lab/graph/cse/node/for_loop').status_code == 200
    assert client.get('/api/lab/graph/cse/search', params={'q': 'loop'}).status_code == 200
    by = _spans(exporter)
    look, req = by['graph.lookup'], by['GET /api/lab/graph/{programme}/node/{node_id}']
    # Same trace as its request. (Run alone it is the request's direct child; with one Langfuse client per test
    # key in one process the SDK can add a level, which the server, with one client, never does.)
    assert look.context.trace_id == req.context.trace_id
    assert 'retriever' in _attrs(look) and 'for_loop' in _attrs(look)
    assert 'retriever' in _attrs(by['graph.search'])


def test_cap_is_a_warning_and_failure_an_error(monkeypatch, settings, store):
    exporter = _on(monkeypatch)
    capped = ModelDoor(replace(settings, llm_daily_cap=0), store, completion_fn=Recorder(), sleep_fn=lambda s: None)
    assert not capped.complete_text(call_type='capped', system='s', user='u', model=MODEL_A).ok
    broken = ModelDoor(settings, store, completion_fn=Recorder(ValueError('bad request')), sleep_fn=lambda s: None)
    assert not broken.complete_text(call_type='broken', system='s', user='u2', model=MODEL_A).ok
    by = {k: _attrs(v) for k, v in _spans(exporter).items()}
    assert 'WARNING' in by['llm.capped'] and 'Daily cap' in by['llm.capped']
    assert 'ERROR' in by['llm.broken'] and 'bad request' in by['llm.broken']


def test_reset_is_traced(monkeypatch, client):
    exporter = _on(monkeypatch)
    client.post('/api/lab/reset', json={'scope': 'everything', 'confirm': True})
    assert 'graph reloaded' in _attrs(_spans(exporter)['lab.reset'])


def test_broken_tracing_never_fails_a_call(monkeypatch, client):
    _on(monkeypatch)

    class Broken:
        def start_as_current_observation(self, **_):
            raise RuntimeError('tracing exploded')

    monkeypatch.setattr(tracing, 'client', lambda: Broken())
    assert client.post('/api/lab/llm', json={'user': 'hi', 'model': MODEL_A}).json()['ok']


def test_health_is_not_traced(monkeypatch, client):
    exporter = _on(monkeypatch)
    assert client.get('/api/health').json() == {'ok': True}
    tracing.flush()
    assert exporter.get_finished_spans() == ()
