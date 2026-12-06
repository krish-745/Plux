"""When to ask before a plan change (Part 4 §4.7.1, decision PC-17). Decided in code, never by the model.

Controls:
- ask         a Change card with Accept, Reject, Tell me more; nothing changes until the tap;
- apply_undo  applied at once; the reply or toast carries Undo, and the log carries Put it back;
- apply       applied at once with no Undo, because no inverse exists (none left in this build: see engine.INVERSE);
- log_only    applied by the engine from the student's answers, an admin edit or the first plan; shown, not reversible.

"Ask only where undo cannot help; otherwise act, show it, and offer undo." A change asks when it would surprise the
student: something beyond what they named moves, a choice they had is gone, coverage or standing changes, the week
churns, the solver could not meet every request, or the preview could not tell.

CONTROL_CHAT_APPLY_UNDO (default off) is case 6: when on, a tier 2 change the student asked for in their own exact
words is applied with Undo instead of asked. Off by default since 2026-11-29: a change asked for in chat always shows
a Change card and waits for Accept or Reject, as TIER-2 says ("proposed, needs approval"; README decision 10).
"""

from __future__ import annotations

import os
import re
from typing import Any

WEEK_CHURN = 3
# bookkeeping fields that move with any re-plan; what the student would notice in them already shows through
# extra_courses and week_churn. A judgement call (Part 4 §4.7.1 says any other change is "unknown"), flagged.
DERIVED = ("self_paced", "week.deferred", "week.no_material", "week.no_check_material", "week.self_study")
# plan fields that move as the direct effect of the value the student named: never a surprise for that kind
NAMED_EFFECTS = {"set_hours": ("week.budget_minutes", "week.deferred"),
                 "change_goal": ("goal_id", "week.deferred"), "reject_course": ("excluded",),
                 "restore_course": ("excluded",)}  # inserted plus pruned micro bundles above this is a surprise
NUMBER_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty".split())}
NUMBER_WORDS.update({"thirty": 30, "forty": 40})

TIER = {"reject_course": 2, "choose_option": 2, "set_hours": 2, "change_goal": 3, "restore_course": 2,
        "clear_option": 2, "revert": 2, "busy_day": 2}
INVERSE = {"set_hours", "change_goal", "reject_course", "choose_option", "restore_course", "clear_option",
           "set_placement", "record_assessment"}


def chat_apply_undo() -> bool:
    return os.environ.get("CONTROL_CHAT_APPLY_UNDO", "0") not in ("0", "false", "off", "")


def _hours_in(text: str) -> set[float]:
    out = {float(x) for x in re.findall(r"\b(\d{1,2}(?:\.\d+)?)\b", text or "")}
    for w in re.findall(r"[a-z]+", (text or "").lower()):
        if w in NUMBER_WORDS:
            out.add(float(NUMBER_WORDS[w]))
    if "twenty" in (text or "").lower():
        for k, v in NUMBER_WORDS.items():
            if 0 < v < 10 and re.search(rf"twenty[- ]{k}\b", text.lower()):
                out.add(20.0 + v)
    return {h for h in out if 1 <= h <= 40}


def exact(kind: str, payload: dict, text: str, aliases: dict[str, str] | None = None) -> bool:
    """Case 6's 'exact': the payload's identifying value is in the student's own message for this turn."""
    low = (text or "").lower()
    if kind in ("reject_course", "restore_course"):
        code = str(payload.get("code", "")).lower()
        names = {code} | {a.lower() for a, c in (aliases or {}).items() if c.lower() == code}
        return any(n and re.search(rf"\b{re.escape(n)}\b", low) for n in names)
    if kind == "set_hours":
        return float(payload.get("hours_per_week", -1)) in _hours_in(text)
    if kind == "choose_option":
        choice = str(payload.get("choice", "")).lower()
        topic = str(payload.get("topic") or "").lower().replace("_", " ")
        said_choice = re.search(rf"\b(option\s+)?{re.escape(choice)}\b", low) is not None
        return said_choice and (not topic or topic in low.replace("_", " "))
    return False


def _course(m: Any) -> str:
    if isinstance(m, dict):
        return str(m.get("course") or m.get("code") or "")
    return str(m[0] if isinstance(m, (list, tuple)) else m)


