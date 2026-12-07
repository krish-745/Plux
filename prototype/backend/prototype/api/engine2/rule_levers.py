"""Adobe cases 2 and 3: the credits lever and the minor (CGPA eligibility) lever.

Both act on a throwaway copy of the student (the caller makes and drops it) and are deterministic: the CP-SAT
planner and the published rule rows decide, no model is involved.

Case 2, credits. `value` is a ceiling on the credits still to plan (this semester on), `elective_slots` the open
electives left. Neither has a published minimum in seed/rules (T033), so the minimum is what the programme itself still
requires in the catalogue (its core courses and one course per elective slot). It is marked unsourced.
Case 3, minor. `value` is the CGPA to try. Eligibility is read from the published rows: `minor_cgpa` (R012) and the
per-minor rows in minor.jsonl (excluded programmes, minimum CGPA, earliest start). The plan is re-solved with that CGPA.
"""

from __future__ import annotations

from typing import Any

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.academic_rules import VERIFIED, _programme

UNSOURCED = ("source: unsourced, needs confirmation. seed/rules has no minimum for remaining credits or elective "
             "slots (T033), so the minimum is what the programme's core courses and elective slots still require")
MINOR_MISSING = "the 'minor_cgpa' rule and the minor rows are not in the published rule release (T033)"


class RuleBlocked(Exception):
    """A lever the rules refuse. The router turns it into the shared blocked shape."""

    def __init__(self, blocked_by: str, text: str, nearest: str | None = None) -> None:
        super().__init__(text)
        self.blocked_by, self.text, self.nearest = blocked_by, text, nearest


def _number(value: Any, what: str, low: float, high: float) -> float:
    from fastapi import HTTPException

    try:
        number = float(value)
    except (TypeError, ValueError):
        number = float("nan")
    if not low <= number <= high:  # also false for nan
        raise HTTPException(422, f"{what} needs a number from {low:g} to {high:g}")
    return number


def plan_credits(w, plan: dict) -> float:
    kg = w.buddy.kg
    return round(sum(kg.courses[c].credits for cs in plan.get("semesters", {}).values() for c in cs
                     if c in kg.courses), 2)


def _unplaced(plan: dict) -> set[str]:
    """Required courses and slots the plan could not place."""
    return set(plan.get("programme", {}).get("not_placed", {}))


def _try(w, cid: str, changes: dict) -> tuple[dict | None, str | None]:
    """Solve the copy's profile with `changes` and verify it, writing nothing. (plan, None), or (None, why)."""
    proposed = w.profile(cid).model_copy(update=changes)
    try:
        plan, _ = w.buddy.prepare_profile(proposed, w.store.planning_states(cid))
    except macro.RulesInfeasible as error:
        return None, ", ".join(error.rules) or "academic_rules"
    return plan, None


def _programme_minimum(w, p) -> float:
    """Credits the programme still requires from this semester on: its core courses and the cheapest course per slot."""
    kg = w.buddy.kg
    need = macro.requirements(p, kg)
    total = sum(kg.courses[c].credits for c in need.cores if c in kg.courses)
    for slot, options in need.slots.items():  # the cheapest course, or the cheapest few for a larger group (R049)
        total += sum(sorted(kg.courses[o].credits for o in options if o in kg.courses)[:need.sizes.get(slot, 1)])
    return round(total, 2)


def credits(w, cid: str, value: Any, elective_slots: int | None) -> tuple[str, dict]:
    """Apply the remaining-credits ceiling and/or the open-elective limit to the copy and re-plan it."""
    from fastapi import HTTPException

    if value is None and elective_slots is None:
        raise HTTPException(422, "credits needs value (remaining credits) or elective_slots")
    w._at(cid)
    p = w.profile(cid)
    base = w.latest(cid)[1]
    before = plan_credits(w, base)
    changes: dict[str, Any] = {}
    words, limits = [], {}
    if value is not None:
        ceiling = _number(value, "credits", 0, 1000)
        changes["max_remaining_credits"] = ceiling
        words.append(f"remaining credits limited to {ceiling:g} (the plan had {before:g})")
        limits["remaining_credits"] = {"asked": ceiling, "before": before, "rule": "REMAINING_CREDITS",
                                       "source": UNSOURCED}
    if elective_slots is not None:
        slots = int(_number(elective_slots, "elective_slots", 0, 10))
        changes["remaining_open_electives"] = slots
        proposed = p.model_copy(update=changes)
        if problem := macro.open_elective_problem(proposed, w.buddy.kg):
            raise RuleBlocked("OPEN_ELECTIVE_SLOTS", problem)
        words.append(f"open elective slots left {p.remaining_open_electives} to {slots}")
        limits["elective_slots"] = {"asked": slots, "before": p.remaining_open_electives, "rule": "OPEN_ELECTIVE_SLOTS",
                                    "source": UNSOURCED}
    plan, broken = _try(w, cid, changes)
    if plan is not None and (dropped := _unplaced(plan) - _unplaced(base)):
        slots = macro.requirements(p, w.buddy.kg).slots
        broken = ", ".join(["REMAINING_CREDITS" if "max_remaining_credits" in changes else "OPEN_ELECTIVE_SLOTS",
                            *(f"PROGRAMME_{'SLOT' if x in slots else 'CORE'}_{x}" for x in sorted(dropped))])
    if broken:
        minimum = _programme_minimum(w, p)
        nearest = None
        if "max_remaining_credits" in changes:
            fit, why = _try(w, cid, {**changes, "max_remaining_credits": max(minimum, 0.0)})
            if fit is not None and not (_unplaced(fit) - _unplaced(base)):
                nearest = f"{minimum:g} remaining credits is the least that keeps the programme's required courses"
            else:
                nearest = f"{before:g} remaining credits (the current plan)"
        text = (f"Not possible: {', '.join(words)}. The programme still needs about {minimum:g} credits "
                f"of core courses and elective slots, so these limits conflict with {broken}. {UNSOURCED}.")
        raise RuleBlocked(broken, text, nearest)
    w.admin_set_profile(cid, changes)
    after = plan_credits(w, w.latest(cid)[1])
    if "remaining_credits" in limits:
        limits["remaining_credits"].update(after=after, minimum=_programme_minimum(w, p))
    return "; ".join(words), {"limits": limits}


