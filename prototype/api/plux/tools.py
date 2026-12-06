"""The twelve tools (04h §3): strict schemas, one error shape (04h §2), and code that runs each one.

The model only proposes a call. Code checks the arguments, runs the tool, and stages any write; the ledger commits the
turn's writes only when the turn ends without a fallback."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from kb import figures
from psycopg import Error as DatabaseError

from prototype.api import memory  # the base's memory rules (N2): types, the gate

import logging

from . import kgdata, lanes, modality, notebook_port, progress_view, roleplay, switch

log = logging.getLogger(__name__)
NOTES_K = 4  # passages per search: the Professor's search tool asks for 4 too (prototype/api/tools.py)

ERRORS = ("not_found", "blocked", "unsupported", "gated", "timeout", "refused")
# llm_v2_c §10 plus the notebook kinds (Q-NB-TOOL)
KINDS = ("add_review", "pin_first", "defer", "set_minutes", "set_steps_done", "change_goal",
         "notebook_add", "notebook_move", "notebook_edit", "busy_day")
MODALITIES = ("M3", "M4", "M5", "M6", "M7", "M8", "M9", "M11", "M20", "M21", "M22")

S, I, N = "string", "integer", "null"


def _o(props: dict, desc: str, name: str) -> dict:
    return {"type": "function", "function": {"name": name, "description": desc, "strict": True, "parameters": {
        "type": "object", "properties": props, "required": list(props), "additionalProperties": False}}}


TOOLS: list[dict] = [
    _o({"goal": {"type": [S, N]}, "programme": {"type": [S, N], "enum": ["cse", "aids", "me", "econ", None]},
        "semesters_done": {"type": [I, N], "minimum": 0, "maximum": 8},
        "hours_per_week": {"type": [I, N], "minimum": 0, "maximum": 60}},
       "Save goal, programme, semesters done or weekly hours the student stated.", "update_profile"),
    _o({"kind": {"type": S, "enum": list(KINDS)},
        "args": {"type": "object", "additionalProperties": False,
                 "required": ["card", "minutes", "steps", "goal", "date", "minutes_free", "label"],
                 "properties": {"card": {"type": [S, N]}, "minutes": {"type": [I, N]}, "steps": {"type": [I, N]},
                                "goal": {"type": [S, N]},
                                "date": {"type": [S, N], "pattern": r"^\d{4}-\d{2}-\d{2}$"},
                                "minutes_free": {"type": [I, N], "minimum": 0, "maximum": 600},
                                "label": {"type": [S, N], "maxLength": 60}}},
        "why": {"type": S, "maxLength": 200}},
       "Propose a plan change. The student approves it in the app. busy_day: keep args.date free for args.label "
       "(minutes_free 0 unless they have some time); its study moves to nearby days.", "propose_change"),
    _o({"kind": {"type": S, "enum": ["placement", "prove_it", "review", "test_out"]}, "card": {"type": [S, N]}},
       "Start a check; its question shows as stored and the turn ends.", "start_check"),
    _o({"query": {"type": S, "maxLength": 300}, "card": {"type": [S, N]},
        "where": {"type": [S, N], "enum": ["class", "notebook", None]}},
       "Search notes. where=class (default): study material, cite [id]. where=notebook: the student's own saved "
       "Notebook blocks (card limits to one skill); say 'in your notebook'; empty means they saved nothing; never "
       "proof of a skill.", "search_notes"),
    _o({"type": {"type": S, "enum": list(memory.TYPES)}, "name": {"type": S, "pattern": "^[a-z0-9-]{3,40}$"},
        "description": {"type": S, "maxLength": 120}, "body": {"type": [S, N], "maxLength": 600}},
       "Save one fact the student chose to tell you.", "remember"),
    _o({"ids": {"type": ["array", N], "items": {"type": I}, "maxItems": 3}, "query": {"type": [S, N]}},
       "Read memory bodies by id or words.", "recall"),
    _o({"id": {"type": I}}, "Delete a memory the student asked you to forget.", "forget"),
    _o({"ids": {"type": ["array", N], "items": {"type": S}, "maxItems": 6},
        "around": {"type": ["object", N], "additionalProperties": False, "required": ["skill", "steps"],
                   "properties": {"skill": {"type": S}, "steps": {"type": I, "enum": [1, 2]}}}},
       "Show card states and check days. Omit ids and around for a goal tally (\"how am I doing\").", "show_cards"),
    _o({"card": {"type": S}, "level": {"type": [S, N], "enum": ["beginner", "intermediate", "advanced", None]}},
       "Open a card's lesson.", "open_lesson"),
    _o({"question": {"type": S, "maxLength": 140},
        "options": {"type": "array", "items": {"type": S, "maxLength": 40}, "minItems": 2, "maxItems": 4}},
       "Ask one multiple-choice question about the student's wishes.", "ask_choice"),
    _o({"kind": {"type": S, "enum": list(MODALITIES)}, "card": {"type": [S, N]}},
       "Start a practice mode.", "start_modality"),
    _o({"card": {"type": S}, "direction": {"type": S, "enum": ["forward", "back"]}},
       "Explain why a card is in the plan and what it leads to.", "explain_path"),
]
NAMES = tuple(t["function"]["name"] for t in TOOLS)

# T201 (G-1, G-7): the one agent's two extra tools, kept out of TOOLS so the lanes path and AGT-02's twelve stay as
# they are. Offered only with PLUX_AGENT_TOOLS on (lanes.agent_offered).
AGENT_TOOLS: list[dict] = [
    _o({"goal": {"type": S, "maxLength": 60}},
       "Cost a goal switch before any change: what carries over and the hours needed. Changes nothing.",
       "rehearse_switch"),
    _o({}, "End the role play when the student asks to stop, in any words.", "end_roleplay"),
]
FIGURE_TOOL = _o(
    {"skill_id": {"type": [S, N]}, "passage_id": {"type": [S, N]}},
    "Attach one reviewed, cited figure. Provide exactly one known skill or passage ID.",
    "attach_figure",
)
ALL_TOOLS = TOOLS + AGENT_TOOLS + [FIGURE_TOOL]
SCHEMAS = {t["function"]["name"]: t["function"]["parameters"] for t in ALL_TOOLS}


def error(code: str, **detail: Any) -> dict:
    if code not in ERRORS:
        raise ValueError(f"unknown error code {code}")
    return {"error": code, "detail": detail}


# -- argument checks: the subset of JSON Schema these tools use ---------------------------------------------
_PY = {"string": str, "integer": int, "array": list, "object": dict, "null": type(None)}


def _problem(v: Any, s: dict, path: str) -> str | None:
    types = s.get("type")
    types = types if isinstance(types, list) else [types] if types else []
    if types and not any(isinstance(v, _PY[t]) and not (t == "integer" and isinstance(v, bool)) for t in types):
        return f"{path} must be {' or '.join(types)}"
    if v is None:
        return None
    if "enum" in s and v not in s["enum"]:
        return f"{path} must be one of {[e for e in s['enum'] if e is not None]}"
    if isinstance(v, str):
        if len(v) > s.get("maxLength", 10**9):
            return f"{path} is longer than {s['maxLength']}"
        if "pattern" in s and not re.fullmatch(s["pattern"], v):
            return f"{path} must match {s['pattern']}"
    if isinstance(v, int) and not isinstance(v, bool):
        if v < s.get("minimum", -10**9) or v > s.get("maximum", 10**9):
            return f"{path} is out of range"
    if isinstance(v, list):
        if not s.get("minItems", 0) <= len(v) <= s.get("maxItems", 10**9):
            return f"{path} has the wrong number of items"
        for i, x in enumerate(v):
            if (p := _problem(x, s.get("items", {}), f"{path}[{i}]")):
                return p
    if isinstance(v, dict) and "properties" in s:
        extra = set(v) - set(s["properties"])
        if extra and s.get("additionalProperties") is False:
            return f"{path} has unknown fields {sorted(extra)}"
        for k, sub in s["properties"].items():
            if (p := _problem(v.get(k), sub, f"{path}.{k}")):
                return p
    return None


def validate(name: str, args: dict) -> dict | None:
    """None when the arguments fit the strict schema; else the error shape. A missing nullable field reads as null."""
    if not isinstance(args, dict):
        return error("blocked", rule_text="arguments must be a JSON object")
    p = _problem(args, SCHEMAS[name], "args")
    return error("blocked", rule_text=p, nearest=None) if p else None


# -- running a tool --------------------------------------------------------------------------------------------
@dataclass
class Ctx:
    student_id: str
    lane: str
    untrusted: bool
    page: dict
    memories: list[dict]                       # the student's active memories (ledger), read-only here
    text: str = ""                             # the student's words this turn: MOD-12 reads "asked by name" here
    goal: str | None = None                    # the student's goal id, when the page or profile gives it
    turn_id: str = ""                          # G-7: a switch is proposed only in a later turn than its rehearsal
    session: Any = None                        # the live role play (roleplay.Session), for end_roleplay
    staged: list[dict] = field(default_factory=list)
    shows: list[dict] = field(default_factory=list)
    rehearsed: list[str] = field(default_factory=list)  # G-7: goals costed this turn, recorded once it commits
    ledger: Any = None                         # T228: where memory lives (ledger.StoreLedger in the app)
    passages: dict[str, dict] = field(default_factory=dict)  # T228: this turn's searched passages by id, for cites
    _vectors: dict[str, Any] = field(default_factory=dict)   # one embedding per text per turn (recall)
    _turn_vector: tuple | None = None                        # the turn's one embedding try (note_vector)

    def vector(self, text: str) -> list[float] | None:
        """The text's embedding, made once per turn (None with vectors off): vectors.message_vector, never stored."""
        if text not in self._vectors:
            from prototype.api import vectors

            self._vectors[text] = vectors.message_vector(self.student_id, text)[0]
        return self._vectors[text]

    def note_vector(self, query: str) -> list[float] | bool | None:
        """The notes search vector, picked as the Professor's search tool picks it (prototype/api/tools.py
        search_notes, T120): the student's own words share the turn's one embedding; a reworded query is word match
        (False), so a turn waits for at most one embedding. A timed-out embedding is False too (no second wait);
        None (vectors off here) lets ground() embed under its own timeout. Off the record, always False: nothing goes
        to the embedding door with the student's id."""
        if self.lane == "offrecord":
            return False
        if query.strip() != re.sub(r"^\s*/btw\s*", "", self.text, flags=re.I).strip():
            return False
        if self._turn_vector is None:  # one try per turn
            from prototype.api import vectors

            vec, mode = vectors.message_vector(self.student_id, query)
            self._vectors.setdefault(query, vec)  # recall of the same words reuses it
            self._turn_vector = (vec,) if vec else (False if mode == "fts_timeout" else None,)
        return self._turn_vector[0]
    live_sources: bool = False


