"""Prototype 1 HTTP API (PrototypePlan_v1 section 4.2). Run: uvicorn prototype.api.main:app --port 8000

No route here waits on a model except /explanation, /hint (rung 1) and /professor/turn. Home, the plan and
answering a block are pure code (NFR-01).
"""

from __future__ import annotations

import json
import logging
import os
import queue
import threading
import time
import uuid
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from app import tracing
from experiments.prototype_1_3 import settings as engine_settings  # the engine 6.4 runs (DECISIONS N5)
from experiments.prototype_1_3.macro import PlanningTimeout, RulesInfeasible
from experiments.prototype_1_3.orchestrator import PlanInvalid
from prototype.api import (
    config,  # noqa: F401  (pins LiteLLM's local price map before anything imports litellm)
    arena,
    calendar_routes,
    academic_record,
    admin_lab,
    challenges,
    goal_mocks,
    notebook,
    notebook_filing,
    outside_work,
    rewards,
    riff_pages,
    sharing,
    todos,
    uploads,
    transcript_routes,
    source_material,
    admin,
    admin_edit,
    digest,
    behaviour,
    habits,
    you_prefs,
    db,
    explain,
    gate_mock,
    goal_graphs,
    grading,
    kg_read,
    lab,
    livesim,
    onboarding,
    onboarding_v4,
    core_loop_runtime,
    outside,
    progress,
    mock,
    perf,
    feedback,
    flags,
    jobs,
    nudges,
    planlog,
    proposals,
    professor,
    quant_mock,
    threads,
    reasons,
    retrieve,
    strength,
    timemachine,
    views,
)
from prototype.api.engine import world
from prototype.api.ground import router as ground_router
from prototype.api.plux.router import router as plux_router
from prototype.api.plux.agent import TurnIn, TurnOut, run_turn
from prototype.api.engine2 import events_v2, levels_router, levers_router, loop_router
from prototype.api.engine2.router import router as engine2_router
from prototype.api.config import get_door_settings
from prototype.api.llm import budget as llm_budget
from prototype.api.llm import get_llm, note_off, preflight
from prototype.api.modeldoor import effort_override

log = logging.getLogger("funda.api")


def _warm_onboarding() -> None:
    """Build the onboarding question index once at start-up: cold, the chat's first strengths list took over 30 s
    (the web app's proxy gives up at 30 s). Never raises."""
    try:
        from prototype.api import onboarding_v4
        from prototype.api.engine import world

        onboarding_v4.teachable(world(), None)
    except Exception:  # noqa: BLE001 - a warm-up never stops the app
        logging.getLogger("funda.onboarding").warning("onboarding warm-up failed", exc_info=True)


