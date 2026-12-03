"""DEMO-BOARD: one page where the tech lead can try the generative Board on the real agent and the real model.

Kept apart from the product: nothing is mounted unless FUNDA_DEMO_BOARD=1, and no existing route changes.

    GET  /demo/board         the page (prototype/demo/board.html, one file, no network loads)
    POST /demo/board/turn    {student_id, text} -> {reply, tools, steps, scene, sources, cites}
    POST /demo/board/answer  {session_id, beat, response} -> {correct, answer, record}

A turn runs the same code as /api/plux/turn (plux.agent.run_turn with the router's context). Then code, not the model,
picks what to draw: the skill the agent opened or showed, else the first skill ground() resolved that has a Board
scene. ground() (kb, T120) also gives the taught material and its page citations. The Board runtime asks the model for
a scene script, validates it (board/runtime.py) and falls back to the stock scene on a reject. Grading is code:
each graded beat keeps its check on the server, and the page only ever sees the options.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

log = logging.getLogger(__name__)

PAGE = Path(__file__).resolve().parents[1] / "demo" / "board.html"
DEFAULT_STUDENT = "S028"  # the software-engineer walk-through student: a CS goal, CSX03's notes cover search trees
STARTER = "Teach me binary search trees"
SCENE_CALL = "course_draft"  # an existing registry row (shared, cacheable); the registry stays as the tech lead set it
SESSIONS_MAX = 128
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])")
NO_SOURCES = {"no_node", "low_rank"}  # ground() found nothing it trusts: show no citations rather than near misses


def enabled() -> bool:
    return os.environ.get("FUNDA_DEMO_BOARD", "").strip().lower() in ("1", "true", "yes", "on")


class TurnBody(BaseModel):
    student_id: str = Field(default=DEFAULT_STUDENT, min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=2000)


class AnswerBody(BaseModel):
    session_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    beat: int = Field(ge=0, le=16)
    response: str = Field(min_length=1, max_length=64)


# -- the scene writer ---------------------------------------------------------------------------------------------
SCENE_SYSTEM = """You write one Board lesson as a JSON scene script. Reply with the JSON object only.

The Board draws checked components; code computes every answer, so never state one. Shape:
{"v":1,"skill_id":<given>,"title":<short>,"beats":[{"name":<beat>,"commands":[...]}, ...]}
Beats, 3 to 6, unique, in this order of use: placement, why, build, rule, your_turn, feedback, transfer, say_back.
The first beat is "placement", the last is "transfer". placement, your_turn and transfer each END with a board_ask, and
no other beat has an ask. transfer must board_variant the component first (new data, a different answer), then ask.

Commands (exact keys, nothing else):
 {"command":"board_layout","template":"single"}
 {"command":"board_draw","id":"example","slot":"main","data":<component>}
 {"command":"board_say","text":<one or two short sentences, at most 280 chars>}
 {"command":"board_write","id":<new id>,"near":"example","style":"rule"|"plain"|"muted","content":<text>}
 {"command":"board_point","target":"example.node:8"}   (targets: "example" or a part: node:<key> for a tree)
 {"command":"board_mark","target":"example.node:8","style":"circle"|"underline"|"highlight"}
 {"command":"board_step","component_id":"example","op":"insert","value":<int>}   (tree only; not the asked key)
 {"command":"board_cite","citation_id":<one of the given note ids>}
 {"command":"board_clear","region":"all","keep":["example"]}
 {"command":"board_variant","component_id":"example","data":<same component, new numbers>}
 {"command":"board_ask","component_id":"example","ask":"choose"}   ("choose" for tree, funnel, contrast and rice;
   "fill" for numbers)
Components: tree {"component":"tree","keys":[ints, first is the root, 3 to 7],"insert":int not in keys}.
 funnel {"component":"funnel","stages":[{"label","count"}...3-6, counts never rise]}.
 stack {"component":"stack","function":"factorial"|"sum","n":2-6}.
