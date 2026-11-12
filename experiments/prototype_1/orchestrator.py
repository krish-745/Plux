"""Module 10: one entry point per event or command, end to end.

normalise -> log and update state -> triggers -> micro and/or macro adapt -> verify -> PlanDelta -> save -> narrate.
A plan is saved as a new version only when it changes; a plan that fails verification is never saved.
"""

from __future__ import annotations

import copy

from experiments.prototype_1 import macro, micro, triggers
from experiments.prototype_1.event_store import Store
from experiments.prototype_1.graph import Course, KnowledgeGraph
from experiments.prototype_1.narrate import narrate
from experiments.prototype_1.normalizer import normalize_signal
from experiments.prototype_1.schemas import EvidenceEvent, PlanDelta, SkillKTState
from experiments.prototype_1.verify import verify_plan


class PlanInvalid(RuntimeError):
    pass


class Buddy:
    def __init__(self, store: Store, method: str = "ra4kt", llm=None, rules: dict | None = None):
        self.store = store
        self.kg = store.kg
        self.method = method  # "ra4kt" or "baseline": the T010 comparison
        self.llm = llm
        self.rules = {**macro.DEFAULT_RULES, **(rules or {})}
        self._seed = copy.deepcopy(store.kg.seed)  # what reset restores, whatever admins add later
        self._rules0 = dict(self.rules)

    def reset_all(self, students: list[dict]) -> None:
        """Back to the seed: catalogue, rules, students, evidence and plans."""
        self.kg = KnowledgeGraph(copy.deepcopy(self._seed))
        self.store.kg = self.kg
        self.rules = dict(self._rules0)
        self.store.reset_all(students)

    # ---- building plans ----

    def _macro(self, student_id: str, requests=None) -> macro.MacroResult:
        p = self.store.profile(student_id)
        return macro.solve_macro(
            p, self.kg.goals[p.goal_id], self.kg, self.store.states(student_id), requests=requests, rules=self.rules
        )

    def _compose(self, student_id: str, mres: macro.MacroResult, remediation: dict, options: dict | None) -> dict:
        p = self.store.profile(student_id)
        states = self.store.states(student_id)
        week = micro.build_week(p, self.kg.goals[p.goal_id], self.kg, states, remediation)
        return {
            "goal_id": p.goal_id,
            "semesters": {str(s): cs for s, cs in mres.semesters.items()},
            "excluded": mres.excluded,
            "self_paced": mres.self_paced,
            "remediation": remediation,
            "week": week,
            "options": options or {},
            "method": self.method,
        }

    def _finish(
        self,
        student_id: str,
        plan: dict,
        trig: str,
        reason: str,
        event_id: int | None,
        kt_changes: dict,
        mus: list[str],
    ) -> dict:
        p = self.store.profile(student_id)
        violations = verify_plan(plan, p, self.kg, self.store.states(student_id), self.rules)
        if violations:
            raise PlanInvalid(f"{trig}: {violations}")
        prev = self.store.latest_plan(student_id)
        v_from, old = prev if prev else (0, {})
        if prev and old == plan:
            return {"version": v_from, "changed": False, "triggers": [trig], "delta": None, "explanation": None}
        delta = diff(old, plan, v_from, v_from + 1, trig, reason, kt_changes, mus)
        v = self.store.save_plan(student_id, plan, trig, event_id, delta.model_dump())
        assert v == v_from + 1
        return {
            "version": v,
            "changed": True,
            "triggers": [trig],
            "delta": delta,
            "explanation": narrate(delta, self.llm),
        }

    def initial_plan(self, student_id: str) -> dict:
        plan = self._compose(student_id, self._macro(student_id), {}, None)
        return self._finish(student_id, plan, "INIT", "first plan", None, {}, [])

    def _current(self, student_id: str) -> dict:
        latest = self.store.latest_plan(student_id)
        if latest is None:
            raise RuntimeError(f"{student_id} has no plan yet: call initial_plan first")
        return latest[1]

    # ---- evidence events ----

    def process_event(self, event: EvidenceEvent) -> dict:
        sid = event.student_id
        old = self._current(sid)
        event, prev, new = self.store.append_event(event)
        y_eff, _, _ = normalize_signal(event)
        p = self.store.profile(sid)
        found = triggers.detect_triggers(prev, new, event, y_eff, self.kg.goals[p.goal_id])
        codes = [t.code for t in found]
        states = self.store.states(sid)
        remediation = _prune_remediation(old.get("remediation", {}), states)
        options = dict(old.get("options", {}))
        for t in found:
            if t.code == triggers.T2:
                remediation[t.node] = micro.remediation_path(t.node, self.kg, states, self.method)["path"]
            if t.code == triggers.T4:
                options = {"T4": self._dual_path(sid, t)}
        # micro triggers keep the semester plan; only T4 among evidence triggers touches macro, and only as options
        mres = macro.MacroResult(
            "OK", {int(s): cs for s, cs in old["semesters"].items()}, old["excluded"], old["self_paced"]
        )
        plan = self._compose(sid, mres, remediation, options)
        top = found[0] if found else None
        out = self._finish(
            sid,
            plan,
            top.code if top else "NO_TRIGGER",
            top.reason if top else "new evidence",
            event.event_id,
            {event.node_id: _kt_change(prev, new)},
            [],
        )
        out["triggers"] = codes or ["NO_TRIGGER"]
        return out

    def _dual_path(self, sid: str, t: triggers.Trigger) -> dict:
        """T4: option A closes the gap on this topic; option B is the goal the evidence fits best."""
        states = self.store.states(sid)
        p = self.store.profile(sid)

        def fit(goal_id):
            g = self.kg.goals[goal_id]
            return sum(states[k].predicted_mean for k in g.targets) / len(g.targets) if g.targets else 0.0

        others = sorted(
            (g for g in self.kg.goals if g != p.goal_id and self.kg.goals[g].targets), key=lambda g: (-fit(g), g)
        )
        return {
            "A_close_gap": {"topic": t.node, "path": micro.baseline_path(t.node, self.kg, states)},
            "B_pivot": {"goal": others[0] if others else None, "fit": round(fit(others[0]), 4) if others else None},
            "evidence": t.facts,
        }

    # ---- commands: T5, T6, T7 ----

    def _replan_macro(self, sid: str, trig: str, reason: str, requests=None, event_id=None) -> dict:
        old = self._current(sid)
        states = self.store.states(sid)
        mres = self._macro(sid, requests)
        plan = self._compose(sid, mres, _prune_remediation(old.get("remediation", {}), states), old.get("options"))
        return self._finish(sid, plan, trig, reason, event_id, {}, mres.mus)

    def reject_course(self, sid: str, code: str) -> dict:
        p = self.store.profile(sid)
        p.locked_out_nodes = set(p.locked_out_nodes) | {code}
        self.store.update_profile(p)
        return self._replan_macro(sid, triggers.T5, f"student rejected {code}")

    def request_placement(self, sid: str, requests: list[macro.Request]) -> dict:
        return self._replan_macro(sid, triggers.T5, "student asked for a placement", requests=requests)

    def change_goal(self, sid: str, goal_id: str) -> dict:
        if goal_id not in self.kg.goals:
            raise KeyError(goal_id)
        p = self.store.profile(sid)
        old = p.goal_id
        p.goal_id = goal_id
        self.store.update_profile(p)  # skill states are untouched: everything learned carries over
        return self._replan_macro(sid, triggers.T6, f"goal changed from {old} to {goal_id}")

    def admin_edit_score(self, sid: str, event_id: int, new_score: float) -> dict:
        before = self.store.states(sid)
        after = self.store.admin_edit_and_replay(sid, event_id, new_score)
        changed = {
            k: _kt_change(before[k], after[k]) for k in sorted(after) if before[k].model_dump() != after[k].model_dump()
        }
        old = self._current(sid)
        remediation = _prune_remediation(old.get("remediation", {}), after)
        # a score edit can undo or create a struggle: same T2 predicate as a live event, on the latest result
        last_y = {}
        for e in self.store.events(sid):
            last_y[e.node_id] = normalize_signal(e)[0]
        for k in changed:
            if triggers.struggling(after[k], last_y.get(k)):
                remediation[k] = micro.remediation_path(k, self.kg, after, self.method)["path"]
            else:
                remediation.pop(k, None)
        mres = self._macro(sid)
        plan = self._compose(sid, mres, remediation, old.get("options"))
        return self._finish(sid, plan, triggers.T7, f"admin set event {event_id} to {new_score}", event_id, changed, [])

    def admin_add_course(self, course: dict, sids: list[str]) -> dict[str, dict]:
        c = Course(**course)
        self.kg.courses[c.code] = c
        self.kg.rebuild()
        self.store.log_admin("add_course", course)
        return {s: self._replan_macro(s, triggers.T7, f"admin added {c.code}") for s in sids}

    def admin_change_rule(self, key: str, value, sids: list[str]) -> dict[str, dict]:
        self.rules[key] = value
        self.store.log_admin("change_rule", {key: value})
        return {s: self._replan_macro(s, triggers.T7, f"admin set {key} = {value}") for s in sids}


