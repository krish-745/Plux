"""The twelve tools (04h §3): strict schemas, one error shape (04h §2), and code that runs each one.

The model only proposes a call. Code checks the arguments, runs the tool, and stages any write; the ledger commits the
turn's writes only when the turn ends without a fallback."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from prototype.api import memory  # the base's memory rules (N2): types, the gate

from . import kgdata
from .ledger import recall as recall_memories

ERRORS = ("not_found", "blocked", "unsupported", "gated", "timeout", "refused")
# 04h §3: llm_v2_c §10 plus the notebook kinds (Q-NB-TOOL), then the kinds the base's proposals.py runs today
# (set_hours, reject_course, choose_option). On the base the 04h-only kinds answer `unsupported` until the engine runs
# them (stores.BASE_KINDS; drift flagged with the T150 receipt). Undo stays the app's Undo button (a tap, path A).
KINDS = ("add_review", "pin_first", "defer", "set_minutes", "set_steps_done", "change_goal",
         "notebook_add", "notebook_move", "notebook_edit", "set_hours", "reject_course", "choose_option")
MODALITIES = ("M3", "M4", "M5", "M6", "M7", "M8", "M9", "M11")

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
                 "required": ["card", "minutes", "steps", "goal", "hours_per_week"],
                 "properties": {"card": {"type": [S, N]}, "minutes": {"type": [I, N]}, "steps": {"type": [I, N]},
                                "goal": {"type": [S, N]}, "hours_per_week": {"type": [I, N]}}},
        "why": {"type": S, "maxLength": 200}},
       "Propose a plan change. card: the card, course or option it is about.", "propose_change"),
    _o({"kind": {"type": S, "enum": ["placement", "prove_it", "review", "test_out"]}, "card": {"type": [S, N]}},
       "Start a check; the turn ends.", "start_check"),
    _o({"query": {"type": S, "maxLength": 300}, "card": {"type": [S, N]}},
       "Search course notes.", "search_notes"),
    _o({"type": {"type": S, "enum": list(memory.TYPES)}, "name": {"type": S, "pattern": "^[a-z0-9-]{3,40}$"},
        "description": {"type": S, "maxLength": 120}, "body": {"type": [S, N], "maxLength": 600}},
       "Save one fact the student chose to tell you.", "remember"),
    _o({"ids": {"type": ["array", N], "items": {"type": I}, "maxItems": 3}, "query": {"type": [S, N]}},
       "Read memory bodies by id or words.", "recall"),
    _o({"id": {"type": I}}, "Delete a memory the student asked you to forget.", "forget"),
    _o({"ids": {"type": ["array", N], "items": {"type": S}, "maxItems": 6},
        "around": {"type": ["object", N], "additionalProperties": False, "required": ["skill", "steps"],
                   "properties": {"skill": {"type": S}, "steps": {"type": I, "enum": [1, 2]}}}},
       "Show cards, or the map around a skill.", "show_cards"),
    _o({"card": {"type": S}, "level": {"type": [S, N], "enum": ["beginner", "intermediate", "advanced", None]}},
       "Open a card's lesson.", "open_lesson"),
    _o({"question": {"type": S, "maxLength": 140},
        "options": {"type": "array", "items": {"type": S, "maxLength": 40}, "minItems": 2, "maxItems": 4}},
       "Ask a multiple-choice question about the student's wishes.", "ask_choice"),
    _o({"kind": {"type": S, "enum": list(MODALITIES)}, "card": {"type": [S, N]}},
       "Start a practice mode such as a mock interview.", "start_modality"),
    _o({"card": {"type": S}, "direction": {"type": S, "enum": ["forward", "back"]}},
       "Explain why a card is in the plan and what it leads to.", "explain_path"),
]
NAMES = tuple(t["function"]["name"] for t in TOOLS)
SCHEMAS = {t["function"]["name"]: t["function"]["parameters"] for t in TOOLS}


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
    stores: Any = None                         # stores.SeedStores or BaseStores (None: the seed graph)
    text: str = ""                             # the student's message, kept with a staged change (request_text)
    staged: list[dict] = field(default_factory=list)
    shows: list[dict] = field(default_factory=list)
    cites: list[str] = field(default_factory=list)


def run(name: str, args: dict, c: Ctx) -> dict:
    if name == "remember" and c.lane == "offrecord":  # 04c §2: always refused off the record, whatever the args
        return error("refused", reason="this chat is off the record")
    bad = validate(name, args)
    if bad:
        return bad
    a = {k: args.get(k) for k in SCHEMAS[name]["properties"]}
    try:
        return _RUN[name](a, c)
    except Exception as e:  # noqa: BLE001 - a tool that breaks never breaks the turn; the model hears it plainly
        from prototype.api import degraded
        degraded.note("job", f"plux_tool:{name}:{type(e).__name__}")
        return error("unsupported", tool=name, why="that didn't work just now; nothing changed")


def _st(c: Ctx):
    if c.stores is None:
        from .stores import SeedStores
        c.stores = SeedStores()
    return c.stores


def _known(c: Ctx, i: str) -> bool:
    return _st(c).known(i)


def _stage(c: Ctx, kind: str, status: str, **row: Any) -> dict:
    w = {"kind": kind, "status": status, "student_id": c.student_id, **row}
    c.staged.append(w)
    return w


def _update_profile(a: dict, c: Ctx) -> dict:
    """Checked and read back (B-2a.5). On the base the record wins: a programme or semester that differs is read back,
    not changed (G-6: a verified record beats a claim); hours and goal become a change card the student decides on,
    or are blocked with the rule and the best valid option."""
    missing = [k for k in ("goal", "programme", "semesters_done") if a[k] is None]
    on = _st(c).on_file(c.student_id)
    if not on:  # no record (seed): stage what the student said
        saved = [k for k, v in a.items() if v is not None]
        if saved:
            _stage(c, "profile", "active", fields={k: a[k] for k in saved})
        return {"saved": saved, "missing": missing}
    out: dict = {"same": [], "record_says": {}, "cards": [], "blocked": {}, "missing": missing}
    for k in ("programme", "semesters_done"):
        if a[k] is not None:
            if a[k] == on[k]:
                out["same"].append(k)
            else:
                out["record_says"][k] = on[k]
    for k, kind, arg in (("hours_per_week", "set_hours", "hours_per_week"), ("goal", "change_goal", "goal")):
        if a[k] is None:
            continue
        if a[k] == on[k]:
            out["same"].append(k)
            continue
        pv = _st(c).preview(c.student_id, kind, {arg: a[k]})
        if not pv.get("valid"):
            out["blocked"][k] = {"rule_text": pv.get("blocked_by"), "nearest": pv.get("nearest"),
                                 **({"goals": pv["goals"]} if pv.get("goals") else {})}
            continue
        _stage(c, "change", "proposed", change=kind, args={arg: a[k]}, payload=pv["payload"],
               why=f"you said {k.replace('_', ' ')}", request_text=c.text)
        out["cards"].append(kind)
    return out


def _propose_change(a: dict, c: Ctx) -> dict:
    """A dry run now (nothing written); the card itself is made when the turn's ledger commits."""
    args = a["args"] or {}
    card = args.get("card")
    if card and not _known(c, card):
        return error("not_found", what="card", id=card)
    pv = _st(c).preview(c.student_id, a["kind"], args)
    if pv.get("unsupported"):
        return error("unsupported", kind=a["kind"], can=pv.get("can"))
    if not pv.get("valid"):
        return error("blocked", rule_text=pv.get("blocked_by"), nearest=pv.get("nearest"))
    w = _stage(c, "change", "proposed", change=a["kind"], args=args, payload=pv.get("payload", args), why=a["why"],
               request_text=c.text)
    return {"change_id": f"chg-{len(c.staged)}", "status": w["status"],
            "note": "the student sees a card and decides; nothing has changed yet"}


