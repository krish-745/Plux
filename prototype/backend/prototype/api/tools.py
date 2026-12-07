"""The Professor's tools (Part 4 §4.2, decision PC-11). Fixed definitions, the same bytes on every call; the
executor refuses in code instead of removing a tool (Manus), and every result is a fact from records.

Tiers: read (always allowed) · propose · write (the student's own notes, through the memory gate) · UI.
Non-read tools are refused when guard() flagged the turn untrusted, on an onboarding thread, and in an aside: an agent
that reads untrusted text must not also act ("rule of two"). A refusal is a normal result the model can act on.
No tool sets mastery, proof, grades or eligibility, approves a proposal, or reverts a change: those tools don't exist.
Every exception becomes {"error": ...}; results are cut to 1,500 tokens; every call is logged in p1_tool_calls.
Each definition keeps MCP's shape (name, description, JSON Schema input), so an MCP wrapper later is a loop.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Callable

from psycopg.types.json import Jsonb

from experiments.prototype_1_3.outcomes import blocked_answer
from prototype.api import copilot, db

RESULT_TOKENS = 1500
SOURCE_TOOL_INSTRUCTION = (
    "For ‘learn this’ on a served item, use learn_this. For evidence about a skill, use source_passages and cite "
    "the returned passages. For ‘make me notes’, use make_notes; present its citation blocks as one draft."
)
TAB_LABEL = {"week": "See this week", "semester": "See your semesters", "history": "See plan history"}
KINDS = ["change_goal", "choose_option", "reject_course", "set_hours"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_tool_calls (
  id         bigserial PRIMARY KEY,
  turn_id    text,
  thread_id  text,
  student_id text NOT NULL,
  name       text NOT NULL,
  args       jsonb,
  ok         boolean NOT NULL,
  error      text,
  ms         int,
  at         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_tool_calls_student ON p1_tool_calls (student_id, id);
ALTER TABLE p1_tool_calls ADD COLUMN IF NOT EXISTS result jsonb;  -- T254: what the tool returned (already capped by _cut)
"""
TABLES = ("p1_tool_calls",)

TIER = {"search_notes": "read", "learn_this": "read", "source_passages": "read", "make_notes": "propose",
        "look_up": "read", "recall": "read", "check_change": "read",
        "propose_change": "propose", "remember": "write", "show": "ui",
        "list_open": "read", "request_decision": "propose"}  # the last two only on speech turns (Part 5 v3 §5.7)

_PAYLOAD = {"type": "object", "description": "reject_course: {code}; choose_option: {choice: A|B, topic}; "
            "set_hours: {hours_per_week}; change_goal: {goal_id}, one of GOAL_SDE, GOAL_FOUNDER (product or founder), "
            "GOAL_AI, GOAL_DESIGNER, GOAL_HIGHER_STUDIES, GOAL_GATE_CS, GOAL_QUANT, GOAL_FINANCE, GOAL_CIVIL_SERVICES"}
# 6 Dec (audit): the app has nine goals; the payload and GOAL_HINTS below listed seven, so Quant and GATE were offered
# as Finance and Higher studies.