def run(name: str, args: dict, c: Ctx) -> dict:
    if name == "remember" and c.lane == "offrecord":  # 04c §2: always refused off the record, whatever the args
        return error("refused", reason="this chat is off the record")
    bad = validate(name, args)
    if bad:
        return bad
    a = {k: args.get(k) for k in SCHEMAS[name]["properties"]}
    return _RUN[name](a, c)


def _stage(c: Ctx, kind: str, status: str, **row: Any) -> dict:
    w = {"kind": kind, "status": status, "student_id": c.student_id, **row}
    c.staged.append(w)
    return w


def _update_profile(a: dict, c: Ctx) -> dict:
    if lanes.agent_tools() and a["goal"] and c.goal and a["goal"] != c.goal:  # G-7: no switch around the talk-through
        return error("blocked", rule_text="a goal change is talked through and proposed: rehearse_switch, then "
                     "propose_change", nearest="rehearse_switch")
    saved =[k for k, v in a.items() if v is not None]
    if saved:
        _stage(c, "profile", "active", fields={k: a[k] for k in saved})
    return {"saved": saved, "missing": [k for k in ("goal", "programme", "semesters_done") if a[k] is None]}


BUSY_AHEAD_DAYS = 56  # calendar_busy.MAX_AHEAD_DAYS: the next 8 weeks