def _start_check(a: dict, c: Ctx) -> dict:
    unit = a["card"] or c.page.get("card")
    if unit and not _known(c, unit):
        return error("not_found", what="card", id=unit)
    if not unit and a["kind"] != "placement":
        return {"none": True}
    got = _st(c).check(c.student_id, a["kind"], unit)
    if got.get("unsupported"):
        return error("unsupported", kind=a["kind"], why=got.get("why"))
    if got.get("blocked"):
        return error("blocked", rule_text=got["blocked"], nearest=got.get("nearest"))
    if got.get("staged"):
        _stage(c, "check", "started", check_kind=a["kind"], unit=unit)
        return {"check_id": f"chk-{len(c.staged)}", "n_items": 3, "unit": unit}
    c.shows.append({"kind": "check", "data": {"kind": a["kind"], "topic": got["topic"], "question": got["question"]}})
    return {"shown": True, "topic": got["topic"], "name": got["name"]}


def _search_notes(a: dict, c: Ctx) -> dict:
    notes = _st(c).notes(c.student_id, a["query"], a["card"])
    c.cites += [n["id"] for n in notes]
    return {"notes": notes, "untrusted": True}


def _remember(a: dict, c: Ctx) -> dict:
    if c.lane == "offrecord":
        return error("refused", reason="this chat is off the record")
    clean, why = memory.check(a["type"], a["name"], a["description"], a["body"] or "")
    if not clean:
        return error("refused", reason=why)
    status = "proposed" if c.untrusted else "active"  # untrusted turns propose; the student taps to keep (04c §7)
    _stage(c, "memory", status, **clean)
    return {"status": status, "name": clean["name"]}


