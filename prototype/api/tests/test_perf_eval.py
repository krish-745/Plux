"""The cost and latency eval's own logic (no server): hashing ignores volatile fields, the bars judge as written."""

from __future__ import annotations

import yaml

from evals.cost_latency import run as cl


def test_digest_ignores_times_and_request_ids_but_not_content():
    a = {"plan": [1, 2], "latency_ms": 5, "created_at": "x"}
    b = {"plan": [1, 2], "latency_ms": 900, "created_at": "y"}
    assert cl.digest(a) == cl.digest(b)
    assert cl.digest(a) != cl.digest({"plan": [1, 3]})


def _run(name, plan=("p", "q"), hit=None, errors=0):
    return {"run": name, "plan_hash": {"first": plan[0], "last": plan[1]}, "reply_hashes": {"00_x": "h"},
            "model_calls": {"total": 4, "cache_hit_share": hit, "real": 0}, "errors_5xx_or_unexpected": errors}


def test_bars_pass_and_fail_as_written():
    bars = yaml.safe_load(cl.BARS.read_text(encoding="utf-8"))
    assert all("untested" in v["status"] for v in bars.values())  # every bar says who proposed it and that it is untested
    routes = [{"route": "/a", "makes_model_calls": False, "p95_ms": 399.0, "n": 3},
              {"route": "/m", "makes_model_calls": True, "p95_ms": 5000.0, "n": 3}]
    runs = [_run("cold", hit=0.0), _run("warm", hit=0.95), _run("after_reset", hit=1.0)]
    ok = cl.judge(runs, routes, {"ok": True}, bars, live=False)
    assert all(v["pass"] for v in ok.values())
    slow = cl.judge(runs, [{**routes[0], "p95_ms": 401.0}, routes[1]], {"ok": True}, bars, live=False)
    assert not slow["non_model_route_p95_ms"]["pass"]
    drift = cl.judge([runs[0], _run("warm", plan=("p", "z"), hit=0.95)], routes, {"ok": True}, bars, live=False)
    assert not drift["same_plan_hash_on_every_run"]["pass"]
    cold_cache = cl.judge([runs[0], _run("warm", hit=0.5)], routes, {"ok": True}, bars, live=False)
    assert not cold_cache["warm_cache_hit_share"]["pass"]
    assert not cl.judge(runs, routes, {"ok": False}, bars, live=False)["fallback_with_provider_down"]["pass"]
    assert not cl.judge([_run("cold", errors=1)], routes, None, bars, live=False)["unhandled_errors"]["pass"]
