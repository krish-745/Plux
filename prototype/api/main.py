"""Prototype 1 HTTP API (PrototypePlan_v1 section 4.2). Run: uvicorn prototype.api.main:app --port 8000

No route here waits on a model except /explanation, /hint (rung 1) and /professor/turn. Home, the plan and
answering a block are pure code (NFR-01).
"""

from __future__ import annotations

import os
import threading
import time
import uuid
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import tracing
from experiments.prototype_1 import settings as engine_settings
from experiments.prototype_1.macro import PlanningTimeout, RulesInfeasible
from experiments.prototype_1.orchestrator import PlanInvalid
from prototype.api import (
    config,  # noqa: F401  (pins LiteLLM's local price map before anything imports litellm)
    admin,
    admin_edit,
    digest,
    behaviour,
    db,
    explain,
    gate_mock,
    grading,
    kg_read,
    livesim,
    onboarding,
    outside,
    progress,
    mock,
    perf,
    feedback,
    flags,
    professor,
    quant_mock,
    reasons,
    retrieve,
    strength,
    timemachine,
    views,
)
from prototype.api.engine import world
from prototype.api.ground import router as ground_router
from prototype.api.engine2 import events_v2, levels_router, levers_router, loop_router
from prototype.api.engine2.router import router as engine2_router
from prototype.api.llm import get_llm, preflight


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.ensure_ready()
    kg_read.preload()
    world()
    admin_edit.sync(world(), force=True)  # C1: re-apply retired questions and pick up Adminer edits made while down
    threading.Thread(target=preflight, daemon=True).start()  # the status page shows it; nothing waits on it
    threading.Thread(target=retrieve.embed_on_start, daemon=True).start()  # vectors seed + missing rows; search is word-only until then
    yield
    tracing.flush()


app = FastAPI(title="Funda prototype 1.1", lifespan=lifespan)
app.include_router(onboarding.router)
app.include_router(outside.router)
app.include_router(behaviour.router)  # p1.1 C2
app.include_router(strength.router)  # B3 S2
app.include_router(feedback.router)  # B3 S5
app.include_router(flags.router)  # B3 S6 (the flag route moved here)
app.include_router(admin.router)  # p1.1 C1: the /admin console
app.include_router(ground_router)  # T051 (tech-1): /api/ground for the eval lab; the agent calls kb.ground in-process
app.include_router(timemachine.router)  # p1.1 D1: /api/admin/time
app.include_router(livesim.router)  # live journey: simulated weeks on the real student
app.include_router(gate_mock.router)  # R-368: opt-in GATE draft session
app.include_router(quant_mock.router)  # R-363: compound Quant practice test
app.include_router(levels_router.router)  # R-024 levels, R-031 evidence view
app.include_router(loop_router.router)  # R-020 rapid fire, R-022 fit band
app.include_router(digest.router)  # p1.1 C1: admin summaries, worded by a cheap model, checked by code
app.include_router(engine2_router)  # T052: read-only shadow routes
app.include_router(levers_router.router)  # T056: the Adobe-case levers and the blocked answer

MAX_BODY_BYTES = 256 * 1024  # the largest real body is a block of answers, a few KB


UNTRACED = {"/api/health"}  # the Docker healthcheck hits it every 10 s


@app.middleware("http")
async def trace_requests(request: Request, call_next):
    """One Langfuse trace per API request when tracing is on (D015); the model calls inside nest under it as
    generations (app/llm/client.py). Route template, method, status and latency only: never bodies, query
    strings, headers, cookies or the student id in the path."""
    if request.url.path in UNTRACED or not tracing.status()[0]:
        return await call_next(request)
    start = time.perf_counter()
    with tracing.observe(f"{request.method} request", as_type="span") as obs:
        response = await call_next(request)
        route = getattr(request.scope.get("route"), "path", None) or "unmatched"
        tracing.update(obs, name=f"{request.method} {route}", output={"status": response.status_code},
                       metadata={"app": "prototype_1", "route": route, "method": request.method,
                                 "status": response.status_code,
                                 "latency_ms": round((time.perf_counter() - start) * 1000, 1)},
                       level="ERROR" if response.status_code >= 500 else None)
    return response