def _prune_remediation(rem: dict, states: dict[str, SkillKTState]) -> dict:
    """Drop remediation for topics that are no longer struggling."""
    return {
        k: list(v)
        for k, v in sorted(rem.items())
        if not states[k].routine_unlocked and states[k].consecutive_misses > 0
    }


def _kt_change(prev: SkillKTState, new: SkillKTState) -> dict:
    return {
        "prev_mean": round(prev.predicted_mean, 4),
        "new_mean": round(new.predicted_mean, 4),
        "prev_lcb25": round(prev.lcb_25, 4),
        "new_lcb25": round(new.lcb_25, 4),
        "prev_p": round(prev.p_mastery, 4),
        "new_p": round(new.p_mastery, 4),
        "ci_90": [round(x, 4) for x in new.conformal_ci_90],
    }


def diff(
    old: dict, new: dict, v_from: int, v_to: int, trig: str, reason: str, kt_changes: dict, mus: list[str]
) -> PlanDelta:
    def placed(p):
        return {c for cs in p.get("semesters", {}).values() for c in cs}

    def blocks(p):
        return {(b["micro"], b["reason"]): b for b in p.get("week", {}).get("blocks", [])}

    ob, nb = blocks(old), blocks(new)
    return PlanDelta(
        version_from=v_from,
        version_to=v_to,
        trigger_code=trig,
        trigger_reason=reason,
        kt_changes=copy.deepcopy(kt_changes),
        added_courses=sorted(placed(new) - placed(old)),
        removed_courses=sorted(placed(old) - placed(new)),
        inserted_micro_bundles=[
            {"micro": m, "reason": r, "minutes": sum(i["minutes"] for i in nb[(m, r)]["items"])}
            for (m, r) in nb
            if (m, r) not in ob
        ],
        pruned_micro_bundles=sorted(f"{m} ({r})" for (m, r) in ob if (m, r) not in nb),
        mus_conflicts=mus,
    )
