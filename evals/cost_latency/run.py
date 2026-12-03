"""V8 / PS section 7 Engineering: cost, latency, robustness and re-run consistency, measured through the API.

    PYTHONPATH=. python -m evals.cost_latency            # fake model, no outbound call (default)
    PYTHONPATH=. python -m evals.cost_latency --live     # one cold session against the real provider, 30 calls at most

One seed student runs a fixed script: open today and the plan, open a block, answer 10 questions, take a hint, ask for
the explanation of the plan change, ask 2 side questions, advance a week, open the plan again. The script runs three
times, each after `/api/admin/reset` so every run starts from the same state: cold (model cache emptied), warm (same
inputs, cache kept) and after a second reset. Then the provider is simulated down (a timeout, then a 429 with
Retry-After) through the door's `completion_fn`, and the Professor's reply and the explanation must still come back,
from the template, in time. The bars are in bars.yaml and were fixed before the first result was looked at.

Results: evals/out/cost_latency.json and evals/out/cost_latency.md. Needs the compose `db` service (its own database,
`funda_cost`, on the same server). Exit 1 when a bar fails.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out"
BARS = Path(__file__).with_name("bars.yaml")
DEFAULT_DB = "postgresql://funda:funda@127.0.0.1:5433/funda"
LIVE_CALL_CAP = 30
RUNS = ("cold", "warm", "after_reset")
SIDE_QUESTIONS = ("What is a hash table?", "What does a compiler do?")
VOLATILE = {"created_at", "updated_at", "at", "ts", "request_id", "latency_ms", "ms", "route_ms"}


def _setup(live: bool) -> None:
    import psycopg

    base = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL") or DEFAULT_DB
    os.environ.pop("PGOPTIONS", None)
    with psycopg.connect(base, autocommit=True, connect_timeout=5) as c:
        if not c.execute("SELECT 1 FROM pg_database WHERE datname='funda_cost'").fetchone():
            c.execute("CREATE DATABASE funda_cost")
    os.environ["DATABASE_URL"] = base.rsplit("/", 1)[0] + "/funda_cost"
    os.environ["P1_DATA_DIR"] = tempfile.mkdtemp(prefix="costlat-")  # an empty call log and cache of its own
    os.environ["FUNDA_TRACING"] = "off"
    os.environ["LLM_CACHE"] = "1"
    if live:
        if not os.environ.get("LLM_API_KEY"):
            _load_key_from_env_file()
        os.environ["LLM_FAKE"] = ""
        os.environ["LLM_DAILY_CAP"] = str(LIVE_CALL_CAP)  # the door's own cap: a hard stop at 30 real calls
    else:
        os.environ["LLM_FAKE"] = "1"
        os.environ["LLM_API_KEY"] = ""  # belt and braces: nothing can leave the machine in the default run


def _load_key_from_env_file() -> None:
    from prototype.api import config  # noqa: F401  (reads prototype/.env without overriding the environment)


def normalise(x):
    """A reply without the fields that differ on every run (times, request ids)."""
    if isinstance(x, dict):
        return {k: normalise(v) for k, v in sorted(x.items()) if k not in VOLATILE}
    if isinstance(x, list):
        return [normalise(v) for v in x]
    return x


def digest(x) -> str:
    return hashlib.sha256(json.dumps(normalise(x), sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


class Session:
    """One scripted student session. Every step is timed on the client and keeps its request id."""

    def __init__(self, client, sid: str) -> None:
        self.c, self.sid, self.steps = client, sid, []

    def call(self, name: str, route: str, method: str, path: str, expect: int = 200, **kw) -> dict | list | None:
        t0 = time.perf_counter()
        try:
            r = self.c.request(method, path, **kw)
            status, rid = r.status_code, r.headers.get("X-Request-Id")
            body = r.json() if r.headers.get("content-type", "").startswith("application/json") else None
        except Exception as e:  # noqa: BLE001 - a transport or app crash is an unhandled error
            status, rid, body = 599, None, {"error": type(e).__name__}
        ms = (time.perf_counter() - t0) * 1000.0
        self.steps.append({"step": name, "route": route, "method": method, "status": status, "ok": status == expect,
                           "client_ms": round(ms, 2), "request_id": rid, "hash": digest(body)})
        return body


def pick_student(client) -> str:
    """The first seed student, by id, whose week has an assessed block: the same one every time."""
    for sid in sorted(s["id"] for s in client.get("/api/students").json()):
        wk = client.get(f"/api/students/{sid}/plan/week").json()
        if any(b["assessed"] for b in wk["blocks"]):
            return sid
    raise SystemExit("no seed student has a week with questions")


def script(client, sid: str) -> Session:
    s = Session(client, sid)
    base = f"/api/students/{sid}"
    sess = "costlat-session"
    s.call("open_today", "/api/students/{sid}/today", "GET", f"{base}/today")
    wk = s.call("open_plan", "/api/students/{sid}/plan/week", "GET", f"{base}/plan/week") or {"blocks": []}
    blocks = [b for b in wk["blocks"] if b["assessed"]]
    asked, first_item, version = 0, None, 1
    for i, b in enumerate(blocks):
        if asked >= 10:
            break
        bl = s.call("open_block" if i == 0 else "open_next_block", "/api/students/{sid}/blocks/{topic}", "GET",
                    f"{base}/blocks/{b['topic']}") or {"questions": []}
        qs = [q for q in bl["questions"] if not q["done"]][: 10 - asked]
        if not qs:
            continue
        first_item = first_item or qs[0]["item_id"]
        answers = [{"item_id": q["item_id"], "response": 0, "seconds": 20, "hints": 0, "session": sess} for q in qs]
        out = s.call("answer_block", "/api/students/{sid}/blocks/{topic}/answers", "POST",
                     f"{base}/blocks/{b['topic']}/answers", json={"answers": answers}) or {}
        asked += len(qs)
        version = out.get("version", version)
    s.answers = asked
    if first_item:
        s.call("hint", "/api/items/{item_id}/hint", "POST", f"/api/items/{first_item}/hint",
               json={"rung": 1, "student_id": sid, "session": sess})
    s.call("explanation", "/api/students/{sid}/changes/{version}/explanation", "GET",
           f"{base}/changes/{version}/explanation")
    for q in SIDE_QUESTIONS:
        s.call("side_question", "/api/professor/turn", "POST", "/api/professor/turn",
               json={"student_id": sid, "text": q, "session_id": sess})
    s.call("advance_week", "/api/students/{sid}/clock/advance", "POST", f"{base}/clock/advance", json={"days": 7})
    s.call("open_plan_again", "/api/students/{sid}/plan/week", "GET", f"{base}/plan/week")
    return s


def door_rows(store, request_ids: set[str]) -> tuple[list[dict], list[dict]]:
    rows = [r for r in store.report_rows() if r["request_id"] in request_ids]
    fbs = [f for f in store.fallback_rows() if f["request_id"] in request_ids]
    return rows, fbs


def summarise_run(name: str, s: Session, rows: list[dict], fbs: list[dict]) -> dict:
    from prototype.api import perf

    calls = len(rows)
    real = [r for r in rows if not r["cached"] and not r["fake"]]
    cached = sum(1 for r in rows if r["cached"])
    cost = perf._cost_block(rows)
    by_req: dict[str, int] = {}
    for r in rows:
        by_req[r["request_id"]] = by_req.get(r["request_id"], 0) + 1
    for st in s.steps:
        st["model_calls"] = by_req.get(st["request_id"], 0)
    return {
        "run": name, "student": s.sid, "questions_answered": s.answers, "steps": len(s.steps),
        "model_calls": {"total": calls, "real": len(real), "cached": cached,
                        "fake": sum(1 for r in rows if r["fake"] and not r["cached"]),
                        "cache_hit_share": round(cached / calls, 4) if calls else None},
        "tokens": {"in": perf._sum(rows, "input_tokens"), "out": perf._sum(rows, "output_tokens"),
                   "reasoning": perf._sum(rows, "reasoning_tokens")},
        **cost,
        "fallbacks": {"count": len(fbs), "rate": round(len(fbs) / calls, 4) if calls else None},
        "errors_5xx_or_unexpected": sum(1 for st in s.steps if not st["ok"]),
        "client_ms_total": round(sum(st["client_ms"] for st in s.steps), 1),
        "plan_hash": {"first": next((st["hash"] for st in s.steps if st["step"] == "open_plan"), None),
                      "last": next((st["hash"] for st in s.steps if st["step"] == "open_plan_again"), None)},
        "reply_hashes": {f"{i:02d}_{st['step']}": st["hash"] for i, st in enumerate(s.steps)
                         if st["model_calls"] == 0},
        "model_text_hashes": {f"{i:02d}_{st['step']}": st["hash"] for i, st in enumerate(s.steps)
                              if st["model_calls"] > 0},
        "step_detail": [{k: st[k] for k in ("step", "status", "client_ms", "model_calls")} for st in s.steps],
    }


def route_table(sessions: list[Session]) -> list[dict]:
    from prototype.api import perf

    by: dict[tuple[str, str], list[dict]] = {}
    for s in sessions:
        for st in s.steps:
            by.setdefault((st["method"], st["route"]), []).append(st)
    out = []
    for (m, route), sts in sorted(by.items()):
        ms = [x["client_ms"] for x in sts]
        zero = all(x.get("model_calls", 0) == 0 for x in sts)
        out.append({"method": m, "route": route, "n": len(sts), "p50_ms": perf.percentile(ms, 50),
                    "p95_ms": perf.percentile(ms, 95), "max_ms": max(ms), "makes_model_calls": not zero,
                    "model_calls": sum(x.get("model_calls", 0) for x in sts)})
    return out


# ---------------------------------------------------------------- the provider simulated down

class Timeout(Exception):
    """Named like LiteLLM's timeout error: the door retries it."""


