"""DEMO-BOARD: one page where the tech lead can try the generative Board on the real agent and the real model.

Kept apart from the product: nothing is mounted unless FUNDA_DEMO_BOARD=1, and no existing route changes.

    GET  /demo/board         the page (prototype/demo/board.html, one file, no network loads)
    POST /demo/board/turn    {student_id, text, conversation_id} -> {reply, tools, steps, scene, relation, sources,
                             made, conversation_id}
    POST /demo/board/answer  {session_id, beat, response} -> {correct, answer, record}

A turn runs the same agent code as /api/plux/turn (plux.agent.run_turn), plus the page's conversation: the earlier
turns go in as `history`, the way agent_context builds the call's turns. Then code, not the model, picks what to draw,
in this order: the lesson or cards the agent showed, the skills behind the notes its search_notes returned, ground()
on the conversation, and only last the skills under ground's top nodes. A question about how two topics relate gets a
link check in code (prerequisite path or a shared note in the graph): with a link, the model writes a two-part scene;
without one, Plux is told to say so and the Board draws no lesson. The Board runtime validates every model scene
(board/runtime.py), with one repair try and the stock scene as fallback. Grading is code: each graded beat keeps its
check on the server, and the page only ever sees the options.

Each reply carries `made`: the steps that produced it, in plain words, for the "How this was made" panel.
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
STARTER = "What is a CPU job scheduling problem?"
SCENE_CALL = "course_draft"  # an existing registry row (shared, cacheable); the registry stays as the tech lead set it
SESSIONS_MAX = 128
HISTORY_TURNS = 8  # earlier messages passed to the agent (4 exchanges)
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])")
NO_SOURCES = {"no_node", "low_rank"}  # ground() found nothing it trusts: show no citations rather than near misses
RELATION = re.compile(r"\b(?:link(?:ed|s)?|relat(?:e|ed|es|ion|ionship)|connect(?:ed|s|ion)?|compare[sd]?|"
                      r"difference between|similar(?:ity)?|versus|vs)\b", re.I)
LINK_HOPS = 3
SOURCE_WORDS = {"agent_show": "the agent opened or showed it",
                "agent_search": "it is behind a note the agent's search returned",
                "ground": "ground() resolved it from the conversation",
                "ground_near": "last resort: it sits under ground()'s top nodes"}


def enabled() -> bool:
    return os.environ.get("FUNDA_DEMO_BOARD", "").strip().lower() in ("1", "true", "yes", "on")


class TurnBody(BaseModel):
    student_id: str = Field(default=DEFAULT_STUDENT, min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{32}$")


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
no other beat has an ask. transfer must board_variant the asked component first (new data, a different answer), then
ask about it.

Commands (exact keys, nothing else):
 {"command":"board_layout","template":"single"|"split"}   (split has slots "left" and "right"; single has "main")
 {"command":"board_draw","id":<lowercase id>,"slot":<slot>,"data":<component>}
 {"command":"board_say","text":<one or two short sentences, at most 280 chars>}
 {"command":"board_write","id":<new id>,"near":<drawn id>,"style":"rule"|"plain"|"muted","content":<text>}
 {"command":"board_point","target":"<id>.<part>"}   or just "<id>"
 {"command":"board_mark","target":"<id>.<part>","style":"circle"|"underline"|"highlight"}
 {"command":"board_step","component_id":<tree id>,"op":"insert","value":<int>}   (tree only; not the asked key)
 {"command":"board_cite","citation_id":<one of the given note ids>}
 {"command":"board_clear","region":"all","keep":[<ids to keep>]}
 {"command":"board_variant","component_id":<id>,"data":<same component kind, new numbers>}
 {"command":"board_ask","component_id":<id>,"ask":"choose"|"fill"}
Components (parts you may point at in brackets; ask "choose" for tree, funnel, contrast and a reach_impact_effort
table, "fill" for the rest):
 tree {"component":"tree","keys":[3-7 ints, first is the root],"insert":int not in keys}  [node:<key>]
 funnel {"component":"funnel","stages":[{"label","count"} x3-6, counts never rise]}  [stage:<i>]
 stack {"component":"stack","function":"factorial"|"sum","n":2-6}  [frame:<i>]
 schedule {"component":"schedule","processes":[{"label","arrive":0-100,"burst":1-100} x2-6]}  (asks the average wait
   under shortest job first)  [job:<i>]
 table {"component":"table","columns":[1-4 labels],"rows":[{"label","values":[one int per column]} x2-8],
   "op":"at_least"|"greater_than","threshold":int}  [row:<i>]
 equation {"component":"equation","formula":"precision","values":[true_pos,false_pos]}  [input:<i>]
 matrix {"component":"matrix","a":[[i,i],[i,i]],"b":[[i,i],[i,i]],"row":0|1,"column":0|1}  [left, right]
 contrast {"component":"contrast","foreground":"#rrggbb","background":"#rrggbb","size":"body"|"large"}  [swatch]
Rules the validator enforces: a "rule" write is at most 9 words; say and write text has no < or > and no links; to
point inside a sentence wrap words as <f ref="example.node:8">this node</f> (at most 2 per sentence); every number
in a board_say must appear in the drawn data or the student's message; never write "the answer is"; ids are
lowercase. At most 12 things on the board. Keep the narration short. Teach from the given notes, in plain words.

When "relation" is given, the lesson connects two topics: use board_layout "split", draw topic A's component in
"left" and topic B's in "right", then say and write the link the relation gives (only that link; never invent one),
pointing at both drawings. Ask about the left drawing in placement, and variant the left drawing in transfer."""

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


