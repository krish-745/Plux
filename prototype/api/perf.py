"""p1.1 V8: what the Professor costs and how fast it answers (PS section 7, Engineering: quality, latency, token cost,
robustness, a sound LLM-versus-code split).

Three parts, one file:
- a middleware that gives every API request an id, a route template and (when the path or body names one) a student
  and a session, hands them to the model door (`modeldoor.door.request_scope`), and afterwards records one timing row
  per request in Postgres (`p1_request_perf`). The write happens on a background thread after the response is made:
  it never blocks a request, a failure is swallowed and counted (`STATS`), and the table is pruned to `MAX_ROWS`.
- `GET /api/admin/cost`: the console's V8 view. Every number carries its count; calls with no price are counted on
  their own and never shown as $0.
- `percentile`/`build_cost`, pure functions that the eval and the tests use directly.

Hooks in hot files (listed in the worker report): `perf.install(app)` in main.py, `perf.SCHEMA` in db.migrate().
"""

from __future__ import annotations

import json
import queue
import re
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request
from starlette.routing import compile_path

from prototype.api import db
from prototype.api.config import ROOT
from prototype.api.modeldoor.door import RequestCtx, request_scope

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_request_perf (
  id bigserial PRIMARY KEY,
  created_at timestamptz NOT NULL DEFAULT now(),
  request_id text NOT NULL,
  route text NOT NULL,              -- the route template, never the path with a student id in it
  method text NOT NULL,
  status int NOT NULL,
  total_ms double precision NOT NULL,
  model_calls int NOT NULL DEFAULT 0,
  real_calls int NOT NULL DEFAULT 0,     -- reached a provider: not cached, not fake
  cached_calls int NOT NULL DEFAULT 0,
  model_ms int NOT NULL DEFAULT 0,       -- time spent waiting on the model (cached calls cost none)
  fallbacks int NOT NULL DEFAULT 0,
  all_cached boolean NOT NULL DEFAULT false,  -- the request made model calls and every one came from the cache
  student_id text,
  session_id text
);
CREATE INDEX IF NOT EXISTS p1_request_perf_route ON p1_request_perf (route, id);
"""

MAX_ROWS = 20000  # the table keeps the newest rows only
PRUNE_EVERY = 200  # inserts between prunes
QUEUE_MAX = 2000
UNTIMED = {"/api/health"}  # the Docker healthcheck hits it every 10 s
ACTIVE_DAYS_PER_WEEK = 4  # the projection's one assumption about students; shown as data, changeable with ?days_per_week=
MAX_PEEK_BYTES = 64 * 1024

STATS = {"queued": 0, "written": 0, "dropped": 0, "failed": 0}  # the timing writer's own health, shown in the view

router = APIRouter(prefix="/api/admin", tags=["admin console"])

_PATH_STUDENT = re.compile(r"^/api/(?:students|sim)/([^/]+)|^/api/admin/journey/([^/]+)")
_q: queue.Queue = queue.Queue(maxsize=QUEUE_MAX)
_thread: threading.Thread | None = None
_thread_lock = threading.Lock()


# ---------------------------------------------------------------- recording

_TEMPLATES: list[tuple[int, Any, set[str], str]] | None = None  # (params, regex, methods, template), built once


def _templates(app) -> list[tuple[int, Any, set[str], str]]:
    """Every route template, from the app's OpenAPI paths (public API). FastAPI 0.13x keeps included routers as
    lazy objects with no `path`, so walking app.router.routes no longer yields templates."""
    global _TEMPLATES
    if _TEMPLATES is None:
        out = []
        for tmpl, ops in app.openapi().get("paths", {}).items():
            regex, _, _ = compile_path(tmpl)
            out.append((tmpl.count("{"), regex, {m.upper() for m in ops}, tmpl))
        _TEMPLATES = sorted(out, key=lambda t: t[0])  # literal segments first: /scenarios/compare before /{id}
    return _TEMPLATES


def template_of(request: Request) -> str:
    """The route template for this request ('/api/students/{sid}/today'), resolved before the handler runs."""
    path, method = request.url.path, request.method.upper()
    try:
        tpls = _templates(request.app)
    except Exception:  # noqa: BLE001 - a broken schema must never break a request
        return "unmatched"
    for _, regex, methods, tmpl in tpls:
        if regex.match(path) and (method in methods or (method == "HEAD" and "GET" in methods)):
            return tmpl
    return "unmatched"


def student_of_path(path: str) -> str | None:
    m = _PATH_STUDENT.match(path)
    return (m.group(1) or m.group(2)) if m else None


async def _peek(request: Request) -> dict:
    """The student and session a small JSON body names (/professor/turn, the hint route), without consuming it."""
    if request.method not in ("POST", "PUT", "PATCH"):
        return {}
    n = request.headers.get("content-length")
    if not n or not n.isdigit() or int(n) > MAX_PEEK_BYTES:
        return {}
    try:
        body = json.loads(await request.body())
    except Exception:  # noqa: BLE001
        return {}
    if not isinstance(body, dict):
        return {}
    out = {}
    if body.get("off_record") is True:  # T154: an off-the-record request is timed, but tied to no student or session
        return {}
    for key, names in (("student", ("student_id", "student")), ("session", ("session_id", "session"))):
        for nm in names:
            if isinstance(body.get(nm), str) and body[nm]:
                out[key] = body[nm][:80]
                break
    return out


async def record_requests(request: Request, call_next):
    """Outermost middleware (install it last). Times the whole request, attributes the model calls inside it."""
    path = request.url.path
    if path in UNTIMED or not path.startswith("/api/"):
        return await call_next(request)
    rid = uuid.uuid4().hex[:12]
    peek = await _peek(request)
    sid = student_of_path(path) or peek.get("student") or request.query_params.get("student_id")
    ctx = RequestCtx(rid, template_of(request), (sid or None) and sid[:80], peek.get("session"))
    started = time.perf_counter()
    status = 500
    try:
        with request_scope(ctx):
            response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-Id"] = rid
        return response
    finally:
        total = (time.perf_counter() - started) * 1000.0
        _enqueue((rid, ctx.route or "unmatched", request.method, status, round(total, 2), ctx.calls, ctx.real,
                  ctx.cached, ctx.model_ms, ctx.fallbacks, bool(ctx.calls and ctx.cached == ctx.calls),
                  ctx.student_id, ctx.session_id))


def _enqueue(row: tuple) -> None:
    _start_writer()
    try:
        _q.put_nowait(row)
        STATS["queued"] += 1
    except queue.Full:
        STATS["dropped"] += 1


def _start_writer() -> None:
    global _thread
    if _thread is not None and _thread.is_alive():
        return
    with _thread_lock:
        if _thread is None or not _thread.is_alive():
            _thread = threading.Thread(target=_writer, name="perf-writer", daemon=True)
            _thread.start()


INSERT = ("INSERT INTO p1_request_perf (request_id, route, method, status, total_ms, model_calls, real_calls, "
          "cached_calls, model_ms, fallbacks, all_cached, student_id, session_id) "
          "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)")


def _writer() -> None:
    conn, since_prune, ready = None, 0, False
    while True:
        row = _q.get()
        try:
            if conn is None or conn.closed or conn.broken:
                conn = db.connect()
                ready = False
            if not ready:
                conn.execute(SCHEMA)  # also created by db.migrate(); this makes the writer work without the hook
                ready = True
            conn.execute(INSERT, row)
            STATS["written"] += 1
            since_prune += 1
            if since_prune >= PRUNE_EVERY:
                since_prune = 0
                conn.execute("DELETE FROM p1_request_perf WHERE id <= (SELECT max(id) FROM p1_request_perf) - %s",
                             (MAX_ROWS,))
        except Exception:  # noqa: BLE001 - timing must never hurt a request, or itself
            STATS["failed"] += 1
            try:
                if conn is not None:
                    conn.close()
            except Exception:  # noqa: BLE001
                pass
            conn = None
        finally:
            _q.task_done()


def flush(timeout: float = 10.0) -> bool:
    """Wait until every queued timing row is written (tests and the eval read right after a request)."""
    end = time.monotonic() + timeout
    while _q.unfinished_tasks and time.monotonic() < end:
        time.sleep(0.01)
    return not _q.unfinished_tasks


def install(app) -> None:
    """The one hook in main.py: the middleware (call it after the other middlewares, so it is outermost) and the view."""
    app.middleware("http")(record_requests)
    app.include_router(router)


# ---------------------------------------------------------------- aggregation (pure)

def percentile(values: list[float], q: float) -> float | None:
    """Nearest-rank percentile; None for an empty list. q in 0..100."""
    if not values:
        return None
    v = sorted(values)
    k = max(1, -(-len(v) * q // 100))  # ceil
    return v[int(min(k, len(v))) - 1]


def _share(n: int, of: int) -> dict:
    return {"n": n, "of": of, "share": round(n / of, 4) if of else None}


def _is_copy(sid: str | None) -> bool:
    return bool(sid) and "~" in sid


def _real(r: dict) -> bool:
    return not r["cached"] and not r["fake"]


def _priced(r: dict) -> bool:
    return _real(r) and bool(r["ok"]) and r["cost_usd"] is not None


def _unpriced(r: dict) -> bool:
    return _real(r) and bool(r["ok"]) and r["cost_usd"] is None


def _sum(rows: list[dict], key: str) -> int:
    """Tokens actually spent: a cache hit is logged with the original call's counts, so cached rows are left out
    (fake rows hold word counts, not provider tokens)."""
    return int(sum(r[key] or 0 for r in rows if not r["cached"]))


def _cost_block(rows: list[dict]) -> dict:
    priced = [r for r in rows if _priced(r)]
    return {"cost_usd": round(sum(r["cost_usd"] for r in priced), 6), "priced_calls": len(priced),
            "unpriced_calls": sum(1 for r in rows if _unpriced(r))}


def by_call_type(rows: list[dict], fallbacks: list[dict]) -> list[dict]:
    types = sorted({r["call_type"] for r in rows})
    out = []
    for t in types:
        rs = [r for r in rows if r["call_type"] == t]
        real = [r for r in rs if _real(r)]
        lat = [r["latency_ms"] for r in real if r["ok"]]
        fb = [f for f in fallbacks if f["call_type"] == t]
        errors = sum(1 for r in rs if not r["ok"])
        out.append({
            "call_type": t, "calls": len(rs), "real": len(real), "cached": sum(1 for r in rs if r["cached"]),
            "fake": sum(1 for r in rs if r["fake"] and not r["cached"]),
            "models": sorted({r["model"] for r in rs}),
            "errors": _share(errors, len(rs)), "fallbacks": _share(len(fb), len(rs)),
            "latency_ms": {"n": len(lat), "p50": percentile(lat, 50), "p95": percentile(lat, 95)},
            "tokens": {"in": _sum(rs, "input_tokens"), "out": _sum(rs, "output_tokens"),
                       "reasoning": _sum(rs, "reasoning_tokens")},
            **_cost_block(rs),
            "model_notes": sum(1 for r in rs if r.get("model_note")),
        })
    return out


def by_route(perf: list[dict]) -> list[dict]:
    out = []
    for key in sorted({(p["method"], p["route"]) for p in perf}):
        ps = [p for p in perf if (p["method"], p["route"]) == key]
        ms = [p["total_ms"] for p in ps]
        zero = sum(1 for p in ps if p["model_calls"] == 0)
        total_ms = sum(ms)
        out.append({
            "method": key[0], "route": key[1], "requests": len(ps),
            "p50_ms": percentile(ms, 50), "p95_ms": percentile(ms, 95),
            "no_model": _share(zero, len(ps)),
            "model_ms_share": {"model_ms": sum(p["model_ms"] for p in ps), "total_ms": round(total_ms, 1),
                               "share": round(sum(p["model_ms"] for p in ps) / total_ms, 4) if total_ms else None},
            "server_errors": sum(1 for p in ps if p["status"] >= 500),
            "all_cached": sum(1 for p in ps if p["all_cached"]),
        })
    out.sort(key=lambda r: -(r["p95_ms"] or 0))
    return out


def _owners(rows: list[dict], key) -> list[dict]:
    groups: dict[Any, list[dict]] = {}
    for r in rows:
        groups.setdefault(key(r), []).append(r)
    out = []
    for k, rs in groups.items():
        out.append({"key": k, "calls": len(rs), "real": sum(1 for r in rs if _real(r)),
                    "cached": sum(1 for r in rs if r["cached"]), **_cost_block(rs),
                    "tokens": {"in": _sum(rs, "input_tokens"), "out": _sum(rs, "output_tokens"),
                               "reasoning": _sum(rs, "reasoning_tokens")}})
    out.sort(key=lambda g: (-g["cost_usd"], -g["calls"], str(g["key"])))
    return out


def projection(rows: list[dict], days_per_week: int) -> dict:
    """Cost per active student per week = (real cost per student-day seen) x (days a student is active per week).
    A student-day is one student on one UTC date with at least one real call. Both inputs are shown."""
    real = [r for r in rows if _real(r) and r["student_id"] and not _is_copy(r["student_id"])]
    days = {(r["student_id"], r["created_at"][:10]) for r in real}
    priced = [r for r in real if _priced(r)]
    unpriced = sum(1 for r in real if _unpriced(r))
    cost = sum(r["cost_usd"] for r in priced)
    per_day = cost / len(days) if days and priced else None
    out = {
        "usd_per_active_student_per_week": round(per_day * days_per_week, 6) if per_day is not None else None,
        "complete": unpriced == 0 and per_day is not None,
        "assumptions": {"active_days_per_week": days_per_week, "student_days_seen": len(days),
                        "students_seen": len({s for s, _ in days}), "real_calls_seen": len(real),
                        "priced_calls": len(priced), "unpriced_calls": unpriced, "cost_seen_usd": round(cost, 6),
                        "usd_per_student_day": round(per_day, 6) if per_day is not None else None,
                        "real_calls_per_student_day": round(len(real) / len(days), 2) if days else None,
                        "counts": "real calls only: cached and fake calls cost nothing and are left out"},
    }
    if per_day is None:
        out["why_none"] = ("no real, priced model call by a student yet" if not unpriced
                           else "every real call so far has no price in LiteLLM's list")
    elif unpriced:
        out["note"] = f"{unpriced} real call(s) have no price, so this is a lower bound"
    return out


def side_questions(turns: list[dict]) -> dict:
    asked = len(turns)
    declined = answered = model = template = fell_back = 0
    for t in turns:
        reply = t.get("reply") or {}
        if t.get("intent") == "outside_kb":  # no topic in the student's graphs: said so, no guess
            declined += 1
            continue
        if isinstance(reply, str):
            try:
                reply = json.loads(reply)
            except ValueError:
                reply = {}
        detail = reply.get("detail") or {}
        if detail.get("declined"):
            declined += 1
        elif reply.get("cites"):
            answered += 1
        model += int(t.get("source") == "llm")
        template += int(t.get("source") == "template")
        fell_back += int(bool(detail.get("fallback") or detail.get("rejected")))
    return {"asked": asked, "answered_with_source": answered, "declined": declined, "from_model": model,
            "template": template, "fell_back": fell_back}


def latest_e6(out_dir: Path | None = None) -> dict | None:
    """The newest E6 side-question result file in evals/out, summarised (it may be missing in a slim image)."""
    d = out_dir or ROOT / "evals" / "out"
    files = [p for p in d.glob("side_questions*.json")] if d.exists() else []
    if not files:
        return None
    p = max(files, key=lambda f: f.stat().st_mtime)
    try:
        j = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return {"file": p.name, "started": j.get("started"), "mode": j.get("mode"), "summary": j.get("summary"),
            "gates": j.get("gates"), "calls": (j.get("door") or {}).get("calls")}


def build_cost(rows: list[dict], fallbacks: list[dict], perf: list[dict], turns: list[dict], cap: dict,
               e6: dict | None, stats: dict, days_per_week: int = ACTIVE_DAYS_PER_WEEK,
               tags: dict[str, str] | None = None) -> dict:
    """The whole view from plain rows, so the eval and the tests can call it without a server."""
    tags = tags or {}
    copies = [r for r in rows if _is_copy(r["student_id"])]
    rows_main = [r for r in rows if not _is_copy(r["student_id"])]
    fb_main = [f for f in fallbacks if not _is_copy(f.get("student_id"))]
    perf_main = [p for p in perf if not _is_copy(p.get("student_id"))]
    real = [r for r in rows_main if _real(r)]
    cost = _cost_block(rows_main)
    n_perf = len(perf_main)
    zero = sum(1 for p in perf_main if p["model_calls"] == 0)
    students = [{"student": g["key"], "tag": tags.get(g["key"], "Session"),
                 "sessions": len({r["session_id"] for r in rows_main if r["student_id"] == g["key"] and r["session_id"]}),
                 **{k: v for k, v in g.items() if k != "key"}}
                for g in _owners([r for r in rows_main if r["student_id"]], lambda r: r["student_id"])][:50]
    sessions = [{"student": g["key"][0], "session": g["key"][1], **{k: v for k, v in g.items() if k != "key"}}
                for g in _owners([r for r in rows_main if r["student_id"] and r["session_id"]],
                                 lambda r: (r["student_id"], r["session_id"]))][:30]
    proj = projection(rows_main, days_per_week)
    cost_txt = (f"${cost['cost_usd']:.4f} across {cost['priced_calls']} priced real call(s)"
                + (f"; {cost['unpriced_calls']} real call(s) have no price and are not in that figure"
                   if cost["unpriced_calls"] else ""))
    line = (f"{len(rows_main)} model call(s): {len(real)} real, {sum(1 for r in rows_main if r['cached'])} cached, "
            f"{sum(1 for r in rows_main if r['fake'] and not r['cached'])} fake; {cost_txt}. "
            + (f"{round(100 * zero / n_perf)}% of {n_perf} timed requests used no model at all."
               if n_perf else "No timed requests yet."))
    return {
        "title": "Is the Professor answering well, and at what cost?", "line": line, "tag": "Session",
        "calls": {"count": len(rows_main), "real": len(real), "cached": sum(1 for r in rows_main if r["cached"]),
                  "fake": sum(1 for r in rows_main if r["fake"] and not r["cached"]),
                  "errors": _share(sum(1 for r in rows_main if not r["ok"]), len(rows_main)), **cost},
        "by_call_type": by_call_type(rows_main, fb_main),
        "by_route": by_route(perf_main),
        "requests": {"count": n_perf, "no_model": _share(zero, n_perf),
                     "timing_writer": dict(stats), "kept_rows_max": MAX_ROWS},
        "by_student": students,
        "by_session": sessions,
        "no_student": {"calls": sum(1 for r in rows_main if not r["student_id"]),
                       **_cost_block([r for r in rows_main if not r["student_id"]])},
        "simulation_copies": {"calls": len(copies), **_cost_block(copies),
                              "note": "calls made for a throwaway copy (id with ~); counted here, not under a student"},
        "projection": proj,
        "context_sections": context_sections(rows_main),
        "cap": cap,
        "quality": {
            "side_questions": side_questions(turns),
            "fallbacks": {"count": len(fb_main),
                          "by_reason": [{"call_type": k[0], "reason": k[1], "count": c} for k, c in
                                        sorted(_count((f["call_type"], f["reason"]) for f in fb_main).items())]},
            "e6": e6,
        },
        "empty": None if rows_main or n_perf else
        "No model calls or timed requests yet. Open a student's plan or ask the Professor something, then come back.",
    }


def context_sections(rows: list[dict]) -> list[dict]:
    """Part 2 §2.5: how much context each conversation call gets. Median estimated tokens per section, per call
    type, and the prompt tokens the provider served from its cache. This is the table the README quotes."""
    groups: dict[str, list[dict]] = {}
    for r in rows:
        raw = r.get("sections")
        if not raw:
            continue
        try:
            sec = json.loads(raw) if isinstance(raw, str) else dict(raw)
        except (TypeError, ValueError):
            continue
        groups.setdefault(r["call_type"], []).append({**r, "_sec": sec})
    out = []
    for ct, rs in sorted(groups.items()):
        names = sorted({k for r in rs for k in r["_sec"]})
        med = {k: percentile([float(r["_sec"].get(k, 0)) for r in rs], 50) for k in names}
        cached = [r.get("cache_read_tokens") for r in rs if r.get("cache_read_tokens") is not None]
        prompt = [r.get("input_tokens") for r in rs if r.get("input_tokens")]
        out.append({"call_type": ct, "calls": len(rs), "median_tokens_by_section": med,
                    "median_total": percentile([float(sum(r["_sec"].values())) for r in rs], 50),
                    "cache_read_tokens": sum(cached) if cached else None,
                    "prompt_tokens": sum(prompt) if prompt else None})
    return out


def _count(items) -> dict:
    out: dict = {}
    for i in items:
        out[i] = out.get(i, 0) + 1
    return out


# ---------------------------------------------------------------- the route

def _perf_rows() -> list[dict]:
    flush(2.0)
    with db.cursor() as cur:
        cur.execute("SELECT request_id, route, method, status, total_ms, model_calls, real_calls, cached_calls, "
                    "model_ms, fallbacks, all_cached, student_id, session_id FROM p1_request_perf ORDER BY id")
        return [dict(r) for r in cur.fetchall()]


def _turn_rows() -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT intent, source, reply FROM p1_turns WHERE role='professor' AND intent IN ('side_question','outside_kb') "
                    "AND student_id NOT LIKE '%%~%%'")
        return [dict(r) for r in cur.fetchall()]


def _tags(student_ids: set[str]) -> dict[str, str]:
    try:  # the console's own tagging (Simulated / Onboarded / Session); the view still works without it
        from prototype.api import admin
        from prototype.api.engine import world

        w, tagged = world(), admin._tagged_sessions()
        return {s: admin.tag_for(w, s, tagged) for s in student_ids if s in w.student_ids}
    except Exception:  # noqa: BLE001
        return {}


@router.get("/cost")
def cost(days_per_week: int = ACTIVE_DAYS_PER_WEEK) -> dict:
    """V8. What the model costs, how long things take, how often a template stood in, and the side-question outcomes."""
    from prototype.api.llm import get_llm

    days_per_week = min(max(days_per_week, 1), 7)
    llm = get_llm()
    if llm is None:  # no model and no fake: there are no calls, only request timings
        rows, fbs = [], []
        cap = {"daily_cap": None, "real_calls_today": 0, "left": None, "model": None}
    else:
        store = llm.door.store
        rows, fbs = store.report_rows(), store.fallback_rows()
        used = store.real_calls_today()
        cap = {"daily_cap": llm.ds.llm_daily_cap, "real_calls_today": used,
               "left": max(llm.ds.llm_daily_cap - used, 0), "model": llm.ds.llm_model or None,
               "model_by_call": llm.ds.llm_model_by_call}
    out = build_cost(rows, fbs, _perf_rows(), _turn_rows(), cap, latest_e6(), STATS, days_per_week,
                     _tags({r["student_id"] for r in rows if r["student_id"]}))
    return out