@app.middleware("http")
async def body_limit(request: Request, call_next):
    n = request.headers.get("content-length")
    if n is not None and (not n.isdigit() or int(n) > MAX_BODY_BYTES):
        return JSONResponse({"detail": "request body too large"}, status_code=413)
    return await call_next(request)


perf.install(app)  # p1.1 V8: request timing and attribution (outermost middleware) and GET /api/admin/cost


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    """422 without echoing the input back: an echoed NaN can't be written as JSON and turned the 422 into a 500."""
    errs = [{k: v for k, v in e.items() if k in ("type", "loc", "msg")} for e in exc.errors()]
    return JSONResponse({"detail": errs}, status_code=422)


@app.exception_handler(Exception)
async def during_reset(request: Request, exc: Exception):
    """A read that lands while an admin reset wipes the store fails half-way; say so instead of a bare 500."""
    if world().resetting:
        return JSONResponse({"detail": "the prototype is resetting; try again in a moment"}, status_code=503)
    raise exc


def _sid(sid: str) -> str:
    if sid not in world().student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return sid


# ---------------- students and plans ----------------

@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/students")
def students() -> list[dict]:
    w = world()
    return [{**views.student_card(w, s), "readiness": views.readiness(w, s)} for s in w.student_ids]


@app.get("/api/students/{sid}/today")
def today(sid: str, minutes: int = Query(30, ge=5, le=600)) -> dict:
    return views.today(world(), _sid(sid), minutes)


@app.get("/api/students/{sid}/plan/semester")
def plan_semester(sid: str) -> dict:
    return views.semester(world(), _sid(sid))


@app.get("/api/students/{sid}/plan/past")
def plan_past(sid: str) -> dict:
    """Finished weeks with each task's outcome (done, failed, missed), newest first."""
    return {"weeks": livesim.past_weeks(_sid(sid))}


@app.get("/api/students/{sid}/plan/week")
def plan_week(sid: str) -> dict:
    w = world()
    out = views.week(w, _sid(sid))
    done = views.answered_this_week(w, sid)
    for b in out["blocks"]:
        for it in b["items"]:
            it["done"] = views.is_done(it["id"], done)
        b["done"] = all(i["done"] for i in b["items"] if i["activity"] in views.ASSESSED) and b["assessed"] > 0
    return out


@app.get("/api/students/{sid}/history")
def plan_history(sid: str, limit: int = Query(50, ge=1, le=500)) -> list[dict]:
    """The newest versions (50 by default), newest first, each as a change card. Only the newest few get the
    model's words on demand."""
    return views.change_cards(world(), _sid(sid), limit)


@app.get("/api/students/{sid}/model")
def student_model(sid: str) -> dict:
    w = world()
    return {**views.model(w, _sid(sid)), "evidence": views.evidence(w, sid), "memory": professor.memories(sid)}


@app.get("/api/students/{sid}/changes/{version}")
def change(sid: str, version: int) -> dict:
    c = views.change_card(world(), _sid(sid), version)
    if c is None:
        raise HTTPException(404, "no such version")
    return c


@app.get("/api/students/{sid}/changes/{version}/explanation")
def explanation(sid: str, version: int) -> dict:
    """The model's words for a change, made once and cached. The template is already on screen meanwhile."""
    if views.change_card(world(), _sid(sid), version) is None:
        raise HTTPException(404, "no such version")
    return explain.explain(sid, version)


# ---------------- practice ----------------

@app.get("/api/students/{sid}/blocks/{topic}")
def block(sid: str, topic: str) -> dict:
    w = world()
    wk = views.week(w, _sid(sid))
    b = next((b for b in wk["blocks"] if b["topic"] == topic), None)
    if b is None:
        raise HTTPException(404, "that topic isn't in this week's plan")
    done = views.answered_this_week(w, sid)
    qs, seen = [], set()
    for it in b["items"]:
        if it["activity"] not in views.ASSESSED:
            continue
        pub = kg_read.item_public(it["id"])
        if pub and pub["question_id"] not in seen:  # one question once, even when two items wrap it
            seen.add(pub["question_id"])
            qs.append({**pub, "minutes": it["minutes"], "done": views.is_done(it["id"], done)})
    return {**{k: b[k] for k in ("topic", "topic_name", "support", "reason_words", "minutes", "recommended")},
            "questions": qs}


