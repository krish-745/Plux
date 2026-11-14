"""The Professor's FastAPI server. For now it serves the /admin-test lab API; the Professor turn joins it later.

Run from the professor/ folder:  uvicorn professor.server:create_app --factory --port 8000 --reload
"""

from __future__ import annotations

import json
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import tracing
from .config import Settings, has_provider_key, load_settings
from .graph import Graph
from .pg_graph import PgGraph
from .ask import NoteIndex, ask
from .agent import agent_turn
from .chat import turn as code_turn
from . import memory as mem
from .guidance import Guide
from .students import Students
from .plan import Planner
from .llm import ModelDoor
from .reset import ResetStep, default_steps, run_reset
from .store import Store


class LlmRequest(BaseModel):
    user: str = Field(min_length=1, max_length=20000)
    system: str = Field(default="You are a helpful assistant.", max_length=20000)
    model: str | None = None
    use_cache: bool = True
    fake: bool | None = None


class ResetRequest(BaseModel):
    scope: str = "students"
    clear_references: bool = False
    confirm: bool = False


class PlanRequest(BaseModel):
    programme: str = "cse"
    goal: str = "goal_software_engineer"
    done_courses: list[str] = Field(default_factory=list, max_length=100)
    proven_topics: list[str] = Field(default_factory=list, max_length=500)
    minutes: int = Field(default=30, ge=0, le=240)
    steps: int = Field(default=10, ge=1, le=40)
    with_materials: int = Field(default=3, ge=0, le=10)  # steps that get their notes and questions fetched
    explain: bool = False  # one model call that tells the student the plan in plain words
    model: str | None = None
    fake: bool | None = None


EXPLAIN_SYSTEM = (
    "You are Funda's Professor. Tell a student their next study steps in plain, warm words, in under 150 words. "
    "Use only the facts in the JSON you are given: the topic names, their order and the reason codes "
    "(learn = new, test_out = they said they know it so prove it quickly, practise = not yet at the bar, "
    "unblock = a prerequisite they are stuck on, review = due for review). Do not add topics, numbers or advice "
    "that is not in the facts."
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=4, ge=1, le=8)
    model: str | None = None
    fake: bool | None = None
    use_cache: bool = True


class ChatRequest(BaseModel):
    conversation_id: int | None = None
    message: str = Field(min_length=1, max_length=2000)
    model: str | None = None
    fake: bool | None = None
    use_cache: bool = True


class MemoryRequest(BaseModel):
    type: str | None = None
    name: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=200)
    body: str | None = Field(default=None, max_length=1000)


class ReferenceRequest(BaseModel):
    kind: str = Field(min_length=1, max_length=40)
    payload: dict[str, Any]


UNTRACED = {"/api/health"}


def _source(graph: Any) -> str:
    return "postgres" if isinstance(graph, PgGraph) else "files"