def _warm_search() -> None:
    """One throwaway note search at start-up (6.4, 1 Dec). The first embedding after a start opens the provider
    connection and the first search warms Postgres; measured cold, they took 2.5 s and 7 s, so the first student's
    question fell back to word match. Never raises; costs one embedding call."""
    try:
        import time as _time

        from prototype.api import db, retrieval_port
        from prototype.api.engine import world

        for _ in range(60):  # the vectors load in the background (about 45 s on a fresh start): kb skips the
            with db.cursor() as cur:  # question's embedding until they exist, which would warm nothing
                cur.execute("SELECT EXISTS (SELECT 1 FROM kg_vectors) AS x")
                if cur.fetchone()["x"]:
                    break
            _time.sleep(5)
        w = world()
        sid = next(iter(w.student_ids), None)
        if sid is not None:
            retrieval_port.passages(w.profile(sid), "what is recursion", 3)
    except Exception:  # noqa: BLE001 - a warm-up must never stop the app
        log.info("search warm-up skipped", exc_info=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.ensure_ready()
    kg_read.preload()
    world()
    admin_edit.sync(world(), force=True)  # C1: re-apply retired questions and pick up Adminer edits made while down
    core_loop_runtime.start(world())  # the live learning engine: its bank from the synced catalogue, the nightly job
    threading.Thread(target=preflight, daemon=True).start()  # the status page shows it; nothing waits on it
    threading.Thread(target=retrieve.embed_on_start, daemon=True).start()  # vectors seed + missing rows; search is word-only until then
    from prototype.api import course_map
    threading.Thread(target=course_map.warm, daemon=True).start()  # skill-name vectors, so the first course preview is not slow
    for line in config.warn_retired():
        log.warning(line)
    from prototype.api import memory_store, vectors

    memory_store.load_seed()
    vectors.backfill()  # memory v2: rows lacking a vector for the current model (a no-op while vectors are off)
    jobs.enqueue("spoken_cleanup", "daily", delay_s=3600)  # Part 5: spoken lines live a day
    jobs.enqueue("idle_sweep", "every", delay_s=60)  # 04i §2: close idle chats about every 10 minutes
    threading.Thread(target=_warm_search, daemon=True).start()  # 6.4, 1 Dec: the first student's search isn't the cold one
    threading.Thread(target=_warm_onboarding, daemon=True).start()  # the chat onboarding's strengths list
    from prototype.api.speech import config as speech_cfg

    threading.Thread(target=speech_cfg.startup_check, daemon=True).start()  # v4 §5.3: Indus asked for but not there
    jobs.start()  # Part 2 §2.9: compaction, thread close (off under tests: P1_JOBS_WORKER=0)
    yield
    jobs.stop()
    tracing.flush()


app = FastAPI(title="Funda prototype 1.1", lifespan=lifespan)
app.include_router(calendar_routes.router)
app.include_router(calendar_routes.admin_router)
app.include_router(academic_record.router)  # T198 academic record (Plan: degree view, CGPA runway)
app.include_router(transcript_routes.router)  # T205 upload and confirm
app.include_router(source_material.router)  # T221/T222 teaching sources and passages
app.include_router(onboarding.router)
app.include_router(core_loop_runtime.router)  # CoreLoop practice: one question at a time, graded on the server
app.include_router(onboarding_v4.router)  # the chat onboarding (frontend riff onboarding/v5)
app.include_router(outside.router)
app.include_router(behaviour.router)  # p1.1 C2
app.include_router(habits.router)  # T227 (G-5): weekly habit rollup, opt-in
app.include_router(you_prefs.router)  # You page: the student's own settings and disputes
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
app.include_router(levels_router.router, prefix="/api")  # D07: the front end reaches the API only under /api (You v1 levels)
app.include_router(loop_router.router)  # R-020 rapid fire, R-022 fit band
app.include_router(digest.router)  # p1.1 C1: admin summaries, worded by a cheap model, checked by code
app.include_router(lab.router)  # 6.4: the tech lead's test lab at /lab
app.include_router(engine2_router)  # T052: read-only shadow routes
app.include_router(levers_router.router)  # T056: the Adobe-case levers and the blocked answer
from prototype.api.plux import notebook_port as _plux_notebook_port

_plux_notebook_port.register(notebook.agent_search, notebook.agent_context)  # Plux reads the student's own Notebook
app.include_router(plux_router)  # T108 (B-2a.1): Plux v2 beside /api/professor/turn until cut-over (T151)
from prototype.api.support import router as support_router
app.include_router(support_router)
# 6.60: student APIs the new frontend's Today and Plan screens call (contract audit tickets 02 and 04)
app.include_router(todos.router)  # T171 to-dos: own, accept, skip, done
app.include_router(rewards.router)  # T166 points, shop, packs
app.include_router(challenges.router)  # T166 challenges
app.include_router(goal_mocks.router)  # goal-specific mock forms
app.include_router(arena.router)  # the Arena page: record, practice, papers, talk rubrics, the sprint
app.include_router(quant_mock.interview_router)  # quant interview
app.include_router(quant_mock.arena_router)  # mental-maths arena
app.include_router(admin_lab.router)
if outside_work.enabled():
    app.include_router(outside_work.router)
if config.studio_enabled():
    from prototype.api.studio.routes import router as studio_router

    app.include_router(studio_router)
if config.sharing_enabled():
    app.include_router(sharing.router)  # T178: no share route unless explicitly enabled
if config.note_uploads_enabled():
    app.include_router(uploads.router)  # T175: local-only Notebook uploads, separately gated
if config.board_runtime_enabled():
    from prototype.api.board.live import mount_live
    from prototype.api.board.routes import mount_board

    mount_board(app)
    mount_live(app)  # the live Board channel: WS /api/board/live, its SSE fallback, /api/board/students

MAX_BODY_BYTES = 256 * 1024  # the largest real body is a block of answers, a few KB


UNTRACED = {"/api/health"}  # the Docker healthcheck hits it every 10 s


@app.middleware("http")
async def sync_viewer_edits(request: Request, call_next):
    """T186: an edit made in the database viewer (Adminer) reaches the next request. One indexed query on the edit
    queue; the full reprocessing only when something is waiting. Off the event loop: it may wait on the world's lock."""
    path = request.url.path
    if path.startswith("/api/") and path not in UNTRACED:
        await run_in_threadpool(admin_edit.sync_pending)
    return await call_next(request)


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
                       metadata={"app": "prototype_1_3", "route": route, "method": request.method,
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


app.include_router(notebook.router, dependencies=[Depends(_sid)])  # T167 Notebook
app.include_router(notebook_filing.router, dependencies=[Depends(_sid)])  # misses and lesson lines, filed once
app.include_router(riff_pages.router, dependencies=[Depends(_sid)])  # Plan v1 and Today v2 riff read models


def _plux_cutover() -> bool:
    return os.environ.get("PLUX_CUTOVER", "0").strip().lower() in ("1", "true", "on", "yes")


def _plux_page(body: TurnReq) -> dict:
    page = body.page.model_dump(exclude_none=True) if body.page else {}
    for key in ("screen", "topic", "item_id"):
        value = getattr(body, key)
        if value is not None:
            page[key] = value
    return page


def _plux_reply(body: TurnReq, sid: str) -> dict:
    page = _plux_page(body)
    lane = "side" if body.mode == "aside" or body.text.lstrip().lower().startswith("/btw") else "main"
    if lane == "main" and (r := _plux_typed_answer(body, sid)) is not None:
        return r
    from prototype.api.modeldoor.door import call_meta

    ctx = {"page": page, "btw": lane == "side", "off_record": body.off_record,
           "end": bool(page.get("end")) or body.text.strip().lower() == "/end"}
    if "goal" in page:
        ctx["goal"] = page["goal"]
    # 6 Dec: the cutover route talks on the student's thread too, as /api/plux/turn does (plux/chat_store)
    from prototype.api.plux import chat_store

    thread = None if body.off_record else chat_store.thread_for(sid, body.thread_id)
    if thread:
        ctx["thread_id"] = thread["id"]
        if lane == "side":
            ctx["history"] = chat_store.recent_lines(thread)
    try:
        with call_meta(off_record=body.off_record):
            out = run_turn(TurnIn(student_id=sid, text=body.text, context=ctx, lane=lane, session_id=body.session_id))
    except Exception:  # noqa: BLE001 - the web app never gets an error for a turn
        log.exception("plux cutover turn failed")
        out = TurnOut(turn_id=uuid.uuid4().hex[:12], lane=lane, offered=[], fallback_used=True,
                      sentences=["I'll have that in a moment. Ask me again."])
    if thread and out.lane == "main" and out.mode != "roleplay" and not (out.guard or out.fallback_used or out.roleplay):
        chat_store.record(sid, thread["id"], out.turn_id, body.text, " ".join(out.sentences), cites=out.cites,
                          sources=out.sources, page=page, ms=out.ms)
    thread_id = body.thread_id or body.session_id or uuid.uuid4().hex[:24]
    intent = "side_question" if out.lane == "side" else ("roleplay" if out.mode == "roleplay" else "open_question")
    r = {"thread_id": thread_id, "turn_id": body.client_turn_id or out.turn_id, "kind": "words",
         "intent": intent, "text": " ".join(out.sentences), "actions": _plux_show_actions(out.shows),
         "cites": out.cites, "sources": out.sources, "resume": out.resume_beat, "done": True,
         # the client can tell a canned or offline reply from a real one: "fallback" for the stand-in sentence,
         # "fake" when LLM_FAKE is on, else "agent" (as digest.py reports source "template")
         "source": "fallback" if out.fallback_used else ("fake" if get_door_settings().llm_fake else "agent"),
         "fake": bool(get_door_settings().llm_fake),
         "detail": {"calls": out.calls, "shows": out.shows}, "fallback": out.fallback_used,
         "roleplay": out.roleplay, "latency_ms": out.ms, "auto_ok": True, "context": out.context,
         "memory_saved": None, "proposal": None, "effort": None, "thinking": None, "route": None,
         "row_id": None}
    return _plux_change(r, out, sid, body.text)


# The agent's staged plan changes, as the plan engine's change kinds. The other agent kinds (add_review, pin_first,
# defer, set_minutes, set_steps_done, notebook_*) have no engine change yet: they stay in detail, with no card.
def _plux_changes(writes: list[dict]) -> tuple[list[tuple[str, dict, str]], list[str]]:
    mapped, unmapped = [], []
    for wr in writes:
        if wr.get("kind") == "change":
            args = wr.get("args") or {}
            if wr.get("change") == "change_goal" and args.get("goal"):
                mapped.append(("change_goal", {"goal_id": str(args["goal"])}, wr.get("why") or "a goal change"))
            else:
                unmapped.append(str(wr.get("change")))
        elif wr.get("kind") == "profile" and (wr.get("fields") or {}).get("hours_per_week") is not None:
            h = float(wr["fields"]["hours_per_week"])
            mapped.append(("set_hours", {"hours_per_week": h}, f"plan for {h:g} hours a week"))
    return mapped, unmapped


def _plux_change(r: dict, out, sid: str, text: str) -> dict:
    """E2E step 7: an agent turn that proposed a plan change gets the Professor's Change card. The committed write
    (none after a fallback, R08) goes through proposals.create via professor.change_reply, so the reply's text,
    `actions` (Accept, Reject, Tell me more; or Undo once applied) and `proposal` are the Professor's, and the tap
    reaches /api/students/{sid}/proposals/{id}/approve. A change the engine refuses says why, with no chips. One card
    per turn, as in the Professor."""
    from types import SimpleNamespace

    mapped, unmapped = _plux_changes(out.writes)
    if unmapped:
        r["detail"]["unmapped_changes"] = unmapped
    if not mapped or out.fallback_used:
        return r
    kind, payload, reason = mapped[0]
    t = SimpleNamespace(sid=sid, thread={"id": r["thread_id"]}, text=text, untrusted=False, modality="text",
                        intent="plan_request")
    try:
        c = professor.change_reply(world(), t, kind, payload, reason)
    except Exception:  # noqa: BLE001 - the reply still stands without its card
        log.exception("plux cutover change failed")
        return r
    r.update(kind=c["kind"], text=c["text"], intent=c["intent"], actions=c["actions"],
             proposal=c.get("proposal"), source="agent")
    r["detail"]["change"] = c.get("detail")
    return r


def _plux_typed_answer(body: TurnReq, sid: str) -> dict | None:
    """6.4's rule, kept under cut-over: a typed "go ahead" / "no" answers the newest open Change card in code, through
    professor.answer_change (the same path as its buttons), never through the model. With no open card, or by voice,
    the agent answers (None)."""
    from types import SimpleNamespace

    text = body.text or ""
    yes, no = professor.TYPED_YES.search(text), professor.TYPED_NO.search(text)
    if not (yes or no) or body.off_record or getattr(body, "modality", None) == "speech":
        return None
    w = world()
    if not proposals.open_for(w, sid):
        return None
    t = SimpleNamespace(sid=sid, intent="approve_change" if yes else "decline_change")
    c = professor.answer_change(w, t)
    thread_id = body.thread_id or body.session_id or uuid.uuid4().hex[:24]
    return {"thread_id": thread_id, "turn_id": body.client_turn_id or uuid.uuid4().hex[:12], "kind": c["kind"],
            "intent": c["intent"], "text": c["text"], "actions": c["actions"], "cites": [], "sources": [],
            "resume": None, "done": True, "source": "rules", "detail": c.get("detail"), "fallback": False,
            "roleplay": None, "latency_ms": 0, "auto_ok": True, "context": None, "memory_saved": None,
            "proposal": None, "applied": c.get("applied"), "effort": None, "thinking": None, "route": None,
            "row_id": None}


def _plux_show_actions(shows: list[dict]) -> list[dict]:
    """The agent's shows the web app can act on, in the actions it already handles (components/funda/actions.ts):
    ask_choice's options as ask chips, open_lesson as Practise when the card is a topic of the plan's graph. Cards,
    maps and modality cards have no web handler yet; they stay in detail.shows."""
    from prototype.api.explain import topic_name

    acts = []
    for s in shows:
        d = s.get("data") or {}
        if s.get("kind") == "choice":
            acts += [{"type": "ask", "label": o, "payload": {"text": o}} for o in d.get("options") or []]
        elif s.get("kind") == "lesson" and d.get("card") in world().kg.micro:
            acts.append({"type": "practise", "label": f"Start {topic_name(d['card'])}", "payload": {"topic": d["card"]}})
    return acts


# ---------------- students and plans ----------------

@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/demo/students")
def demo_students() -> dict:
    """The demo's walk-through students (config.DEMO_STUDENTS, FUNDA_DEMO_STUDENTS overrides), read-only."""
    return {"students": views.demo_students(world())}


@app.get("/api/students")
def students(readiness: bool = False) -> list[dict]:
    """The student list (admin, onboarding picker, the pass front): profile fields only, so it answers at once.
    Goal readiness replays every student's evidence; it comes with ?readiness=1, or per student on /model."""
    w = world()
    if not readiness:
        return [views.student_card(w, s) for s in w.student_ids]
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
    blocks, _ = w.calendar_blocks(sid, plan["week"])
    items = {it["id"]: it for b in blocks if b["micro"] == topic for it in b["items"]}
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
        if correct is False:  # a miss goes into the notebook under this block's skill
            notebook_filing.file_miss(w, sid, a.item_id, topic, a.response, f"A block on {explain.topic_name(topic)}")
    out = w.submit_block(sid, topic, graded)
    planlog.record(w, sid, out, origin="evidence", kind="evidence", control="log_only")  # Part 4 §4.7.3
    try:
        nudges.on_answers(sid, topic, graded, out)  # Part 4 §4.5: after the block, never during a question
    except Exception as e:  # noqa: BLE001
        log.warning("nudges: %s", type(e).__name__)
    try:
        # T052: the shadow run goes to a one-worker queue, off the request path. Off by default (DECISIONS F5:
        # engine2 is shadow-only and admin-lab-only); ENGINE2_SHADOW=1 turns it on.
        if os.environ.get("ENGINE2_SHADOW", "0") == "1":
            from prototype.api.engine2 import shadow

            shadow.record_submit_async(w, sid, topic, graded, body.answers, last_event, held_now)
    except Exception:  # noqa: BLE001
        log.warning("Engine v2 shadow submit failed", exc_info=True)
    card = views.change_card(w, sid, out["version"]) if out.get("changed") else None
    n_held = sum(1 for r in results if r["held"] and r["correct"] is not None)
    return {"results": results, "recorded": len(graded) - n_held, "changed": out.get("changed", False),
            "version": out["version"], "triggers": [reasons.slug(t) for t in out.get("triggers", [])],
            "invalid": out.get("invalid"), "change": card,
            "moved": strength.moved(topic, moved_before, strength.snapshot(w, sid, topic), n_held) if graded else None,
            "progress": progress.compute(w, sid, since_event=last_event),
            "proven_now": [{"id": t, "name": explain.topic_name(t)} for t in sorted(views.proven_set(w, sid) - proven_before)]}


@app.get("/api/students/{sid}/pass")
def pass_front(sid: str) -> dict:
    """The You page's pass front (intro, tags, what they can teach), as onboarding's finish saved it."""
    _sid(sid)
    with db.cursor() as cur:
        cur.execute("SELECT reveal FROM p1_onboarding WHERE student_id = %s", (sid,))
        r = cur.fetchone()
    p = ((r or {}).get("reveal") or {}).get("pass")
    if p is None and r is None and world().is_seed(sid):  # a seed student never onboarded: lines from the profile
        from prototype.api import onboarding_v4

        p = onboarding_v4.pass_from_profile(world(), sid)
    if p is None:
        # A known student who never onboarded (the seeded ones) has an empty pass, not a 404: in the demo build a 404
        # here put a load error on the You page. An unknown student still 404s in _sid above. The model's cards
        # (interests, teach) still come with it.
        p = {"intro": "", "tags": [], "teach": None}
    return {**p, "could_teach": p.get("teach"), **_pass_cards(world(), sid)}


PASS_INTERESTS = 6
_PROVEN = ("proven", "review_due")


def _pass_cards(w, sid: str) -> dict:
    """The pass's cards, from the student's model. `interests`: the cards of topics they claimed at onboarding (never
    how they like to learn), strongest claim first. `teach`: their strongest proven card, else null. `could_teach`
    keeps the subject they said at onboarding they could teach."""
    from prototype.api import card_ids

    names = {c["id"]: c["name"] for c in card_ids.cards()}
    try:
        topics = views.model(w, sid)["topics"]
    except KeyError:  # no plan yet, so no model to read
        return {"interests": [], "teach": None}
    rows = [x for x in topics if x.get("card") in names]
    claimed = [x for x in rows if x.get("claimed_level") is not None or x.get("evidence_source") == "you said"]
    claimed.sort(key=lambda x: (-(x.get("claimed_level") or 0), names[x["card"]]))
    interests = [{"card": c, "name": names[c]} for c in dict.fromkeys(x["card"] for x in claimed)][:PASS_INTERESTS]
    proven = sorted((x for x in rows if x.get("state") in _PROVEN),
                    key=lambda x: (-((x.get("bar") or {}).get("value") or 0), x["state"] != "proven",
                                   not x.get("for_goal"), names[x["card"]]))
    best = proven[0] if proven else None
    teach = {"card": best["card"], "name": names[best["card"]], "topic": names[best["card"]], "proven": True,
             "evidence": (best.get("progress") or {}).get("evidence")} if best else None
    return {"interests": interests, "teach": teach}


CHECK_SIZE = 3  # a 60-second check: a few short questions


def _check_items(w, topic: str) -> list:
    """Trusted, gradable multiple-choice items for one topic: the same pool onboarding's check draws from."""
    if topic not in w.kg.micro:
        raise HTTPException(404, "no such topic")
    pool = sorted(onboarding.trusted_items_by_micro(w).get(topic, []), key=lambda i: i.item_id)
    pool = [i for i in pool if (pub := kg_read.item_public(i.item_id)) and pub["gradable"] and pub["format"] == "mcq"]
    if not pool:
        raise HTTPException(404, "no check for this topic yet")
    return kg_read.prefer_short(pool, need=CHECK_SIZE)[:CHECK_SIZE]


@app.get("/api/students/{sid}/topics/{topic}/check")
def topic_check(sid: str, topic: str) -> dict:
    """A short gradable check for one topic. Questions only: the answers come back after grading."""
    w = world()
    _sid(sid)
    return {"topic": topic, "topic_name": explain.topic_name(topic),
            "questions": [kg_read.item_public(i.item_id) for i in _check_items(w, topic)]}


@app.post("/api/students/{sid}/topics/{topic}/check/answers")
def topic_check_answers(sid: str, topic: str, body: BlockAnswers) -> dict:
    """Grade a topic check on the server, as a block's answers are graded (same key, same grader). It shows the
    student where they stand; the planner's evidence log is untouched, and each answer also goes to the core loop
    (once, however often the same request is sent)."""
    w = world()
    _sid(sid)
    items = {i.item_id for i in _check_items(w, topic)}
    if len(body.answers) > len(items):
        raise HTTPException(422, f"this check has {len(items)} questions; got {len(body.answers)} answers")
    results, seen = [], set()
    for a in body.answers:
        if a.item_id not in items:
            raise HTTPException(400, f"{a.item_id} isn't in this check")
        qid = kg_read.question_id(a.item_id)
        if qid in seen:
            continue
        seen.add(qid)
        k = kg_read.key_for(qid)
        correct = None if (k is None or a.shown) else grading.grade(k[0], a.response)
        results.append({"item_id": a.item_id, "correct": correct, "shown": a.shown, **kg_read.item_reveal(a.item_id)})
        core_loop_runtime.bridge(w, sid, topic, qid, source="topic_check", correct=correct, shown=a.shown, hints=a.hints,
                                 seconds=a.seconds, key=core_loop_runtime.digest(a.response, a.seconds, a.hints, a.shown))
    return {"topic": topic, "results": results, "right": sum(1 for r in results if r["correct"]), "of": len(items)}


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
        if llm is None and pub["source"] == "derived":
            note_off("hint")  # T156: no model, so the first solution step stands in for the nudge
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
    return _ui_change(sid, "reject_course", {"code": body.code})


class GoalReq(BaseModel):
    goal_id: str


@app.post("/api/students/{sid}/goal", response_model=dict)
def change_goal(sid: str, body: GoalReq) -> dict | JSONResponse:
    """6.4: a tap applies through `_ui_change` (change log, undo). Codex: an unknown goal is 422, and a goal no valid
    plan can meet comes back as the blocked answer instead of an error."""
    try:
        out = _ui_change(sid, "change_goal", {"goal_id": body.goal_id})
    except KeyError as e:
        raise HTTPException(422, f"unknown goal {e}") from e
    except (RulesInfeasible, PlanningTimeout) as error:
        return levers_router.planning_blocked(error)
    except PlanInvalid:
        blocked = levers_router.blocked_answer("plan_invalid", "The proposed plan failed verification.", None)
        return JSONResponse(blocked, status_code=409)
    except _Blocked as refused:  # the planner refused the goal: the same blocked answer as above, never a 200
        detail = refused.args[0]["detail"]
        if detail["blocked_by"] == "solver_unknown":  # out of time: 503, named as the raised timeout is
            return levers_router.planning_blocked(PlanningTimeout())
        return levers_router.refusal_response({"error": "blocked", "detail": detail})
    if out.get("changed"):  # memory v2 (Part 3 §3.8): goals memories learned before the change ask "Still true?"
        from prototype.api import memory_store

        memory_store.goal_changed(sid)
    return out


@app.get("/api/students/{sid}/options")
def options(sid: str) -> dict:
    out = world().options(_sid(sid))
    return {t: {**o, "name": explain.topic_name(t)} for t, o in out.items()}


class Choice(BaseModel):
    choice: str
    topic: str | None = None


@app.post("/api/students/{sid}/options/choose")
def choose(sid: str, body: Choice) -> dict:
    return _ui_change(sid, "choose_option", {"choice": body.choice, "topic": body.topic})


class PlanAdd(BaseModel):
    topic: str = Field(min_length=1, max_length=200)  # a topic id, or its name as the screen shows it


@app.post("/api/students/{sid}/plan/add")
def plan_add(sid: str, body: PlanAdd) -> dict:
    """"Add to plan": the student names a topic and it joins their declared topics (`set_interests`), so the week puts
    it in the earliest free lesson slot, prerequisites first. Applies at once like any tap: a change-log row when the
    week moves. A topic already on the plan, or already first in line, answers `changed: false` and no new version."""
    w = world()
    sid = _sid(sid)
    want = body.topic.strip().lower()
    topic = next((t for t in w.kg.micro if t.lower() == want), None) or next(
        (t for t, m in w.kg.micro.items() if str(m.get("name") or "").lower() == want), None)
    if topic is None:
        raise HTTPException(422, f"unknown topic {body.topic!r}")
    have = list(w.profile(sid).interests)
    if topic in have:
        return {"changed": False, "already": True, "topic": topic, "topic_name": explain.topic_name(topic)}
    out = _ui_change(sid, "set_interests", {"micro_ids": [*have, topic]})
    return {**out, "topic": topic, "topic_name": explain.topic_name(topic), "already": False}


@app.post("/api/students/{sid}/profile")
def profile_update(sid: str, body: onboarding.ProfileUpdate) -> dict:
    """Stage B of onboarding: grades for passed courses and limits, asked later from the Plan tab."""
    w = world()
    only_hours = body.hours_per_week is not None and not (body.grades or body.not_together or body.cgpa is not None
                                                          or body.credit_headroom is not None)
    if only_hours:  # Part 4 §4.7: an hours change is a student change that can be undone
        return _ui_change(sid, "set_hours", {"hours_per_week": body.hours_per_week})
    before = planlog.inputs_of(w, _sid(sid))
    was = w.profile(sid).model_copy(deep=True)
    out = onboarding.profile_update(w, sid, body)
    if "error" in out:  # kept a 200: the frontend reads `error` in the body as a refusal (riffs plan/you saveCgpa)
        return {**reasons.scrub(out), "change": None}
    now = w.profile(sid)
    # what changed, before and after (the log row was {} for a CGPA change); grades are listed by course only
    payload = {k: {"before": getattr(was, k), "after": getattr(now, k)}
               for k in ("cgpa", "cgpa_known", "weekly_hours_available", "next_sem_credit_headroom")
               if getattr(was, k) != getattr(now, k)}
    if body.grades:
        payload["grades_for"] = sorted(body.grades)
    planlog.record(w, sid, out, origin="student_ui", kind="profile", control="log_only", before=before,
                   payload=payload)
    return {**reasons.scrub(out), "change": views.change_card(w, sid, out["version"]) if out.get("changed") else None}


class _Blocked(Exception):
    """A goal change a rule refused; carries the blocked answer to the goal route."""


CREDITS_NOT_WIRED = ("Saving a credits limit is not wired: seed/rules has no published minimum for remaining credits "
                     "or elective slots (T033 rows not published). Preview it with /api/engine2/{sid}/levers/credits.")


@app.post("/api/students/{sid}/levers/{kind}", response_model=dict)
def student_lever(sid: str, kind: str, body: levers_router.LeverBody) -> dict | JSONResponse:
    """T130: the Adobe levers saved for the student (change log, undo). Restored after the 4 Dec merge a31d2a77 dropped
    it; /api/engine2/{sid}/levers/{kind} stays the throwaway-copy preview."""
    w = world()
    sid = _sid(sid)
    with w.lock:
        if kind == "study_time":
            _, _, hours = levers_router.study_hours(w, sid, body)
            return _ui_change(sid, "set_hours", {"hours_per_week": hours}, readback=True)
        if kind == "goal":
            try:
                out = _ui_change(sid, "change_goal", {"goal_id": levers_router.goal_id(w, body)}, readback=True)
            except _Blocked as refused:  # no valid plan meets that goal: the blocked answer, the plan stays
                return levers_router.refusal_response({"error": "blocked", "detail": refused.args[0]["detail"]})
            if isinstance(out, dict) and out.get("changed"):  # goals memories learned before ask "Still true?"
                from prototype.api import memory_store

                memory_store.goal_changed(sid)
            return out
        if kind == "offering":
            course, term = levers_router.placement(w, body)
            return _ui_change(sid, "set_placement", {"course": course, "semester": term}, readback=True)
        if kind == "skill_score":
            skill, score, count = levers_router.assessment(w, body)
            if levers_router.outside_skill(w, skill):  # founder/design skills: done or not, never proof (fix 17)
                return levers_router.outside_score(w, sid, skill, score, save=True)
            return _ui_change(sid, "record_assessment", {"skill": skill, "score": score, "count": count}, readback=True)
        if kind == "credits":
            return levers_router.refusal_response(levers_router.blocked_answer("missing_source", CREDITS_NOT_WIRED, None))
        if kind == "exam_date":
            return _ui_change(sid, "set_exam_date", {"exam_date": levers_router.exam_date(body)}, readback=True)
        raise HTTPException(404, f"unknown lever {kind}")


def _ui_change(sid: str, kind: str, payload: dict, *, readback: bool = False) -> dict | JSONResponse:
    """A direct tap on a plan screen (Part 4 §4.7.1 case 3): the tap is the decision, so it applies at once, with Undo
    where an inverse exists. Every change gets a change-log row."""
    from prototype.api import control

    w = world()
    sid = _sid(sid)
    if kind == "reject_course" and payload.get("code") not in w.kg.courses:
        raise HTTPException(404, f"unknown course {payload.get('code')!r}")
    before = planlog.inputs_of(w, sid)
    out = w.apply(sid, kind, payload)
    if not out.get("valid"):
        if kind == "change_goal" and out.get("error") == "blocked":  # the goal route's structured refusal (409)
            raise _Blocked(out)
        if readback and "error" in out:  # a saved lever's refusal: the shared blocked answer (T130)
            return levers_router.refusal_response({"error": out["error"], "detail": out["detail"]})
        if readback:  # the candidate failed verification (PlanInvalid): nothing was saved
            return levers_router.refusal_response(levers_router.blocked_answer(
                "plan_invalid", str(out.get("blocked_by") or "The proposed plan failed verification.")[:300], None))
        raise HTTPException(422, out.get("blocked_by") or "that change isn't allowed")
    saved = {"plan": w.verified_readback(sid, out["version"])} if readback else {}  # the persisted plan, re-verified
    origin = "student_ui"
    if out.get("triggers") == ["INIT"]:
        kind, origin = "init", "system"
    ctl, _ = control.decide(kind, origin)
    planlog.record(w, sid, out, origin=origin, kind=kind, control=ctl, before=before, payload=payload)
    return {**reasons.scrub(out), **saved, "control": ctl, "undo": {"version": out["version"]} if out.get("changed")
            and ctl == "apply_undo" else None,
            "change": views.change_card(w, sid, out["version"]) if out.get("changed") else None}


@app.get("/api/goals")
def goals() -> list[dict]:
    kg = world().kg  # a goal is mapped when the graph gives it topics to check or outside steps to take
    return [goal_graphs.plan_scope(kg, gid) for gid in kg.goals]


class BoardTap(BaseModel):
    skill: str = Field(max_length=200)
    item: str = Field(max_length=200)
    correct: bool


@app.post("/api/students/{sid}/board-tap")
def board_tap(sid: str, body: BoardTap) -> dict:
    """X5: a graded tap on a Board `ask` beat. A correct one adds a light practice signal for the skill; a wrong one
    records nothing. It never proves a skill and never lowers mastery."""
    w = world()
    _sid(sid)
    if body.skill not in w.kg.micro:
        raise HTTPException(404, f"unknown skill {body.skill}")
    return w.submit_board_tap(sid, body.skill, body.item, body.correct)


@app.get("/api/students/{sid}/gaps")
def gaps(sid: str) -> dict:
    """X5: skills the student does well on in practice but not in recent exams. Read-only, computed from events."""
    from prototype.api import practice_gap

    return {"gaps": practice_gap.gaps_for(world(), _sid(sid))}


@app.get("/api/students/{sid}/mock")
def mock_test(sid: str) -> dict:
    """PS 2.4: a timed mock test across this week's topics (mock.py)."""
    w = world()
    return mock.public(mock.build(w, _sid(sid)))


class MockAnswers(BaseModel):
    answers: list[Answer] = Field(max_length=mock.SIZE)
    seconds: float = Field(0, ge=0)  # the whole test, as the client timed it


@app.post("/api/students/{sid}/mock/answers")
def mock_submit(sid: str, body: MockAnswers) -> dict:
    """Grade the mock on the server; exam-strength evidence; one re-plan. Readiness before and after is returned."""
    w = world()
    _sid(sid)
    served = mock.build(w, sid)
    if not served["ready"]:
        raise HTTPException(409, served["why"])
    # only what the test showed (a week item or, 6.4, a bank question on a practised topic): no exam weight for others
    topic_of = {q["item_id"]: (q["topic"], q["_item"]) for q in served["questions"]}
    allowed = set(topic_of)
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
        core_loop_runtime.bridge(w, sid, topic, qid, source="mock", correct=correct, shown=a.shown, hints=a.hints,
                                 seconds=a.seconds, key=core_loop_runtime.digest(a.response, a.seconds, a.hints, a.shown))
        results.append({"item_id": a.item_id, "topic": topic, "topic_name": explain.topic_name(topic),
                        "correct": correct, **kg_read.item_reveal(a.item_id)})
    within = body.seconds <= mock.MINUTES * 60 + 30
    out = w.submit_mock(sid, graded, exam=within)  # over time: ordinary practice weight
    planlog.record(w, sid, out, origin="evidence", kind="evidence", control="log_only")  # Part 4 §4.7.3
    right = sum(1 for r in results if r["correct"])
    try:
        arena.record_mock(sid, right=right, of=len(body.answers), answered=len(results), seconds=body.seconds,
                          minutes=mock.MINUTES, within=within)
    except Exception:  # noqa: BLE001 - the record is a convenience; the graded mock and its evidence stand
        log.warning("arena: could not record the mock run", exc_info=True)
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

class PageReq(BaseModel):
    screen: str | None = None
    topic: str | None = None
    item_id: str | None = None
    view: str | None = None
    step: dict | None = None
    open_change: int | None = None
    minutes: int | None = None
    available: list[dict] | None = Field(None, max_length=8)  # Part 9 §9.3: the moves the screen declares


class VoiceReq(BaseModel):
    """Part 5 v3 §5.9: what the browser knows about a spoken turn."""
    mode: str = Field("hold", pattern="^(hold|hands_free)$")
    overlapped_playback: bool = False
    playing: bool = False
    pending_id: int | None = None
    focused: dict | None = None  # {kind, id}: the card highlighted on screen
    suggestion: dict | None = None  # {type, label}: a "See plan history?" card waiting under the last reply


class TurnReq(BaseModel):
    student_id: str
    text: str = Field(max_length=4000)
    session_id: str | None = Field(None, max_length=64)  # legacy: a client-made key, kept for old callers and evals
    screen: str | None = None
    topic: str | None = None
    item_id: str | None = None
    thread_id: str | None = Field(None, max_length=24)
    mode: str | None = Field(None, pattern="^(main|aside)$")
    client_turn_id: str | None = Field(None, max_length=64)
    modality: str = Field("text", pattern="^(text|speech)$")
    page: PageReq | None = None
    voice: VoiceReq | None = None
    effort: Literal["low", "medium", "high"] | None = None  # the dock's switch; None = the server default
    off_record: bool = False  # T154: this message is off the record: answered, stored nowhere (offrecord.py)
    off_record_id: str | None = Field(None, max_length=24)  # the off-the-record chat to continue, from the last reply


def _turn_kwargs(body: TurnReq) -> dict:
    voice = body.voice.model_dump() if body.voice else None
    if voice and voice.get("focused") is not None:  # only {kind, id}, as strings
        f = voice["focused"]
        voice["focused"] = {"kind": str(f.get("kind", ""))[:20], "id": str(f.get("id", ""))[:20]}
    if voice and voice.get("suggestion") is not None:  # only {type, label}, as short strings
        s = voice["suggestion"]
        voice["suggestion"] = {"type": str(s.get("type", ""))[:20], "label": str(s.get("label", ""))[:80]}
    return {"thread_id": body.thread_id, "mode": body.mode, "client_turn_id": body.client_turn_id,
            "modality": body.modality, "page_ctx": body.page.model_dump(exclude_none=True) if body.page else None,
            "voice": voice}


def _flag_course_change(reply: dict, w) -> dict:
    """R-379: a reply that started before an admin course change finishes on the data it started with (nothing is
    dropped); it says so, and the next turn reads the new catalogue (reload_planner replaces the world)."""
    if isinstance(reply, dict) and world() is not w:
        reply["course_data_changed"] = True
    return reply


def _distress_reply(body: TurnReq) -> dict | None:
    """Use the same no-write safety response on every Professor entry path."""
    from prototype.api.plux import guard as plux_guard

    hit = plux_guard.check(body.text)
    if not hit or hit[0] not in ("distress", "support_contacts"):
        return None
    return {"kind": "words", "text": hit[1], "intent": hit[0], "source": "rules",
            "actions": [], "cites": [], "sources": [], "detail": None, "done": True,
            "turn_id": None, "thread_id": None, "off_record_id": body.off_record_id}


@app.post("/api/professor/turn")
def professor_turn(body: TurnReq) -> dict:
    w = world()
    sid = _sid(body.student_id)
    if (response := _distress_reply(body)) is not None:
        return response
    if body.off_record:
        from prototype.api import offrecord

        return offrecord.turn(w, sid, body.text, body.off_record_id)
    admin_edit.sync_record_edits(w, sid)
    if _plux_cutover():
        return _plux_reply(body, sid)
    try:
        with effort_override(body.effort):
            out = professor.turn(w, sid, body.text, body.session_id, body.screen, body.topic, body.item_id,
                                 **_turn_kwargs(body))
        return _flag_course_change(out, w)
    except threads.UnknownThread:
        raise HTTPException(404, "unknown thread")


@app.post("/api/professor/turn/stream")
def professor_turn_stream(body: TurnReq) -> StreamingResponse:
    """Server-sent events (Part 2 §2.7): ack, status, the model's thinking as it arrives (not on a practice question),
    one checked sentence at a time, then final. The turn runs in its own thread, so a client that drops the connection
    does not cancel it: the reply is still stored."""
    import contextvars

    from prototype.api import stream

    w = world()
    sid = _sid(body.student_id)
    if (response := _distress_reply(body)) is not None:
        def distress_events():
            yield stream.sse("ack", {"turn_id": None, "thread_id": None, "kind": "words", "intent": response["intent"]}, 1)
            yield stream.sse("sentence", {"n": 2, "text": response["text"]}, 2)
            yield stream.sse("final", response, 3)

        return StreamingResponse(distress_events(), media_type="text/event-stream",
                                 headers={"cache-control": "no-cache", "x-accel-buffering": "no"})
    if body.off_record:  # T154: one reply, sent as the same events a streamed turn sends; nothing is stored
        from prototype.api import offrecord

        r = offrecord.turn(w, sid, body.text, body.off_record_id)

        def once():
            yield stream.sse("ack", {"turn_id": None, "thread_id": None, "kind": "off_record", "intent": r["intent"],
                                     "off_record_id": r["off_record_id"]}, 1)
            n = 1
            for s in stream.split_all(r["text"]):
                n += 1
                yield stream.sse("sentence", {"n": n, "text": s}, n)
            yield stream.sse("final", r, n + 1)

        return StreamingResponse(once(), media_type="text/event-stream",
                                 headers={"cache-control": "no-cache", "x-accel-buffering": "no"})
    admin_edit.sync_record_edits(w, sid)
    if _plux_cutover():
        def plux_events():
            reply = _plux_reply(body, sid)
            yield stream.sse("ack", {"turn_id": reply["turn_id"], "thread_id": reply["thread_id"],
                                      "kind": reply["kind"], "intent": reply["intent"]}, 1)
            yield stream.sse("status", {"code": "thinking"}, 2)
            n = 2
            for sentence in stream.split_all(reply["text"]):
                n += 1
                yield stream.sse("sentence", {"n": n, "text": sentence}, n)
            if reply.get("resume"):
                n += 1
                yield stream.sse("resume", {"text": reply["resume"]}, n)
            n += 1
            yield stream.sse("final", reply, n)

        return StreamingResponse(plux_events(), media_type="text/event-stream",
                                 headers={"cache-control": "no-cache", "x-accel-buffering": "no"})
    if body.thread_id:
        th = threads.get(body.thread_id)
        if th is None or th["student_id"] != sid:
            raise HTTPException(404, "unknown thread")
    q: queue.Queue = queue.Queue()

    def run() -> None:
        try:
            with effort_override(body.effort):  # inside the thread: its context was copied before this is set
                for ev in professor.turn_events(w, sid, body.text, body.session_id, body.screen, body.topic,
                                                body.item_id, **_turn_kwargs(body)):
                    if ev and ev[0] == "final" and isinstance(ev[1], dict):
                        _flag_course_change(ev[1], w)
                    q.put(ev)
        except Exception as e:  # noqa: BLE001 - the student still gets a final event
            log.warning("stream turn failed: %s", type(e).__name__)
            q.put(("final", {"kind": "words", "text": "I couldn't answer that just now. Try again in a moment.",
                             "intent": "error", "source": "rules", "actions": [], "cites": [], "sources": []}))
        finally:
            q.put(None)

    ctx = contextvars.copy_context()
    threading.Thread(target=ctx.run, args=(run,), daemon=True).start()

    def events():
        seq = 0
        while True:
            item = q.get()
            if item is None:
                return
            ev, data = item
            seq += 1
            if ev == "status":
                data = {"code": data}
            elif ev == "thinking":
                data = {"text": data}
            elif ev == "sentence":
                data = {"n": seq, **data} if isinstance(data, dict) else {"n": seq, "text": data}
            yield stream.sse(ev, data, seq)

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"cache-control": "no-cache", "x-accel-buffering": "no"})