@app.get("/api/topics/{skill_id}/past-papers")  # A3 hook (L8): a topic page's "Past papers on this topic"
def past_papers(skill_id: str, student_id: str | None = None, limit: int = Query(6, ge=1, le=20)) -> dict:
    """Past-paper, tutorial and assignment questions on a topic, each with its exam and year as a Source."""
    from prototype.api import retrieve

    graphs = retrieve.graphs_for(world().profile(_sid(student_id))) if student_id else []
    own = retrieve.skill_graph(skill_id)
    if own is None:
        raise HTTPException(404, "no such topic")
    if own not in {v for g in graphs for v in retrieve.visible(g)}:
        graphs = [own]  # no student, or a topic outside their graphs: read it from the graph it lives in
    qs = retrieve.past_questions(graphs, skill_id, limit)
    return {"topic": skill_id, "topic_name": explain.topic_name(skill_id), "questions": [
        {"item_id": q["id"], "question_id": q["id"], "format": q["format"], "text": q["text"], "difficulty": q["difficulty"],
         "source": q["source"], "sources": q["sources"]} for q in qs]}


class Answer(BaseModel):
    item_id: str
    response: int | list[int] | str | None = None
    seconds: float = Field(0, ge=0)
    hints: int = Field(0, ge=0, le=3)
    session: str | None = None  # p1.1 C2: web session id
    shown: bool = False  # "Just show me": no evidence for this item (decision F)
    confidence: Literal[1, 2, 3] | None = None  # R-031: 1 not sure .. 3 sure; None = not asked (v2 contracts, 3.3)


class BlockAnswers(BaseModel):
    answers: list[Answer] = Field(max_length=200)  # a block holds a few dozen items at most; capped again below


@app.post("/api/students/{sid}/blocks/{topic}/answers")
def submit(sid: str, topic: str, body: BlockAnswers) -> dict:
    """Grade on the server, turn graded answers into evidence, one re-plan for the block (D017 replan: block)."""
    w = world()
    _sid(sid)
    _, plan = w.latest(sid)
    items = {it["id"]: it for b in plan["week"]["blocks"] if b["micro"] == topic for it in b["items"]}
    if not items:
        raise HTTPException(409, "this block is no longer in the plan; reload the week")
    if len(body.answers) > len(items):
        raise HTTPException(422, f"this block has {len(items)} items; got {len(body.answers)} answers")
    results, graded = [], []
    shown_before = views.shown_this_week(w, sid)
    last_event = w._event_id  # PTS: the finish screen shows what this block earned (events after this id)
    held_now = flags.held_questions(sid)  # S6: flagged generated questions
    moved_before = strength.snapshot(w, sid, topic)  # S4
    proven_before = views.proven_set(w, sid)
    seen_q: set[str] = set()
    for a in body.answers:
        it = items.get(a.item_id)
        if it is None:
            raise HTTPException(400, f"{a.item_id} isn't in this block")
        qid = kg_read.question_id(a.item_id)
        # one answer per question per submit: a repeated item (or two items wrapping one question) is evidence once
        if qid in seen_q:
            continue
        seen_q.add(qid)
        if a.shown:  # remembered on the server, so a reload can't turn a revealed answer into evidence
            with db.cursor() as cur:
                cur.execute("INSERT INTO p1_shown (student_id, question_id, day) VALUES (%s,%s,%s) "
                            "ON CONFLICT DO NOTHING", (sid, qid, w.clock(sid)))
        was_shown = a.shown or qid in shown_before
        k = kg_read.key_for(qid)
        correct = None if (k is None or was_shown) else grading.grade(k[0], a.response)
        behaviour.record(sid, "answer_given", a.session, item=a.item_id, correct=correct, seconds=a.seconds, attempts=1, hints=a.hints, dont_know=False, shown=was_shown)  # p1.1 C2
        events_v2.record_answer(sid, a, topic=topic, question_id=qid, correct=correct)  # R-030, never raises
        results.append({"item_id": a.item_id, "correct": correct, "shown": was_shown, "held": qid in held_now,
                        **kg_read.item_reveal(a.item_id)})
        if correct is not None:
            graded.append({"item": it, "correct": correct, "attempts": 1 + a.hints,
                           "minutes": round(a.seconds / 60.0, 2)})
    out = w.submit_block(sid, topic, graded)
    try:
        # T052: the shadow run goes to a one-worker queue, off the request path. ENGINE2_SHADOW=0 turns it off.
        if os.environ.get("ENGINE2_SHADOW", "1") != "0":
            from prototype.api.engine2 import shadow

            shadow.record_submit_async(w, sid, topic, graded, body.answers, last_event, held_now)
    except Exception:
        import logging

        logging.getLogger(__name__).warning("Engine v2 shadow submit failed", exc_info=True)
    card = views.change_card(w, sid, out["version"]) if out.get("changed") else None
    n_held = sum(1 for r in results if r["held"] and r["correct"] is not None)
    return {"results": results, "recorded": len(graded) - n_held, "changed": out.get("changed", False),
            "version": out["version"], "triggers": [reasons.slug(t) for t in out.get("triggers", [])],
            "invalid": out.get("invalid"), "change": card,
            "moved": strength.moved(topic, moved_before, strength.snapshot(w, sid, topic), n_held) if graded else None,
            "progress": progress.compute(w, sid, since_event=last_event),
            "proven_now": [{"id": t, "name": explain.topic_name(t)} for t in sorted(views.proven_set(w, sid) - proven_before)]}


