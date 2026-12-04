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
VOICE_ASK = ("This is a live voice call and your reply is read aloud. Answer in 2 to 4 short spoken sentences in plain "
             "words. No lists, headings, code, tables, symbols or note ids. One small example if it helps. End with one "
             "short question that keeps the conversation going.")
SCENE_MAX_TOKENS = 4000  # the scene JSON plus the model's thinking; the low-effort default (1200) cut scenes off


def _lift_scene_cap(llm) -> None:
    """Raise the low-effort output cap on this demo process so a 2-3 slide scene fits (the env default is 1200)."""
    s = getattr(getattr(llm, "door", None), "s", None)
    caps = getattr(s, "max_tokens_by_effort", None)
    if not isinstance(caps, dict) or caps.get("low", 0) >= SCENE_MAX_TOKENS:
        return
    new = {**caps, "low": SCENE_MAX_TOKENS}
    try:
        s.max_tokens_by_effort = new
    except Exception:  # noqa: BLE001  a frozen settings object
        object.__setattr__(s, "max_tokens_by_effort", new)


NO_NOTES_DISCLAIMER = "(This one isn't in your course notes, so it's from general knowledge.)"
# Board turns teach first; a plan or notes caveat is one short line at the end, never a gate before the lesson.
TEACH_FIRST = ("If the student asks to learn, be taught or have something explained, teach it straight away. Open "
               "with a one-line plain definition; then how it works step by step, and one small concrete example with "
               "real values. Code, if any, only after the explanation. Be specific, not vague. Never ask permission or "
               "offer a choice before teaching. If the topic is not in the student's plan, or a tool says it was not "
               "found, still teach it and mention that in one short sentence at the very end.")
RELATION = re.compile(r"\b(?:link(?:ed|s)?|relat(?:e|ed|es|ion|ionship)|connect(?:ed|s|ion)?|compare[sd]?|"
                      r"difference between|similar(?:ity)?|versus|vs)\b", re.I)
LINK_HOPS = 3
BACKGROUND = {"kb_rows", "embed_rows", "embed_backfill"}  # the seed's vector jobs run beside a turn; not part of it
SOURCE_WORDS = {"agent_show": "the agent opened or showed it",
                "agent_search": "it is behind a note the agent's search returned",
                "ground": "ground() resolved it from the conversation",
                "ground_near": "last resort: it sits under ground()'s top nodes",
                "named": "the question names it outright",
                "raw_concept": "no skill names it: the scene is written for the concept itself"}


def enabled() -> bool:
    return os.environ.get("FUNDA_DEMO_BOARD", "").strip().lower() in ("1", "true", "yes", "on")