@app.get("/api/students/{sid}/conversation")
def conversation(sid: str) -> list[dict]:
    return professor.history(_sid(sid))


# ---------------- threads (Part 2 §2.2) ----------------

class ThreadOpen(BaseModel):
    kind: str = Field("dock", pattern="^(dock|board|onboarding)$")
    surface_key: str | None = Field(None, max_length=120)


@app.get("/api/students/{sid}/threads")
def list_threads(sid: str, kind: str | None = Query(None, pattern="^(dock|board|onboarding)$"),
                 status: str | None = Query(None, pattern="^(open|closed)$"),
                 limit: int = Query(20, ge=1, le=100)) -> list[dict]:
    return threads.list_threads(_sid(sid), kind, status, limit)


@app.post("/api/students/{sid}/threads")
def open_thread(sid: str, body: ThreadOpen) -> dict:
    sid = _sid(sid)
    title = None
    if body.kind == "board":
        if not body.surface_key or body.surface_key not in world().kg.micro:
            raise HTTPException(422, "a board needs a known topic as its surface_key")
        title = explain.topic_name(body.surface_key)
    return threads.open_or_resume(sid, body.kind, body.surface_key, title)


def _thread(tid: str) -> dict:
    th = threads.get(tid)
    if th is None:
        raise HTTPException(404, "unknown thread")
    return th