class RateLimitError(Exception):
    """Named like LiteLLM's 429, with a Retry-After header the door must honour."""

    def __init__(self) -> None:
        super().__init__("429 rate limited")

        class _Resp:
            headers = {"retry-after": "1"}

        self.response = _Resp()


def provider_down(client, sid: str, version: int) -> dict:
    """Each failure kind goes through the real door with a failing completion_fn. The reply and the explanation must be
    the templates, arrive inside LLM_TIMEOUT_S, and be logged as fallbacks."""
    from prototype.api import db, llm as llmmod

    results = []
    saved = llmmod._llm
    keep = {k: os.environ.get(k) for k in ("LLM_FAKE", "LLM_MODEL", "LLM_CACHE", "LLM_MODEL_BY_CALL")}
    try:
        # the shipped retry setting (LLM_MAX_RETRIES is left alone), so the check runs on what a student would get
        os.environ.update(LLM_FAKE="", LLM_MODEL="test/provider-down", LLM_CACHE="0", LLM_MODEL_BY_CALL="")
        for kind, exc in (("timeout", Timeout), ("rate_limit_429_retry_after", RateLimitError)):
            attempts = []

            def down(**kw):
                attempts.append(1)
                raise exc()

            llmmod._llm = llmmod.P1LLM(completion_fn=down)
            limit = llmmod._llm.ds.llm_timeout
            seen_calls = len(llmmod._llm.door.store.report_rows())  # the file also holds the earlier runs' rows
            seen_fb = len(llmmod._llm.door.store.fallback_rows())
            t0 = time.perf_counter()
            turn = client.post("/api/professor/turn", json={"student_id": sid, "text": SIDE_QUESTIONS[0],
                                                            "session_id": f"down-{kind}"})
            turn_s = time.perf_counter() - t0
            with db.cursor() as cur:  # the explanation is stored once made: drop it so the model is asked again
                cur.execute("DELETE FROM p1_explanations WHERE student_id=%s AND version=%s", (sid, version))
            t0 = time.perf_counter()
            ex = client.get(f"/api/students/{sid}/changes/{version}/explanation")
            ex_s = time.perf_counter() - t0
            tb, eb = turn.json() if turn.status_code == 200 else {}, ex.json() if ex.status_code == 200 else {}
            fbs = llmmod._llm.door.store.fallback_rows()[seen_fb:]
            rows = llmmod._llm.door.store.report_rows()[seen_calls:]
            ok = (turn.status_code == 200 and ex.status_code == 200 and tb.get("source") in ("template", "rules")
                  and eb.get("source") == "template" and turn_s < limit and ex_s < limit and len(fbs) >= 1
                  and bool(rows) and all(not r["ok"] for r in rows))
            results.append({"failure": kind, "ok": bool(ok), "turn_status": turn.status_code,
                            "turn_source": tb.get("source"), "turn_s": round(turn_s, 2),
                            "explanation_status": ex.status_code, "explanation_source": eb.get("source"),
                            "explanation_s": round(ex_s, 2), "limit_s": limit, "provider_attempts": len(attempts),
                            "fallbacks_logged": len(fbs),
                            "fallback_reasons": sorted({f["reason"] for f in fbs}),
                            "door_errors": sorted({(r["error"] or "").split(":")[0] for r in rows}),
                            "door_attempts_per_call": sorted({r["attempts"] for r in rows})})
        s = llmmod._llm.ds
        retries = s.llm_max_retries
        # what a real outage costs one call with today's settings: the timeout on each try, plus the back-off
        worst = {"per_call_s": s.llm_timeout * (retries + 1) + sum(min(2.0 ** (i + 1), 30.0) for i in range(retries)),
                 "with_retries": retries, "timeout_s": s.llm_timeout,
                 "note": "the simulated failures answer at once; a real provider that hangs takes this long per call"}
    finally:
        llmmod._llm = saved
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return {"checks": results, "ok": all(r["ok"] for r in results) and len(results) == 2, "worst_case": worst}