# --- case 3 ---------------------------------------------------------------------------------------------------------


def _verdicts(w, p, cgpa: float, known: bool, only: str | None) -> list[dict]:
    release = w.buddy.rules.get("academic_rules")
    cutoff = release.scalar("minor_cgpa") if release else None
    rows = [r for r in (release.rows["minor"] if release else ()) if r.state == VERIFIED]
    if cutoff is None or not rows:
        raise RuleBlocked("missing_source", MINOR_MISSING)
    own = _programme(p.programme)
    out = []
    for r in rows:
        row = r.row
        if only and only not in (row["minor_id"].casefold(), str(row.get("title", "")).casefold()):
            continue
        if own in map(_programme, row["excluded_programmes"]):
            out.append({"minor": row["minor_id"], "title": row["title"], "eligible": False, "excluded": True,
                        "reason": f"MINOR_PROGRAMME_EXCLUDED per {r.reference}"})
            continue
        minimum = max(row["cgpa_min"], cutoff.row["value"])
        source = f"{cutoff.reference}; {r.reference}"
        if not known:
            ok, reason = False, f"CGPA_UNKNOWN (min_cgpa {minimum:g}) per {source}"
        elif cgpa < minimum:
            ok, reason = False, f"CGPA_BELOW_MIN ({cgpa:g} < {minimum:g}) per {source}"
        else:
            ok, reason = True, f"CGPA {cgpa:g} meets {minimum:g} per {source}"
        out.append({"minor": row["minor_id"], "title": row["title"], "eligible": ok, "excluded": False,
                    "minimum": minimum, "earliest_start_sem": row.get("earliest_start_sem"), "reason": reason})
    return out


def minor(w, cid: str, value: Any, which: str | None) -> tuple[str, dict]:
    """Try a new CGPA on the copy: say which minors become eligible or not, with the rule, and re-plan with it."""
    from fastapi import HTTPException

    cgpa = _number(value, "minor (value = the CGPA to try)", 0, 10)
    w._at(cid)
    p = w.profile(cid)
    only = which.casefold().replace(" ", "-") if which else None
    now = _verdicts(w, p, cgpa, True, only)
    if only and not now:
        raise HTTPException(422, f"unknown minor {which}")
    was = {v["minor"]: v for v in _verdicts(w, p, p.cgpa, p.cgpa_known, only)}
    w.admin_set_profile(cid, {"cgpa": cgpa, "cgpa_known": True})
    open_to_her = [v for v in now if not v["excluded"]]
    flips = [v for v in open_to_her if v["eligible"] != was[v["minor"]]["eligible"]]
    old = f"{p.cgpa:g}" if p.cgpa_known else "unknown"
    words = f"CGPA {old} to {cgpa:g}"
    if flips:
        words += "; " + "; ".join(
            f"{v['title']} is now {'eligible' if v['eligible'] else 'not eligible'} ({v['reason']})" for v in flips)
    elif open_to_her:
        v = open_to_her[0]
        words += f"; no minor changes eligibility ({v['reason']})"
    else:
        words += f"; {p.programme} has no minor open to it ({now[0]['reason']})" if now else ""
    eligible = [v for v in open_to_her if v["eligible"]]
    return words, {"eligibility": {"cgpa_before": p.cgpa if p.cgpa_known else None, "cgpa_after": cgpa,
                                   "eligible_count": len(eligible), "changed": [v["minor"] for v in flips],
                                   "minors": open_to_her}}