@app.get("/api/threads/{tid}")
def get_thread(tid: str, before: int | None = Query(None, ge=1), limit: int = Query(40, ge=1, le=200),
               asides: bool = True) -> dict:
    _thread(tid)
    return threads.view(tid, before, limit, asides)


class ThreadClose(BaseModel):
    reason: str = Field("new_chat", pattern="^(new_chat|idle|lesson_done|reset|sim_jump)$")


@app.post("/api/threads/{tid}/close")
def close_thread(tid: str, body: ThreadClose) -> dict:
    _thread(tid)
    return {"closed": threads.close(tid, body.reason)}


class Compact(BaseModel):
    focus: str | None = Field(None, max_length=300)


@app.post("/api/threads/{tid}/compact")
def compact_thread(tid: str, body: Compact) -> dict:
    from prototype.api import context

    _thread(tid)
    got = context.compact(tid, force=True, focus=body.focus)
    return {"compacted": bool(got), "folded": (got or {}).get("folded", 0), "by": (got or {}).get("by")}


@app.post("/api/threads/{tid}/asides/{turn_id}/save")
def save_aside(tid: str, turn_id: int) -> dict:
    """Keep a side question: one note turn on the main line, so from now on it is in the summary (§2.4)."""
    _thread(tid)
    with db.cursor() as cur:
        cur.execute("SELECT id, role, text FROM p1_turns WHERE thread_id=%s AND kind='aside' AND id IN (%s, %s) "
                    "ORDER BY id", (tid, turn_id, turn_id - 1))
        rows = [dict(r) for r in cur.fetchall()]
    q = next((r["text"] for r in rows if r["role"] == "student"), None)
    a = next((r["text"] for r in rows if r["role"] == "professor"), None)
    if not q or not a:
        raise HTTPException(404, "unknown side question")
    nid = threads.note(tid, f"Side note: {' '.join(q.split())[:100]} → {' '.join(a.split())[:300]}", limit=420)
    return {"note_id": nid}