def scene_writer(skill_name: str, notes: list[dict], text: str, used: dict, relation: dict | None = None):
    """One model call per try through the door. `used` counts calls and keeps the last error."""

    def propose(skill_id: str, repair: str | None) -> dict | None:
        from prototype.api.llm import get_llm

        llm = get_llm()
        if llm is None:
            used["error"] = "no model"
            return None
        user: dict = {"skill_id": skill_id, "skill": skill_name, "student_message": text[:300],
                      "notes": [{"id": n["id"], "text": n["text"][:700]} for n in notes[:3]],
                      "example_scene": EXAMPLE}
        if relation:
            user["relation"] = relation
        if repair:
            user["previous_attempt_rejected_because"] = repair
        used["calls"] = used.get("calls", 0) + 1
        r = llm.door.complete_text(call_type=SCENE_CALL, system=SCENE_SYSTEM,
                                   user=json.dumps(user, ensure_ascii=False))
        if not r.ok:
            used["error"] = r.error_kind or "error"
            return None
        return _parse(r.text)

    return propose


# -- stores: conversations and drawn scenes, in memory; a scene's checks never reach the page -----------------------
class _Store:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.items: OrderedDict[str, dict] = OrderedDict()

    def put(self, value: dict, key: str | None = None) -> str:
        key = key or uuid4().hex
        with self.lock:
            self.items[key] = value
            self.items.move_to_end(key)
            while len(self.items) > SESSIONS_MAX:
                self.items.popitem(last=False)
        return key

    def get(self, key: str | None) -> dict | None:
        with self.lock:
            return self.items.get(key) if key else None


STORE = _Store()          # board sessions: scene and answers
CONVERSATIONS = _Store()  # page conversations: turns and what the Board shows
_SCENES: dict[tuple, Any] = {}  # (skill, citations, relation) -> a validated model scene: a retry never pays twice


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


def _name(skill: str | None) -> str:
    from prototype.api.plux import kgdata

    return kgdata.graph().names.get(skill or "", skill or "")


def _ground(student_id: str, text: str) -> dict:
    """ground() over the student's visible graphs, with what the panel needs to explain it."""
    from kb import vectors
    from kb.ground import ground

    from prototype.api import engine, retrieval_port, retrieve

    t = time.monotonic()
    out: dict = {"text": text, "skills": [], "near": [], "rows": [], "fallback": None, "error": None,
                 "embed_wait_ms": vectors.embed_timeout_ms(), "graphs": []}
    try:
        profile = engine.world().profile(student_id)
        graphs = retrieve.graphs_for(profile)
        out["graphs"] = graphs
        g = ground(graphs, text, k=3)
        out.update(skills=list(g.skills), fallback=g.fallback, ms_parts=dict(g.ms), by_meaning=bool(g.query_vector),
                   nodes=[{"id": n["id"], "kind": n.get("kind")} for n in g.nodes[:6]])
        out["rows"] = [] if g.fallback in NO_SOURCES else retrieval_port._shape(g.passages[:3])
        try:  # the skills under the top nodes (a topic stands for its skills), as ground() scopes its passages
            from kb import retrieve as kb_retrieve

            out["near"] = kb_retrieve._skills_of(graphs, g.nodes[:8])
        except Exception:  # noqa: BLE001
            out["near"] = []
    except Exception as e:  # noqa: BLE001  the Board still works from the agent's own finds
        log.warning("demo ground failed", exc_info=True)
        out["error"] = type(e).__name__
    out["ms"] = int((time.monotonic() - t) * 1000)
    return out


