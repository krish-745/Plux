"""G-3 (T201): the one agent's call gets the base's context blocks, cut by the base's builder to E4's 50K.

`context.gather` reads the records: tone (S1), the student card (S2), the session goal (3b), recalled past chat (6),
extra by question type (7) and the live plan (V). It runs on a stand-in thread with no `p1_threads` row: opening a
real one inserts a row and fires the session-start nudge, and Plux keeps no turns of its own until the cut-over
(T151). So the session's turns come from the request's history, and the memory index from Plux's ledger.
`context.build` then applies E4's section caps and shrink order. Its S0 (the Professor's rules, with the
four-sentence cap G-2 drops) gives way to Plux's rules and persona, and the target leaves room for them and the tool
schemas.

If the records can't be read (no database, no graph), the same builder runs on what the turn has, and `about` says
`gathered: false`. A turn never fails for want of context.
"""
from __future__ import annotations

import json
from typing import Any

from prototype.api import context

from . import budget, calls, tools


def turns_of(history: list[Any]) -> list[dict]:
    """The request's history as the builder's turns: dicts pass through; "You: ..." lines are Plux's, the rest the
    student's."""
    out = []
    for h in history or []:
        if isinstance(h, dict) and "text" in h:
            out.append({"role": h.get("role") or "student", "text": str(h["text"])})
            continue
        s = str(h)
        if s.startswith(("You:", "Plux:", "Professor:")):
            out.append({"role": "professor", "text": s.split(":", 1)[1].strip()})
        else:
            out.append({"role": "student", "text": s.split(":", 1)[1].strip() if s.startswith("Student:") else s})
    return out


GOAL_CHANGE = "session_goal_change"  # a proposed change to block 3b ({topic, minutes, why}); code checks it (B-2d.6)


def gather(student_id: str, text: str, page: dict, memory_lines: list[str], instruction: str) -> context.Inputs:
    """The base's gather on a stand-in thread (see the module note). Raises when the records can't be read.

    A proposed session-goal change (`page["session_goal_change"]`, from the UI or a later validator hook; the model has
    no tool for it) goes through `session_goal.adjust`: taken only when the skill is in this week's plan and the minutes
    are inside the bound, else the code goal stands. The verdict is on the returned Inputs as `goal_check`."""
    from prototype.api import engine, session_goal

    change = (page or {}).get(GOAL_CHANGE)
    page = {k: v for k, v in (page or {}).items() if k != GOAL_CHANGE}  # not model-facing
    thread = {"id": None, "student_id": student_id, "summary": "", "summary_upto": 0, "state": {},
              "frozen": {"memory_index": list(memory_lines), "session_notes": []}}
    w = engine.world()
    inp = context.gather(w, thread, message=text, page=page, instruction=instruction)
    goal = (thread.get("state") or {}).get("session_goal")
    if isinstance(change, dict) and goal:
        new, why = session_goal.adjust(w, student_id, goal, change)
        inp.session_goal = session_goal.render(new)
        inp.goal_check = {"accepted": why is None, "why": why, "goal": new}
    return inp


def tool_tokens(offered: list[str]) -> int:
    return budget.tokens(json.dumps([t for t in tools.ALL_TOOLS if t["function"]["name"] in offered],
                                    separators=(",", ":")))


def messages(student_id: str, text: str, page: dict, history: list[Any], memory_lines: list[str],
             system: str, offered: list[str], untrusted_text: str | None = None,
             instruction: str = "") -> tuple[list[dict], dict]:
    """The call's messages and an `about` dict: each block's tokens, the shrink level and the total against the cap."""
    turns = turns_of(history)
    gathered = True
    try:
        inp = gather(student_id, text, page, memory_lines, instruction)
    except Exception:  # noqa: BLE001 - no records, the turn still goes on
        gathered = False
        page = {k: v for k, v in (page or {}).items() if k != GOAL_CHANGE}
        inp = context.Inputs(memory_lines=list(memory_lines), page=page, message=text, instruction=instruction)
    inp.turns = turns
    untrusted = f"\n\n<untrusted>\n{untrusted_text}\n</untrusted>" if untrusted_text else ""
    cap = calls.CALLS["agent"].in_cap
    fixed = budget.tokens(system) + tool_tokens(offered) + budget.tokens(untrusted)
    msgs, about = context.build(inp, target=cap - fixed)
    parts = [p for p in msgs[0]["content"] if p.get("section") != "S0"]
    out = [{"role": "system", "content": "\n\n".join([system, *(p["text"] for p in parts)])}]
    out += [{"role": m["role"], "content": m["content"]} for m in msgs[1:]]
    if untrusted:
        out[-1] = {**out[-1], "content": out[-1]["content"] + untrusted}
    sections = {k: v for k, v in about["sections"].items() if k != "S0"}
    total = about["tokens"] - about["sections"].get("S0", 0) + fixed
    kept = about["level"] < 3  # shrink level 3 drops recalled chat and extra context first
    blocks = {"3b": sections.get("S3b", 0),
              "6": context.est(json.dumps(inp.recalled, ensure_ascii=False)) if kept and inp.recalled else 0,
              "7": context.est(json.dumps(inp.extra, ensure_ascii=False)) if kept and inp.extra else 0}
    about = {**about, "sections": sections, "gathered": gathered, "fixed_tokens": fixed, "total_tokens": total,
             "cap": cap, "blocks": blocks}
    if getattr(inp, "goal_check", None):
        about["goal_check"] = inp.goal_check
    return out, about
