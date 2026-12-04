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
    if to_goal not in kg.goals:
        return None
    src = kg.goals[from_goal].targets if from_goal in kg.goals else {}
    out = rehearse(src, kg.goals[to_goal].targets, minutes_by_skill(kg), levels(student_id) if levels else None)
    return {"from": from_goal, "to": to_goal, "to_name": kg.goals[to_goal].name, **out}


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