DEFINITIONS = sorted([
    {"name": "check_change", "description": "Dry-run a plan change on a copy of the student: is it allowed, what would "
     "it change, and would the student be asked first. Changes nothing.",
     "input_schema": {"type": "object", "properties": {"kind": {"type": "string", "enum": KINDS}, "payload": _PAYLOAD},
                      "required": ["kind", "payload"]}},
    {"name": "look_up", "description": "Read a record: a course by code, this week's plan, the semester plan "
     "(including any question for the student's profile form), the "
     "plan's change log, readiness for the goal, one change by version number, the goals a student can choose "
     "(with ids and the everyday words for each), or the student's profile on record (year, semester, CGPA, hours, "
     "credit and elective limits).",
     "input_schema": {"type": "object", "properties": {
         "what": {"type": "string", "enum": ["course", "plan_week", "plan_semester", "plan_history", "readiness",
                                             "change", "goals", "profile", "path"]},
         "id": {"type": "string", "description": "course code, topic id for 'path', or plan version for 'change'"}},
         "required": ["what"]}},
    {"name": "propose_change", "description": "Put one checked plan change in front of the student as a Change card. "
     "Ends the turn. Use only after check_change says it is valid.",
     "input_schema": {"type": "object", "properties": {"kind": {"type": "string", "enum": KINDS}, "payload": _PAYLOAD,
                                                       "reason": {"type": "string"}},
                      "required": ["kind", "payload", "reason"]}},
    {"name": "recall", "description": "Search what the student told you in earlier sessions: memories and session notes.",
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "remember", "description": "Save one durable fact the student said about themselves (how they learn, a "
     "limit on their time, a dated target, a source they use). Code may refuse it.",
     "input_schema": {"type": "object", "properties": {
         "type": {"type": "string", "enum": ["about", "learning", "goals", "pointers"]},
         "name": {"type": "string"}, "description": {"type": "string"}, "body": {"type": "string"}},
         "required": ["type", "name", "description", "body"]}},
    {"name": "search_notes", "description": "Search study material by query. Returns up to four excerpts with "
     "citation ids. Use source_passages to retrieve provenance and citations for an exact skill.",
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "learn_this", "description": "Find teaching sources for a served practice or mock item. Cite their "
     "titles and provenance. A link-only source provides a URL.",
     "input_schema": {"type": "object", "properties": {"item_id": {"type": "string"}}, "required": ["item_id"]}},
    {"name": "source_passages", "description": "Find cited passages for one exact skill id. Internal notes are "
     "included when available. External text is available only when external grounding is enabled.",
     "input_schema": {"type": "object", "properties": {"skill_id": {"type": "string"}}, "required": ["skill_id"]}},
    {"name": "make_notes", "description": "Draft a Notebook proposal when the student requests notes. Each block "
     "cites the original passage. This tool only drafts.",
     "input_schema": {"type": "object", "properties": {"skill_ids": {"type": "array", "items": {"type": "string"},
                                                                      "minItems": 1, "maxItems": 12}},
                      "required": ["skill_ids"]}},
    {"name": "show", "description": "Open something on screen, or put a button for it in the reply. 'tab' and "
     "'source' work only when the page's can_show lists them. Ends the turn.",
     "input_schema": {"type": "object", "properties": {
         "kind": {"type": "string", "enum": ["card", "step", "change", "check", "source", "tab"]},
         "ref": {"type": "string", "description": "a topic id, a plan version, a course code, a plan tab "
                 "(week, semester, history) or a passage id N1..N4 from search_notes"}},
         "required": ["kind", "ref"]}},
], key=lambda d: d["name"])


SPEECH_DEFINITIONS = sorted(DEFINITIONS + [
    {"name": "list_open", "description": "What is waiting on the student's screen right now: up to 3 numbered items "
     "(open proposals, the latest change that can be put back, a nudge), as the screen shows them.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "request_decision", "description": "Ask the student to confirm a decision on an item list_open returned "
     "or the card in focus. Code reads it back and applies it only after they confirm. Ends the turn. Never say it is "
     "done.",
     "input_schema": {"type": "object", "properties": {
         "target_kind": {"type": "string", "enum": ["proposal", "log_entry", "undo", "objection"]},
         "target_id": {"type": "string"},
         "decision": {"type": "string", "enum": ["approve", "decline", "put_back", "undo", "object"]},
         "note": {"type": "string"}},
         "required": ["target_kind", "target_id", "decision"]}},
], key=lambda d: d["name"])


def openai_tools(speech: bool = False) -> list[dict]:
    """The definitions in the provider's function format, byte-stable and sorted (they head the cached prefix).
    Speech turns get a second, equally stable list with the two voice tools."""
    defs = SPEECH_DEFINITIONS if speech else DEFINITIONS
    return [{"type": "function", "function": {"name": d["name"], "description": d["description"],
                                              "parameters": d["input_schema"]}} for d in defs]


@dataclass
class Ctx:
    w: Any
    sid: str
    thread: dict | None = None
    turn_key: str | None = None
    untrusted: bool = False
    aside: bool = False
    origin: str = "professor"  # student_request when the student asked for a change this turn
    request_text: str = ""
    query_vector: Callable[[], list[float] | tuple[str, str] | bool] | None = None
    results: dict = field(default_factory=dict)  # merged into the turn's facts
    actions: list = field(default_factory=list)
    sources: list = field(default_factory=list)
    proposal: dict | None = None
    ended: bool = False
    passages: list = field(default_factory=list)
    notebook_draft: dict | None = None
    modality: str = "text"
    focused: dict | None = None
    voice: dict | None = None  # a pending decision request_decision made
    available: list = field(default_factory=list)  # Part 9 §9.3: the moves the screen declared, checked