Rules the validator enforces: a "rule" write is at most 9 words; say and write text has no < or > and no links; to
point inside a sentence wrap words as <f ref="example.node:8">this node</f> (at most 2 per sentence); every number
in a board_say must appear in the drawn data or the student's message; never write "the answer is"; ids are
lowercase. Keep the whole script under 1,500 characters of narration. Teach from the given notes, in plain words."""

EXAMPLE = {
    "v": 1, "skill_id": "bst_search_insert", "title": "Where does a new key go?",
    "beats": [
        {"name": "placement", "commands": [
            {"command": "board_layout", "template": "single"},
            {"command": "board_draw", "id": "example", "slot": "main",
             "data": {"component": "tree", "keys": [8, 3, 10, 1, 6], "insert": 7}},
            {"command": "board_say", "text": "Here is a search tree. Before I explain, where would you put 7?"},
            {"command": "board_ask", "component_id": "example", "ask": "choose"}]},
        {"name": "build", "commands": [
            {"command": "board_say", "text": "Start at <f ref=\"example.node:8\">the root</f>. Smaller keys go left."},
            {"command": "board_write", "id": "rule", "near": "example", "style": "rule",
             "content": "Smaller goes *left*. Bigger goes *right*."}]},
        {"name": "transfer", "commands": [
            {"command": "board_clear", "region": "all", "keep": ["example"]},
            {"command": "board_variant", "component_id": "example",
             "data": {"component": "tree", "keys": [20, 12, 30, 25, 40], "insert": 27}},
            {"command": "board_ask", "component_id": "example", "ask": "choose"}]},
    ],
}


def _parse(text: str) -> dict:
    from prototype.api.board.runtime import SceneRejected

    body = (text or "").strip()
    if body.startswith("```"):
        body = re.sub(r"^```(?:json)?\s*|\s*```$", "", body)
    start, end = body.find("{"), body.rfind("}")
    try:
        draft = json.loads(body[start:end + 1]) if start >= 0 else None
    except ValueError:
        draft = None
    if not isinstance(draft, dict):
        raise SceneRejected("L1: the reply was not one JSON object")
    return draft


def scene_writer(skill_name: str, notes: list[dict], text: str, used: dict):
    """A Proposer for board.runtime.select_scene: one model call per try through the door. `used` counts the calls."""

    def propose(skill_id: str, repair: str | None) -> dict | None:
        from prototype.api.llm import get_llm

        llm = get_llm()
        if llm is None:
            return None
        user = {"skill_id": skill_id, "skill": skill_name, "student_message": text[:300],
                "notes": [{"id": n["id"], "text": n["text"][:700]} for n in notes[:3]],
                "example_scene": EXAMPLE}
        if repair:
            user["previous_attempt_rejected_because"] = repair
        used["calls"] = used.get("calls", 0) + 1
        r = llm.door.complete_text(call_type=SCENE_CALL, system=SCENE_SYSTEM,
                                   user=json.dumps(user, ensure_ascii=False))
        if not r.ok:
            used["error"] = (r.error_kind or "error")
            return None  # select_scene then falls back to the stock scene
        return _parse(r.text)

    return propose


# -- sessions: a drawn scene and the student's answers, in memory, never sent to the page with their checks ---------
class _Store:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.items: OrderedDict[str, dict] = OrderedDict()

    def put(self, scene, student_id: str) -> str:
        sid = uuid4().hex
        with self.lock:
            self.items[sid] = {"scene": scene, "student_id": student_id, "answers": [], "at": time.time()}
            while len(self.items) > SESSIONS_MAX:
                self.items.popitem(last=False)
        return sid

    def get(self, sid: str) -> dict | None:
        with self.lock:
            return self.items.get(sid)


STORE = _Store()
_SCENES: dict[tuple, Any] = {}  # (skill, citations) -> a validated model scene: a retry never pays twice


def _trim(v: Any, depth: int = 0) -> Any:
    """Tool results as the page shows them: long strings and lists cut, nothing else changed."""
    if isinstance(v, str):
        return v if len(v) <= 400 else v[:400] + "…"
    if isinstance(v, list):
        return [_trim(x, depth + 1) for x in v[:8]] + (["…"] if len(v) > 8 else [])
    if isinstance(v, dict) and depth < 6:
        return {k: _trim(x, depth + 1) for k, x in v.items()}
    return v


def _source(p: dict) -> dict:
    src = (p.get("sources") or [{}])[0] or {}
    title = src.get("label") or src.get("title") or src.get("name") or p.get("id")
    return {"id": p["id"], "title": title, "pages": p.get("pages") or src.get("pages") or [],
            "course": src.get("course_code"), "kind": src.get("kind"), "url": src.get("url"),
            "snippet": re.sub(r"\s+", " ", p.get("text") or "")[:320]}


def _ground(student_id: str, text: str) -> tuple[Any, list[dict], str | None, list[str]]:
    """ground() over the student's visible graphs: (Grounding or None, shaped passages, error)."""
    from kb.ground import ground

    from prototype.api import engine, retrieval_port, retrieve

    try:
        profile = engine.world().profile(student_id)
        graphs = retrieve.graphs_for(profile)
        g = ground(graphs, text, k=3)
        rows = [] if g.fallback in NO_SOURCES else retrieval_port._shape(g.passages[:3])
        try:  # the skills under the top nodes (a topic stands for its skills), as ground() scopes its passages
            from kb import retrieve as kb_retrieve

            near = kb_retrieve._skills_of(graphs, g.nodes[:8])
        except Exception:  # noqa: BLE001
            near = []
        return g, rows, None, near
    except Exception as e:  # noqa: BLE001  the Board still draws its stock scene without notes
        log.warning("demo ground failed", exc_info=True)
        return None, [], type(e).__name__, []