def _covers(note_ids: list[str]) -> dict[str, list[str]]:
    """note id -> the skills it covers, strongest first (kg `covers` edges)."""
    from prototype.api import db

    if not note_ids:
        return {}
    out: dict[str, list[str]] = {}
    try:
        with db.cursor() as cur:
            cur.execute("SELECT e.src, e.dst FROM kg_edges e JOIN kg_nodes n ON n.id = e.dst AND n.kind = 'skill' "
                        "WHERE e.type = 'covers' AND e.src = ANY(%s) ORDER BY e.src, e.w DESC NULLS LAST, e.dst",
                        (list(note_ids),))
            for r in cur.fetchall():
                out.setdefault(r["src"], []).append(r["dst"])
    except Exception:  # noqa: BLE001  no graph tables: the next source decides
        log.warning("demo covers lookup failed", exc_info=True)
    return out


def _searched_notes(out) -> list[str]:
    ids: list[str] = []
    for c in (out.calls if out else []):
        if c["name"] == "search_notes":
            ids += [n["id"] for n in (c["result"] or {}).get("notes") or [] if n.get("id")]
    return list(dict.fromkeys(ids + list(out.cites if out else [])))


def _candidates(out, grounded: dict, exclude: set[str] = frozenset()) -> list[dict]:
    """Every skill the Board could draw, ranked by where it came from, each once."""
    from prototype.api.board.runtime import base_skill_ids
    from prototype.api.board.stock import stock_scenes

    base, stock = base_skill_ids(), stock_scenes()
    ranked: list[tuple[str, str, str]] = []
    for s in (out.shows if out else []):
        if s["kind"] == "lesson":
            ranked.append((s["data"].get("card"), "agent_show", "open_lesson"))
        elif s["kind"] in ("cards", "map"):
            ranked += [(i, "agent_show", "show_cards") for i in s["data"].get("ids") or []]
    for note, skills in _covers(_searched_notes(out)).items():
        ranked += [(k, "agent_search", note) for k in skills[:3]]
    ranked += [(k, "ground", "") for k in grounded.get("skills") or []]
    ranked += [(k, "ground_near", "") for k in grounded.get("near") or []]
    seen, cands = set(), []
    for skill, source, via in ranked:
        if not skill or skill in seen or skill in exclude:
            continue
        seen.add(skill)
        cands.append({"skill": skill, "name": _name(skill), "source": source, "via": via,
                      "drawable": skill in base, "stock": skill in stock})
    return cands


def _choose(cands: list[dict]) -> dict | None:
    """The first drawable candidate, by source rank. ground_near counts only when nothing else can be drawn."""
    for c in cands:
        if c["drawable"] and c["source"] != "ground_near":
            return c
    return next((c for c in cands if c["drawable"] and c["stock"]), None)


def _link(a: str, b: str) -> dict:
    """Is there a real link between two skills in the graph? A `requires` path of up to LINK_HOPS steps (either
    direction), or a note that covers both. A shared topic alone doesn't count: it says they sit in one area."""
    from prototype.api import db

    out: dict = {"linked": False, "kind": "none", "path": [], "notes": []}
    try:
        with db.cursor() as cur:
            cur.execute("SELECT src FROM kg_edges WHERE type = 'covers' AND dst = %s "
                        "INTERSECT SELECT src FROM kg_edges WHERE type = 'covers' AND dst = %s", (a, b))
            out["notes"] = sorted(r["src"] for r in cur.fetchall())[:5]
            prev, frontier, seen = {a: None}, {a}, {a}
            for _ in range(LINK_HOPS):
                if not frontier or b in seen:
                    break
                cur.execute("SELECT src, dst FROM kg_edges WHERE type = 'requires' AND (src = ANY(%s) OR dst = ANY(%s))",
                            (list(frontier), list(frontier)))
                nxt = set()
                for r in cur.fetchall():
                    for here, there in ((r["src"], r["dst"]), (r["dst"], r["src"])):
                        if here in frontier and there not in seen:
                            seen.add(there)
                            prev[there] = here
                            nxt.add(there)
                frontier = nxt
            if b in prev:
                path, at = [], b
                while at is not None:
                    path.append(at)
                    at = prev[at]
                out["path"] = path[::-1]
    except Exception:  # noqa: BLE001
        log.warning("demo link check failed", exc_info=True)
        out["error"] = True
    if out["path"]:
        out.update(linked=True, kind="prerequisite path")
    elif out["notes"]:
        out.update(linked=True, kind="shared note")
    out["path_names"] = [_name(s) for s in out["path"]]
    return out