def allowed(name: str, ctx: Ctx) -> str | None:
    """None if the call may run, else why not (an error the model can read)."""
    tier = TIER.get(name)
    if name in ("list_open", "request_decision") and ctx.modality != "speech":
        tier = None
    if tier is None:
        return f"there is no tool called {name}; the tools are {', '.join(TIER)}"
    if tier == "read":
        return None
    if ctx.untrusted:
        return "not available on this turn: the message contains pasted text"
    if ctx.thread and ctx.thread.get("kind") == "onboarding":
        return "not available during onboarding: only reading tools work here"
    if ctx.aside:
        return "not available in a side question"
    return None


def _cut(obj: Any) -> Any:
    text = json.dumps(obj, ensure_ascii=False, default=str)
    if len(text) <= RESULT_TOKENS * 4:
        return obj
    return {"truncated": text[: RESULT_TOKENS * 4 - 200],
            "note": "cut to fit; ask look_up for one item by id to see the rest"}


def run(ctx: Ctx, name: str, args: dict) -> dict:
    """Run one tool call. Never raises."""
    t0 = time.monotonic()
    err = allowed(name, ctx)
    out: dict
    if err is None and "_unparsed" in (args or {}):
        err = "the arguments were not a JSON object; send them as an object matching the schema"
    if err is None:
        try:
            out = _cut(getattr(_Impl, name)(ctx, **(args or {})))
        except TypeError as e:
            out = {"error": f"bad arguments for {name}: {e}"}
        except Exception as e:  # noqa: BLE001 - a tool failure is a result, never a 500
            out = {"error": f"{name} failed: {type(e).__name__}: {str(e)[:200]}"}
    else:
        out = {"error": err}
    ms = int((time.monotonic() - t0) * 1000)
    try:
        with db.cursor() as cur:
            cur.execute("INSERT INTO p1_tool_calls (turn_id, thread_id, student_id, name, args, ok, error, ms, result) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        (ctx.turn_key, (ctx.thread or {}).get("id"), ctx.sid, name, Jsonb(args or {}),
                         "error" not in out, out.get("error") if isinstance(out, dict) else None, ms, Jsonb(out, dumps=lambda v: json.dumps(v, default=str))))
    except Exception:  # noqa: BLE001 - the log never breaks a turn
        pass
    ctx.results.setdefault(name, []).append(out)
    return out


# What each goal covers, in students' words: shown to the model by look_up("goals") so it can map "a product guy" or
# "data science" itself, and confirm when unsure. Descriptions, not routing rules.
GOAL_HINTS = {
    "GOAL_SDE": "software developer, SDE, coding roles, placements",
    "GOAL_FOUNDER": "product manager, PM, APM, startups, entrepreneur, business roles",
    "GOAL_AI": "AI/ML engineer, data scientist, data analyst, deep learning",
    "GOAL_DESIGNER": "UX/UI or product design, portfolio roles",
    "GOAL_HIGHER_STUDIES": "MS, M.Tech, PhD, research abroad",
    "GOAL_GATE_CS": "GATE computer science exam",
    "GOAL_QUANT": "quant trading and research, HFT, trader roles",
    "GOAL_FINANCE": "finance, consulting, MBA, banking",
    "GOAL_CIVIL_SERVICES": "UPSC, IAS/IPS, government service",
}


def _goal_payload(ctx: Ctx, kind: str, payload: dict | None) -> dict:
    """6.4 (1 Dec, lab): the model sent change_goal {goal_id: "GOAL_PRODUCT_OR_FOUNDER"}, an id it made up from the
    name, and then told the student the goal didn't exist. A goal given by its name, or an id that names one goal,
    becomes the real id; anything else is passed on and refused by the preview as before."""
    payload = dict(payload or {})
    gid = str(payload.get("goal_id") or "")
    if kind != "change_goal" or not gid or gid in ctx.w.kg.goals:
        return payload
    from prototype.api.professor import goals_named

    named = goals_named(ctx.w, gid.replace("GOAL_", "").replace("_", " "))
    if len(named) == 1:
        payload["goal_id"] = named[0]
    return payload