def _recall(a: dict, c: Ctx) -> dict:
    got = _st(c).recall(c.student_id, a["query"] or "", a["ids"])
    return {"memories": (got if got is not None else recall_memories(c.memories, a["query"] or "", a["ids"]))[:3]}


def _forget(a: dict, c: Ctx) -> dict:
    if not any(m["id"] == a["id"] for m in c.memories):
        return error("not_found", what="memory", id=a["id"])
    _stage(c, "memory", "forgotten", id=a["id"])
    return {"forgotten": a["id"]}


def _show_cards(a: dict, c: Ctx) -> dict:
    ids = a["ids"] or []
    if a["around"]:
        if not _known(c, a["around"]["skill"]):
            return error("not_found", what="skill", id=a["around"]["skill"])
        ids = kgdata.around(a["around"]["skill"], a["around"]["steps"])
    missing = [i for i in ids if not _known(c, i)]
    if missing:
        return error("not_found", what="card", ids=missing)
    c.shows.append({"kind": "map" if a["around"] else "cards", "data": {"ids": ids}})
    return {"shown": ids}


def _open_lesson(a: dict, c: Ctx) -> dict:
    if not _known(c, a["card"]):
        return error("not_found", what="card", id=a["card"])
    c.shows.append({"kind": "lesson", "data": {"card": a["card"], "level": a["level"]}})
    return {"preparing": True, "card": a["card"]}


def _ask_choice(a: dict, c: Ctx) -> dict:
    if any(s["kind"] == "choice" for s in c.shows):
        return error("blocked", rule_text="one ask_choice per turn")
    c.shows.append({"kind": "choice", "data": {"question": a["question"], "options": a["options"]}})
    return {"asked": True}


def _start_modality(a: dict, c: Ctx) -> dict:
    if a["card"] and not _known(c, a["card"]):
        return error("not_found", what="card", id=a["card"])
    got = _st(c).modality(c.student_id, a["kind"], a["card"])
    if got.get("unsupported"):
        return error("unsupported", kind=a["kind"], why=got.get("why"))
    if got.get("staged"):
        _stage(c, "session", "started", modality=a["kind"], card=a["card"])
        return {"session": {"kind": a["kind"], "card": a["card"]}}
    c.shows.append({"kind": "mock", "data": got["mock"]})
    return {"session": {"kind": a["kind"]}, "shown": True}


def _explain_path(a: dict, c: Ctx) -> dict:
    if not _known(c, a["card"]):
        return error("not_found", what="card", id=a["card"])
    if a["direction"] == "back":
        return error("gated", gate="G-EDGE")
    return {"card": a["card"], "needs": kgdata.prereqs(a["card"]), "leads_to": kgdata.dependents(a["card"]),
            "hedge": False}


_RUN = {"update_profile": _update_profile, "propose_change": _propose_change, "start_check": _start_check,
        "search_notes": _search_notes, "remember": _remember, "recall": _recall, "forget": _forget,
        "show_cards": _show_cards, "open_lesson": _open_lesson, "ask_choice": _ask_choice,
        "start_modality": _start_modality, "explain_path": _explain_path}