class HintReq(BaseModel):
    rung: int = Field(1, ge=1, le=3)
    student_id: str | None = None  # p1.1 C2
    session: str | None = None


HINT_SYSTEM = (
    "You give a student one short nudge (one or two sentences) toward solving a practice question, without giving "
    "the answer, the correct option letter, or the final number. Ask a guiding question or point at the idea to use."
)


@app.post("/api/items/{item_id}/hint")
def hint(item_id: str, body: HintReq) -> dict:
    """Rungs 1 and 2: the stored hints (R-034). Rung 3: the stored solution. Only a question with no stored hint falls
    back to a model nudge (model-written questions, leak-checked, decision E) or to the first solution steps."""
    pub = kg_read.item_public(item_id)
    if pub is None:
        raise HTTPException(404, "no such question")
    behaviour.record(body.student_id, "hint_given", body.session, item=item_id, rung=body.rung)  # p1.1 C2
    steps = kg_read.solution_steps(item_id)
    if stored := kg_read.stored_hint(item_id, body.rung):
        return {"rung": body.rung, "text": stored, "source": "stored"}
    if body.rung == 1:
        llm = get_llm()
        if llm and pub["source"] == "derived":
            try:
                import json as _json

                text = llm.text("hint", system=HINT_SYSTEM,
                                user=_json.dumps({"question": pub["text"], "options": pub["options"]})).strip()
                if text and not professor.leak(text, item_id) and not grading.re.search(r"\b[A-H]\b\)?\s*is", text):
                    return {"rung": 1, "text": text, "source": "llm"}
                llm.note_fallback("hint", "leak" if text else "empty")
            except Exception as e:  # noqa: BLE001
                llm.note_fallback("hint", type(e).__name__)
        first = steps[0] if steps else "Re-read the question and name the idea it's testing."
        return {"rung": 1, "text": f"Start here: {first}", "source": "stored"}
    if body.rung == 2:
        return {"rung": 2, "text": " ".join(steps[:2]) or "Work it one step at a time.", "source": "stored"}
    return {"rung": 3, "text": " ".join(steps) or "No worked solution is stored for this one.", "source": "stored"}


# ---------------- commands ----------------

class Code(BaseModel):
    code: str
    reason: str | None = None


@app.post("/api/students/{sid}/reject-course")
def reject_course(sid: str, body: Code) -> dict:
    if body.code not in world().kg.courses:
        raise HTTPException(404, f"unknown course {body.code!r}")
    try:
        out = world().command(_sid(sid), "reject_course", body.code)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    return {**reasons.scrub(out), "change": views.change_card(world(), sid, out["version"]) if out.get("changed") else None}


class GoalReq(BaseModel):
    goal_id: str