class TurnBody(BaseModel):
    student_id: str = Field(default=DEFAULT_STUDENT, min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{32}$")
    voice: bool = False  # a live voice call: a short spoken reply and no Board scene, so the answer comes back fast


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

SLIDES. The student sees the Board, not a wall of text, so teach in 2 or 3 slides BEFORE the first question, all inside
the "placement" beat. A slide is a fresh board: begin each one after the first with {"command":"board_clear",
"region":"all","keep":[]}. Follow "chat_reply" (the explanation the student just read): reuse its example and its steps,
never a different example, and never state a number the validator cannot find in a drawn component. Element ids are
unique for the whole lesson, even after a clear, so give every draw and write a new id.
 slide 1, the problem: board_draw a WORKED component (id "worked") that holds the chat reply's example, then one
   board_say.
 slide 2, the working: board_clear, then board_write (style "plain", slot "main", up to 250 chars) the steps in order
   with the reply's numbers, then one board_say. A tree can instead use board_step on "worked" before the clear.
 slide 3, the result or rule: only when chat_reply is long (more than about 600 characters, or three or more steps):
   board_clear, then board_write the outcome and a style "rule" write of at most 9 words, then one board_say. A short
   reply gets just slides 1 and 2.
 then board_clear, board_draw the component "example" with NEW data (this is the question), one board_say, and the
 board_ask last. The later beats (build, rule, ...) then say more, as in the example; transfer ends the lesson.
Choose the component that fits the topic: tree for search trees, funnel for stage drop-off, stack for recursion,
schedule for CPU scheduling (it shows the job table; put the run order and waits in the slide 2 and 3 writes), table
for row filtering or scoring, equation for precision or LTV:CAC, matrix for a product cell, contrast for colour
contrast. A raw concept with no matching component: use table to show the example's numbers, and writes for the steps.

When "relation" is given, the lesson connects two topics: use board_layout "split", draw topic A's component in
"left" and topic B's in "right", then say and write the link the relation gives (only that link; never invent one),
pointing at both drawings. Ask about the left drawing in placement, and variant the left drawing in transfer."""

EXAMPLE = {
    "v": 1, "skill_id": "bst_search_insert", "title": "Where does a new key go?",
    "beats": [
        {"name": "placement", "commands": [
            {"command": "board_layout", "template": "single"},
            {"command": "board_draw", "id": "worked", "slot": "main",
             "data": {"component": "tree", "keys": [8, 3, 10, 1, 6], "insert": 7}},
            {"command": "board_say", "text": "A search tree holds 8, 3, 10, 1 and 6. Where does 7 go?"},
            {"command": "board_clear", "region": "all", "keep": []},
            {"command": "board_write", "id": "steps", "slot": "main", "style": "plain",
             "content": "7 is less than 8, so go left. 7 is more than 3, so go right. 7 is more than 6, so it sits right of 6."},
            {"command": "board_say", "text": "Each step is one comparison, then a turn."},
            {"command": "board_clear", "region": "all", "keep": []},
            {"command": "board_write", "id": "result", "slot": "main", "style": "rule",
             "content": "Smaller goes *left*. Bigger goes *right*."},
            {"command": "board_say", "text": "That one rule places every key."},
            {"command": "board_clear", "region": "all", "keep": []},
            {"command": "board_draw", "id": "example", "slot": "main",
             "data": {"component": "tree", "keys": [50, 30, 70, 20, 40], "insert": 45}},
            {"command": "board_say", "text": "Your turn. Where does 45 go?"},
            {"command": "board_ask", "component_id": "example", "ask": "choose"}]},
        {"name": "build", "commands": [
            {"command": "board_say", "text": "Start at <f ref=\"example.node:50\">the root</f>. Smaller keys go left."},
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


def scene_writer(skill_name: str, notes: list[dict], text: str, used: dict, relation: dict | None = None,
                 reply: str = ""):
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
        if reply:
            user["chat_reply"] = reply[:1800]
        if relation:
            user["relation"] = relation
        if repair:
            user["previous_attempt_rejected_because"] = repair
        used["calls"] = used.get("calls", 0) + 1
        sent = json.dumps(user, ensure_ascii=False)
        _lift_scene_cap(llm)
        r = llm.door.complete_text(call_type=SCENE_CALL, system=SCENE_SYSTEM, user=sent)
        used.setdefault("drafts", []).append({"request": sent, "raw": r.text if r.ok else None,
                                              "error": None if r.ok else (r.error_kind or "error")})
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
                   nodes=[{k: n.get(k) for k in ("id", "name", "kind", "level", "graph", "rank")} for n in g.nodes[:20]])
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


def _agent_rows(out, k: int = 3) -> list[dict]:
    """The passages the agent's search_notes returned, cited ones first, each with its text."""
    found: dict[str, dict] = {}
    for c in (out.calls if out else []):
        if c["name"] == "search_notes":
            for n in (c["result"] or {}).get("notes") or []:
                if n.get("id") and n.get("text") and n["id"] not in found:
                    found[n["id"]] = n
    cited = [i for i in (out.cites if out else []) if i in found]
    order = cited + [i for i in found if i not in cited]
    return [{**found[i], "_from": "agent cited" if i in cited else "agent searched"} for i in order[:k]]


def _searched_notes(out) -> list[str]:
    ids: list[str] = []
    for c in (out.calls if out else []):
        if c["name"] == "search_notes":
            ids += [n["id"] for n in (c["result"] or {}).get("notes") or [] if n.get("id")]
    return list(dict.fromkeys(ids + list(out.cites if out else [])))


def _candidates(out, grounded: dict, exclude: set[str] = frozenset(), text: str = "") -> list[dict]:
    """Every skill the Board could draw, ranked by where it came from, each once.

    A note covers several skills, in no order that knows the question. So the skills behind the notes Plux searched
    are ranked: one ground() also returned first, then by the name words it shares with the question, rarer words
    counting more ("sjf" over "scheduling"); alias words only break ties. One that neither ground() nor the
    question names drops below ground()'s own picks."""
    from prototype.api.board.runtime import base_skill_ids
    from prototype.api.board.stock import stock_scenes

    base, stock = base_skill_ids(), stock_scenes()
    ranked: list[tuple[str, str, str]] = []
    for s in (out.shows if out else []):
        if s["kind"] == "lesson":
            ranked.append((s["data"].get("card"), "agent_show", "open_lesson"))
        elif s["kind"] in ("cards", "map"):
            ranked += [(i, "agent_show", "show_cards") for i in s["data"].get("ids") or []]
    grounded_ids = list(grounded.get("skills") or []) + list(grounded.get("near") or [])
    asked = _stems(text)
    behind = []
    for n, (note, skills) in enumerate(_covers(_searched_notes(out)).items()):
        for j, k in enumerate(skills):
            name, alias = _named(k) if k else (set(), set())
            hit_n, hit_a = _rarity(asked & name), _rarity(asked & alias)
            behind.append((k not in grounded_ids, -hit_n, -hit_a, -len(asked & name) / max(1, len(name)), n, j, k,
                           note))
    behind.sort(key=lambda t: t[:6])
    ranked += [(k, "agent_search", note) for weak, nn, na, *_, k, note in behind if not weak or nn or na]
    ranked += [(k, "ground", "") for k in grounded.get("skills") or []]
    ranked += [(k, "agent_search", note) for weak, nn, na, *_, k, note in behind if weak and not (nn or na)]
    ranked += [(k, "ground_near", "") for k in grounded.get("near") or []]
    seen, cands = set(), []
    for skill, source, via in ranked:
        if not skill or skill in seen or skill in exclude:
            continue
        seen.add(skill)
        cands.append({"skill": skill, "name": _name(skill), "source": source, "via": via,
                      "drawable": skill in base, "stock": skill in stock})
    return cands


# A plain English stopword list. No topic words here: words that belong to topic A are dropped per question instead.
STOP = set("""a about above after again all also am an and any are as at be because been before being below both but
by can could did do does doing down during each few for from further had has have having he her here hers him his how
i if in into is it its itself just me more most my no nor not now of off on once only or other our out over own same
she should so some such than that the their them then there these they this those through to too under until up very
was we were what when where which while who whom why will with would you your""".split())


def _stems(text: str) -> set[str]:
    """Content words, roughly stemmed. "binary search tree" also counts as "bst", the graph's short name for it."""
    t = text.lower()
    t = re.sub(r"binary search trees?", " bst ", t)
    out = set()
    for w in re.findall(r"[a-z]{3,}", t):
        if w in STOP or RELATION.fullmatch(w):
            continue
        for suf in ("ing", "ion", "ive", "es", "ed", "s", "e"):
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                w = w[: -len(suf)]
                break
        out.add(w)
    return out


_INDEX: dict = {"graph": None, "words": {}}


def _word_index() -> dict[str, tuple[set[str], set[str]]]:
    """skill -> (words of its name, words of its aliases), built once per loaded graph."""
    from prototype.api.plux import kgdata

    g = kgdata.graph()
    if _INDEX["graph"] is not g:
        words: dict[str, tuple[set[str], set[str]]] = {k: (_stems(v or ""), set()) for k, v in g.names.items()}
        for alias, ids in g.lexicon.items():
            stems = _stems(alias)
            for k in ids:
                words.setdefault(k, (set(), set()))[1].update(stems)
        _INDEX.update(graph=g, words={k: (n, a - n) for k, (n, a) in words.items()})
    return _INDEX["words"]


def _rarity(words: set[str]) -> float:
    """How telling these words are: a word few skill names use ("sjf") outweighs one many use ("scheduling")."""
    import math

    index = _word_index()
    if "_df" not in _INDEX or _INDEX.get("_df_for") is not index:
        df: dict[str, int] = {}
        for name, alias in index.values():
            for w in name | alias:
                df[w] = df.get(w, 0) + 1
        _INDEX.update(_df=df, _df_for=index)
    n, df = len(index) or 1, _INDEX["_df"]
    return sum(math.log(1 + n / df.get(w, 1)) for w in words)


def _named(skill: str) -> tuple[set[str], set[str]]:
    """(words of the skill's name, words of its aliases)."""
    return _word_index().get(skill, (set(), set()))


def _topic_words(skill: str, message: str, rows: list[dict]) -> list[str]:
    """Words that belong to topic A: its skill name and aliases, the message that put it on the Board, and the notes
    it was drawn from. A follow-up's words that are only A's ("the job" after a scheduling lesson) then can't pick B."""
    name, alias = _named(skill)
    words = name | alias | _stems(message)
    for r in rows[:3]:
        words |= _stems((r.get("text") or "")[:800])
    return sorted(words)


def _second_topic(text: str, grounded: dict, exclude: str, a_words: set[str] = frozenset()) -> dict | None:
    """Topic B of a relation question: the drawable skill whose name best matches the words the student typed, among
    every candidate (ground()'s, then any skill the question names). Name words count 1, alias words 1/2, "bst" (the
    whole phrase "binary search tree") once more; ties go to the name the question covers best, then source order.
    Other graphs' x_ skills only when nothing in the student's own graph matches. A skill needs at least one matched
    word that isn't topic A's; A's words then count half. Relation words and stopwords never count."""
    a_words = set(a_words)
    typed = _stems(text)
    fresh = typed - a_words
    cands = [c for c in _candidates(None, grounded, exclude={exclude}) if c["drawable"]][:16]
    cands += _by_name(fresh, exclude, {c["skill"] for c in cands})
    scored = []
    for i, c in enumerate(cands):
        name, alias = _named(c["skill"])
        hit_n, hit_a = typed & name, typed & alias
        if not (hit_n | hit_a) & fresh:
            continue  # only topic A's words match: that's A again, not B
        weigh = lambda ws: sum(0.5 if w in a_words else 1 for w in ws)  # noqa: E731
        score = weigh(hit_n) + 0.5 * weigh(hit_a) + ("bst" in fresh & (hit_n | hit_a))
        if score:
            scored.append((c["skill"].startswith("x_"), -score, -len(hit_n) / max(1, len(name)), i,
                           {**c, "words": sorted(hit_n | hit_a)}))
    # Nothing named: no guess. Plux asks which topic the student means.
    return min(scored, key=lambda t: t[:4])[4] if scored else None


def _named_by(asked: set[str], skill: str) -> bool:
    """The student's words cover at least half of the skill's name words ("teach me X" must not match a skill
    that merely shares "teach")."""
    name, _ = _named(skill)
    return bool(name) and len(asked & name) * 2 >= len(name)


def _by_name(asked: set[str], exclude: str, have: set[str]) -> list[dict]:
    """Every drawable skill whose name or alias shares a word with the question. ground() ranks by meaning and can
    miss a short name ("the binary search tree"), so these are candidates too; _second_topic scores them."""
    from prototype.api.board.runtime import base_skill_ids
    from prototype.api.board.stock import stock_scenes

    if not asked:
        return []
    base, stock = base_skill_ids(), stock_scenes()
    found = [k for k, (n, a) in _word_index().items()
             if k in base and k != exclude and k not in have and asked & (n | a)]
    return [{"skill": k, "name": _name(k), "source": "named", "via": "", "drawable": True, "stock": k in stock}
            for k in sorted(found)]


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


def _write_scene(skill: str, rows: list[dict], text: str, relation: dict | None = None,
                 raw: str | None = None, reply: str = "") -> tuple[Any, dict]:
    """Model scene, validated, one repair; stock on failure (not for a relation: a single-topic lesson would answer
    the wrong question). `info` keeps every try for the panel."""
    from prototype.api.board.runtime import SceneRejected, validate_scene
    from prototype.api.board.stock import stock_scenes
    from prototype.api.config import get_door_settings

    cites = frozenset(r["id"] for r in rows)
    numbers = frozenset(m.group() for m in NUMBER.finditer(text))
    key = (skill, cites, json.dumps(relation, sort_keys=True) if relation else "", raw or "",
           hash(reply[:1800]))
    # raw: a concept no skill names. The validator only accepts a known base skill id, so `skill` is a carrier id
    # for validation; the scene is written and labelled for the concept, and never falls back to a stock lesson.
    info: dict = {"skill": raw or skill, "name": raw or _name(skill), "tries": [], "model_calls": 0}
    if key in _SCENES:
        info.update(source="cached", why="the same topic and notes were drawn earlier; reused without a model call")
        return _SCENES[key], info
    s = get_door_settings()
    live = bool(s.models) and not s.llm_fake
    t = time.monotonic()
    scene, used, repair = None, {}, None
    if live:
        propose = scene_writer(info["name"], rows, text, used, relation, reply)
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
    for tr, d in zip(info["tries"], used.get("drafts", [])):
        tr.update(d)  # the trace shows each try's request and the model's raw script; the panel drops them
    info["ms"] = int((time.monotonic() - t) * 1000)
    if scene is not None:
        info["source"] = "model"
        _SCENES[key] = scene
    elif relation is None and raw is None and skill in stock_scenes():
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
            for r in sorted(rows, key=lambda r: r["id"]) if r["id"] > mark and r["call_type"] not in BACKGROUND]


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
                              "else. Code works out the second topic and checks the course graph for a link first; "
                              "Plux is told what it found, so it explains a real link or says plainly there is none."})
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
                          "text": f"Topic A is {r['a_name']} (on the Board). Topic B is {r['b_name']}: "
                                  + (f"words that belong to topic A ({', '.join(r['set_aside'])}) were set aside; "
                                     if r.get("set_aside") else "")
                                  + (f"its name shares the words {', '.join(r['b_words'])} with your question, among "
                                     "what ground() found. " if r.get("b_words") else
                                     "ground()'s first skill for your question. ")
                                  + f"Code checked the link before Plux answered, and told Plux the result. {link}",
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

    # ground() on the conversation: the earlier student message gives a follow-up its topic. A relation question
    # grounds on its own words, which name the second topic.
    earlier = [t["text"] for t in history if t["role"] == "student"][-1:]
    gtext = body.text if is_relation else " ".join([*earlier, body.text])
    ms: dict = {}
    pool = ThreadPoolExecutor(max_workers=1)
    pending = pool.submit(_ground, body.student_id, gtext)
    relation = None
    no_notes = False
    try:
        grounded = pending.result(timeout=90)
    except Exception as e:  # noqa: BLE001
        grounded = {"text": gtext, "skills": [], "near": [], "rows": [], "error": type(e).__name__, "ms": 0}
    no_notes = not grounded.get("rows")
    page["ask"] = TEACH_FIRST
    if no_notes:
        page["ask"] = (f"There are no course-note passages for this question. Teach {body.text[:240]} from general "
                       "knowledge. " + TEACH_FIRST + " End with this exact sentence: " + NO_NOTES_DISCLAIMER)
    if is_relation:
        # Code decides topic B and checks the link before the agent answers, so the chat and the Board agree.
        b = _second_topic(body.text, grounded, board["skill"], set(board.get("words") or []))
        relation = {"a": board["skill"], "a_name": board["name"]}
        if b:
            relation.update(b=b["skill"], b_name=b["name"], b_source=b["source"], b_words=b.get("words", []),
                            set_aside=sorted(_stems(body.text) & set(board.get("words") or [])),
                            **_link(board["skill"], b["skill"]))
            if relation["linked"]:
                how = (" → ".join(relation["path_names"]) if relation["path"] else
                       f"{len(relation['notes'])} note(s) cover both")
                page["ask"] = (f"The student asks how {board['name']} relates to {b['name']}. The course graph "
                               f"links them: {how}. Explain that link from the notes, briefly.")
            else:
                page["ask"] = (f"The student asks how {board['name']} relates to {b['name']}. The course graph "
                               "has no link between them. Say so plainly in one or two sentences; don't reteach "
                               f"{b['name']}.")
        else:
            relation.update(linked=False, kind="none", path=[], path_names=[], notes=[])
            page["ask"] = (f"The student asks how {board['name']} relates to something else, but it's unclear "
                           "what. Ask which topic they mean, in one sentence.")
    if body.voice:
        page["ask"] = page["ask"] + " " + VOICE_ASK
    out = None
    t = time.monotonic()
    try:
        ctx = {"page": page, "btw": False, "end": False, "off_record": False, "history": history}
        with call_meta(off_record=False):
            # A lesson turn on this demo page keeps its worked example: the claim check would cut every sentence whose
            # example values (insert 50, 30, 70...) aren't in a tool result. The leak check stays on. A relation turn
            # keeps the full claim check, because there the graph link is the fact being claimed.
            out = run_turn(TurnIn(student_id=body.student_id, text=body.text, context=ctx, lane="main"),
                           demo_off_notes=no_notes or not is_relation)
        reply = " ".join(out.sentences)
    except Exception:  # noqa: BLE001  the page never sees an error, as on /api/plux/turn
        log.warning("demo agent turn failed", exc_info=True)
        reply = "I'll have that in a moment. Ask me again."
    ms["agent"] = int((time.monotonic() - t) * 1000)
    pool.shutdown(wait=False)
    agent_rows = _agent_rows(out)
    if agent_rows:
        no_notes = False
    # A no-notes turn is allowed to teach from general knowledge on this demo page.
    # The normal agent still applies its claim checks. The local flag lets the page
    # explain why this turn has no citations, and the recovery below supplies a
    # useful answer if those checks remove every model sentence.
    if no_notes:
        if not out or not reply or out.fallback_used:
            reply = "I couldn't explain this without notes."
        if not reply.endswith(NO_NOTES_DISCLAIMER):
            reply = reply.rstrip() + " " + NO_NOTES_DISCLAIMER
    ms["ground"] = grounded.get("ms", 0)
    # The Board teaches from the notes the chat used: the agent's cited notes, then the rest it searched; ground()'s
    # passages only when the agent read none.
    rows, rows_from = (agent_rows, "agent") if agent_rows else (grounded["rows"], "ground")

    scene, scene_info, chosen = None, None, None
    t = time.monotonic()
    if body.voice:
        cands = []  # a voice call answers by voice only; no scene call, so the reply returns about 20 s sooner
    elif relation is not None:
        cands = _candidates(None, grounded, exclude={board["skill"]})
        if relation.get("linked"):
            spec = {"topic_a": board["name"], "topic_b": relation["b_name"], "kind": relation["kind"],
                    "path": relation["path_names"], "shared_notes": relation["notes"]}
            scene, scene_info = _write_scene(board["skill"], rows, body.text, spec, reply=reply)
            chosen = {"skill": board["skill"], "name": board["name"], "source": "relation", "via": relation["b"]}
    else:
        cands = _candidates(out, grounded, text=gtext)
        if no_notes:
            asked = _stems(gtext)
            # With no notes, only a skill the student's own words name may be drawn (at least half of its name
            # words); a weak guess would teach an unrelated topic.
            cands = [c for c in cands if _named_by(asked, c["skill"])]
            cands += [c for c in _by_name(asked, "", {c["skill"] for c in cands}) if _named_by(asked, c["skill"])]
        chosen = _choose(cands)
        if chosen:
            scene, scene_info = _write_scene(chosen["skill"], rows, body.text, reply=reply)
        elif no_notes:
            from prototype.api.board.runtime import base_skill_ids

            concept = body.text.strip()[:80]
            carrier = sorted(base_skill_ids())[0]
            scene, scene_info = _write_scene(carrier, [], body.text, raw=concept, reply=reply)
            if scene is not None:
                chosen = {"skill": concept, "name": concept, "source": "raw_concept", "via": ""}
    ms["scene"] = int((time.monotonic() - t) * 1000)

    steps = [{"name": "ground", "args": {"text": gtext[:120]}, "result": {
        "skills": grounded.get("skills", [])[:5], "fallback": grounded.get("fallback") or grounded.get("error"),
        "by_meaning": grounded.get("by_meaning"), "passages": len(rows), "ms": ms["ground"]}}]
    if relation:
        steps.append({"name": "link_check", "args": {"a": relation["a"], "b": relation.get("b")},
                      "result": {k: relation.get(k) for k in ("linked", "kind", "path", "notes")}})
    steps.append({"name": "board_scene", "args": {"skill": chosen["skill"] if chosen else None},
                  "result": {**(_slim(scene_info) or {"source": "none"}),
                             "picked_by": chosen["source"] if chosen else None}})

    scene_out = None
    if scene is not None:
        is_raw = bool(chosen and chosen["source"] == "raw_concept")
        scene_out = _scene_payload(scene, STORE.put({"scene": scene, "student_id": body.student_id, "answers": [],
                                                     "raw": is_raw}))
        if is_raw:
            scene_out["skill_id"] = chosen["name"]  # the carrier id never leaves the server
        if not relation and not is_raw:
            conv["board"] = {"skill": chosen["skill"], "name": chosen["name"], "title": scene.title,
                             "words": _topic_words(chosen["skill"], body.text, rows)}
    conv["turns"] += [{"role": "student", "text": body.text[:1500]}, {"role": "professor", "text": reply[:1500]}]
    ms["total"] = int((time.monotonic() - started) * 1000)
    calls = _calls_since(mark)
    made = _made(history, out, grounded, cands, None if relation else chosen, _slim(scene_info), relation, calls, ms)
    trace = _trace(mark, out, grounded, scene_info, chosen, relation)
    if trace.get("scene") is not None:
        trace["scene"]["notes_given"] = [{"id": r["id"], "title": _source(r)["title"], "pages": _source(r)["pages"],
                                          "from": r.get("_from") or "ground"} for r in rows]
        trace["scene"]["notes_from"] = ("the notes the agent read" if rows_from == "agent"
                                        else "ground()'s passages (the agent read no notes)")

    return {
        "conversation_id": conv_id,
        "reply": reply,
        "tools": [{"name": c["name"], "args": c["args"], "result": _trim(c["result"])} for c in (out.calls if out else [])],
        "shows": [{"kind": s["kind"], "data": _trim(s["data"])} for s in (out.shows if out else [])],
        "steps": steps,
        "scene": scene_out,
        "relation": relation,
        "board": {k: v for k, v in conv["board"].items() if k != "words"} if conv["board"] else None,
        "sources": [_source(r) for r in rows],
        "cites": list(out.cites) if out else [],
        "made": made,
        "trace": trace,
        "fallback": bool(out.fallback_used) if out else True,
        "grounded": not no_notes,
        "lane": out.lane if out else None,
        "ms": ms["total"],
    }