# ---------------- memory version 2 (Part 3 §3.5 to §3.7): the student sees, edits, forgets ----------------

class MemoryIn(BaseModel):
    type: str = Field("about", pattern="^(about|learning|goals|pointers)$")
    description: str = Field(min_length=1, max_length=150)
    body: str | None = Field(None, max_length=600)
    name: str | None = Field(None, max_length=60)
    expires_day: float | None = Field(None, ge=0, le=10000, allow_inf_nan=False)


class MemoryEdit(BaseModel):
    type: str | None = Field(None, pattern="^(about|learning|goals|pointers)$")
    description: str | None = Field(None, min_length=1, max_length=150)
    body: str | None = Field(None, max_length=600)
    name: str | None = Field(None, max_length=60)


class OnOff(BaseModel):
    on: bool


def _mem():
    from prototype.api import memory_store

    return memory_store


@app.get("/api/students/{sid}/memory")
def memory_list(sid: str) -> dict:
    return _mem().list_for_you(_sid(sid))


@app.post("/api/students/{sid}/memory")
def memory_add(sid: str, body: MemoryIn) -> dict:
    row, why = _mem().add(_sid(sid), body.model_dump())
    if row is None:
        raise HTTPException(422, why)
    return row


@app.patch("/api/students/{sid}/memory/{memory_id}")
def memory_edit(sid: str, memory_id: int, body: MemoryEdit) -> dict:
    row, why = _mem().edit(_sid(sid), memory_id, body.model_dump(exclude_none=True))
    if row is None:
        raise HTTPException(404 if why == "no such memory" else 422, why)
    return row