@app.post("/api/students/{sid}/goal", response_model=dict)
def change_goal(sid: str, body: GoalReq) -> dict | JSONResponse:
    try:
        out = world().command(_sid(sid), "change_goal", body.goal_id)
    except KeyError as e:
        raise HTTPException(422, f"unknown goal {e}") from e
    except (RulesInfeasible, PlanningTimeout) as error:
        return levers_router.planning_blocked(error)
    except PlanInvalid:
        blocked = levers_router.blocked_answer("plan_invalid", "The proposed plan failed verification.", None)
        return JSONResponse(blocked, status_code=409)
    return {**reasons.scrub(out), "change": views.change_card(world(), sid, out["version"]) if out.get("changed") else None}


@app.get("/api/students/{sid}/options")
def options(sid: str) -> dict:
    out = world().options(_sid(sid))
    return {t: {**o, "name": explain.topic_name(t)} for t, o in out.items()}


class Choice(BaseModel):
    choice: str
    topic: str | None = None


@app.post("/api/students/{sid}/options/choose")
def choose(sid: str, body: Choice) -> dict:
    try:
        out = world().command(_sid(sid), "choose_option", body.choice, body.topic)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    return {**reasons.scrub(out), "change": views.change_card(world(), sid, out["version"]) if out.get("changed") else None}


@app.post("/api/students/{sid}/profile")
def profile_update(sid: str, body: onboarding.ProfileUpdate) -> dict:
    """Stage B of onboarding: grades for passed courses and limits, asked later from the Plan tab."""
    w = world()
    out = onboarding.profile_update(w, _sid(sid), body)
    return {**reasons.scrub(out), "change": views.change_card(w, sid, out["version"]) if out.get("changed") else None}


@app.get("/api/goals")
def goals() -> list[dict]:
    kg = world().kg  # a goal is mapped when the graph gives it topics to check or outside steps to take
    return [{"id": g.id, "name": g.name, "mapped": bool(g.targets or kg.ext_goal_targets.get(g.id))}
            for g in kg.goals.values()]


@app.get("/api/students/{sid}/mock")
def mock_test(sid: str) -> dict:
    """PS 2.4: a timed mock test across this week's topics (mock.py)."""
    w = world()
    return mock.build(w, _sid(sid))


class MockAnswers(BaseModel):
    answers: list[Answer] = Field(max_length=mock.SIZE)
    seconds: float = Field(0, ge=0)  # the whole test, as the client timed it


@app.post("/api/students/{sid}/mock/answers")
def mock_submit(sid: str, body: MockAnswers) -> dict:
    """Grade the mock on the server; exam-strength evidence; one re-plan. Readiness before and after is returned."""
    w = world()
    _sid(sid)
    wk = views.week(w, sid)
    topic_of = {it["id"]: (b["topic"], it) for b in wk["blocks"] for it in b["items"]}
    served = mock.build(w, sid)
    if not served["ready"]:
        raise HTTPException(409, served["why"])
    allowed = {q["item_id"] for q in served["questions"]}  # only what the test showed: no exam weight for other items
    before = views.readiness(w, sid)
    proven_before = views.proven_set(w, sid)
    last_event = w._event_id
    graded, results, seen = [], [], set()
    for a in body.answers:
        if a.item_id not in allowed or a.item_id not in topic_of:
            raise HTTPException(400, f"{a.item_id} isn't part of this mock test")
        qid = kg_read.question_id(a.item_id)
        k = kg_read.key_for(qid)
        if qid in seen or k is None or a.response is None or a.response == "" or a.response == []:
            continue  # unanswered: no evidence either way (like "Just show me")
        correct = grading.grade(k[0], a.response)
        if correct is None:
            continue  # the server can't grade it for certain: no exam evidence either way
        seen.add(qid)
        topic, it = topic_of[a.item_id]
        if not a.shown:
            graded.append({"micro": topic, "item": it, "correct": correct, "attempts": 1 + a.hints,
                           "minutes": round(a.seconds / 60.0, 2)})
        events_v2.record_answer(sid, a, topic=topic, question_id=qid, correct=correct, modality="mock")  # R-030
        results.append({"item_id": a.item_id, "topic": topic, "topic_name": explain.topic_name(topic),
                        "correct": correct, **kg_read.item_reveal(a.item_id)})
    within = body.seconds <= mock.MINUTES * 60 + 30
    out = w.submit_mock(sid, graded, exam=within)  # over time: ordinary practice weight
    right = sum(1 for r in results if r["correct"])
    return {"results": results, "right": right, "of": len(results), "minutes": round(body.seconds / 60.0, 1),
            "within_time": within, "skipped": len(body.answers) - len(results), "before": before, "after": views.readiness(w, sid),
            "change": views.change_card(w, sid, out["version"]) if out.get("changed") else None,
            "progress": progress.compute(w, sid, since_event=last_event),
            "proven_now": [{"id": t, "name": explain.topic_name(t)} for t in sorted(views.proven_set(w, sid) - proven_before)]}


