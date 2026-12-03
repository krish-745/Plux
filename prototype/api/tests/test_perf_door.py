"""V8 at the door: attribution on every call row, fallbacks kept on disk, per-call-type models, unpriced calls.
No Postgres needed: these run the door on a temporary SQLite file."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from prototype.api import perf
from prototype.api.config import DoorSettings, _model_map
from prototype.api.modeldoor import ModelDoor
from prototype.api.modeldoor.door import RequestCtx, request_scope
from prototype.api.modeldoor.store import ADDED_COLUMNS, Store

MAIN, CHEAP, STRAY = "test/main-model", "test/cheap-model", "test/not-allowed"


def settings(tmp_path: Path, by_call: dict | None = None, fake: bool = False) -> DoorSettings:
    return DoorSettings(
        llm_model=MAIN, llm_models=(CHEAP,), llm_api_key="", llm_api_base="", llm_fake=fake, llm_cache=False,
        llm_timeout=20, llm_max_tokens=700, llm_max_retries=0, llm_daily_cap=50, llm_reasoning_effort="",
        llm_effort_by_call={}, llm_send_temperature=False, openrouter_data_collection="deny",
        max_tokens_by_effort={}, timeout_by_effort={}, data_dir=tmp_path, llm_model_by_call=by_call or {})


def reply(text="hi", cost=0.001):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text, reasoning_content=None), finish_reason="stop")],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5, completion_tokens_details=None),
        _hidden_params={"response_cost": cost} if cost is not None else {})


def door(tmp_path, by_call=None, fake=False, fn=None):
    s = settings(tmp_path, by_call, fake)
    store = Store(tmp_path)
    return ModelDoor(s, store, completion_fn=fn or (lambda **kw: reply()), sleep_fn=lambda _s: None), store


def test_old_sqlite_file_gets_the_new_columns_and_keeps_its_rows(tmp_path):
    old = sqlite3.connect(tmp_path / "llm.sqlite3")
    old.executescript("""CREATE TABLE llm_calls (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        call_type TEXT NOT NULL, model TEXT NOT NULL, effort TEXT, system TEXT NOT NULL, user TEXT NOT NULL,
        text TEXT NOT NULL, thinking TEXT, ok INTEGER NOT NULL, error TEXT, latency_ms INTEGER NOT NULL,
        input_tokens INTEGER, output_tokens INTEGER, reasoning_tokens INTEGER, cost_usd REAL, cached INTEGER NOT NULL,
        fake INTEGER NOT NULL, attempts INTEGER NOT NULL);
        INSERT INTO llm_calls (created_at, call_type, model, system, user, text, ok, latency_ms, cached, fake, attempts)
        VALUES ('2026-11-01T00:00:00+00:00','reply','m','','','t',1,5,0,0,1);""")
    old.commit()
    old.close()
    store = Store(tmp_path)
    cols = {r[1] for r in store._db.execute("PRAGMA table_info(llm_calls)")}
    assert set(ADDED_COLUMNS) <= cols
    assert store.report_rows()[0]["student_id"] is None  # the old row is still there, with empty new fields
    Store(tmp_path).close()  # opening again must not fail on the existing columns


def test_every_call_row_carries_the_request_ids(tmp_path):
    d, store = door(tmp_path)
    ctx = RequestCtx("req123", "/api/students/{sid}/today", "S001", "sess9")
    with request_scope(ctx):
        r = d.complete_text(call_type="explain", system="s", user="u")
    row = store.report_rows()[0]
    assert (row["request_id"], row["route"], row["student_id"], row["session_id"]) == \
           ("req123", "/api/students/{sid}/today", "S001", "sess9")
    assert (ctx.calls, ctx.real, ctx.cached) == (1, 1, 0) and r.ok
    d.complete_text(call_type="explain", system="s", user="u")  # outside a request: no ids, nothing breaks
    assert store.report_rows()[1]["request_id"] is None


def test_fallbacks_are_kept_on_disk(tmp_path, monkeypatch):
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setenv("LLM_MODEL", "")
    monkeypatch.setenv("LLM_STORE", "sqlite")  # this test is about the SQLite file surviving a restart
    from prototype.api.llm import P1LLM

    llm = P1LLM()
    with request_scope(RequestCtx("r1", "/api/items/{item_id}/hint", "S002", None)) as ctx:
        llm.note_fallback("hint", "Timeout")
    assert ctx.fallbacks == 1
    llm.door.store.close()
    rows = Store(tmp_path).fallback_rows()  # a "restart": a new store on the same file
    assert [(f["call_type"], f["reason"], f["request_id"], f["student_id"]) for f in rows] == \
           [("hint", "Timeout", "r1", "S002")]


def test_model_by_call_uses_an_allowed_model_and_says_why_when_it_cannot(tmp_path):
    seen = []
    d, store = door(tmp_path, {"admin_digest": CHEAP, "route": STRAY}, fn=lambda **kw: (seen.append(kw["model"]), reply())[1])
    d.complete_text(call_type="admin_digest", system="s", user="u")
    d.complete_text(call_type="route", system="s", user="u")
    d.complete_text(call_type="reply", system="s", user="u")
    d.complete_text(call_type="admin_digest", system="s", user="u2", model=MAIN)  # the caller's own pick wins
    assert seen == [CHEAP, MAIN, MAIN, MAIN]
    notes = [r["model_note"] for r in store.report_rows()]
    assert notes[0] is None and notes[2] is None and notes[3] is None
    assert STRAY in notes[1] and "allowed list" in notes[1]


def test_model_map_format_and_no_model_names_in_code():
    assert _model_map("admin_digest=openrouter/x/y:free, route = a/b ,bad,=c") == \
           {"admin_digest": "openrouter/x/y:free", "route": "a/b"}
    assert _model_map("") == {}


def test_unpriced_calls_are_counted_apart_and_never_shown_as_zero(tmp_path):
    prices = iter([0.002, None, None])
    d, store = door(tmp_path, fn=lambda **kw: reply(cost=next(prices)))
    for i in range(3):
        d.complete_text(call_type="explain", system="s", user=f"u{i}")
    # litellm's price list can't price the made-up model, so cost_of() may also answer None: the rows say it
    rows = store.report_rows()
    out = perf.by_call_type(rows, [])[0]
    assert out["calls"] == 3 and out["real"] == 3
    assert out["priced_calls"] + out["unpriced_calls"] == 3 and out["unpriced_calls"] >= 2
    assert out["cost_usd"] == round(sum(r["cost_usd"] for r in rows if r["cost_usd"] is not None), 6)
    assert store.summary_today()["unpriced_calls"] == out["unpriced_calls"]


def test_percentile_is_nearest_rank():
    assert perf.percentile([], 50) is None
    assert perf.percentile([5], 95) == 5
    assert perf.percentile(list(range(1, 101)), 50) == 50
    assert perf.percentile(list(range(1, 101)), 95) == 95


def _row(**kw):
    base = dict(id=1, created_at="2026-11-17T10:00:00+00:00", call_type="reply", model="m", effort=None, ok=1, error=None,
                latency_ms=100, input_tokens=10, output_tokens=5, reasoning_tokens=None, cost_usd=0.01, cached=0, fake=0,
                attempts=1, request_id="r", route="/x", student_id="S1", session_id="a", model_note=None)
    return {**base, **kw}


def test_projection_shows_its_assumptions_and_flags_a_lower_bound():
    rows = [_row(), _row(cost_usd=None), _row(student_id="S2", created_at="2026-11-18T10:00:00+00:00"),
            _row(student_id="S1~sim", cost_usd=5.0), _row(cached=1, cost_usd=0.0), _row(fake=1, cost_usd=0.0)]
    p = perf.projection(rows, 4)
    a = p["assumptions"]
    assert a["student_days_seen"] == 2 and a["real_calls_seen"] == 3 and a["unpriced_calls"] == 1
    assert p["usd_per_active_student_per_week"] == round(0.02 / 2 * 4, 6) and p["complete"] is False
    assert "lower bound" in p["note"]
    assert perf.projection([_row(cost_usd=None)], 4)["usd_per_active_student_per_week"] is None


def test_build_cost_filters_copies_and_counts_everything():
    rows = [_row(), _row(student_id="S1~twin", cost_usd=1.0), _row(cached=1, cost_usd=0.0, session_id="b")]
    perf_rows = [dict(route="/r", method="GET", status=200, total_ms=10.0, model_calls=0, real_calls=0, cached_calls=0,
                      model_ms=0, fallbacks=0, all_cached=False, student_id="S1", session_id=None),
                 dict(route="/r", method="GET", status=200, total_ms=300.0, model_calls=2, real_calls=1, cached_calls=1,
                      model_ms=250, fallbacks=0, all_cached=False, student_id="S1", session_id=None)]
    v = perf.build_cost(rows, [], perf_rows, [], {"daily_cap": 5, "real_calls_today": 1, "left": 4}, None, perf.STATS)
    assert v["calls"]["count"] == 2 and v["simulation_copies"]["calls"] == 1
    assert [s["student"] for s in v["by_student"]] == ["S1"] and v["by_student"][0]["sessions"] == 2
    r = v["by_route"][0]
    assert r["requests"] == 2 and r["no_model"] == {"n": 1, "of": 2, "share": 0.5} and r["p95_ms"] == 300.0
    assert r["model_ms_share"]["share"] == round(250 / 310, 4)
    assert v["cap"]["left"] == 4 and v["empty"] is None
    assert perf.build_cost([], [], [], [], {}, None, perf.STATS)["empty"]


def test_every_route_resolves_to_its_template_including_included_routers():
    """FastAPI keeps included routers as lazy objects; the cost page showed every admin route as 'unmatched'."""
    from starlette.requests import Request

    from prototype.api import perf
    from prototype.api.main import app

    def tpl(method, path):
        return perf.template_of(Request({"type": "http", "method": method, "path": path, "root_path": "",
                                         "query_string": b"", "headers": [], "app": app}))

    assert tpl("GET", "/api/admin/journey/S028") == "/api/admin/journey/{sid}"
    assert tpl("GET", "/api/admin/cost") == "/api/admin/cost"
    assert tpl("PATCH", "/api/admin/edit/course/CSX02") == "/api/admin/edit/course/{code}"
    assert tpl("POST", "/api/admin/time/compare") == "/api/admin/time/compare"
    assert tpl("GET", "/api/students/S028/today") == "/api/students/{sid}/today"
    assert tpl("GET", "/api/nope") == "unmatched"
