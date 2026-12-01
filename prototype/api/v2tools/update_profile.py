"""Tool 1, update_profile(goal, programme, semesters_done, hours_per_week) (04c §3; schema 04h §3).

Decided 2026-12-01: draft only. The tool fills the onboarding draft of a student with no goal yet (`ctx.draft_id`),
through onboarding's own step check and save, staged until the turn commits (LLM v2 step 5). The draft saves fields in
steps: goal is `goals`; programme and semesters_done are `background` and save only together (one may come from the
draft); hours_per_week is `time` and keeps the draft's session length and learning styles (30 minutes, the guide's
own default, when none is set). A student with a profile gets `unsupported`: goal and hours changes go through
propose_change (change_goal, set_hours), so the student approves them and can undo.

Returns {saved, missing}: the fields this call will save, and the four fields the draft still lacks after it. A
value the draft's check refuses is listed in `rejected` with the reason, and nothing about that field is saved."""

from __future__ import annotations

from typing import Any

from prototype.api.v2tools._common import err, gate, strict

FIELDS = ("goal", "programme", "semesters_done", "hours_per_week")
COVERED = {"cse": "B.Tech in Computer Science and Engineering", "me": "B.Tech in Mechanical Engineering"}
SESSION_MINUTES = 30

TOOL = strict("update_profile", "Save what a student with no goal yet told you about themselves: their goal (an id "
              "from the goals list), programme, semesters done and hours a week. Leave unknown fields null.",
              {"goal": {"type": ["string", "null"]},
               "programme": {"type": ["string", "null"], "enum": ["cse", "aids", "me", "econ", None]},
               "semesters_done": {"type": ["integer", "null"], "minimum": 0, "maximum": 8},
               "hours_per_week": {"type": ["integer", "null"], "minimum": 0, "maximum": 60}})
LANES = ("main", "talk")
ON_UNTRUSTED = False
STATUS = "Saving that"


# ---- the onboarding seams (tests replace these three) ----

def _load(draft_id: str) -> dict:
    from prototype.api import onboarding

    return onboarding._load(draft_id)


def _check(step: str, value: dict, facts: dict) -> tuple[dict | None, str | None]:
    from fastapi import HTTPException

    from prototype.api import onboarding
    from prototype.api.engine import world

    try:
        clean, _ = onboarding._value(step, value, facts, world())
        return clean, None
    except HTTPException as e:
        return None, str(e.detail)


def _save(draft_id: str, step: str, value: dict) -> None:
    from prototype.api import onboarding

    onboarding.save_step(draft_id, onboarding.Step(step=step, value=value))


# ---- the tool ----

def _v(facts: dict, step: str) -> dict:
    return dict(((facts or {}).get(step) or {}).get("value") or {})


def _known(facts: dict) -> dict[str, bool]:
    g, b, t = _v(facts, "goals"), _v(facts, "background"), _v(facts, "time")
    return {"goal": g.get("lead") not in (None, "not_sure"), "programme": bool(b.get("programme")),
            "semesters_done": b.get("semester") is not None, "hours_per_week": t.get("hours_per_week") is not None}


def run(ctx: Any, args: dict) -> dict:
    no = gate(ctx, "update_profile", LANES, ON_UNTRUSTED)
    if no:
        return no
    draft_id = getattr(ctx, "draft_id", None)
    unsupported = err("unsupported", supported=["propose_change"])
    if not draft_id:
        return unsupported
    try:
        d = _load(draft_id)
    except Exception:  # noqa: BLE001 - no such draft
        return err("not_found", draft=draft_id)
    if d.get("student_id"):
        return unsupported
    facts = dict(d.get("facts") or {})
    a = {k: (args or {}).get(k) for k in FIELDS}
    steps: list[tuple[str, dict, tuple[str, ...]]] = []  # (draft step, value, fields it saves)
    rejected: dict[str, str] = {}

    if a["goal"] is not None:
        steps.append(("goals", {"lead": a["goal"], "others": _v(facts, "goals").get("others") or []}, ("goal",)))
    if a["programme"] is not None or a["semesters_done"] is not None:
        b = _v(facts, "background")
        prog = b.get("programme")
        if a["programme"] is not None:
            if a["programme"] not in COVERED:
                rejected["programme"] = f"{a['programme']} isn't covered yet; Funda plans cse and me for now"
            else:
                prog = COVERED[a["programme"]]
        sem = a["semesters_done"] + 1 if isinstance(a["semesters_done"], int) else b.get("semester")
        if "programme" not in rejected and prog and sem is not None:
            same = prog == b.get("programme")
            steps.append(("background", {"programme": prog, "semester": sem,
                                         "not_passed": b.get("not_passed") or [] if same else [],
                                         "grades": b.get("grades") or {} if same else {},
                                         "cgpa": b.get("cgpa") if same else None},
                          tuple(f for f in ("programme", "semesters_done") if a[f] is not None)))
    if a["hours_per_week"] is not None:
        t = _v(facts, "time")
        steps.append(("time", {"hours_per_week": a["hours_per_week"],
                               "session_minutes": t.get("session_minutes") or SESSION_MINUTES,
                               "learn_by": t.get("learn_by") or []}, ("hours_per_week",)))

    good: list[tuple[str, dict]] = []
    saved: list[str] = []
    after = dict(facts)
    for step, value, fields in steps:
        clean, why = _check(step, value, after)
        if clean is None:
            for f in fields:
                rejected[f] = why or "not valid"
            continue
        good.append((step, clean))
        after[step] = {"value": clean}
        saved += fields
    if good:
        def write(draft_id=draft_id, good=tuple(good)) -> dict:
            for step, value in good:
                _save(draft_id, step, value)
            return {"saved": [s for s, _ in good]}
        ctx.staged.append(("update_profile", write))
    known = _known(after)
    out: dict = {"saved": [f for f in FIELDS if f in saved], "missing": [f for f in FIELDS if not known[f]]}
    if rejected:
        out["rejected"] = rejected
    return out