def create_app(settings: Settings | None = None, store: Store | None = None, door: ModelDoor | None = None,
               reset_steps: list[ResetStep] | None = None, graph: Graph | PgGraph | None = None,
               students: Students | None = None) -> FastAPI:
    settings = settings or load_settings()
    store = store or Store(settings.data_dir)
    door = door or ModelDoor(settings, store)
    if graph is None:
        if settings.graph_source == "postgres":
            graph = PgGraph(settings.database_url, reload_cmd=settings.kg_reload_cmd,
                            reload_cwd=settings.kg_reload_cwd)
        else:
            graph = Graph(settings.kg_dir)
        graph.load()
    students_error = None
    if students is None and isinstance(graph, PgGraph):
        students = Students(graph.database_url)
    if students is not None:
        try:
            students.migrate()  # the student_* tables next to the graph (professor/migrations)
        except Exception as exc:  # noqa: BLE001 - shown on the lab page
            students_error = f"Student tables unavailable: {type(exc).__name__}: {str(exc)[:200]}"
            students = None
    steps = reset_steps if reset_steps is not None else default_steps(store, graph, students)

    @asynccontextmanager
    async def lifespan(_: FastAPI):  # type: ignore[no-untyped-def]
        yield
        tracing.flush()  # send what is buffered before the process exits

    app = FastAPI(title="Funda Professor", version="0.1.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["*"])

    @app.middleware("http")
    async def trace_requests(request: Request, call_next):  # type: ignore[no-untyped-def]
        """One Langfuse trace per API request when tracing is on (D015): route template, method, status and
        latency only, never bodies, query strings, headers or cookies. Model calls and lookups nest under it."""
        if request.url.path in UNTRACED or request.method == "OPTIONS" or not tracing.status()[0]:
            return await call_next(request)
        start = time.perf_counter()
        with tracing.observe(f"{request.method} request", as_type="span") as obs:
            response = await call_next(request)
            route = getattr(request.scope.get("route"), "path", None) or "unmatched"
            tracing.update(obs, name=f"{request.method} {route}", output={"status": response.status_code},
                           metadata={"route": route, "method": request.method, "status": response.status_code,
                                     "latency_ms": round((time.perf_counter() - start) * 1000, 1)},
                           level="ERROR" if response.status_code >= 500 else None)
        return response


    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"ok": True}

    # -- model door ----------------------------------------------------------------------------
    @app.get("/api/lab/models")
    def models() -> dict[str, Any]:
        on, why = tracing.status()
        return {
            "tracing": {"on": on, "why": why},
            "default": settings.llm_model or None,
            "models": door.allowed_models(),
            "fake_mode": settings.llm_fake,
            "reasoning_effort": settings.llm_reasoning_effort or None,
            "key_present": has_provider_key(),
            "daily_cap": settings.llm_daily_cap,
            "real_calls_today": store.real_calls_today(),
        }

    @app.post("/api/lab/llm")
    def send(req: LlmRequest) -> dict[str, Any]:
        result = door.complete_text(call_type="lab", system=req.system, user=req.user, model=req.model,
                                    use_cache=req.use_cache, fake=req.fake)
        return result.to_dict()

    @app.get("/api/lab/calls")
    def calls(limit: int = 50) -> dict[str, Any]:
        return {"calls": store.recent_calls(max(1, min(limit, 500))), "today": store.summary_today()}

    # -- graph lookups (read-only, stream 4's built files) ----------------------------------------
    @app.get("/api/lab/graph")
    def graph_info() -> dict[str, Any]:
        return graph.info()

    @app.post("/api/lab/graph/reload")
    def graph_reload() -> dict[str, Any]:
        return graph.load()  # re-read files or recount the tables; the seed reload is reset's job

    @app.get("/api/lab/graph/{programme}/search")
    def graph_search(programme: str, q: str = "", kind: str | None = None, limit: int = 20) -> dict[str, Any]:
        with tracing.observe("graph.search", as_type="retriever",
                             input={"programme": programme, "q": q, "kind": kind, "limit": limit}) as obs:
            started = time.perf_counter()
            try:
                results = graph.search(programme, q, kind, max(1, min(limit, 100)))
            except KeyError as e:
                tracing.update(obs, level="WARNING", status_message=e.args[0])
                raise HTTPException(404, e.args[0]) from e
            tracing.update(obs, output={"results": len(results), "ids": [r["id"] for r in results[:10]]},
                           metadata={"source": _source(graph), "ms": round((time.perf_counter() - started) * 1000, 2)})
        return {"results": results}

    @app.get("/api/lab/graph/{programme}/node/{node_id}")
    def graph_node(programme: str, node_id: str) -> dict[str, Any]:
        with tracing.observe("graph.lookup", as_type="retriever",
                             input={"programme": programme, "node_id": node_id}) as obs:
            try:
                r = graph.lookup(programme, node_id)
            except KeyError as e:
                tracing.update(obs, level="WARNING", status_message=e.args[0])
                raise HTTPException(404, e.args[0]) from e
            tracing.update(obs, output={"kind": r["node"]["kind"],
                                        "lists": {k: v["count"] for k, v in r["lists"].items()}},
                           metadata={"source": _source(graph), "ms": r["lookup_ms"]})
        return r

    # -- make a plan: real graph -> engine -> retrieval -> model ----------------------------------
    planner = Planner(graph, settings.engine_dir) if isinstance(graph, PgGraph) else None

    def _need_planner() -> Planner:
        if planner is None:
            raise HTTPException(409, "Planning reads the graph database: set PROFESSOR_GRAPH_SOURCE=postgres.")
        return planner

    @app.get("/api/lab/plan/options")
    def plan_options() -> dict[str, Any]:
        return _need_planner().options()

    @app.post("/api/lab/plan")
    def make_plan(req: PlanRequest) -> dict[str, Any]:
        p = _need_planner()
        with tracing.observe("engine.plan", as_type="chain",
                             input={"programme": req.programme, "goal": req.goal, "done_courses": len(req.done_courses),
                                    "proven_topics": len(req.proven_topics), "minutes": req.minutes}) as obs:
            result = p.plan(programme=req.programme, goal=req.goal, done_courses=req.done_courses,
                            proven_topics=req.proven_topics, minutes=req.minutes, steps=req.steps)
            if not result.get("ok"):
                tracing.update(obs, level="WARNING", status_message=result.get("error"))
                return result
            tracing.update(obs, output={"steps": [(s["kind"], s.get("topic", {}).get("id")) for s in result["steps"]]},
                           metadata=result["timing"])
        started = time.perf_counter()
        for s in result["steps"][: req.with_materials]:
            ids = [k["id"] for k in s.get("skills", [])]
            with tracing.observe("plan.materials", as_type="retriever", input={"skills": ids}) as obs:
                s["materials"] = p.materials(ids)
                tracing.update(obs, output={k: [i["id"] for i in v] for k, v in s["materials"].items()})
        result["timing"]["materials_ms"] = round((time.perf_counter() - started) * 1000)
        if req.explain:
            facts = {"goal": result["goal"]["name"], "minutes_per_session": req.minutes,
                     "steps": [{"n": s["n"], "do": s["kind"], "topic": s.get("topic", {}).get("name"),
                                "course": s.get("course"), "why": s["reason"]} for s in result["steps"][:6]]}
            call = door.complete_text(call_type="plan_explain", system=EXPLAIN_SYSTEM,
                                      user=json.dumps(facts, ensure_ascii=False), model=req.model, fake=req.fake)
            result["explanation"] = call.to_dict()
        return result

    # -- ask the Professor: our notes -> model -> citations, every step shown --------------------
    notes_index = NoteIndex(graph) if isinstance(graph, PgGraph) else None

    @app.post("/api/lab/ask")
    def ask_professor(req: AskRequest) -> dict[str, Any]:
        if notes_index is None:
            raise HTTPException(409, "Asking reads the notes in the graph database: set PROFESSOR_GRAPH_SOURCE=postgres.")
        with tracing.observe("professor.ask", as_type="chain", input={"question_chars": len(req.question), "k": req.k}) as obs:
            result = ask(notes_index, door, req.question, k=req.k, model=req.model, fake=req.fake,
                         use_cache=req.use_cache, tracing=tracing)
            tracing.update(obs, output={"sources": [n["id"] for n in result["sources"]],
                                        "citations": result["citations"]},
                           level=None if result["ok"] else "ERROR")
        return result

    # -- chat with the Professor: guidance, multi-turn, one test student per conversation --------
    guide = Guide(graph, planner, students, door) if planner is not None and students is not None else None

    def _need_students() -> Students:
        if students is None:
            raise HTTPException(409, students_error or "Student data needs PROFESSOR_GRAPH_SOURCE=postgres.")
        return students

    @app.post("/api/lab/chat")
    def chat(req: ChatRequest) -> dict[str, Any]:
        st = _need_students()
        if guide is None or notes_index is None:
            raise HTTPException(409, "The chat needs the graph database and the engine.")
        with tracing.observe("professor.turn", as_type="chain",
                             input={"conversation_id": req.conversation_id, "message_chars": len(req.message)}) as obs:
            try:
                chat_turn = agent_turn if settings.chat_mode == "agent" else code_turn
                out = chat_turn(students=st, door=door, planner=planner, notes_index=notes_index, guide=guide,
                                conversation_id=req.conversation_id, message=req.message, model=req.model,
                                fake=req.fake, use_cache=req.use_cache)
            except KeyError as e:
                raise HTTPException(404, e.args[0]) from e
            last = out["conversation"]["turns"][-1]["meta"]
            tracing.update(obs, output={"kind": last.get("kind"), "steps": [t["step"] for t in last.get("trace", [])]})
        return out

    @app.get("/api/lab/chats")
    def chats() -> dict[str, Any]:
        return {"conversations": _need_students().conversations()}

    @app.get("/api/lab/chats/{cid}")
    def chat_get(cid: int) -> dict[str, Any]:
        conv = _need_students().conversation(cid)
        if conv is None:
            raise HTTPException(404, "No conversation with that id.")
        return {"conversation": conv}

    # -- students: what is saved about each test student -----------------------------------------
    @app.get("/api/lab/students")
    def students_list() -> dict[str, Any]:
        return {"students": _need_students().profiles(), "error": students_error}

    @app.get("/api/lab/students/{sid}")
    def student_get(sid: str) -> dict[str, Any]:
        st = _need_students()
        prof = st.profile(sid)
        if prof is None:
            raise HTTPException(404, "No student with that id.")
        courses = st.courses_done(sid)
        evidence = st.evidence(sid)
        names = {c["id"]: c for c in (planner.options().get("courses", []) if planner else [])}
        out: dict[str, Any] = {
            "profile": prof,
            "courses_done": [{"id": c, "name": names.get(c, {}).get("name", c),
                              "semester": names.get(c, {}).get("semester")} for c in courses],
            "evidence": {"rows": len(evidence), "by_source": {}},
            "sessions": [], "plans": st.plans(sid), "topics": None, "readiness": None, "next_step": None,
            "memories": st.memories(sid),
        }
        for e in evidence:
            key = f"{e['source']} {'pass' if e['passed'] else 'fail'}"
            out["evidence"]["by_source"][key] = out["evidence"]["by_source"].get(key, 0) + 1
        attempts = st.attempts(sid=sid)
        texts: dict[str, str] = {}
        for qid in {a["question_id"] for a in attempts}:
            try:
                texts[qid] = (guide.question(qid)["text"] or "")[:160] if guide else qid
            except KeyError:
                texts[qid] = qid
        for sess in st.sessions(sid):
            sess["attempts"] = [{**a, "question": texts.get(a["question_id"], a["question_id"])}
                                for a in attempts if a["session_id"] == sess["id"]]
            out["sessions"].append(sess)
        if prof["programme"] and prof["goal_id"] and planner is not None:
            plan = planner.plan(programme=prof["programme"], goal=prof["goal_id"], done_courses=courses,
                                evidence_rows=evidence, steps=1, with_states=True)
            if plan.get("ok"):
                out["topics"] = plan["states"]
                out["readiness"] = plan["journey"]["readiness_now"]
                out["next_step"] = plan["steps"][0]
        return out

    # -- a student's memory: they can see, add, edit and delete every fact ----------------------
    @app.post("/api/lab/students/{sid}/memories")
    def memory_add(sid: str, req: MemoryRequest) -> dict[str, Any]:
        st = _need_students()
        if st.profile(sid) is None:
            raise HTTPException(404, "No student with that id.")
        clean, why = mem.check(req.type or "", req.name or req.description or "", req.description or "", req.body or "")
        if clean is None:
            raise HTTPException(400, f"Not saved: {why}")
        row, created = st.save_memory(sid, clean["type"], clean["name"], clean["description"], clean["body"], "student")
        return {"memory": row, "created": created}

    @app.put("/api/lab/students/{sid}/memories/{mid}")
    def memory_edit(sid: str, mid: int, req: MemoryRequest) -> dict[str, Any]:
        st = _need_students()
        m = st.memory(mid)
        if m is None or m["student_id"] != sid:
            raise HTTPException(404, "No such memory.")
        merged = {k: getattr(req, k) if getattr(req, k) is not None else m[k] for k in ("type", "description", "body")}
        clean, why = mem.check(merged["type"], m["name"], merged["description"], merged["body"])
        if clean is None:
            raise HTTPException(400, f"Not saved: {why}")
        return {"memory": st.update_memory(mid, type=clean["type"], description=clean["description"], body=clean["body"])}

    @app.delete("/api/lab/students/{sid}/memories/{mid}")
    def memory_delete(sid: str, mid: int) -> dict[str, Any]:
        st = _need_students()
        m = st.memory(mid)
        if m is None or m["student_id"] != sid:
            raise HTTPException(404, "No such memory.")
        st.delete_memory(mid)
        return {"deleted": mid}

    # -- references: one saved result per test -------------------------------------------------
    @app.get("/api/lab/references")
    def references() -> dict[str, Any]:
        return store.list_references()

    @app.put("/api/lab/references/{test_key}")
    def set_reference(test_key: str, req: ReferenceRequest) -> dict[str, Any]:
        if not test_key.strip() or len(test_key) > 120:
            raise HTTPException(400, "Give the test a short name.")
        return store.set_reference(test_key, req.kind, req.payload)

    @app.delete("/api/lab/references/{test_key}")
    def delete_reference(test_key: str) -> dict[str, Any]:
        if not store.delete_reference(test_key):
            raise HTTPException(404, "No reference with that name.")
        return {"deleted": test_key}

    # -- reset ---------------------------------------------------------------------------------
    @app.post("/api/lab/reset")
    def reset(req: ResetRequest) -> dict[str, Any]:
        if not req.confirm:
            raise HTTPException(400, "Reset needs confirm=true.")
        with tracing.observe("lab.reset", input={"scope": req.scope, "clear_references": req.clear_references}) as obs:
            try:
                result = run_reset(steps, store, req.scope, req.clear_references)
            except ValueError as e:
                tracing.update(obs, level="WARNING", status_message=str(e))
                raise HTTPException(400, str(e)) from e
            tracing.update(obs, output=result)
        return result

    return app