@app.delete("/api/students/{sid}/memory/{memory_id}")
def forget(sid: str, memory_id: int) -> dict:
    from prototype.api import forget as F

    if not F.forget(_sid(sid), memory_id):
        raise HTTPException(404, "no such memory")
    return {"ok": True}


@app.post("/api/students/{sid}/memory/forget-all")
def forget_all(sid: str, include_notebook: bool = False) -> dict:
    from prototype.api import forget as F

    # the Notebook is kept unless the student asks for it to go too (the route used to drop this choice)
    return {"forgotten": F.forget_all(_sid(sid), include_notebook=include_notebook)}


@app.post("/api/students/{sid}/memory/{memory_id}/confirm")
def memory_confirm(sid: str, memory_id: int) -> dict:
    row = _mem().confirm(_sid(sid), memory_id)
    if row is None:
        raise HTTPException(404, "nothing to confirm")
    return row


@app.post("/api/students/{sid}/memory/{memory_id}/reject")
def memory_reject(sid: str, memory_id: int) -> dict:
    row = _mem().reject(_sid(sid), memory_id)
    if row is None:
        raise HTTPException(404, "nothing to reject")
    return row


@app.post("/api/students/{sid}/memory/{memory_id}/pin")
def memory_pin(sid: str, memory_id: int, body: OnOff) -> dict:
    row = _mem().pin(_sid(sid), memory_id, body.on)
    if row is None:
        raise HTTPException(404, "no such memory")
    return row