def _busy_day(a: dict, c: Ctx) -> dict | None:
    """busy_day's own checks: a real date, not past, at most 8 weeks out (the student's calendar today)."""
    from datetime import date

    args = a["args"] or {}
    try:
        on = date.fromisoformat(str(args.get("date") or ""))
    except ValueError:
        return error("blocked", rule_text="busy_day needs args.date as YYYY-MM-DD", nearest=None)
    try:
        from prototype.api import calendar_busy, engine

        today = calendar_busy.today_of(engine.world(), c.student_id)
    except Exception:  # noqa: BLE001 - no calendar here (unit tests): the date check waits for the proposal
        log.info("plux busy_day: no calendar for %s", c.student_id)
        return None
    if on < today:
        return error("blocked", rule_text=f"{on.isoformat()} has already passed (today is {today.isoformat()})",
                     nearest=None)
    if (on - today).days > BUSY_AHEAD_DAYS:
        return error("blocked", rule_text="only days in the next 8 weeks can be kept free", nearest=None)
    return None


def _propose_change(a: dict, c: Ctx) -> dict:
    if a["kind"] == "busy_day" and (bad := _busy_day(a, c)):
        return bad
    card = (a["args"] or {}).get("card")
    if card and not kgdata.known(card):
        return error("not_found", what="card", id=card)
    cost = None
    if a["kind"] == "change_goal" and lanes.phase_l_tools():  # YAP-02: the student sees the cost before deciding
        to = (a["args"] or {}).get("goal")
        if not to:
            return error("blocked", rule_text="change_goal needs args.goal", nearest=None)
        if lanes.agent_tools() and not switch.TALKS.talked(c.student_id, to, c.turn_id):  # G-7
            return error("blocked", rule_text="talk the switch through first: rehearse_switch, then the student's "
                         "answer in a later turn", nearest="rehearse_switch")
        cost = switch.from_world(c.student_id, c.goal, to)
        if cost is None:
            return error("not_found", what="goal", id=to)
    w = _stage(c, "change", "proposed", change=a["kind"], args=a["args"], why=a["why"])
    out = {"change_id": f"chg-{len(c.staged)}", "status": w["status"]}
    if cost is not None:  # a goal change is tier 3: only the student makes it, in the app (v0.2 TIER-3)
        out.update(tier=3, cost=cost)
    return out