def _preview_change(ctx: Ctx, kind: str, payload: dict) -> dict:
    """Add model-facing guidance to a planning refusal without changing the HTTP contract."""
    hours = None
    if kind == "set_hours":
        try:
            hours = float(payload.get("hours_per_week"))
        except (TypeError, ValueError):
            pass
    impossible_week = hours is not None and isfinite(hours) and hours > 168
    if impossible_week:
        preview = blocked_answer("WEEKLY_HOURS", f"a week has only 168 hours, so {hours:g} can't be right")
    else:
        preview = ctx.w.preview(ctx.sid, kind, payload)
    if preview.get("valid"):
        return preview

    detail = preview["detail"].copy()
    if kind == "set_hours" and detail["blocked_by"] == "WEEKLY_HOURS":
        from prototype.api.engine import MAX_WEEKLY_HOURS, MIN_WEEKLY_HOURS

        detail["valid_range"] = [MIN_WEEKLY_HOURS, MAX_WEEKLY_HOURS]
        if impossible_week:
            detail["ask"] = "how many hours a week they really have"
    elif kind == "change_goal" and str(payload.get("goal_id")) not in ctx.w.kg.goals:
        detail["rule_text"] = f"no goal {payload.get('goal_id')!r} on file"
        detail["goals"] = [{"goal_id": g.id, "name": g.name, "also_called": GOAL_HINTS.get(g.id, "")}
                           for g in ctx.w.kg.goals.values()]
    return {"error": preview["error"], "detail": detail,
            "say": "explain why in plain words and offer the nearest valid option, or ask what they'd accept"}