def _pick_skill(out, grounding, near: list[str] = ()) -> tuple[str | None, str]:
    """Which skill to draw, and why. Agent first (a lesson it opened, then cards it showed), then ground()."""
    from prototype.api.board.runtime import base_skill_ids
    from prototype.api.board.stock import stock_scenes

    from prototype.api.plux import kgdata

    stock, base = stock_scenes(), base_skill_ids()
    agent = []
    for s in (out.shows if out else []):
        if s["kind"] == "lesson":
            agent.append(s["data"].get("card"))
        elif s["kind"] in ("cards", "map"):
            agent += list(s["data"].get("ids") or [])
    grounded = list(grounding.skills) if grounding is not None else []
    # A skill the Board has checked components for beats a closer skill it would have to improvise: "binary search
    # trees" grounds to binary_search first, but bst_search_insert sits under the same top nodes.
    for source, ids in (("agent", agent), ("ground", grounded), ("ground_near", near)):
        for i in ids:
            if i in stock:
                return i, source
    for source, ids in (("agent", agent), ("ground", grounded)):
        for i in ids:
            if i in base and i in kgdata.graph().names:
                return i, source
    return None, "none"


def _scene(skill: str, rows: list[dict], text: str) -> tuple[Any, dict]:
    from prototype.api.board.runtime import select_scene
    from prototype.api.board.stock import stock_scenes
    from prototype.api.config import get_door_settings
    from prototype.api.plux import kgdata

    cites = frozenset(r["id"] for r in rows)
    numbers = frozenset(m.group() for m in NUMBER.finditer(text))
    key = (skill, cites)
    info: dict = {"skill": skill, "name": kgdata.graph().names.get(skill, skill)}
    if key in _SCENES:
        info.update(source="model", cached=True)
        return _SCENES[key], info
    used: dict = {}
    s = get_door_settings()
    live = bool(s.models) and not s.llm_fake
    t = time.monotonic()
    scene = select_scene(skill, propose=scene_writer(info["name"], rows, text, used) if live else None,
                         citations=cites, student_numbers=numbers)
    info["ms"] = int((time.monotonic() - t) * 1000)
    info["model_calls"] = used.get("calls", 0)
    if used.get("error"):
        info["model_error"] = used["error"]
    if scene is None:
        info["source"] = "none"
    elif scene is stock_scenes().get(skill):
        info["source"] = "stock"
        info["why_stock"] = ("fake model" if not live else
                             "model failed validation twice" if used.get("calls", 0) >= 2 else "model unavailable")
    else:
        info["source"] = "model"
        _SCENES[key] = scene
    return scene, info


def _scene_payload(scene, session_id: str) -> dict:
    return {"session_id": session_id, "skill_id": scene.skill_id, "title": scene.title,
            "beats": [{**b.payload, "graded": b.check is not None} for b in scene.beats]}