# -- "Under the hood": the whole turn, read from the call log and the turn's own records (no extra model calls) ----
SECRET_ENV = re.compile(r"KEY|SECRET|TOKEN|PASSWORD|PASSWD|CREDENTIAL|DATABASE_URL|DSN", re.I)
SECRET_TEXT = re.compile(r"\b(?:sk|pk|rk)-[A-Za-z0-9_\-]{12,}|\bBearer\s+[A-Za-z0-9._\-]{12,}|"
                         r"\b[a-z][a-z0-9+]*://[^\s/:@]+:[^\s/@]+@", re.I)


def _redact(v, secrets: list[str]):
    """Strip anything key-like: the values of secret env vars, provider key shapes, passwords in URLs."""
    if isinstance(v, str):
        for x in secrets:
            v = v.replace(x, "[hidden]")
        return SECRET_TEXT.sub("[hidden]", v)
    if isinstance(v, list):
        return [_redact(x, secrets) for x in v]
    if isinstance(v, dict):
        return {k: _redact(x, secrets) for k, x in v.items()}
    return v


def _json(text: str):
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


def _model_calls(mark: int, tool_calls: list[dict]) -> list[dict]:
    """Every model call this turn, in order, in full. The log keeps each agent round's messages but not the tool
    calls the model asked for, so those are paired from the agent's own record: round i asked for as many tools as
    round i+1 has new tool results."""
    try:
        from prototype.api.llm import get_llm

        llm = get_llm()
        rows = llm.door.store.recent_calls(80) if llm else []
    except Exception:  # noqa: BLE001
        return []
    rows = [r for r in sorted(rows, key=lambda r: r["id"]) if r["id"] > mark and r["call_type"] not in BACKGROUND]
    out, queue = [], list(tool_calls)
    turns = [r for r in rows if r["call_type"] == "turn"]
    for r in rows:
        msgs = _json(r.get("user") or "")
        item = {"id": r["id"], "type": r["call_type"], "model": r.get("model"), "effort": r.get("effort"),
                "ms": r.get("latency_ms"), "usd": round(float(r.get("cost_usd") or 0), 5),
                "tokens": {"in": r.get("input_tokens"), "out": r.get("output_tokens"),
                           "cached": r.get("cache_read_tokens"), "reasoning": r.get("reasoning_tokens")},
                "ok": bool(r.get("ok")), "error": r.get("error"), "error_kind": r.get("error_kind"),
                "attempts": r.get("attempts"), "from_cache": bool(r.get("cached")), "fake": bool(r.get("fake")),
                "system": r.get("system") or "",
                "messages": msgs if isinstance(msgs, list) else None,
                "user": None if isinstance(msgs, list) else r.get("user") or "",
                "text": r.get("text") or "", "thinking": r.get("thinking") or ""}
        if r["call_type"] == "turn":
            i = turns.index(r)
            item["round"] = i + 1
            if i + 1 < len(turns) and isinstance(msgs, list):
                nxt = _json(turns[i + 1].get("user") or "") or []
                n = sum(1 for m in nxt[len(msgs):] if isinstance(m, dict) and m.get("role") == "tool")
                item["asked_for"], queue = [{"name": c["name"], "args": c["args"]} for c in queue[:n]], queue[n:]
            else:
                item["asked_for"] = []
        out.append(item)
    return out