@app.post("/api/students/{sid}/memory/pause")
def memory_pause(sid: str, body: OnOff) -> dict:
    _mem().set_paused(_sid(sid), body.on)
    return {"paused": body.on}


@app.get("/api/students/{sid}/memory/export")
def memory_export(sid: str) -> dict:
    return _mem().export(_sid(sid))


@app.get("/api/admin/students/{sid}/conversation")
def admin_conversation(sid: str) -> dict:
    """ADM-03: the admin's read view of a student's memory (with its log) and threads (summary, note, sizes)."""
    sid = _sid(sid)
    with db.cursor() as cur:
        cur.execute("SELECT id, memory_id, op, actor, before, after, thread_id, turn_id, at FROM p1_memory_log "
                    "WHERE student_id=%s ORDER BY id DESC LIMIT 200", (sid,))
        mlog = [dict(r) for r in cur.fetchall()]
        cur.execute("SELECT t.id, t.kind, t.surface_key, t.title, t.status, t.closed_reason, t.summary, t.summary_n, "
                    "t.state->>'summary_by' AS summary_by, n.note AS session_note, t.last_turn_at, "
                    "(SELECT count(*) FROM p1_turns u WHERE u.thread_id=t.id) AS turns, "
                    "(SELECT coalesce(sum(u.tokens),0) FROM p1_turns u WHERE u.thread_id=t.id) AS tokens "
                    "FROM p1_threads t LEFT JOIN p1_session_notes n ON n.thread_id=t.id "
                    "WHERE t.student_id=%s ORDER BY t.last_turn_at DESC LIMIT 50", (sid,))
        ths = [dict(r) for r in cur.fetchall()]
    return {"memory": _mem().list_for_you(sid), "memory_log": mlog, "threads": ths}


@app.patch("/api/admin/students/{sid}/memory/{memory_id}")
def admin_memory_edit(sid: str, memory_id: int, body: MemoryEdit) -> dict:
    row, why = _mem().edit(_sid(sid), memory_id, body.model_dump(exclude_none=True), actor="admin")
    if row is None:
        raise HTTPException(404 if why == "no such memory" else 422, why)
    return row


# ---------------- Part 4: proposals, the change log, putting back, nudges ----------------

@app.get("/api/students/{sid}/proposals")
def list_proposals(sid: str) -> list[dict]:
    return proposals.open_for(world(), _sid(sid))


def _proposal_out(w, sid: str, out: dict) -> dict:
    if out.get("status") == "missing":
        raise HTTPException(404, "no such proposal")
    if out.get("status") == "applied" and out.get("changed"):
        from prototype.api import memory_store

        row = proposals.get(out["id"])
        if row and row["kind"] == "change_goal":
            memory_store.goal_changed(sid)
    return out


@app.post("/api/students/{sid}/proposals/{pid}/approve")
def approve_proposal(sid: str, pid: int) -> dict:
    w = world()
    out = _proposal_out(w, _sid(sid), proposals.approve(w, sid, pid))
    with db.cursor() as cur:
        cur.execute("UPDATE p1_proposals SET decided_via='tap' WHERE id=%s AND decided_via IS NULL", (pid,))
    return out


class DeclineIn(BaseModel):
    reason: str = Field("something_else", pattern="^(not_enough_time|not_my_goal|rather_choose|something_else)$")
    note: str | None = Field(None, max_length=200)


@app.post("/api/students/{sid}/proposals/{pid}/decline")
def decline_proposal(sid: str, pid: int, body: DeclineIn) -> dict:
    w = world()
    return _proposal_out(w, _sid(sid), proposals.decline(w, sid, pid, body.reason, body.note or ""))


@app.get("/api/students/{sid}/plan-log")
def plan_log(sid: str, before: int | None = Query(None, ge=1), limit: int = Query(20, ge=1, le=100)) -> dict:
    return planlog.view(world(), _sid(sid), before, limit)


@app.post("/api/students/{sid}/plan-log/{version}/put-back")
def put_back(sid: str, version: int) -> dict:
    w = world()
    out = proposals.put_back(w, _sid(sid), version)
    if out["status"] in ("invalid", "refused"):
        raise HTTPException(422, out.get("blocked_by") or "this change can't be put back")
    if out["status"] == "applied":
        out["entry"] = next((e for e in planlog.view(w, sid, limit=3)["entries"]
                             if e["version"] == out.get("version")), None)
    return out


class ObjectIn(BaseModel):
    note: str | None = Field(None, max_length=300)


@app.post("/api/students/{sid}/plan-log/{version}/object")
def object_to(sid: str, version: int, body: ObjectIn) -> dict:
    planlog.object_to(_sid(sid), version, body.note or "This was marked wrong")
    return {"ok": True}


@app.get("/api/students/{sid}/nudges")
def list_nudges(sid: str) -> list[dict]:
    return nudges.ready(_sid(sid))


@app.post("/api/students/{sid}/nudges/{nid}/{status}")
def mark_nudge(sid: str, nid: int, status: str) -> dict:
    if not nudges.mark(_sid(sid), nid, status):
        raise HTTPException(404, "no such nudge, or that isn't opened or dismissed")
    return {"ok": True}


@app.get("/api/admin/plan-log-stats")
def plan_log_stats() -> dict:
    """§4.7.1 'measure it': per kind and control, how often changes are applied, approved, declined and put back."""
    return planlog.stats()


# ---------------- Part 5 v3/v4: speech in, the voice out, decisions by voice ----------------

@app.get("/api/speech/config")
def speech_config() -> dict:
    from prototype.api.speech import config as speech_cfg

    return speech_cfg.payload()


def _tts_response(ref: str, sid: str | None):
    from prototype.api.speech import spoken, tts

    got = spoken.resolve(ref, sid)
    if got is None:
        raise HTTPException(404, "nothing to say for that ref")
    it = tts.open_stream(*got)
    if it is None:
        raise HTTPException(503, "the voice is not available; captions only")
    return StreamingResponse(it, media_type="audio/L16;rate=24000;channels=1",
                             headers={"cache-control": "no-cache", "x-say-chars": str(len(got[0]))})


@app.get("/api/students/{sid}/speech/tts")
def speech_tts(sid: str, ref: str = Query(..., max_length=80)):
    """Only text the server stored, by reference (§5.3): no text parameter exists."""
    return _tts_response(ref, _sid(sid))


@app.get("/api/speech/tts")
def speech_tts_fixed(ref: str = Query(..., pattern="^tpl:[a-z_.]+$")):
    """Fixed lines (onboarding steps and the like) need no student."""
    return _tts_response(ref, None)


class ServerSay(BaseModel):
    """Admin > Speech lab only (§5.20): any text, to time the server voice. Never reached by a student's page."""
    engine: str = Field(pattern="^(supertonic|kokoro)$")
    voice: str | None = Field(None, max_length=20)
    steps: int | None = Field(None, ge=2, le=10)
    text: str = Field(min_length=1, max_length=400)


