"""The tech lead's test lab (6.4): one page at /lab to chat as any student and see, for every turn, what the model
was sent, what it thought, what was retrieved, which tools ran, and where text was blocked or let through.

Read-only on the data: it only adds routes that read the call log (schema llm), the tool log and the graph's notes.
Dev use only; like the rest of /api/admin it has no login (the prototype has none).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from fastapi.responses import HTMLResponse

from prototype.api import db

router = APIRouter()
PAGE = Path(__file__).with_name("lab.html")


@router.get("/lab", response_class=HTMLResponse, include_in_schema=False)
def lab_page() -> str:
    return PAGE.read_text(encoding="utf-8")


@router.get("/lab/plan", response_class=HTMLResponse, include_in_schema=False)
def lab_plan_page() -> str:
    """The whole plan for one student on one page: every semester, done and ahead, each course and its topics."""
    return PAGE.with_name("lab_plan.html").read_text(encoding="utf-8")


@router.get("/api/admin/lab/course-topics")
def course_topics(code: str) -> dict:
    """Every topic a course teaches, by name, for the plan page's course rows."""
    from prototype.api.engine import world
    from prototype.api.explain import topic_name

    course = world().kg.courses.get(code)
    tids = list((course.teaches if course else {}).keys())
    with db.cursor() as cur:  # the graph it lives in: a course-data change (case 4) is sent to that graph
        cur.execute("SELECT graph FROM kg_nodes WHERE id = %s AND kind = 'course'", (code,))
        row = cur.fetchone()
    return {"code": code, "graph": row["graph"] if row else None,
            "topics": [{"id": t, "name": topic_name(t)} for t in tids]}


@router.get("/api/admin/lab/last-call")
def last_call() -> dict:
    """The newest call id, so the page can fetch exactly the calls one turn makes (id > this)."""
    with db.cursor() as cur:
        cur.execute("SELECT coalesce(max(id), 0) AS id FROM llm.llm_calls")
        return {"id": int(cur.fetchone()["id"])}


def _json(v: Any) -> Any:
    if isinstance(v, str) and v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            return v
    return v


@router.get("/api/admin/lab/calls")
def calls(after: int = Query(0, ge=0), student_id: str | None = None, limit: int = Query(30, le=200)) -> list[dict]:
    """Every model call after `after`: the full prompt sent (system and user/messages), the reply, the thinking,
    tokens, cost, latency and any error. Calls with no student (embeddings, probes) are included."""
    with db.cursor() as cur:
        cur.execute("""SELECT id, created_at, call_type, model, effort, system, "user", text, thinking, ok, error,
                              error_kind, latency_ms, input_tokens, output_tokens, reasoning_tokens, cost_usd, cached,
                              fake, attempts, student_id, turn_id, thread_id, sections, model_note
                       FROM llm.llm_calls WHERE id > %s AND (%s::text IS NULL OR student_id IS NULL OR student_id = %s)
                       ORDER BY id LIMIT %s""", (after, student_id, student_id, limit))
        rows = [dict(r) for r in cur.fetchall()]
    for r in rows:
        r["sections"] = _json(r["sections"])
        r["user"] = _json(r["user"])
    return rows