def _trace(mark: int, out, grounded: dict, scene_info: dict | None, chosen: dict | None, relation) -> dict:
    tools = [{"name": c["name"], "args": c["args"], "result": c["result"]} for c in (out.calls if out else [])]
    ground_trace = {
        "query": grounded.get("text"), "by_meaning": grounded.get("by_meaning"),
        "matched_by": "meaning and words" if grounded.get("by_meaning") else "words only (no query vector)",
        "fallback": grounded.get("fallback"), "error": grounded.get("error"),
        "embed_wait_ms": grounded.get("embed_wait_ms"), "ms": grounded.get("ms"), "ms_parts": grounded.get("ms_parts"),
        "graphs": grounded.get("graphs"),
        "nodes": grounded.get("nodes") or [],
        "skills": [{"rank": i + 1, "skill": k, "name": _name(k)} for i, k in enumerate(grounded.get("skills") or [])],
        "near": [{"rank": i + 1, "skill": k, "name": _name(k)} for i, k in enumerate(grounded.get("near") or [])],
        "passages": [{"rank": i + 1, "id": p.get("id"), "title": _source(p)["title"], "pages": _source(p)["pages"],
                      "text": p.get("text") or ""} for i, p in enumerate(grounded.get("rows") or [])],
    }
    scene = None
    if scene_info:
        scene = {"skill": scene_info.get("skill"), "picked_by": chosen and chosen.get("source"),
                 "source": scene_info.get("source"), "why": scene_info.get("why"),
                 "cache_hit": scene_info.get("source") == "cached",
                 "stock_fallback": scene_info.get("source") == "stock",
                 "tries": scene_info.get("tries") or [], "ms": scene_info.get("ms")}
    trace = {"model_calls": _model_calls(mark, tools), "tools": tools, "ground": ground_trace, "scene": scene,
             "relation": relation}
    secrets = [v for k, v in os.environ.items() if SECRET_ENV.search(k) and v and len(v) >= 8]
    return _redact(trace, secrets)