# ---------------------------------------------------------------- bars

def judge(runs: list[dict], routes: list[dict], down: dict | None, bars: dict, live: bool) -> dict:
    res: dict[str, dict] = {}
    b = bars["non_model_route_p95_ms"]
    non = [r for r in routes if not r["makes_model_calls"]]
    worst = max(non, key=lambda r: r["p95_ms"]) if non else None
    res["non_model_route_p95_ms"] = {
        "bar": f"<= {b['max']}", "value": worst["p95_ms"] if worst else None, "worst_route": worst["route"] if worst else None,
        "over": [{"route": r["route"], "p95_ms": r["p95_ms"], "n": r["n"]} for r in non if r["p95_ms"] > b["max"]],
        "pass": bool(non) and all(r["p95_ms"] <= b["max"] for r in non), "status": b["status"]}
    if len(runs) > 1:
        plans = {(r["plan_hash"]["first"], r["plan_hash"]["last"]) for r in runs}
        other = {tuple(sorted(r["reply_hashes"].items())) for r in runs}
        diff = sorted({k for r in runs[1:] for k, v in r["reply_hashes"].items() if runs[0]["reply_hashes"].get(k) != v})
        res["same_plan_hash_on_every_run"] = {
            "bar": "identical", "value": len(plans) == 1, "plan_hashes": sorted(map(list, plans)),
            "other_deterministic_replies_identical": len(other) == 1, "replies_that_differ": diff,
            "pass": len(plans) == 1, "status": bars["same_plan_hash_on_every_run"]["status"]}
        warm = runs[1]["model_calls"]
        share = warm["cache_hit_share"]
        res["warm_cache_hit_share"] = {
            "bar": f">= {bars['warm_cache_hit_share']['min']}", "value": share, "calls": warm["total"],
            "pass": share is not None and share >= bars["warm_cache_hit_share"]["min"],
            "status": bars["warm_cache_hit_share"]["status"]}
    res["unhandled_errors"] = {"bar": f"<= {bars['unhandled_errors']['max']}",
                               "value": sum(r["errors_5xx_or_unexpected"] for r in runs),
                               "pass": sum(r["errors_5xx_or_unexpected"] for r in runs) <= bars["unhandled_errors"]["max"],
                               "status": bars["unhandled_errors"]["status"]}
    if down is not None:
        res["fallback_with_provider_down"] = {"bar": "template reply and explanation, in time, logged",
                                              "value": down["ok"], "pass": down["ok"],
                                              "status": bars["fallback_with_provider_down"]["status"]}
    if live:
        res["live_call_cap"] = {"bar": f"<= {LIVE_CALL_CAP} real calls", "value": runs[0]["model_calls"]["real"],
                                "pass": runs[0]["model_calls"]["real"] <= LIVE_CALL_CAP}
    return res