class _Impl:
    @staticmethod
    def learn_this(ctx: Ctx, item_id: str) -> dict:
        from prototype.api import source_material

        return {"teaching_sources": source_material.learn_this(
            item_id, source_material.profile_graphs(ctx.w.profile(ctx.sid)), limit=4)}

    @staticmethod
    def source_passages(ctx: Ctx, skill_id: str) -> dict:
        from prototype.api import source_material

        rows = source_material.source_passages(skill_id, source_material.profile_graphs(ctx.w.profile(ctx.sid)),
                                               limit=3)
        ctx.passages.extend(row for row in rows if row["text"])
        for row in rows:
            ctx.sources.extend(row["sources"])
        return {"passages": [{**row, "text": row["text"][:500]} for row in rows]}

    @staticmethod
    def make_notes(ctx: Ctx, skill_ids: list[str]) -> dict:
        from prototype.api import source_material

        if not isinstance(skill_ids, list) or not 1 <= len(skill_ids) <= 12 or not all(
            isinstance(skill, str) and 0 < len(skill) <= 160 for skill in skill_ids
        ):
            return {"error": "make_notes requires one to twelve exact skill ids"}
        draft = source_material.notes_draft(skill_ids, source_material.profile_graphs(ctx.w.profile(ctx.sid)))
        if draft["status"] == "proposed":
            ctx.notebook_draft = draft
        # The Notebook endpoint provides the full draft. Keep model tool results within their token budget.
        return {**draft, "blocks": [{**row, "content": {**row["content"], "text": row["content"]["text"][:300]}}
                                    for row in draft["blocks"][:4]], "skill_ids": skill_ids}

    @staticmethod
    def search_notes(ctx: Ctx, query: str) -> dict:
        from prototype.api import retrieval_port

        text = str(query)[:300]
        qvec = None
        if ctx.query_vector is not None:
            qvec = (ctx.query_vector() or False) if text == ctx.request_text else False
        ps = retrieval_port.study_passages(ctx.w.profile(ctx.sid), text, 4, qvec=qvec)
        ctx.passages += ps
        for p in ps:
            ctx.sources += p.get("sources") or []
        return {"passages": [{"id": f"N{i}", "text": p["text"], "source": (p.get("sources") or [{}])[0].get("label")}
                             for i, p in enumerate(ps, 1)]} if ps else {"passages": [], "note": "no study material matches"}

    @staticmethod
    def look_up(ctx: Ctx, what: str, id: str | None = None) -> dict:  # noqa: A002
        from prototype.api import planlog, views

        w, sid = ctx.w, ctx.sid
        if what == "course":
            code = (id or "").upper()
            c = w.kg.courses.get(code)
            if c is None:
                return {"error": f"no course {id!r}; give a course code like CSX06"}
            _, plan = w.latest(sid)
            sem = next((s for s, cs in plan.get("semesters", {}).items() if code in cs), None)
            return {"code": code, "title": getattr(c, "title", None), "credits": getattr(c, "credits", None),
                    "in_plan_semester": sem, "required": code in plan.get("programme", {}).get("required", []),
                    "rejected": code in (w.profile(sid).locked_out_nodes or [])}
        if what == "plan_week":
            _, plan = w.latest(sid)
            return {"week": [{"topic": b["micro"], "minutes": round(sum(i["minutes"] for i in b["items"])),
                              "reason": b.get("reason")} for b in plan.get("week", {}).get("blocks", [])][:12]}
        if what == "plan_semester":
            v, plan = w.latest(sid)
            p = w.profile(sid)
            plan = views.semester_eligibility(w, p, plan)
            result = {"version": v, "ask": plan.get("ask"),
                      "semesters": plan.get("semesters", {}), "excluded": plan.get("excluded", {}),
                      "current_semester": p.current_semester}
            if rules := plan.get("academic_rules"):
                result["academic_rules"] = rules
                if _cut(result) is not result:
                    states = dict.fromkeys((r["kind"], r["state"]) for r in rules["rules"])
                    result["academic_rules"] = {
                        "rules": [{"kind": kind, "state": state} for kind, state in states],
                        "unresolved_count": len(rules["unresolved"]),
                    }
            return result
        if what == "plan_history":
            return {"entries": [{k: e[k] for k in ("version", "who", "what", "why", "status")}
                                for e in planlog.view(w, sid, limit=6)["entries"]]}
        if what == "readiness":
            out = views.readiness(w, sid)
            try:
                from prototype.api import core_loop_runtime as clr
                if clr.enabled():
                    vs = clr.views_for(w, sid)
                    out = {**out, "core_loop": {
                        "note": "Mastery here is the core loop's: level is proven or advanced once certified.",
                        "proven": sorted(k for k, v in vs.items() if v.get("status") == "proven"),
                        "advanced": sorted(k for k, v in vs.items() if v.get("level") == "advanced"),
                        "reviews_due": clr.due_topics(w, sid)}}
            except Exception:  # noqa: BLE001
                import logging
                logging.getLogger(__name__).warning("core loop readiness unavailable", exc_info=True)
            return out
        if what == "goals":  # 6.4: the model picks a goal from this list; it never makes an id up
            mine = w.profile(sid).goal_id
            return {"current": mine, "goals": [
                {"goal_id": g.id, "name": g.name, "also_called": GOAL_HINTS.get(g.id, ""), "is_current": g.id == mine,
                 "plans_course_topics": bool(g.targets)} for g in w.kg.goals.values()]}
        if what == "profile":  # what the record holds; what the student says is checked against it
            from prototype.api import context

            card = views.student_card(w, sid)
            return {k: card.get(k) for k in ("programme", "year", "semester", "cgpa", "goal", "weekly_hours",
                                             "remaining_open_electives", "credit_headroom", "preferences",
                                             "completed_courses")} | {"limits": {"weekly_hours": [1, 40]},
                                                                      "record": context.transcript_of(w, sid)}
        if what == "path":  # O6: the walk-back behind a topic; gated until its edges are checked
            from experiments.prototype_1_3.micro import explain_path

            return explain_path(w.kg, id or "")
        if what == "change":
            try:
                return views.change_card(w, sid, int(id or 0)) or {"error": f"no plan version {id}"}
            except ValueError:
                return {"error": "give the plan version as a number"}
        return {"error": f"unknown record {what!r}"}

    @staticmethod
    def recall(ctx: Ctx, query: str = "", ids: list | None = None) -> dict:
        from prototype.api import memory_store

        return {"found": memory_store.search(ctx.sid, query or "")}

    @staticmethod
    def check_change(ctx: Ctx, kind: str, payload: dict) -> dict:
        from prototype.api import control, proposals

        if kind not in KINDS:
            return {"error": f"kind must be one of {KINDS}"}
        payload = _goal_payload(ctx, kind, payload)
        pv = _preview_change(ctx, kind, payload)
        if "error" in pv:
            return pv
        ctl, found = control.decide(kind, ctx.origin, ctx.request_text, payload, pv)
        return {"valid": True, "preview": control.preview_summary(pv.get("delta"), proposals._name),
                "control": ctl, "surprise": control.surprise_words(kind, payload, found, proposals._name),
                # 6.4: "control: ask" read as "not allowed" ("I can't raise that card, only you can change your goal")
                "next": "If this is what the student wants, call propose_change now with this kind and payload: it "
                        "shows them a card, and the change happens only when they press Accept."}

    @staticmethod
    def propose_change(ctx: Ctx, kind: str, payload: dict, reason: str) -> dict:
        from prototype.api import proposals

        if kind not in KINDS:
            return {"error": f"kind must be one of {KINDS}"}
        payload = _goal_payload(ctx, kind, payload)
        if kind in ("set_hours", "change_goal"):
            pv = _preview_change(ctx, kind, payload)
            if "error" in pv:
                return pv
        out = proposals.create(ctx.w, ctx.sid, kind, payload or {}, origin=ctx.origin, reason=str(reason)[:200],
                               thread_id=(ctx.thread or {}).get("id"), request_text=ctx.request_text,
                               untrusted=ctx.untrusted)
        ctx.proposal = out
        ctx.ended = out["status"] in ("proposed", "applied")
        return {k: v for k, v in out.items() if k in ("status", "id", "blocked_by", "nearest", "version")}

    @staticmethod
    def remember(ctx: Ctx, type: str, name: str, description: str, body: str) -> dict:  # noqa: A002
        from prototype.api import memory_store

        row, why = memory_store.save(ctx.sid, {"type": type, "name": name, "description": description, "body": body},
                                     origin="inferred", actor="professor", thread_id=(ctx.thread or {}).get("id"))
        if row is None:
            return {"status": "refused", "why": why}
        return {"status": "proposed" if row["action"] == "proposed" else "saved", "id": row["id"]}

    @staticmethod
    def list_open(ctx: Ctx) -> dict:
        from prototype.api.voice import pending

        return {"items": pending.list_open(ctx.w, ctx.sid, ctx.thread)}

    @staticmethod
    def request_decision(ctx: Ctx, target_kind: str, target_id: str, decision: str, note: str | None = None) -> dict:
        from prototype.api import threads
        from prototype.api.voice import pending

        th = threads.get(ctx.thread["id"]) if ctx.thread else None  # fresh state: what list_open just stored
        out = pending.request(ctx.w, ctx.sid, target_kind, str(target_id), decision, thread=th,
                              turn_id=ctx.turn_key, note=note, focused=ctx.focused)
        ctx.voice = out
        ctx.ended = out.get("status") in ("pending", "applied") or bool(out.get("focus"))
        return {k: v for k, v in out.items() if k in ("status", "pending_id", "readback", "say", "say_tpl")}

    @staticmethod
    def show(ctx: Ctx, kind: str, ref: str) -> dict:
        ref = str(ref)
        if kind in ("step", "check") and ref in ctx.w.kg.micro:
            ctx.actions.append({"type": "practise", "label": "Open it", "payload": {"topic": ref}})
        elif kind == "change":
            ctx.actions.append({"type": "open", "label": "See the change", "target": "plan?tab=history"})
        elif kind == "card" and ref in ctx.w.kg.micro:
            ctx.actions.append({"type": "practise", "label": "Open the card", "payload": {"topic": ref}})
        elif kind == "tab" and copilot.allows(ctx.available, "open_tab", "tab", ref):
            ctx.actions.append({"type": "open_tab", "label": TAB_LABEL[ref], "payload": {"tab": ref}})
        elif kind == "source" and copilot.allows(ctx.available, "open_source", "passage", ref) \
                and int(ref[1:]) <= len(ctx.passages):
            src = (ctx.passages[int(ref[1:]) - 1].get("sources") or [None])[0]
            if not src:
                return {"error": f"passage {ref} has no recorded source"}
            ctx.actions.append({"type": "open_source", "label": "Show the source", "payload": {"passage": ref},
                                "source": src})
        elif kind in ("tab", "source"):
            return {"error": f"this screen can't show {kind} {ref!r}; use only what can_show lists"}
        else:
            return {"error": f"nothing to show for {kind} {ref!r}"}
        ctx.ended = True
        return {"shown": True}