def _slim(info: dict | None) -> dict | None:
    """The scene step without each try's full request and raw script (those are in the trace)."""
    if not info:
        return info
    return {**info, "tries": [{k: v for k, v in t.items() if k not in ("request", "raw")}
                              for t in info.get("tries") or []]}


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
    if s.get("raw"):  # a raw-concept scene is drawn on a carrier skill id: nothing is recorded against it
        return {"correct": correct, "answer": right, "answer_label": label, "record": []}
    record = {"beat": beats[body.beat].payload["name"], "response": body.response, "correct": correct,
              "at": time.strftime("%H:%M:%S")}
    s["answers"].append(record)
    return {"correct": correct, "answer": right, "answer_label": label, "record": s["answers"]}


# Extra one-file demo pages beside the Board, served from prototype/demo/<name>.html. Each page only calls the
# existing /api routes; nothing here adds behaviour.
DEMO_PAGES = ("memory", "course-changes", "agent-view")


def mount_demo(app: FastAPI) -> None:
    pages = APIRouter(prefix="/demo", tags=["demo"])

    @pages.get("/{name}", response_class=HTMLResponse)
    def extra_page(name: str) -> HTMLResponse:
        if name not in DEMO_PAGES:
            raise HTTPException(404, "no such demo page")
        path = PAGE.parent / f"{name}.html"
        if not path.exists():
            raise HTTPException(404, "page not built yet")
        return HTMLResponse(path.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})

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
    app.include_router(pages)
    from prototype.api import demo_agent_view

    demo_agent_view.mount(app)
