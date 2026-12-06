"""The switch rehearsal (YAP-02, PLAN L.3, old T082): "what if I switch to X?" Code computes what carries over; Plux
only explains it, and the student sees the cost before deciding. Nothing here changes a record: only the student
changes a goal (v0.2 TIER-3), so a goal change is always a proposal.

It comes back as `cost` on propose_change(kind="change_goal") (04h §2), so no thirteenth tool is needed (AGT-02).

`rehearse` is pure and tested. `from_world` feeds it from the engine's graph: goal targets (skill -> level) and the
minutes of each skill's cheapest resources. Readiness kept needs a student's levels, which only the engine may compute
(tech-2's path), so it is counted only when a `levels` reader is passed in; until then it says so instead of guessing.
"""
from __future__ import annotations

import threading
from collections.abc import Callable


def rehearse(from_targets: dict[str, float], to_targets: dict[str, float], minutes: dict[str, float],
             levels: dict[str, float] | None = None) -> dict:
    to = set(to_targets)
    shared = sorted(set(from_targets) & to)
    if levels is None:
        ready, learn = [], sorted(to)
    else:
        ready = sorted(s for s in to if levels.get(s, 0.0) >= to_targets[s])
        learn = sorted(to - set(ready))
    timed = [s for s in learn if s in minutes]
    return {
        "shared_skills": len(shared),
        "new_skills": len(to - set(from_targets)),
        "ready_kept": len(ready) if levels is not None else None,
        "skills_to_learn": len(learn),
        "hours_needed": round(sum(minutes[s] for s in timed) / 60, 1) if timed else None,
        "hours_basis": (f"resource minutes for {len(timed)} of {len(learn)} skills" if learn
                        else "nothing left to learn"),
        "readiness_basis": ("your current levels" if levels is not None
                            else "not counted yet: needs the engine's levels"),
        "changes_records": False,
    }


def minutes_by_skill(kg) -> dict[str, float]:
    """Each skill's cheapest way through: its shortest non-passive resource plus its shortest passive one."""
    best: dict[str, dict[bool, int]] = {}
    for r in getattr(kg, "resources", {}).values():
        slot = best.setdefault(r.micro, {})
        if r.minutes and (r.passive not in slot or r.minutes < slot[r.passive]):
            slot[r.passive] = r.minutes
    return {k: float(sum(v.values())) for k, v in best.items()}


# 6.4 (1 Dec, lab: "wanna become a product guy" got "not on file"): the words students use for each goal, beside the
# goal's own name and id. Whole words only. A message naming more than one goal gets a choice, never a guess.
# 6 Dec: one table for both resolvers. professor.goals_named and resolve() below disagreed ("design" found no goal
# here; "quant research" was two goals there and Quant here). Next to a Quant word, "research" is Quant's (_YIELDS).
GOAL_WORDS = {
    "GOAL_SDE": r"software|sde|swe|developer|dev|coder|coding|programmer|backend|frontend|full[- ]?stack|placements?",
    "GOAL_FOUNDER": r"product|pm|apm|product manager|founder|start[- ]?up|entrepreneur\w*|business|own (company|venture)",
    "GOAL_AI": r"ai|ml|machine learning|data scien\w*|deep learning|llm|data analyst",
    "GOAL_DESIGNER": r"design\w*|ux|ui|ui/ux|figma|visual",
    "GOAL_HIGHER_STUDIES": r"higher stud\w*|masters|ms|m\.?tech|phd|gre|research|abroad",
    "GOAL_FINANCE": r"finance|financial|consult\w*|mba|banking|investment|ib|cfa",
    "GOAL_QUANT": r"quant|quantitative|trading|trader|hft|quant research",  # "quant" names this goal only
    "GOAL_GATE_CS": r"gate|gate cs|gate exam",  # "gate" names this goal only (ids here are the engine's GOAL_*)
    "GOAL_CIVIL_SERVICES": r"civil services?|upsc|ias|ips|ifs|government|govt|cse exam",
}
# a goal whose only hit is this word gives way when the other goal is named too ("quant trading and research")
_YIELDS = {"GOAL_HIGHER_STUDIES": ("GOAL_QUANT", r"research")}
_STOP = {"goal", "a", "an", "the", "or", "and", "to", "my", "be", "become", "in", "of", "for", "specific", "thing", "role"}