def _start_check(a: dict, c: Ctx) -> dict:
    unit = a["card"] or c.page.get("card")
    if unit and not kgdata.known(unit):
        return error("not_found", what="card", id=unit)
    if not unit and a["kind"] != "placement":
        return {"none": True}
    _stage(c, "check", "started", check_kind=a["kind"], unit=unit)
    return {"check_id": f"chk-{len(c.staged)}", "n_items": 3, "unit": unit}


def _profile(student_id: str) -> Any:
    """The student's profile for the graph scope (retrieve.graphs_for); {} (the CS graph) when there is none."""
    from prototype.api import engine

    try:
        return engine.world().profile(student_id) or {}
    except Exception:  # noqa: BLE001 - an unknown student still gets the default graph
        return {}


def _search_notes(a: dict, c: Ctx) -> dict:
    """T228 on T120's one grounding path: retrieval_port.passages, which searches through kb.ground.ground() (graph
    first, word and meaning search fused, floors, cite the best page), as the Professor and /btw do. The port falls
    back to word match itself when vectors are off or kb fails. Each passage carries its `sources` (page cites); the
    reply cites passages as [id], and the done event carries the cited ones (agent._cites). Off the record: no
    embedding, no retrieval event, no rerank call."""
    from prototype.api import retrieval_port

    if a.get("where") == "notebook":  # the student's own saved blocks, through the port main.py registers
        if c.lane == "offrecord":
            return error("refused", reason="this chat is off the record")
        try:
            return {**notebook_port.search(c.student_id, a["query"], a.get("card"), c.page), "untrusted": True}
        except Exception:  # noqa: BLE001
            log.warning("plux notebook search failed", exc_info=True)
            return error("timeout", what="notebook")
    try:
        notes = retrieval_port.passages(_profile(c.student_id), a["query"], NOTES_K, qvec=c.note_vector(a["query"]),
                                        off_record=c.lane == "offrecord")
    except Exception:  # noqa: BLE001 - a failed search is said, not guessed around
        log.warning("plux search_notes failed", exc_info=True)
        return error("timeout", what="notes")
    for n in notes:
        c.passages.setdefault(str(n["id"]), n)
    return {"notes": notes, "untrusted": True}