class OutsideTick(BaseModel):
    done: bool = True


@app.get("/api/students/{sid}/progress")
def student_progress(sid: str) -> dict:
    w = world()
    return progress.compute(w, _sid(sid))


@app.post("/api/students/{sid}/outside/{skill}")
def outside_tick(sid: str, skill: str, body: OutsideTick) -> dict:
    """OUT-03: "I did this" on an outside step. Weak evidence ("you said so"), kept beside the engine, never in it."""
    w = world()
    with w.lock:
        outside.offered_graph(w, sid, skill)
        progress.set_outside(sid, skill, body.done, w.clock(sid))
    return {"skill": skill, "done": body.done}


# ---------------- the Professor ----------------

class TurnReq(BaseModel):
    student_id: str
    text: str
    session_id: str | None = None
    screen: str | None = None
    topic: str | None = None
    item_id: str | None = None


@app.post("/api/professor/turn")
def professor_turn(body: TurnReq) -> dict:
    w = world()
    return professor.turn(w, _sid(body.student_id), body.text, body.session_id or uuid.uuid4().hex[:12],
                          body.screen, body.topic, body.item_id)


@app.get("/api/students/{sid}/conversation")
def conversation(sid: str) -> list[dict]:
    return professor.history(_sid(sid))


@app.delete("/api/students/{sid}/memory/{memory_id}")
def forget(sid: str, memory_id: int) -> dict:
    professor.forget(_sid(sid), memory_id)
    return {"ok": True}


# ---------------- time machine and admin ----------------

class Advance(BaseModel):
    days: float = Field(7, gt=0, le=120, allow_inf_nan=False)


@app.post("/api/students/{sid}/clock/advance")
def advance(sid: str, body: Advance) -> dict:
    return {"day": world().advance(_sid(sid), body.days)}


class Sim(BaseModel):
    quality: str = Field("strong", pattern="^(strong|weak|mixed)$")


@app.post("/api/sim/{sid}/week")
def sim_week(sid: str, body: Sim) -> dict:
    w = world()
    out = reasons.scrub(w.simulate_week(_sid(sid), body.quality))
    out["change"] = views.change_card(w, sid, out["version_to"]) if out["version_to"] != out["version_from"] else None
    out["day"] = w.clock(sid)
    return out


@app.post("/api/admin/reset")
def reset() -> dict:
    world().reset()
    admin_edit.sync(world(), force=True)  # C1: a reset undoes catalogue edits in kg_* too (audit rows say "reverted")
    return {"ok": True}


class ScoreEdit(BaseModel):
    student_id: str
    event_id: int
    score: float = Field(ge=0, le=100)


@app.post("/api/admin/score")
def admin_score(body: ScoreEdit) -> dict:
    """Kept for old callers; the edit goes through C1's audited path (/api/admin/edit/score)."""
    _sid(body.student_id)
    return admin_edit.edit_score(admin_edit.ScoreIn(**body.model_dump()))


@app.get("/api/admin/status")
def admin_status() -> dict:
    llm = get_llm()
    with db.cursor() as cur:
        cur.execute("SELECT question_id, reason, note, created_at FROM p1_flags ORDER BY id DESC LIMIT 20")
        flags = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT source, count(*) n FROM p1_explanations GROUP BY source")
        expl = {r["source"]: r["n"] for r in cur.fetchall()}
    w = world()
    on, why = tracing.status()
    return {"llm": {**(llm.status() if llm else {"model": None}), "preflight": preflight()},
            "engine": {"preset": w.preset, "proof_rule": engine_settings.PRESETS[w.preset]["proof_rule"]},
            "tracing": {"on": on, "why": why},
            "explanations": expl, "flags": flags,
            "students": [{"id": s, "day": w.clock(s), "version": w.latest(s)[0]} for s in w.student_ids]}