def surprises(kind: str, payload: dict, delta: dict | None) -> list[dict]:
    """The rules that fired on the preview's PlanDelta. The value the student named never counts as a surprise."""
    if not delta:
        return [{"rule": "unknown", "detail": "the preview could not show what would change"}]
    named = str(payload.get("code") or "")
    out: list[dict] = []
    extra = sorted({c for f in ("added_courses", "removed_courses") for c in (delta.get(f) or []) if c != named}
                   | {_course(m) for m in (delta.get("moved_courses") or []) if _course(m) != named})
    if extra and kind not in ("change_goal",):
        out.append({"rule": "extra_courses", "detail": extra})
    if delta.get("options_withdrawn"):
        out.append({"rule": "options_gone", "detail": list(delta["options_withdrawn"])})
    if delta.get("coverage"):
        out.append({"rule": "coverage", "detail": delta["coverage"]})
    if delta.get("standing"):
        out.append({"rule": "standing", "detail": delta["standing"]})
    churn = len(delta.get("inserted_micro_bundles") or []) + len(delta.get("pruned_micro_bundles") or [])
    if churn > WEEK_CHURN and kind != "set_hours":
        out.append({"rule": "week_churn", "detail": churn})
    if delta.get("mus_conflicts"):
        out.append({"rule": "conflicts", "detail": list(delta["mus_conflicts"])})
    other = [x for x in (delta.get("other_changes") or [])
             if x not in NAMED_EFFECTS.get(kind, ()) and x not in DERIVED]
    if other:
        out.append({"rule": "unknown", "detail": other})
    return out


def decide(kind: str, origin: str, request_text: str = "", payload: dict | None = None,
           preview: dict | None = None, aliases: dict[str, str] | None = None,
           effect_kind: str | None = None, modality: str = "text") -> tuple[str, list[dict]]:
    """(control, surprise). origin: student_ui | student_chat | student_request | professor | evidence | admin |
    system | revert."""
    payload = payload or {}
    if origin in ("evidence", "admin", "system"):  # cases 1 and 2
        return "log_only", []
    has_inverse = kind in INVERSE or kind == "revert"
    if origin == "student_ui" and modality != "speech":  # case 3: the tap is the decision
        return ("apply_undo" if has_inverse else "apply"), []
    delta = (preview or {}).get("delta") if preview and preview.get("valid", True) else None
    # a revert runs an ordinary change (its inverse): that change's own effects are not a surprise
    found = surprises(effect_kind or kind, payload, delta) if preview is not None else []
    if kind == "revert":  # case 8
        return ("apply_undo" if not found else "ask"), found
    if TIER.get(kind, 2) >= 3:  # case 4: a goal is high-stakes, and chat parsing can misread
        return "ask", found
    if origin == "professor":  # case 5
        return "ask", found
    if (modality != "speech" and chat_apply_undo() and exact(kind, payload, request_text, aliases) and not found
            and has_inverse):
        return "apply_undo", found  # case 6 (never by voice: a transcript can be wrong, Part 5 v3 §5.4)
    return "ask", found  # case 7


def surprise_words(kind: str, payload: dict, found: list[dict], name_of=lambda x: x) -> str:
    """Only the rules that fired, in plain words, for the card."""
    parts: list[str] = []
    for f in found:
        r = f["rule"]
        if r == "extra_courses":
            parts.append("it also changes " + ", ".join(name_of(c) for c in f["detail"][:3]))
        elif r == "options_gone":
            parts.append("a choice you had would go")
        elif r == "coverage":
            parts.append("how much of your goal fits before your last semester changes")
        elif r == "standing":
            parts.append("your standing changes")
        elif r == "week_churn":
            parts.append(f"{f['detail']} steps in your week change")
        elif r == "conflicts":
            parts.append("not every request fits")
        elif r == "unknown":
            parts.append("I can't fully preview it")
    if not parts:
        return ""
    s = "; ".join(parts)
    return s[0].upper() + s[1:] + "."


def preview_summary(delta: dict | None, name_of=lambda x: x) -> dict[str, Any]:
    d = delta or {}
    return {"added": [name_of(c) for c in d.get("added_courses") or []],
            "removed": [name_of(c) for c in d.get("removed_courses") or []],
            "moved": [name_of(_course(m)) for m in d.get("moved_courses") or []],
            "week_changes": len(d.get("inserted_micro_bundles") or []) + len(d.get("pruned_micro_bundles") or [])}