def _write_scene(skill: str, rows: list[dict], text: str, relation: dict | None = None) -> tuple[Any, dict]:
    """Model scene, validated, one repair; stock on failure (not for a relation: a single-topic lesson would answer
    the wrong question). `info` keeps every try for the panel."""
    from prototype.api.board.runtime import SceneRejected, validate_scene
    from prototype.api.board.stock import stock_scenes
    from prototype.api.config import get_door_settings

    cites = frozenset(r["id"] for r in rows)
    numbers = frozenset(m.group() for m in NUMBER.finditer(text))
    key = (skill, cites, json.dumps(relation, sort_keys=True) if relation else "")
    info: dict = {"skill": skill, "name": _name(skill), "tries": [], "model_calls": 0}
    if key in _SCENES:
        info.update(source="cached", why="the same topic and notes were drawn earlier; reused without a model call")
        return _SCENES[key], info
    s = get_door_settings()
    live = bool(s.models) and not s.llm_fake
    t = time.monotonic()
    scene, used, repair = None, {}, None
    if live:
        propose = scene_writer(info["name"], rows, text, used, relation)
        for n in (1, 2):
            try:
                draft = propose(skill, repair)
                if draft is None:
                    info["tries"].append({"try": n, "result": "no reply", "why": used.get("error")})
                    break
                scene = validate_scene(draft, expected_skill=skill, citations=cites, student_numbers=numbers)
                info["tries"].append({"try": n, "result": "passed"})
                break
            except SceneRejected as exc:
                repair = str(exc)
                info["tries"].append({"try": n, "result": "rejected", "why": repair})
            except TimeoutError:
                info["tries"].append({"try": n, "result": "timed out"})
                break
    info["model_calls"] = used.get("calls", 0)
    info["ms"] = int((time.monotonic() - t) * 1000)
    if scene is not None:
        info["source"] = "model"
        _SCENES[key] = scene
    elif relation is None and skill in stock_scenes():
        scene = stock_scenes()[skill]
        info["source"] = "stock"
        info["why"] = "the fake model writes no scenes" if not live else "the model's scene didn't pass validation"
    else:
        info["source"] = "none"
        info["why"] = ("no model scene passed validation, and a stock lesson would teach one topic, not the link"
                       if relation else "no model scene passed validation and this topic has no stock lesson")
    return scene, info


def _scene_payload(scene, session_id: str) -> dict:
    return {"session_id": session_id, "skill_id": scene.skill_id, "title": scene.title,
            "beats": [{**b.payload, "graded": b.check is not None} for b in scene.beats]}


def _calls_since(mark: int) -> list[dict]:
    """Model calls the door logged after `mark` (the call log's id), for the panel."""
    try:
        from prototype.api.llm import get_llm

        llm = get_llm()
        rows = llm.door.store.recent_calls(60) if llm else []
    except Exception:  # noqa: BLE001
        return []
    return [{"type": r["call_type"], "ms": r.get("latency_ms"), "in": r.get("input_tokens"),
             "out": r.get("output_tokens"), "usd": round(float(r.get("cost_usd") or 0), 5),
             "cached": bool(r.get("cached")), "fake": bool(r.get("fake")), "ok": bool(r.get("ok"))}
            for r in sorted(rows, key=lambda r: r["id"]) if r["id"] > mark]


def _call_mark() -> int:
    try:
        from prototype.api.llm import get_llm

        llm = get_llm()
        rows = llm.door.store.recent_calls(1) if llm else []
        return rows[0]["id"] if rows else 0
    except Exception:  # noqa: BLE001
        return 0