@app.get("/api/admin/speech/server")
def admin_speech_server() -> dict:
    """The tts container: is it up, which engines it loaded, their threads and load times."""
    from prototype.api.speech import config as speech_cfg

    s = speech_cfg.get_speech_settings()
    body = speech_cfg.server_voice()
    return {"up": body is not None, "where": s.tts_where, "engine": s.tts_engine,
            "engines": (body or {}).get("engines", {})}


@app.post("/api/admin/speech/say")
def admin_speech_say(body: ServerSay):
    from prototype.api.speech import tts

    it = tts.open_stream(body.text, "en", body.engine, body.voice, body.steps, fresh=True)  # time the model, not the cache
    if it is None:
        raise HTTPException(503, "the server voice is not running")
    return StreamingResponse(it, media_type="audio/L16;rate=24000;channels=1", headers={"cache-control": "no-cache"})


def _say_response(ref: str, sid: str | None) -> dict:
    from prototype.api.speech import spoken

    got = spoken.resolve(ref, sid)
    if got is None:
        raise HTTPException(404, "nothing to say for that ref")
    return {"say": got[0], "lang": got[1]}


@app.get("/api/students/{sid}/speech/say")
def speech_say(sid: str, ref: str = Query(..., max_length=80)) -> dict:
    """Part 5 v4 §5.5: the stored text of a line, for the browser's own voice (Kokoro). By reference only, like the
    tts route: the voice still says only what the server stored."""
    return _say_response(ref, _sid(sid))


@app.get("/api/speech/say")
def speech_say_fixed(ref: str = Query(..., pattern="^tpl:[a-z_.]+$")) -> dict:
    return _say_response(ref, None)


class SpeechPrefs(BaseModel):
    speech_on: bool | None = None
    speech_lang: str | None = Field(None, pattern="^(en|hi)$")
    speech_light: bool | None = None
    voice_mode: str | None = Field(None, pattern="^(hold|hands_free)$")
    voice_patience: str | None = Field(None, pattern="^(quick|normal|patient)$")  # hands-free: how long a pause may be


@app.get("/api/students/{sid}/speech")
def speech_prefs(sid: str) -> dict:
    from prototype.api.speech.config import get_speech_settings

    default_on = get_speech_settings().default_on
    with db.cursor() as cur:
        cur.execute("SELECT speech_on, speech_chosen, speech_lang, speech_light, voice_mode, voice_patience "
                    "FROM p1_instructions "
                    "WHERE student_id=%s", (_sid(sid),))
        r = cur.fetchone()
    if not r:
        return {"speech_on": default_on, "speech_lang": "en", "speech_light": False, "voice_mode": "hold",
                "voice_patience": "normal"}
    out = dict(r)
    chosen = out.pop("speech_chosen")
    if not chosen:  # Part 5 v4: SPEECH_DEFAULT_ON until the student turns speech on or off themselves
        out["speech_on"] = default_on
    return out


@app.post("/api/students/{sid}/speech")
def set_speech_prefs(sid: str, body: SpeechPrefs) -> dict:
    sid = _sid(sid)
    vals = body.model_dump(exclude_none=True)
    if "speech_on" in vals:
        vals["speech_chosen"] = True
    if vals:
        cols = ", ".join(vals)
        with db.cursor() as cur:
            cur.execute(f"INSERT INTO p1_instructions (student_id, {cols}) VALUES (%s{', %s' * len(vals)}) "
                        f"ON CONFLICT (student_id) DO UPDATE SET " + ", ".join(f"{k}=EXCLUDED.{k}" for k in vals),
                        (sid, *vals.values()))
    return speech_prefs(sid)


class SpokenUpto(BaseModel):
    turn_id: str = Field(max_length=64)
    upto: int = Field(ge=0, le=500)


@app.post("/api/students/{sid}/speech/spoken-upto")
def spoken_upto(sid: str, body: SpokenUpto) -> dict:
    """Barge-in (§5.8): how far the reply was spoken before the student talked over it."""
    from psycopg.types.json import Jsonb

    with db.cursor() as cur:
        cur.execute("UPDATE p1_turns SET reply = coalesce(reply, '{}'::jsonb) || %s WHERE student_id=%s "
                    "AND client_turn_id=%s AND role='professor'", (Jsonb({"spoken_upto": body.upto}), _sid(sid),
                                                                   body.turn_id))
    return {"ok": True}


@app.post("/api/students/{sid}/voice/pending/{pid}/confirm")
def voice_confirm_tap(sid: str, pid: int) -> dict:
    """The Confirm bar under a read-back: a tap works at any time before expiry (§5.5 step 7)."""
    from prototype.api.voice import pending

    out = pending.confirm(world(), _sid(sid), "", by="tap", pending_id=pid)
    if out["status"] == "none":
        raise HTTPException(404, "nothing waiting to confirm")
    return out


@app.post("/api/students/{sid}/voice/pending/{pid}/cancel")
def voice_cancel_tap(sid: str, pid: int) -> dict:
    from prototype.api.voice import pending

    out = pending.cancel(_sid(sid), "tap_cancel", by="tap", pending_id=pid)
    if out["status"] == "none":
        raise HTTPException(404, "nothing waiting")
    return out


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
    before_v = w.latest(_sid(sid))[0]
    out = reasons.scrub(w.simulate_week(sid, body.quality))
    for v in range(before_v + 1, out["version_to"] + 1):  # Part 4 §4.7.3: every evidence version gets its row
        planlog.record(w, sid, {"changed": True, "version": v}, origin="evidence", kind="evidence", control="log_only")
    out["change"] = views.change_card(w, sid, out["version_to"]) if out["version_to"] != out["version_from"] else None
    out["day"] = w.clock(sid)
    return out


@app.post("/api/admin/reset")
def reset() -> dict:
    """Back to the initial seed, everything included (T153, DECISIONS Reset-1): prototype/api/reset.py."""
    from prototype.api import reset as judge_reset

    return judge_reset.run()


class ScoreEdit(BaseModel):
    student_id: str
    event_id: int
    score: float = Field(ge=0, le=100)


@app.post("/api/admin/score")
def admin_score(body: ScoreEdit) -> dict:
    """Kept for old callers; the edit goes through C1's audited path (/api/admin/edit/score)."""
    _sid(body.student_id)
    return admin_edit.edit_score(admin_edit.ScoreIn(**body.model_dump()))


@app.get("/api/models")
def models() -> dict:
    """T008 / R-046, for the model and effort picker: the models the app may use, the efforts each takes, and whether
    to show a picker at all (hidden with one model). The effort pick changes only the reply the student reads."""
    from prototype.api.config import EFFORTS
    from prototype.api.modeldoor import registry
    from prototype.api.modeldoor.capabilities import capabilities

    llm = get_llm()
    if llm is None:
        return {"models": [], "default": None, "show_picker": False, "effort_applies_to": []}
    out = []
    for m in llm.allowed_models():
        c = capabilities(m)
        out.append({"id": m, "efforts": list(EFFORTS) if (c.get("reasoning") or llm.ds.llm_fake) else [],
                    "tools": bool(c.get("tools"))})
    return {"models": out, "default": llm.ds.llm_model or None, "show_picker": len(out) > 1,
            "effort_applies_to": sorted(n for n, c in registry.CALLS.items() if c.student_effort)}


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
    from prototype.api.config import get_door_settings
    from prototype.api.modeldoor.capabilities import capabilities

    from prototype.api import degraded, jobs

    students = []
    for sid in w.student_ids:
        plan = w.store.latest_plan(sid)
        students.append({"id": sid, "day": w.clock(sid), "version": plan[0] if plan else None})

    return {"llm": {**(llm.status() if llm else {"model": None}), "preflight": preflight(),
                    "capabilities": capabilities(get_door_settings().llm_model or None)},
            # 6.4 audit leaks: what quietly did less than it should (search, embedding, memory, jobs, slots, dropped
            # parameters, unknown cost, removed personal details), last 24 h, and jobs that gave up
            "degraded": degraded.summary(), "failed_jobs": jobs.failed(10),
            # T156 (F2): today's real calls, embeddings and dollars against the caps, and the students nearest theirs
            "budget": llm_budget(),
            "engine": {"preset": w.preset, "proof_rule": engine_settings.PRESETS[w.preset]["proof_rule"],
                       "learning": core_loop_runtime.status()},  # the live learning engine, its bank and versions
            "tracing": {"on": on, "why": why},
            "explanations": expl, "flags": flags,
            "students": students}