def _study_material(a: dict, c: Ctx) -> dict:
    from psycopg import Error

    from prototype.api import engine, retrieval_port, source_material

    try:
        world = engine.world()
        if c.student_id not in world.student_ids:
            return error("not_found", what="student")
        profile = world.profile(c.student_id)
        query, card = a["query"], a["card"]
        if query in {"learn_this", "source_passages", "make_notes"} and not card:
            return error("blocked", rule_text="An exact item or skill id is needed.", nearest=None)
        if query == "learn_this":
            rows = source_material.learn_this(card, source_material.profile_graphs(profile), limit=4)
            c.cites.extend(row["source_id"] for row in rows)
            return {"teaching_sources": rows, "untrusted": True}
        if query == "make_notes":
            if c.untrusted or c.lane == "side":
                return error("refused", reason="The Notebook draft is available from a trusted main turn.")
            draft = source_material.notes_draft([card], source_material.profile_graphs(profile))
            if draft["status"] == "proposed":
                c.shows.append({"kind": "notebook_draft", "data": draft})
            return {"status": draft["status"], "citations": [block["content"]["citation"] for block in draft["blocks"]],
                    "missing_skill_ids": draft["missing_skill_ids"], "untrusted": True}
        if query == "source_passages":
            notes = source_material.source_passages(card, source_material.profile_graphs(profile), limit=3)
        else:
            notes = retrieval_port.study_passages(profile, a["query"])
        c.cites.extend(row["id"] for row in notes)
        return {"notes": notes, "untrusted": True}
    except Error:
        return error("unsupported", reason="Study material is temporarily unavailable.")


def _attach_figure(a: dict, c: Ctx) -> dict:
    from prototype.api import engine, retrieval_port

    if not figures.enabled() or any(show["kind"] == "figure" for show in c.shows):
        return {"none": True}
    skill_id, passage_id = ((a[field] or "").strip() or None for field in ("skill_id", "passage_id"))
    if bool(skill_id) == bool(passage_id):
        return error("blocked", rule_text="provide exactly one skill_id or passage_id")
    world = engine.current_world()
    if world is None:
        return {"none": True}
    try:
        student = world.profile(c.student_id)
        found = retrieval_port.figure_passages(student, skill_id=skill_id, passage_id=passage_id)
    except (DatabaseError, KeyError):
        return {"none": True}
    if not found:
        return {"none": True}
    figure = found[0]
    c.shows.append({"kind": "figure", "data": figure})
    c.cites.append(figure["id"])
    return {"figure": figure}


def _remember(a: dict, c: Ctx) -> dict:
    if c.lane == "offrecord":
        return error("refused", reason="this chat is off the record")
    cand = {"type": a["type"], "name": a["name"], "description": a["description"], "body": a["body"] or ""}
    clean, why = c.ledger.gate(c.student_id, cand) if c.ledger else memory.check(*cand.values())
    if not clean:  # the base's gate: paused, health and secrets (T200), a forgotten fact (T154)
        return error("refused", reason=why)
    status = "proposed" if c.untrusted else "active"  # untrusted turns propose; the student taps to keep (04c §7)
    out = {"status": status, "name": clean["name"]}  # the commit adds the row's id
    _stage(c, "memory", status, result=out, **clean)
    return out


def _recall(a: dict, c: Ctx) -> dict:
    query = a["query"] or ""
    if c.ledger is None:
        from .ledger import recall as recall_memories
        return {"memories": recall_memories(c.memories, query, a["ids"])[:3]}
    qvec = c.vector(query) if query.strip() and not a["ids"] else None
    return {"memories": c.ledger.recall(c.student_id, query, a["ids"], qvec)[:3]}