# -- the "How this was made" steps ----------------------------------------------------------------------------------
def _tool_words(c: dict) -> str:
    name, args, res = c["name"], c.get("args") or {}, c.get("result") or {}
    if isinstance(res, dict) and res.get("error"):
        return f"Called {name}; code refused it ({res['error']}: {json.dumps(res.get('detail'))[:120]})."
    if name == "search_notes":
        notes = res.get("notes") or []
        got = "; ".join(n.get("title") or n["id"] for n in notes[:3]) or "nothing above the relevance floor"
        return f"Searched the notes for “{args.get('query')}”. Got {len(notes)}: {got}."
    if name == "open_lesson":
        return f"Opened the lesson for {_name(args.get('card'))} ({args.get('card')})."
    if name == "show_cards":
        return f"Showed cards: {', '.join(res.get('shown') or args.get('ids') or []) or 'a goal tally'}."
    if name == "explain_path":
        return (f"Looked up {args.get('card')} in the graph: needs {', '.join(res.get('needs') or []) or 'nothing'}, "
                f"leads to {', '.join(res.get('leads_to') or []) or 'nothing'}.")
    return f"Called {name} with {json.dumps(args)[:120]}."


def _made(history: list[dict], out, grounded: dict, cands: list[dict], chosen: dict | None, scene_info: dict | None,
          relation: dict | None, calls: list[dict], ms: dict) -> list[dict]:
    steps: list[dict] = []
    given = f"your message and the last {len(history)} messages of this conversation" if history else \
        "your message only (this is the first turn)"
    ctx = (out.context or {}) if out else {}
    steps.append({"title": "What Plux was given",
                  "text": f"Plux got {given}, plus the student's card, plan and memory index "
                          f"(about {ctx.get('total_tokens', '?')} tokens in all). "
                          f"Tools offered: {', '.join(out.offered) if out else 'none'}.",
                  "raw": {"history": history, "context": _trim(ctx)}})
    if relation:
        steps.append({"title": "A question about how two topics relate",
                      "text": f"Your message asks how the Board's topic, {relation['a_name']}, relates to something "
                              "else. Plux was told to answer the link from the notes, and to say plainly if the "
                              "notes don't link them."})
    if out:
        if out.calls:
            for c in out.calls:
                steps.append({"title": f"Tool: {c['name']}", "text": _tool_words(c),
                              "raw": {"args": c.get("args"), "result": _trim(c.get("result"))}})
        else:
            steps.append({"title": "Tools", "text": "Plux answered without calling a tool."})
        blocked = len(out.blocked)
        cited = ", ".join(out.cites) or "none"
        steps.append({"title": "The reply",
                      "text": f"Plux wrote the reply{' after ' + str(len(out.calls)) + ' tool call(s)' if out.calls else ''}. "
                              f"Notes it cited: {cited}. "
                              + (f"Code blocked {blocked} sentence(s) that failed the claim or leak check."
                                 if blocked else "Every sentence passed the claim and leak checks.")
                              + (" The turn fell back to a code-written line." if out.fallback_used else ""),
                      "raw": {"blocked": out.blocked, "cites": out.cites, "fallback": out.fallback_used}})
    meaning = grounded.get("by_meaning")
    fb = grounded.get("fallback")
    how = ("by meaning and words (the embedding came back in time)" if meaning else
           f"by words only: the embedding didn't come back within {grounded.get('embed_wait_ms')} ms, so similar "
           "words can match the wrong topic")
    steps.append({"title": "ground() on the conversation",
                  "text": f"Searched the graph for “{grounded.get('text', '')[:140]}”, {how}. "
                          f"Skills found: {', '.join(grounded.get('skills') or []) or 'none'}"
                          + (f" (fallback: {fb})" if fb else "") + f". {len(grounded.get('rows') or [])} note "
                          f"passages for the sources. {grounded.get('ms', 0)} ms.",
                  "raw": {k: grounded.get(k) for k in ("text", "skills", "near", "fallback", "by_meaning",
                                                        "embed_wait_ms", "ms_parts", "nodes", "graphs", "error")},
                  "warn": not meaning})
    if relation:
        r = relation
        if r.get("b"):
            link = (f"Code found a link: {' → '.join(r['path_names'])}." if r["kind"] == "prerequisite path" else
                    f"Code found {len(r['notes'])} note(s) that cover both." if r["linked"] else
                    f"Code found no link: no prerequisite path within {LINK_HOPS} steps and no note covering both. "
                    "So the Board draws no lesson; a single-topic lesson would answer the wrong question.")
            steps.append({"title": "Is there a real link?",
                          "text": f"Topic A is {r['a_name']} (on the Board). Topic B is {r['b_name']} "
                                  f"({SOURCE_WORDS.get(r['b_source'], r['b_source'])}). {link}",
                          "raw": r})
        else:
            steps.append({"title": "Is there a real link?",
                          "text": "Code couldn't tell which second topic you meant, so it didn't check a link.",
                          "raw": r})
    pick = (f"The Board drew {chosen['name']} ({chosen['skill']}) because {SOURCE_WORDS[chosen['source']]}"
            f"{' (' + chosen['via'] + ')' if chosen.get('via') else ''}." if chosen else
            "The Board drew no lesson: no candidate topic could be drawn." if not relation else
            "The Board shows the two topics instead of a lesson.")
    ranked = "; ".join(f"{i + 1}. {c['skill']} ({c['source'].replace('_', ' ')}"
                       f"{', no Board lesson possible' if not c['drawable'] else ''})" for i, c in enumerate(cands[:6]))
    steps.append({"title": "Which topic the Board drew",
                  "text": f"{pick} Candidates in rank order: {ranked or 'none'}.",
                  "raw": {"chosen": chosen, "candidates": cands[:12]}})
    if scene_info:
        tries = scene_info.get("tries") or []
        said = {"model": "The model wrote the scene script", "cached": "The scene was reused from an earlier turn",
                "stock": "The Board used its stock lesson", "none": "No scene was drawn"}[scene_info["source"]]
        tried = " ".join(f"Try {t['try']}: {t['result']}" + (f" ({t['why']})" if t.get("why") else "") + "."
                         for t in tries)
        steps.append({"title": "The scene",
                      "text": f"{said}. {tried} {scene_info.get('why', '')} "
                              f"{('Code validated it before anything was drawn: components, targets, citations, '
                                  'numbers and the lesson arc. Answers are computed in code, never by the model.')
                                 if scene_info['source'] in ('model', 'cached') else ''}".strip(),
                      "raw": scene_info})
    total_usd = round(sum(c["usd"] for c in calls), 4)
    steps.append({"title": "Model calls and time",
                  "text": (f"{len(calls)} model call(s): " + ", ".join(
                      f"{c['type']} {c['ms']} ms{' (cached)' if c['cached'] else ''}" for c in calls)
                           + f". About ${total_usd}. " if calls else "No model calls were logged. ")
                          + f"Time: agent {ms.get('agent', 0)} ms, ground {ms.get('ground', 0)} ms, "
                            f"scene {ms.get('scene', 0)} ms, whole turn {ms.get('total', 0)} ms.",
                  "raw": {"calls": calls, "ms": ms}})
    return steps