def turn(body: TurnBody) -> dict:
    from prototype.api.modeldoor.door import call_meta
    from prototype.api.plux.agent import TurnIn, run_turn

    started = time.monotonic()
    steps: list[dict] = []
    out = None

    def early() -> tuple:
        """ground() and the scene for ground's pick, while the agent runs: the two model calls overlap."""
        t = time.monotonic()
        g, rows, gerr, near = _ground(body.student_id, body.text)
        gms = int((time.monotonic() - t) * 1000)
        skill, _ = _pick_skill(None, g, near)
        drawn = _scene(skill, rows, body.text) if skill else (None, None)
        return g, rows, gerr, near, gms, skill, drawn

    pool = ThreadPoolExecutor(max_workers=1)
    pending = pool.submit(early)
    try:
        ctx = {"page": {"screen": "board"}, "btw": False, "end": False, "off_record": False}  # as plux/router.py
        with call_meta(off_record=False):
            out = run_turn(TurnIn(student_id=body.student_id, text=body.text, context=ctx, lane="main"))
        reply = " ".join(out.sentences)
    except Exception:  # noqa: BLE001  the page never sees an error, as on /api/plux/turn
        log.warning("demo agent turn failed", exc_info=True)
        reply = "I'll have that in a moment. Ask me again."
    try:
        grounding, rows, gerr, near, gms, early_skill, drawn = pending.result(timeout=90)
    except Exception as e:  # noqa: BLE001
        log.warning("demo board side failed", exc_info=True)
        grounding, rows, gerr, near, gms, early_skill, drawn = None, [], type(e).__name__, [], 0, None, (None, None)
    finally:
        pool.shutdown(wait=False)
    steps.append({"name": "ground", "args": {"text": body.text[:120]}, "result": {
        "skills": list(grounding.skills[:5]) if grounding else [], "fallback": grounding.fallback if grounding else gerr,
        "passages": len(rows), "ms": gms}})

    skill, picked_by = _pick_skill(out, grounding, near)  # the agent's lesson or cards win over ground's guess
    scene_out = None
    if skill:
        scene, info = drawn if skill == early_skill and drawn[1] is not None else _scene(skill, rows, body.text)
        info = {**info, "picked_by": picked_by}
        steps.append({"name": "board_scene", "args": {"skill": skill}, "result": info})
        if scene is not None:
            scene_out = _scene_payload(scene, STORE.put(scene, body.student_id))
    else:
        steps.append({"name": "board_scene", "args": {}, "result": {"source": "none",
                                                                      "why": "no skill with a Board scene"}})

    return {
        "reply": reply,
        "tools": [{"name": c["name"], "args": c["args"], "result": _trim(c["result"])} for c in (out.calls if out else [])],
        "shows": [{"kind": s["kind"], "data": _trim(s["data"])} for s in (out.shows if out else [])],
        "steps": steps,
        "scene": scene_out,
        "sources": [_source(r) for r in rows],
        "cites": list(out.cites) if out else [],
        "fallback": bool(out.fallback_used) if out else True,
        "lane": out.lane if out else None,
        "ms": int((time.monotonic() - started) * 1000),
    }


def answer(body: AnswerBody) -> dict:
    s = STORE.get(body.session_id)
    if s is None:
        raise HTTPException(404, "This board has expired. Ask again to draw it fresh.")
    beats = s["scene"].beats
    if body.beat >= len(beats) or beats[body.beat].check is None:
        raise HTTPException(409, "That beat has no question.")
    check = beats[body.beat].check
    correct = check.grade(body.response)
    ex = check.exercise
    right = ex.value if isinstance(ex.value, str) else str(ex.value)
    if ex.choices:  # the option id the student should have picked, so the board can land the key in its spot
        right = next((f"option-{i}" for i, c in enumerate(ex.choices) if c == ex.value), right)
    label = ex.value if isinstance(ex.value, str) else (str(ex.value) if ex.value.denominator == 1 else
                                                        f"{ex.value} ≈ {float(ex.value):.3f}")
    record = {"beat": beats[body.beat].payload["name"], "response": body.response, "correct": correct,
              "at": time.strftime("%H:%M:%S")}
    s["answers"].append(record)
    return {"correct": correct, "answer": right, "answer_label": label, "record": s["answers"]}


def mount_demo(app: FastAPI) -> None:
    router = APIRouter(prefix="/demo/board", tags=["demo"])

    @router.get("", response_class=HTMLResponse)
    def page() -> HTMLResponse:
        html = PAGE.read_text(encoding="utf-8")
        return HTMLResponse(html, headers={"Cache-Control": "no-store"})

    @router.get("/config")
    def config() -> dict:
        from prototype.api.config import get_door_settings

        s = get_door_settings()
        return {"student_id": DEFAULT_STUDENT, "starter": STARTER,
                "model": "fake" if s.llm_fake else ("live" if s.models else "none")}

    router.post("/turn")(turn)
    router.post("/answer")(answer)
    app.include_router(router)