@router.get("/api/admin/lab/tools")
def tool_calls(turn_id: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT * FROM p1_tool_calls WHERE turn_id = %s ORDER BY id", (turn_id,))
        return [dict(r) for r in cur.fetchall()]


@router.get("/api/admin/lab/passages")
def passages(ids: str) -> list[dict]:
    """The text of retrieved notes or resources (the reply's cites), first 1,200 characters each."""
    want = [i for i in ids.split(",") if i][:20]
    with db.cursor() as cur:
        cur.execute("""SELECT n.id, n.kind, n.graph, coalesce(k.name, s.name, t.name, n.id) AS name,
                              left(k.note_text, 1200) AS text, s.course_id
                       FROM kg_nodes n LEFT JOIN kg_notes k ON k.id = n.id
                       LEFT JOIN kg_skills s ON s.id = n.id LEFT JOIN kg_topics t ON t.id = n.id
                       WHERE n.id = ANY(%s)""", (want,))
        rows = {r["id"]: dict(r) for r in cur.fetchall()}
    return [rows.get(i, {"id": i, "kind": "?", "text": None}) for i in want]


def _plan_rows(sid: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT version, trigger, plan_json FROM engine.plan_versions WHERE student_id = %s ORDER BY version",
                    (sid,))
        return [dict(r) for r in cur.fetchall()]


def _readable(sid: str, version: int, trigger: str | None, plan: dict) -> dict:
    """One plan version in words: every semester's courses, this week's topics with minutes, the hours."""
    from prototype.api import kg_read
    from prototype.api.engine import world
    from prototype.api.explain import topic_name

    names = kg_read.course_names()
    kg = world().kg
    cname = lambda c: (names.get(c) or {}).get("name") or (kg.courses[c].title if c in kg.courses else c)  # noqa: E731
    wk = plan.get("week") or {}
    blocks = [{"topic": b["micro"], "name": topic_name(b["micro"]),
               "minutes": round(sum(float(i.get("minutes") or 0) for i in b.get("items") or []))}
              for b in wk.get("blocks") or []]
    return {"version": version, "trigger": trigger, "goal": plan.get("goal_id"),
            "semesters": [{"semester": int(s), "courses": [{"code": c, "name": cname(c)} for c in cs]}
                          for s, cs in sorted((plan.get("semesters") or {}).items(), key=lambda x: int(x[0]))],
            "week": {"budget_minutes": wk.get("budget_minutes") or wk.get("budget"), "blocks": blocks,
                     "minutes": sum(b["minutes"] for b in blocks)}}


@router.get("/api/admin/lab/plan")
def plan(student_id: str, version: int | None = None) -> dict:
    """The student's plan at a version (default: the newest), and the list of all versions."""
    rows = _plan_rows(student_id)
    if not rows:
        return {"versions": [], "plan": None}
    row = next((r for r in rows if r["version"] == version), rows[-1])
    return {"versions": [{"version": r["version"], "trigger": r["trigger"]} for r in rows],
            "plan": _readable(student_id, row["version"], row["trigger"], json.loads(row["plan_json"]))}


@router.get("/api/admin/lab/plan-diff")
def plan_diff(student_id: str, a: int, b: int) -> dict:
    """What differs between two plan versions: courses per semester, this week's topics, minutes, goal."""
    rows = {r["version"]: r for r in _plan_rows(student_id)}
    if a not in rows or b not in rows:
        return {"error": "no such version"}
    return diff_readable(*(_readable(student_id, v, rows[v]["trigger"], json.loads(rows[v]["plan_json"]))
                           for v in (a, b)))


def diff_readable(pa: dict, pb: dict) -> dict:
    sems = sorted({s["semester"] for s in pa["semesters"]} | {s["semester"] for s in pb["semesters"]})
    by = lambda p, s: {c["code"]: c["name"] for x in p["semesters"] if x["semester"] == s for c in x["courses"]}  # noqa: E731
    sem_diff = []
    for s in sems:
        ca, cb = by(pa, s), by(pb, s)
        sem_diff.append({"semester": s, "added": [{"code": c, "name": cb[c]} for c in cb if c not in ca],
                         "removed": [{"code": c, "name": ca[c]} for c in ca if c not in cb],
                         "kept": len([c for c in cb if c in ca])})
    wa = {x["topic"]: x for x in pa["week"]["blocks"]}
    wb = {x["topic"]: x for x in pb["week"]["blocks"]}
    return {"a": pa, "b": pb, "goal_changed": pa["goal"] != pb["goal"], "semesters": sem_diff,
            "week": {"added": [wb[t] for t in wb if t not in wa], "removed": [wa[t] for t in wa if t not in wb],
                     "resized": [{"topic": t, "name": wb[t]["name"], "from": wa[t]["minutes"], "to": wb[t]["minutes"]}
                                 for t in wb if t in wa and wa[t]["minutes"] != wb[t]["minutes"]],
                     "minutes": [pa["week"]["minutes"], pb["week"]["minutes"]],
                     "budget_minutes": [pa["week"]["budget_minutes"], pb["week"]["budget_minutes"]]}}


@router.get("/api/admin/lab/goals")
def goals() -> list[dict]:
    from prototype.api import goal_graphs
    from prototype.api.engine import world

    kg = world().kg  # one definition of "mapped", the same as /api/goals
    return [{"id": g.id, "name": g.name, "has_topic_map": goal_graphs.plan_scope(kg, g.id)["mapped"]}
            for g in kg.goals.values()]


class AssessIn(BaseModel):
    student_id: str
    topic: str  # a topic in this week's plan (its assessed items are answered)
    score: float = Field(ge=0, le=100)  # the share of its items answered right
    better: float | None = Field(None, ge=0, le=100)  # case 6: a second, stronger result from the same snapshot
    apply: bool = False  # True: case 5 on the real student; False: throwaway copies only


def _answers(w, sid: str, topic: str, score: float) -> list[dict]:
    """The topic's assessed items in this week's plan, answered right in the given share (first ones first)."""
    from experiments.prototype_1_3.real_run import ACTIVITY_SIGNAL

    plan = w.latest(sid)[1]
    items = [it for b in plan["week"]["blocks"] if b["micro"] == topic for it in b["items"]
             if it["activity"] in ACTIVITY_SIGNAL]
    if not items:
        raise HTTPException(422, f"{topic} has no assessed items in this week's plan: pick a topic from the week")
    right = round(len(items) * score / 100)
    return [{"item": it, "correct": k < right, "attempts": 1, "minutes": float(it["minutes"])}
            for k, it in enumerate(items)]


def _state(w, sid: str, topic: str) -> dict | None:
    from prototype.api import views

    row = next((r for r in views.model(w, sid)["topics"] if r["topic"] == topic), None)
    return {"state": row["state"], "belief": row["progress"]["belief"], "checks": row["progress"]["checks"]} if row else None


def _now(w, sid: str) -> dict:
    v, p = w.latest(sid)
    return _readable(sid, v, None, p)


@router.post("/api/admin/lab/assess")
def assess(body: AssessIn) -> dict:
    """Adobe cases 5 and 6. A score for one topic, answered on throwaway copies made from the same snapshot (the
    student as they are now), so a weak and a stronger result can be compared from one starting point. With
    apply=True the first score is entered for the real student instead (a new plan version if it moves)."""
    from prototype.api.engine import world

    w = world()
    sid = body.student_id
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    base = _now(w, sid)
    out: dict[str, Any] = {"topic": body.topic, "before": {"plan_version": base["version"],
                                                            "skill": _state(w, sid, body.topic)}}
    runs = [("score", body.score)] + ([("better", body.better)] if body.better is not None else [])
    if body.apply:
        r = w.submit_block(sid, body.topic, _answers(w, sid, body.topic, body.score))
        after = _now(w, sid)
        out["score"] = {"score": body.score, "triggers": r.get("triggers"), "invalid": r.get("invalid"),
                        "plan_version": after["version"], "skill": _state(w, sid, body.topic),
                        "diff": diff_readable(base, after)}
        return out
    for name, score in runs:
        cid = w.copy(sid, f"lab{name}")
        try:
            start = _now(w, cid)
            r = w.submit_block(cid, body.topic, _answers(w, cid, body.topic, score))
            after = _now(w, cid)
            out[name] = {"score": score, "triggers": r.get("triggers"), "invalid": r.get("invalid"),
                         "skill": _state(w, cid, body.topic), "diff": diff_readable(start, after)}
        finally:
            w.drop(cid)
    return out


@router.get("/api/admin/lab/students")
def students() -> list[dict]:
    from prototype.api.engine import world

    w = world()
    out = []
    for s in w.student_ids:
        g = (w.raw.get(s) or {}).get("goal")
        out.append({"id": s, "goal": (g.get("statement") or g.get("type")) if isinstance(g, dict) else g})
    return out