def _forget(a: dict, c: Ctx) -> dict:
    if not any(m["id"] == a["id"] for m in c.memories):
        return error("not_found", what="memory", id=a["id"])
    out = {"forgotten": a["id"]}
    _stage(c, "memory", "forgotten", id=a["id"], result=out)
    return out


def _show_cards(a: dict, c: Ctx) -> dict:
    ids = a["ids"] or []
    if a["around"]:
        if not kgdata.known(a["around"]["skill"]):
            return error("not_found", what="skill", id=a["around"]["skill"])
        ids = kgdata.around(a["around"]["skill"], a["around"]["steps"])
    missing = [i for i in ids if not kgdata.known(i)]
    if missing:
        return error("not_found", what="card", ids=missing)
    out = progress_view.read_cards(c.student_id, ids, overview=not ids and not a["around"])
    c.shows.append({"kind": "map" if a["around"] else "cards", "data": {"ids": out["shown"]}})
    return out


def _open_lesson(a: dict, c: Ctx) -> dict:
    if not kgdata.known(a["card"]):
        return error("not_found", what="card", id=a["card"])
    c.shows.append({"kind": "lesson", "data": {"card": a["card"], "level": a["level"]}})
    return {"preparing": True, "card": a["card"]}


def _ask_choice(a: dict, c: Ctx) -> dict:
    if any(s["kind"] == "choice" for s in c.shows):
        return error("blocked", rule_text="one ask_choice per turn")
    c.shows.append({"kind": "choice", "data": {"question": a["question"], "options": a["options"]}})
    return {"asked": True}


def _start_modality(a: dict, c: Ctx) -> dict:
    if a["card"] and not kgdata.known(a["card"]):
        return error("not_found", what="card", id=a["card"])
    if lanes.phase_l_tools():  # MOD-11 and MOD-12 decide; a role play gets a code-picked brief (04c §2)
        r = modality.start(c.student_id, c.goal, a["kind"], a["card"], c.text)
        if "session_id" in r:
            _stage(c, "session", "pending", modality=a["kind"], card=a["card"], session_id=r["session_id"],
                   brief_id=r["brief_id"])
        if "session_id" in r or "launch_url" in r:
            c.shows.append({"kind": "modality", "data": r})  # a card the student taps to start
        return r
    _stage(c, "session", "started", modality=a["kind"], card=a["card"])
    return {"session": {"kind": a["kind"], "card": a["card"]}}


def _explain_path(a: dict, c: Ctx) -> dict:
    if not kgdata.known(a["card"]):
        return error("not_found", what="card", id=a["card"])
    if a["direction"] == "back":
        return error("gated", gate="G-EDGE")
    return {"card": a["card"], "needs": kgdata.prereqs(a["card"]), "leads_to": kgdata.dependents(a["card"]),
            "hedge": False}


def _rehearse_switch(a: dict, c: Ctx) -> dict:
    """G-7: code costs the switch (switch.from_world); nothing is staged, so no record changes."""
    cost = switch.from_world(c.student_id, c.goal, a["goal"])
    if cost is None:
        return error("not_found", what="goal", id=a["goal"])
    c.rehearsed.append(a["goal"])  # agent.py records it only if the turn ends without a fallback
    return {**cost, "next": "explain it and ask what draws the student to it; propose only after they answer"}


def _end_roleplay(a: dict, c: Ctx) -> dict:
    s = c.session
    if s is None or s.status != "live":
        return error("not_found", what="role play")
    return {"ended": True, "grade": roleplay.STORE.end(s, "student")}


_RUN = {"update_profile": _update_profile, "propose_change": _propose_change, "start_check": _start_check,
        "search_notes": _search_notes, "remember": _remember, "recall": _recall, "forget": _forget,
        "show_cards": _show_cards, "open_lesson": _open_lesson, "ask_choice": _ask_choice,
        "start_modality": _start_modality, "explain_path": _explain_path,
        "rehearse_switch": _rehearse_switch, "end_roleplay": _end_roleplay, "attach_figure": _attach_figure}