def markdown(doc: dict) -> str:
    L = [f"# Cost and latency ({doc['mode']} mode, {doc['started'][:10]})", "",
         "Bars: proposed by tech-pm 17 Nov, untested (`evals/cost_latency/bars.yaml`).", "",
         "| Bar | Needed | Got | Result |", "| --- | --- | --- | --- |"]
    for k, v in doc["bars"].items():
        L.append(f"| {k} | {v['bar']} | {v['value']} | {'PASS' if v['pass'] else 'FAIL'} |")
    L += ["", "## Per route (client ms, all runs)", "", "| Route | n | p50 | p95 | max | model calls |",
          "| --- | --- | --- | --- | --- | --- |"]
    for r in doc["routes"]:
        L.append(f"| {r['method']} {r['route']} | {r['n']} | {r['p50_ms']} | {r['p95_ms']} | {r['max_ms']} | {r['model_calls']} |")
    L += ["", "## Per session", "", "| Run | model calls | real | cached | cache hit | tokens in/out/reasoning | cost USD | unpriced | fallbacks | 5xx |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in doc["runs"]:
        m = r["model_calls"]
        t = r["tokens"]
        L.append(f"| {r['run']} | {m['total']} | {m['real']} | {m['cached']} | {m['cache_hit_share']} | "
                 f"{t['in']}/{t['out']}/{t['reasoning']} | {r['cost_usd']} | {r['unpriced_calls']} | "
                 f"{r['fallbacks']['count']} | {r['errors_5xx_or_unexpected']} |")
    return "\n".join(L) + "\n"


def run_eval(live: bool = False) -> dict:
    _setup(live)
    bars = yaml.safe_load(BARS.read_text(encoding="utf-8"))
    from fastapi.testclient import TestClient

    from prototype.api import llm as llmmod, perf
    from prototype.api.main import app

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    sessions, runs = [], []
    with TestClient(app, raise_server_exceptions=False) as c:
        llm = llmmod.get_llm()
        if llm is None:
            raise SystemExit("no model door: set LLM_API_KEY and LLM_MODEL for --live")
        store = llm.door.store
        sid = pick_student(c)
        names = RUNS[:1] if live else RUNS
        for name in names:
            c.post("/api/admin/reset")  # every run starts from the same state
            if name == "cold":
                store.wipe_cache()
            s = script(c, sid)
            perf.flush()
            ids = {st["request_id"] for st in s.steps if st["request_id"]}
            rows, fbs = door_rows(store, ids)
            runs.append(summarise_run(name, s, rows, fbs))
            sessions.append(s)
        version = c.get(f"/api/students/{sid}/history?limit=1").json()[0]["version"]
        down = None if live else provider_down(c, sid, version)
        timing = dict(perf.STATS)
    routes = route_table(sessions)
    doc = {"started": started, "mode": "live" if live else "fake", "student": sid, "bars_file": "evals/cost_latency/bars.yaml",
           "runs": runs, "routes": routes, "provider_down": down, "timing_writer": timing,
           "bars": judge(runs, routes, down, bars, live)}
    doc["pass"] = all(v["pass"] for v in doc["bars"].values())
    return doc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m evals.cost_latency", description=__doc__.splitlines()[0])
    ap.add_argument("--live", action="store_true",
                    help=f"one cold session against the real provider ({LIVE_CALL_CAP} calls at most); needs LLM_API_KEY")
    ap.add_argument("--out", default=None, help="result file (default evals/out/cost_latency.json, or _live.json)")
    args = ap.parse_args(argv)
    if args.live and not (os.environ.get("LLM_API_KEY") or _env_file_has_key()):
        print("--live needs LLM_API_KEY (environment or prototype/.env); nothing was run.")
        return 2
    doc = run_eval(args.live)
    OUT.mkdir(parents=True, exist_ok=True)
    path = Path(args.out) if args.out else OUT / ("cost_latency_live.json" if args.live else "cost_latency.json")
    path.write_text(json.dumps(doc, indent=2, default=str), encoding="utf-8")
    path.with_suffix(".md").write_text(markdown(doc), encoding="utf-8")
    print(markdown(doc))
    print(f"{'PASS' if doc['pass'] else 'FAIL'}  (results in {path})")
    return 0 if doc["pass"] else 1


def _env_file_has_key() -> bool:
    f = ROOT / "prototype" / ".env"
    return f.exists() and any(line.strip().startswith("LLM_API_KEY=") and line.split("=", 1)[1].strip()
                              for line in f.read_text(encoding="utf-8").splitlines())


def run_suite(**_) -> dict:
    """For evals/suites.py (a hook for the integrator): the fake-mode run as a registered suite. Not in --quick: three
    resets take minutes."""
    import subprocess

    r = subprocess.run([sys.executable, "-m", "evals.cost_latency"], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"})
    tail = (r.stdout.strip().splitlines() or r.stderr.strip().splitlines() or [""])[-1]
    return {"status": "PASS" if r.returncode == 0 else "FAIL", "summary": tail[:200]}