def goals_named(goals: dict, text: str) -> list[str]:
    """Goal ids the text names, by the goal's name, its id or the everyday words for it (GOAL_WORDS)."""
    import re

    def names(gid: str, g, t: str) -> bool:
        pat = rf"\b({re.escape(g.name)}|{re.escape(gid.split('_', 1)[-1].replace('_', ' '))}"
        pat += (f"|{GOAL_WORDS[gid]}" if gid in GOAL_WORDS else "") + r")\b"
        return re.search(pat, t, re.I) is not None

    out = [gid for gid, g in goals.items() if names(gid, g, text)]
    for gid, (other, word) in _YIELDS.items():
        if gid in out and other in out and not names(gid, goals[gid], re.sub(rf"\b{word}\b", " ", text, flags=re.I)):
            out.remove(gid)
    return out


def _words(text: str) -> set[str]:
    import re

    return {w for w in re.findall(r"[a-z]+", text.lower().replace("goal_", " ")) if w not in _STOP and len(w) > 1}


def resolve(kg, text: str | None) -> str | None:
    """A goal id from what the model passed: the id itself (any case), the goal's name, or the student's own words
    ("founder / product" -> GOAL_FOUNDER). None when nothing matches, or when two goals match equally (6 Dec: the
    model passed the student's words and the switch said the goal didn't exist). The words go through goals_named,
    the Professor's table, so both name the same goal (6 Dec); only text that no goal's words match falls back to
    the words of the goals' names ("computer science")."""
    if not text:
        return None
    t = text.strip()
    for gid, g in kg.goals.items():
        if t.upper() in (gid.upper(), f"GOAL_{t.upper()}") or t.lower() == g.name.lower():
            return gid
    named = goals_named(kg.goals, t.replace("_", " "))
    if named:
        return named[0] if len(named) == 1 else None
    want = _words(t)
    if not want:
        return None
    scored = sorted(((len(want & (_words(g.name) | _words(gid))), gid) for gid, g in kg.goals.items()), reverse=True)
    if not scored or scored[0][0] == 0 or (len(scored) > 1 and scored[1][0] == scored[0][0]):
        return None
    return scored[0][1]


def goal_list(world=None) -> list[dict]:
    """Every goal by id and name, for the model to offer when a name matched nothing."""
    try:
        if world is None:
            from prototype.api import engine
            world = engine.world()
        return [{"id": gid, "name": g.name} for gid, g in world.kg.goals.items()]
    except Exception:  # noqa: BLE001
        return []


def from_world(student_id: str, from_goal: str | None, to_goal: str, world=None,
               levels: Callable[[str], dict[str, float]] | None = None) -> dict | None:
    """None when the graph isn't loaded or a goal is unknown: Plux then says it can't cost the switch yet."""
    try:
        if world is None:
            from prototype.api import engine
            world = engine.world()
        kg = world.kg
    except Exception:  # noqa: BLE001 - no graph, no numbers
        return None
    to_goal = resolve(kg, to_goal) or to_goal
    if to_goal not in kg.goals:
        return None
    src = kg.goals[from_goal].targets if from_goal in kg.goals else {}
    out = {"from": from_goal, "to": to_goal, "to_name": kg.goals[to_goal].name,
           **rehearse(src, kg.goals[to_goal].targets, minutes_by_skill(kg), levels(student_id) if levels else None)}
    if not kg.goals[to_goal].targets:
        # a goal Funda guides but has no skill map for yet: the hours above would read as "nothing to do"
        out["plan_mode"] = "guidance"
        out["note"] = ("Funda can guide this goal (talks, resources, practice rooms) but has no week-by-week skill plan "
                       "for it yet, so there are no hours to compare. Say that plainly.")
    return out


class Talks:
    """G-7 (T201): a goal switch is always talked through first. rehearse_switch records the goal it costed here, with
    its turn; propose_change(change_goal) is refused until a later turn, after the student has seen the cost and
    answered. In process, like roleplay.STORE, until conversation state has a table (the tech lead's schema)."""

    def __init__(self) -> None:
        self.rows: dict[tuple[str, str], str] = {}
        self._lock = threading.Lock()

    def record(self, student_id: str, goal: str, turn_id: str) -> None:
        with self._lock:
            self.rows.setdefault((student_id, goal), turn_id)

    def talked(self, student_id: str, goal: str, turn_id: str) -> bool:
        t = self.rows.get((student_id, goal))
        return t is not None and t != turn_id


TALKS = Talks()