# -- the turn -------------------------------------------------------------------------------------------------------
def turn(body: TurnBody) -> dict:
    from prototype.api.modeldoor.door import call_meta
    from prototype.api.plux.agent import TurnIn, run_turn

    started = time.monotonic()
    mark = _call_mark()
    conv_id = body.conversation_id or uuid4().hex
    conv = CONVERSATIONS.get(conv_id)
    if conv is None or conv["student_id"] != body.student_id:
        conv = {"student_id": body.student_id, "turns": [], "board": None}
    CONVERSATIONS.put(conv, conv_id)
    history = [dict(t) for t in conv["turns"][-HISTORY_TURNS:]]
    board = conv["board"]
    is_relation = bool(board and RELATION.search(body.text))

    page: dict = {"screen": "board"}
    if board:
        page.update(topic=board["skill"], board=f"The Board is showing a lesson on {board['name']}.")
    if is_relation:
        page["ask"] = (f"The student asks how {board['name']} relates to something else. Search the notes for both. "
                       "Explain only a link the notes give. If they give none, say so plainly in one or two "
                       "sentences and don't reteach the other topic.")

    # ground() on the conversation: the earlier student message gives a follow-up its topic. A relation question
    # grounds on its own words, which name the second topic.
    earlier = [t["text"] for t in history if t["role"] == "student"][-1:]
    gtext = body.text if is_relation else " ".join([*earlier, body.text])
    ms: dict = {}
    pool = ThreadPoolExecutor(max_workers=1)
    pending = pool.submit(_ground, body.student_id, gtext)
    out = None
    t = time.monotonic()
    try:
        ctx = {"page": page, "btw": False, "end": False, "off_record": False, "history": history}
        with call_meta(off_record=False):
            out = run_turn(TurnIn(student_id=body.student_id, text=body.text, context=ctx, lane="main"))
        reply = " ".join(out.sentences)
    except Exception:  # noqa: BLE001  the page never sees an error, as on /api/plux/turn
        log.warning("demo agent turn failed", exc_info=True)
        reply = "I'll have that in a moment. Ask me again."
    ms["agent"] = int((time.monotonic() - t) * 1000)
    try:
        grounded = pending.result(timeout=90)
    except Exception as e:  # noqa: BLE001
        grounded = {"text": gtext, "skills": [], "near": [], "rows": [], "error": type(e).__name__, "ms": 0}
    finally:
        pool.shutdown(wait=False)
    ms["ground"] = grounded.get("ms", 0)
    rows = grounded["rows"]

    relation = None
    scene, scene_info, chosen = None, None, None
    t = time.monotonic()
    if is_relation:
        cands = _candidates(out, grounded, exclude={board["skill"]})
        b = _choose(cands)
        relation = {"a": board["skill"], "a_name": board["name"]}
        if b:
            relation.update(b=b["skill"], b_name=b["name"], b_source=b["source"], **_link(board["skill"], b["skill"]))
            if relation["linked"]:
                spec = {"topic_a": board["name"], "topic_b": b["name"], "kind": relation["kind"],
                        "path": relation["path_names"], "shared_notes": relation["notes"]}
                scene, scene_info = _write_scene(board["skill"], rows, body.text, spec)
                chosen = {"skill": board["skill"], "name": board["name"], "source": "relation", "via": b["skill"]}
        else:
            relation.update(linked=False, kind="none", path=[], path_names=[], notes=[])
    else:
        cands = _candidates(out, grounded)
        chosen = _choose(cands)
        if chosen:
            scene, scene_info = _write_scene(chosen["skill"], rows, body.text)
    ms["scene"] = int((time.monotonic() - t) * 1000)

    steps = [{"name": "ground", "args": {"text": gtext[:120]}, "result": {
        "skills": grounded.get("skills", [])[:5], "fallback": grounded.get("fallback") or grounded.get("error"),
        "by_meaning": grounded.get("by_meaning"), "passages": len(rows), "ms": ms["ground"]}}]
    if relation:
        steps.append({"name": "link_check", "args": {"a": relation["a"], "b": relation.get("b")},
                      "result": {k: relation.get(k) for k in ("linked", "kind", "path", "notes")}})
    steps.append({"name": "board_scene", "args": {"skill": chosen["skill"] if chosen else None},
                  "result": {**(scene_info or {"source": "none"}),
                             "picked_by": chosen["source"] if chosen else None}})

    scene_out = None
    if scene is not None:
        scene_out = _scene_payload(scene, STORE.put({"scene": scene, "student_id": body.student_id, "answers": []}))
        if not relation:
            conv["board"] = {"skill": chosen["skill"], "name": chosen["name"], "title": scene.title}
    conv["turns"] += [{"role": "student", "text": body.text[:1500]}, {"role": "professor", "text": reply[:1500]}]
    ms["total"] = int((time.monotonic() - started) * 1000)
    calls = _calls_since(mark)
    made = _made(history, out, grounded, cands, None if relation else chosen, scene_info, relation, calls, ms)

    return {
        "conversation_id": conv_id,
        "reply": reply,
        "tools": [{"name": c["name"], "args": c["args"], "result": _trim(c["result"])} for c in (out.calls if out else [])],
        "shows": [{"kind": s["kind"], "data": _trim(s["data"])} for s in (out.shows if out else [])],
        "steps": steps,
        "scene": scene_out,
        "relation": relation,
        "board": conv["board"],
        "sources": [_source(r) for r in rows],
        "cites": list(out.cites) if out else [],
        "made": made,
        "fallback": bool(out.fallback_used) if out else True,
        "lane": out.lane if out else None,
        "ms": ms["total"],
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
        from kb import vectors

        from prototype.api.config import get_door_settings

        s = get_door_settings()
        return {"student_id": DEFAULT_STUDENT, "starter": STARTER, "embed_wait_ms": vectors.embed_timeout_ms(),
                "model": "fake" if s.llm_fake else ("live" if s.models else "none")}

    router.post("/turn")(turn)
    router.post("/answer")(answer)
    app.include_router(router)
