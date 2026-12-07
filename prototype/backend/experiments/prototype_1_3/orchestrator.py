"""Module 10: one entry point per event or command, end to end.

normalise -> log and update state -> triggers -> micro and/or macro adapt -> verify -> PlanDelta -> save -> narrate.
A plan is saved as a new version only when it changes; a plan that fails verification is never saved.

One compose step builds every plan. The week, the T3 holds, the T4 offers and the coverage boundary
are all computed there from the current state, so a live event, an admin edit and a replay agree by
construction. Only three things are carried from the previous version: the semester plan (when a
micro trigger leaves it alone), T2's remediation paths, and the student's decisions.
"""

from __future__ import annotations

import logging

from collections import Counter

import copy

from experiments.prototype_1_3 import coverage, divergence, macro, micro, ordinance, settings, triggers
from experiments.prototype_1_3.academic_rules import MISSING_SOURCE, Registration
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import Course, Goal, KnowledgeGraph
from experiments.prototype_1_3.narrate import narrate
from experiments.prototype_1_3.normalizer import normalize_signal
from experiments.prototype_1_3.outcomes import (
    blocked_answer,
    empty_plan_note,
    missing_rule,
    no_goal_note,
    planning_answer,
    target_passed_note,
    unpublished_note,
)
from experiments.prototype_1_3.rules import DEFAULT_RULES, T3_UNLOCK_MODES
from experiments.prototype_1_3.schemas import EvidenceEvent, PlanDelta, SkillKTState, StudentProfile
from experiments.prototype_1_3.verify import check_plan as verify_plan


class PlanInvalid(RuntimeError):
    pass


GOAL_PLANNING_MAP = "goal_planning_map"


class Buddy:
    def __init__(self, store: Store, method: str = "ra4kt", llm=None, rules: dict | None = None):
        self.store = store
        self.kg = store.kg
        self.method = method  # "ra4kt" or "baseline": the T010 comparison
        self.llm = llm
        self.explanations: list[dict] = []  # one row per saved version, for the run's report
        self.narration: Counter = Counter()  # explanations by source: template, llm, rejected, llm_error
        self.rules = {**DEFAULT_RULES, **(rules or {})}
        _check_rule("t3_unlock", self.rules["t3_unlock"])
        if self.rules.get("sprint_trigger", "weak_mock") not in settings.SPRINT_TRIGGERS:
            raise ValueError(f"sprint_trigger must be one of {settings.SPRINT_TRIGGERS}")
        self._seed = copy.deepcopy(store.kg.seed)  # what reset restores, whatever admins add later
        self._rules0 = dict(self.rules)

    def reset_all(self, students: list[dict]) -> None:
        """Back to the seed: catalogue, rules, students, evidence and plans."""
        self.kg = KnowledgeGraph(copy.deepcopy(self._seed))
        self.store.kg = self.kg
        self.rules = dict(self._rules0)
        self.store.reset_all(students)

    def _goal(self, profile: StudentProfile) -> Goal:
        """Use an empty goal map for a profile that has no published/declared goal."""
        goal = self.kg.goals.get(profile.goal_id)
        if goal is not None:
            return goal
        if profile.goal_id == "":
            return Goal("", profile.declared_goal_raw or "No declared goal", {}, {}, [])
        raise KeyError(profile.goal_id)

    # ---- building plans ----

    def _macro(self, student_id: str, requests=None) -> macro.MacroResult:
        p = self.store.profile(student_id)
        return self._solve(p, self.store.planning_states(student_id), requests)

    def _solve(self, profile: StudentProfile, states: dict[str, SkillKTState], requests=None) -> macro.MacroResult:
        explicit = list(requests or ())
        overridden = {request.course for request in explicit}
        placements = [macro.Request(code, term) for code, term in sorted(profile.placement_requests.items())
                      if term >= profile.current_semester and code not in profile.completed_courses
                      and code not in overridden]
        res = macro.solve_semester(
            profile,
            self._goal(profile),
            self.kg,
            states,
            requests=placements + explicit,
            rules=self.rules,
        )
        return res

    def _kept_macro(self, sid: str, old: dict) -> macro.MacroResult:
        """Keep the semester projection unless the recorded academic rules have changed."""
        release = self.rules.get("academic_rules")
        if release and old.get("academic_rules") != release.report(old["excluded"]):
            return self._macro(sid)
        kept = macro.MacroResult(
            "OK",
            {int(s): cs for s, cs in old["semesters"].items()},
            old["excluded"],
            old["self_paced"],
            programme=old.get("programme", {}),
        )
        kept.planner = old.get("semester_planner", "p1_3")
        return kept

    def sprint_reason(self, profile: StudentProfile) -> str | None:
        policy = self.rules.get("sprint_trigger", "weak_mock")
        if policy == "days_to_exam":
            today = self.store.now_days or 0
            if profile.exam_date is not None and 0 <= profile.exam_date - today <= settings.SPRINT_EXAM_WINDOW_DAYS:
                return policy
        elif (profile.last_mock_goal == profile.goal_id and profile.last_mock_score is not None
              and profile.last_mock_score <= settings.WEAK_MOCK_MAX_SCORE):
            return policy
        return None

    def _compose(self, student_id: str, mres: macro.MacroResult, remediation: dict, decisions: dict, *,
                 profile: StudentProfile | None = None, states: dict[str, SkillKTState] | None = None) -> dict:
        p = self.store.profile(student_id) if profile is None else profile
        states = self.store.planning_states(student_id) if states is None else states
        goal = self._goal(p)
        unavailable = divergence.unavailable_targets(decisions, goal, self.kg, states, p)
        decisions = divergence.settle(decisions, goal, states, unavailable)
        gaps = divergence.gap_paths(decisions, goal, self.kg, states)
        current_courses = mres.semesters.get(p.current_semester, [])
        sprint = self.sprint_reason(p)
        focus = None
        if sprint:
            targets = p.last_mock_misses
            weight = max((goal.weights.get(t, 0) for t in goal.targets), default=0)
            exam_targets = [t for t in goal.targets if goal.weights.get(t, 0) == weight]
            if sprint == "days_to_exam":
                targets = exam_targets
            else:
                # A weak mock adds its missed topics to the exam focus; it must not remove
                # the goal's highest-weight exam topics from the sprint.
                targets = [*targets, *exam_targets]
            core = {t for c in current_courses if self.kg.courses[c].course_type == "Core"
                    for t in self.kg.courses[c].teaches}
            focus = {p for t in (set(targets) | core) & self.kg.micro.keys() for p in (*self.kg.prereqs(t), t)}
        week = micro.build_week(p, goal, self.kg, states, remediation, gaps, self.rules["t3_unlock"],
                                current_courses=current_courses,
                                academic_share=self.rules.get("academic_share", micro.ACADEMIC_SHARE),
                                today=self.store.now_days, sprint_focus=focus)
        if sprint:
            week.update(mode="sprint", sprint_reason=sprint)
        release = self.rules.get("academic_rules")
        registration = Registration(self.kg, p, release) if release else None
        notes = self._goal_notes(goal, p)
        if p.goal_id and p.weeks_to_target is not None and p.weeks_to_target < 0:
            notes.append(target_passed_note())
        if not any(mres.semesters.values()) and not week.get("self_study") and not notes:
            notes.append(empty_plan_note())
        plan = {
            **({"academic_rules": release.report(mres.excluded)} if release else {}),
            **({"notes": notes} if notes else {}),
            "goal_id": p.goal_id,
            "coverage": coverage.coverage(goal, self.kg, p, mres.semesters, mres.excluded,
                                          registration=registration),
            "standing": ordinance.standing(p.cgpa if p.cgpa_known else None, p.consecutive_low_cpi_semesters),
            "semester_planner": getattr(mres, "planner", "p1_3"),
            "semesters": {str(s): cs for s, cs in mres.semesters.items()},
            "programme": mres.programme,
            "excluded": mres.excluded,
            "self_paced": mres.self_paced,
            "remediation": remediation,
            "week": week,
            "options": divergence.offers(goal, self.kg, states, decisions, unavailable),
            "decisions": decisions,
            "method": self.method,
        }
        if (ask := macro.cgpa_ask(p, self.kg, mres.excluded, registration)) is not None:
            plan["ask"] = ask
        return plan

    def _goal_notes(self, goal: Goal, profile: StudentProfile) -> list[dict]:
        if profile.goal_id == "":
            if profile.declared_goal_raw:
                return [unpublished_note(GOAL_PLANNING_MAP, profile.declared_goal_raw)]
            return [no_goal_note()]
        missing_courses = sorted(set(goal.courses).difference(self.kg.courses))
        has_source = (
            self.kg.ext_goal_targets.get(goal.id)
            or any(code in self.kg.courses for code in goal.courses)
            or any(self.kg.courses_teaching(t) or self.kg.resources_for(t) for t in goal.targets)
        )
        notes = [] if has_source else [unpublished_note(GOAL_PLANNING_MAP, "this goal")]
        notes.extend(unpublished_note(code, code) for code in missing_courses)
        return notes

    def _option_details(self, student_id: str, plan: dict, topics=None) -> dict:
        p = self.store.profile(student_id)
        states = self.store.planning_states(student_id)
        goal = self._goal(p)
        sems = {int(s): cs for s, cs in plan["semesters"].items()}
        return {
            k: divergence.details(k, o, p, goal, self.kg, states, self.store.calib, self.rules, sems)
            for k, o in sorted(plan["options"].items())
            if topics is None or k in topics
        }

    def options(self, student_id: str) -> dict:
        """The T4 offers open right now, with current evidence and the cost of each option."""
        return self._option_details(student_id, self._current(student_id))

    def valid_candidate(self, plan: dict, profile: StudentProfile, states: dict[str, SkillKTState]) -> bool:
        return not verify_plan(plan, profile, self.kg, states, self.rules)

    def _macro_plan(self, profile: StudentProfile, states: dict[str, SkillKTState], old: dict,
                    result: macro.MacroResult) -> dict:
        return self._compose(profile.student_id, result, _prune_remediation(old.get("remediation", {}), states),
                             old.get("decisions", {}), profile=profile, states=states)

    def _solve_profile(self, profile: StudentProfile, states: dict[str, SkillKTState]) -> tuple[dict, macro.MacroResult]:
        latest = self.store.latest_plan(profile.student_id)
        result = self._solve(profile, states)
        plan = self._macro_plan(profile, states, latest[1] if latest else {}, result)
        return plan, result

    def prepare_profile(self, profile: StudentProfile, states: dict[str, SkillKTState]) -> tuple[dict, list[str]]:
        """Solve and verify a proposed profile before persisting any of it."""
        plan, result = self._solve_profile(profile, states)
        violations = verify_plan(plan, profile, self.kg, states, self.rules)
        if violations:
            gates = [f"{code}: {result.excluded[code]}" for code in sorted(profile.registered_courses)
                     if result.excluded.get(code, "").startswith("CGPA_BELOW_MIN")]
            if gates:
                raise macro.RulesInfeasible(gates)
            raise PlanInvalid(str(violations))
        return plan, result.mus

    def _horizon_refusal(self, profile: StudentProfile, plan: dict, states: dict[str, SkillKTState]) -> dict | None:
        if plan["coverage"]["level"] != "none" or plan["week"].get("self_study"):
            return None
        goal = self._goal(profile)
        if any(states[t].proficiency_demonstrated for t in goal.targets):
            return None
        courses = sorted(set(goal.courses) | {c for t in goal.targets for c in self.kg.courses_teaching(t)})
        pending = [c for c in courses if c in self.kg.courses and c not in profile.completed_courses]
        horizon = macro.semesters(profile)
        if pending and not any(macro.allowed_in(self.kg.courses[c], term, profile.current_semester)
                               for c in pending for term in horizon):
            return blocked_answer("PLANNING_HORIZON",
                                  f"{', '.join(pending)} cannot be offered by semester {profile.last_semester}.")
        return None

    def _finish(
        self,
        student_id: str,
        plan: dict,
        trig: str,
        reason: str,
        event_id: int | None,
        kt_changes: dict,
        mus: list[str],
        *,
        record_edit: bool = False,
        commit: bool = True,
    ) -> dict:
        p = self.store.profile(student_id)
        violations = verify_plan(plan, p, self.kg, self.store.planning_states(student_id), self.rules)
        if violations:
            raise PlanInvalid(f"{trig}: {violations}")
        prev = self.store.latest_plan(student_id)
        v_from, old = prev if prev else (0, {})
        if prev and old == plan and not record_edit:
            return {"version": v_from, "changed": False, "triggers": [trig], "delta": None, "explanation": None}
        changed_offers = {k for k, o in plan["options"].items() if old.get("options", {}).get(k) != o}
        details = self._option_details(student_id, plan, changed_offers) if changed_offers else {}
        delta = diff(old, plan, v_from, v_from + 1, trig, reason, kt_changes, mus, details)
        v = self.store.save_plan(student_id, plan, trig, event_id, delta.model_dump(), commit=commit)
        assert v == v_from + 1
        explanation = narrate(delta, self.llm)
        self.explanations.append({"version": v, "trigger": trig, **explanation})
        if self.llm is not None:
            self.narration["llm" if explanation["source"] == "llm" else "template"] += 1
            self.narration["rejected"] += bool(explanation.get("rejected"))
            self.narration["llm_error"] += "llm_error" in explanation
        return {
            "version": v,
            "changed": True,
            "triggers": [trig],
            "delta": delta,
            "explanation": explanation,
        }

    def prepare_initial_plan(self, profile: StudentProfile, states: dict[str, SkillKTState]) -> dict:
        if profile.current_semester > profile.last_semester:
            return blocked_answer("PLANNING_HORIZON", "There are no semesters left in the planning horizon.")
        try:
            plan = self._compose(profile.student_id, self._solve(profile, states), {}, {},
                                 profile=profile, states=states)
        except (macro.RulesInfeasible, macro.PlanningTimeout) as error:
            return planning_answer(error)
        if outcome := self._horizon_refusal(profile, plan, states):
            return outcome
        if not self.valid_candidate(plan, profile, states):
            return blocked_answer("plan_invalid", "The first plan failed verification.")
        return {"plan": plan}

    def save_initial_plan(self, student_id: str, plan: dict) -> dict:
        out = self._finish(student_id, plan, "INIT", "first plan", None, {}, [])
        self.register(student_id)
        return out

    def initial_plan(self, student_id: str) -> dict:
        profile = self.store.profile(student_id)
        out = self.prepare_initial_plan(profile, self.store.planning_states(student_id))
        return out if "error" in out else self.save_initial_plan(student_id, out["plan"])

    def register(self, sid: str) -> None:
        """Fix the current semester's courses as the student's registration (electives and IDE included)."""
        p = self.store.profile(sid)
        p.registered_courses = sorted(self._current(sid)["semesters"].get(str(p.current_semester), [])
                                      or self._current(sid)["semesters"].get(p.current_semester, []))
        self.store.update_profile(p)

    def _current(self, student_id: str) -> dict:
        latest = self.store.latest_plan(student_id)
        if latest is None:
            raise RuntimeError(f"{student_id} has no plan yet: call initial_plan first")
        return latest[1]

    def _unit(self, sid: str, node: str, states: dict[str, SkillKTState] | None = None) -> list[SkillKTState] | None:
        """The states of the topics taught by the same current course as `node` (I-502 #7), or None when the rule is
        per topic or no current course teaches it (then the topic is its own unit, as in e4)."""
        if settings.ACTIVE["struggle_rule"] != "wheel_spin_course":
            return None
        p = self.store.profile(sid)
        course = next(
            (c for c in sorted(self.kg.courses.values(), key=lambda c: c.code)
             if c.semester == p.current_semester and node in c.teaches),
            None,
        )
        if course is None:
            return None
        states = states or self.store.states(sid)
        return [states[t] for t in sorted(course.teaches) if t in states]

    # ---- evidence events ----

    def process_event(self, event: EvidenceEvent) -> dict:
        sid = event.student_id
        old = self._current(sid)
        event, prev, new = self.store.append_event(event)
        y_eff, _, _ = normalize_signal(event)
        p = self.store.profile(sid)
        found = triggers.detect_triggers(prev, new, event, y_eff, self._goal(p), self._unit(sid, event.node_id))
        states = self.store.planning_states(sid)
        remediation = _prune_remediation(old.get("remediation", {}), states)
        for t in found:
            if t.code == triggers.T2:
                remediation[t.node] = micro.remediation_path(t.node, self.kg, states, self.method)["path"]
        # T1, T3 and T4 need nothing here: the week, the holds and the offers are derived in _compose.
        # The semester plan is kept; T4 changes it only if the student picks an option.
        plan = self._compose(sid, self._kept_macro(sid, old), remediation, old.get("decisions", {}))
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
        out["triggers"] = [t.code for t in found] or ["NO_TRIGGER"]
        return out

    def process_events(self, events: list[EvidenceEvent], *, edit_reason: str | None = None) -> dict:
        """Several answers from one sitting, one re-plan. Every answer is logged and updates its belief and fires
        its triggers as in process_event; the week, the verifier and the saved version come once at the end."""
        sid = events[0].student_id
        old = self._current(sid)
        goal = self._goal(self.store.profile(sid))
        first_prev: dict[str, SkillKTState] = {}
        last: dict[str, SkillKTState] = {}
        found_all, last_id = [], None
        for ev in events:
            ev, prev, new = self.store.append_event(ev)
            y_eff, _, _ = normalize_signal(ev)
            first_prev.setdefault(ev.node_id, prev)
            last[ev.node_id] = new
            found_all += triggers.detect_triggers(prev, new, ev, y_eff, goal, self._unit(sid, ev.node_id))
            last_id = ev.event_id
        states = self.store.planning_states(sid)
        remediation = _prune_remediation(old.get("remediation", {}), states)
        for t in found_all:
            if t.code == triggers.T2 and not states[t.node].proficiency_demonstrated:
                remediation[t.node] = micro.remediation_path(t.node, self.kg, states, self.method)["path"]
        plan = self._compose(sid, self._kept_macro(sid, old), remediation, old.get("decisions", {}))
        codes = sorted({t.code for t in found_all}, key=triggers.PRIORITY.index)
        top = next((t for c in codes for t in found_all if t.code == c), None)
        out = self._finish(
            sid,
            plan,
            triggers.T5 if edit_reason else top.code if top else "NO_TRIGGER",
            edit_reason or (top.reason if top else f"{len(events)} new results"),
            last_id,
            {k: _kt_change(first_prev[k], last[k]) for k in first_prev},
            [],
            record_edit=edit_reason is not None,
        )
        out["triggers"] = codes or ["NO_TRIGGER"]
        return out

    def record_assessment(self, sid: str, skill: str, score: float, count: int) -> dict:
        version = self.store.latest_plan(sid)[0] + 1
        events = [EvidenceEvent(event_id=0, student_id=sid, node_id=skill, signal_type="diagnostic_quiz",
                                raw_score=score * 100, time_spent_mins=5, expected_time_mins=5,
                                timestamp_days=self.store.now_days or 0, assessment_edit=version)
                  for _ in range(count)]
        answers = f" from {count} answers" if count > 1 else ""
        name = self.kg.micro[skill].get("name") or skill
        return self.process_events(events, edit_reason=f"recorded {score:.0%} for {name}{answers}")

    def set_exam_date(self, sid: str, exam_date: float | None) -> dict:
        """Persist the exam day on the student's clock and rebuild the week from the same semester plan."""
        profile = self.store.profile(sid)
        proposed = profile.model_copy(update={"exam_date": exam_date})
        old = self._current(sid)
        states = self.store.planning_states(sid)
        plan = self._compose(sid, self._kept_macro(sid, old), old["remediation"], old["decisions"],
                             profile=proposed, states=states)
        if not self.valid_candidate(plan, proposed, states):
            return blocked_answer("plan_invalid", "The proposed exam week failed verification.")
        self.store.update_profile(proposed)
        reason = "cleared the exam date" if exam_date is None else f"set the exam date to day {exam_date:g}"
        if plan["week"].get("mode") == "sprint":
            reason += " and opened a sprint for the approaching exam"
        return self._finish(sid, plan, triggers.T5, reason, None, {}, [], record_edit=proposed != profile)

    def refresh_exam_week(self, sid: str) -> None:
        profile = self.store.profile(sid)
        old = self._current(sid)
        if self.sprint_reason(profile) == old["week"].get("sprint_reason"):
            return
        plan = self._compose(sid, self._kept_macro(sid, old), old["remediation"], old["decisions"])
        self._finish(sid, plan, triggers.T5, "the exam window changed", None, {}, [])

    def prepare_assessment_undo(self, sid: str, version: int) -> dict:
        current_version, current_plan = self.store.latest_plan(sid)
        events = self.store.events(sid)
        batch = [e for e in events if e.assessment_edit == version]
        if current_version != version or not batch or events[-1].event_id != batch[-1].event_id:
            return blocked_answer("NEWER_EVIDENCE", "Newer plans or evidence need to stay in place.")
        profile = self.store.profile(sid)
        raw = self.store.replayed_states(profile, events=[e for e in events if e.assessment_edit != version])
        plan = self.store.plan_at(sid, version - 1)
        if plan is None or not self.valid_candidate(plan, profile, self.store.project_states(raw)):
            return blocked_answer("plan_invalid", "The earlier plan failed verification with the remaining evidence.")
        return {"plan": plan, "current": current_plan, "batch": batch}

    def undo_assessment(self, sid: str, version: int) -> dict:
        result = self.prepare_assessment_undo(sid, version)
        if "error" in result:
            return result
        self.store.withdraw_assessment(sid, result["batch"])
        self.store.replay(sid)
        return self._finish(sid, result["plan"], triggers.T5, "put back the reported assessment", None, {}, [],
                            record_edit=True)

    # ---- T4: the student picks an option ----

    def choose_option(self, sid: str, choice: str, topic: str | None = None) -> dict:
        """Apply option A (close the gap) or B (change goal) for an open T4 offer, and remember the decision."""
        old = self._current(sid)
        open_offers = old.get("options", {})
        if topic is None:
            if len(open_offers) != 1:
                raise ValueError(f"name the topic: {sorted(open_offers) or 'no offers are open'}")
            topic = next(iter(open_offers))
        if topic not in open_offers:
            raise ValueError(f"no open offer for {topic}; open: {sorted(open_offers)}")
        if choice not in (divergence.A, divergence.B):
            raise ValueError("choice must be 'A' or 'B'")
        p = self.store.profile(sid)
        decisions = {**old.get("decisions", {}), divergence.key(p.goal_id, topic): choice}
        if choice == divergence.A:
            if open_offers[topic]["A_close_gap"].get("unavailable_reason") == divergence.NO_GAP_MATERIAL:
                raise ValueError(f"no check or lesson material is available for {topic}")
            states = self.store.planning_states(sid)
            remediation = _prune_remediation(old.get("remediation", {}), states)
            plan = self._compose(sid, self._kept_macro(sid, old), remediation, decisions)
            path = ", ".join(open_offers[topic]["A_close_gap"]["path"])
            reason = (
                f"student chose option A for {topic}: close the gap by working through {path} "
                f"until the estimate reaches {divergence.GAP_TARGET}"
            )
            if plan["decisions"].get(divergence.key(p.goal_id, topic)) == divergence.A_REOPENED:
                reason = f"option A for {topic} needs check or lesson material. The choice is open again"
            return self._finish(sid, plan, triggers.T4, reason, None, {}, [])
        target = (open_offers[topic].get("B_pivot") or {}).get("goal")
        if target is None:
            raise ValueError(f"there is no option B for {topic}: no other goal in the catalogue")
        p.goal_id = target
        self.store.update_profile(p)  # skill states are untouched: everything learned carries over
        return self._replan_macro(
            sid, triggers.T6, f"student chose option B for {topic}: goal changed to {target}", decisions=decisions
        )

    # ---- commands: T5, T6, T7 ----

    def _replan_macro(
        self, sid: str, trig: str, reason: str, requests=None, event_id=None, decisions=None, *, commit: bool = True
    ) -> dict:
        old = self._current(sid)
        states = self.store.planning_states(sid)
        mres = self._macro(sid, requests)
        decisions = old.get("decisions", {}) if decisions is None else decisions
        plan = self._compose(sid, mres, _prune_remediation(old.get("remediation", {}), states), decisions)
        return self._finish(sid, plan, trig, reason, event_id, {}, mres.mus, commit=commit)

    def reorder_week(self, sid: str) -> dict:
        """Rebuild the week's ordering after the student changes declared interests."""
        old = self._current(sid)
        week = micro.order_week_by_interest(old["week"], self.kg, self.store.profile(sid).interests)
        return self._finish(sid, {**old, "week": week}, triggers.T5, "student updated their interests", None, {}, [])

    def reject_course(self, sid: str, code: str) -> dict:
        p = self.store.profile(sid)
        req = macro.requirements(p, self.kg)
        if code in req.cores or code in req.backlog_cores:
            when = "a backlog from an earlier semester" if code in req.backlog_cores else "still ahead"
            raise ValueError(f"{code} is compulsory in the student's programme ({when}) and cannot be rejected")
        if code in p.registered_courses:
            raise ValueError(f"{code} is registered for this semester and cannot be changed until it ends")
        p.locked_out_nodes = set(p.locked_out_nodes) | {code}
        self.store.update_profile(p)
        out = self._replan_macro(sid, triggers.T5, f"student rejected {code}")
        # R-050 (for tech-2 review): when the solver finds no replacement, the delta must say so
        # and what it costs, instead of leaving added_courses silently empty.
        d = out.get("delta")
        if d is not None and not d.added_courses:
            d.no_swap = {
                "reason": f"No other eligible course fits this semester after dropping {code}: "
                "the remaining electives either have prerequisites not yet met or no free credits.",
                "cost": f"The slot {code} held is left empty, so this semester carries fewer credits.",
            }
        return out

    def restore_course(self, sid: str, code: str) -> dict:
        """The inverse of reject_course (Part 4 §4.7.4): the course may be planned again. A new forward change, never
        a rollback: the semester plan is re-solved from today's state."""
        p = self.store.profile(sid)
        if code not in p.locked_out_nodes:
            raise ValueError(f"{code} was not rejected, so there is nothing to put back")
        p.locked_out_nodes = set(p.locked_out_nodes) - {code}
        self.store.update_profile(p)
        return self._replan_macro(sid, triggers.T5, f"student put back {code}")

    def clear_option(self, sid: str, topic: str, goal_id: str | None = None) -> dict:
        """The inverse of choose_option (Part 4 §4.7.4): forget the decision for this topic so the offer can be made
        again, and re-compose. `goal_id` names the goal the decision was taken under (option B changed it)."""
        old = self._current(sid)
        p = self.store.profile(sid)
        key = divergence.key(goal_id or p.goal_id, topic)
        decisions = dict(old.get("decisions", {}))
        if key not in decisions:
            raise ValueError(f"no choice was made for {topic}, so there is nothing to put back")
        del decisions[key]
        states = self.store.planning_states(sid)
        remediation = _prune_remediation(old.get("remediation", {}), states)
        plan = self._compose(sid, self._kept_macro(sid, old), remediation, decisions)
        return self._finish(sid, plan, triggers.T5, f"student put back the choice for {topic}", None, {}, [])

    def request_placement(self, sid: str, requests: list[macro.Request]) -> dict:
        out = self.preview_placement(sid, requests)
        if "error" in out:
            return out
        return self._finish(sid, out["plan"], triggers.T5, "student asked for a placement", None, {}, out["mus"])

    def set_placement(self, sid: str, course: str, term: int | None) -> dict:
        profile = self.store.profile(sid)
        requests = dict(profile.placement_requests)
        requests.pop(course, None)
        if term is not None:
            requests[course] = term
        proposed = profile.model_copy(update={"placement_requests": requests})
        if term is None:
            plan, mus = self.prepare_profile(proposed, self.store.planning_states(sid))
            reason = f"removed the requested placement for {course}"
        else:
            result = self.preview_placement(sid, [macro.Request(course, term)], profile=proposed)
            if "error" in result:
                return result
            plan, mus = result["plan"], result["mus"]
            reason = f"requested {course} in semester {term}"
        self.store.update_profile(proposed)
        return self._finish(sid, plan, triggers.T5, reason, None, {}, mus,
                            record_edit=proposed != profile)

    def preview_placement(self, sid: str, requests: list[macro.Request], *,
                          profile: StudentProfile | None = None) -> dict:
        profile = profile if profile is not None else self.store.profile(sid)
        horizon = macro.semesters(profile)
        if not horizon:
            return blocked_answer("PLANNING_HORIZON", "There are no semesters left in the planning horizon.")
        states = self.store.planning_states(sid)
        latest = self.store.latest_plan(sid)
        old = latest[1] if latest else {}
        registration = Registration(self.kg, profile, self.rules.get("academic_rules"))
        for req in requests:
            course = self.kg.courses.get(req.course)
            if course is None:
                return missing_rule(req.course)
            reason = registration.refusal(course) or macro.cgpa_exclusion(profile, course)
            if reason and reason.startswith(("CGPA_BELOW_MIN", "CGPA_UNKNOWN")):
                result = blocked_answer(reason, f"{course.code} cannot be placed in semester {req.semester}: {reason}")
                ask = macro.cgpa_ask(profile, self.kg, {course.code: reason}, registration)
                if ask:
                    result["detail"]["ask"] = ask
                return result
        try:
            result = self._solve(profile, states, requests)
            denied = [r for r in requests if r.course not in result.semesters.get(r.semester, [])]
            if not denied:
                requested = profile.model_copy(update={"placement_requests": {
                    **profile.placement_requests, **{r.course: r.semester for r in requests},
                }})
                plan = self._macro_plan(requested, states, old, result)
                if not self.valid_candidate(plan, requested, states):
                    return blocked_answer("plan_invalid", "The proposed placement failed verification.")
                return {"plan": plan, "mus": result.mus}
        except (macro.RulesInfeasible, macro.PlanningTimeout) as error:
            return planning_answer(error)

        reasons = [result.excluded[r.course] for r in denied if r.course in result.excluded]
        missing = [reason for reason in reasons if reason.startswith(MISSING_SOURCE)]
        if missing:
            return blocked_answer(MISSING_SOURCE, " ".join(missing))
        rule = ", ".join(result.mus) or ", ".join(r.group for r in denied)
        if any(r.semester not in horizon or not any(
            macro.allowed_in(self.kg.courses[r.course], s, profile.current_semester) for s in horizon
        ) for r in denied):
            rule = f"PLANNING_HORIZON, {rule}"
        if any((r.course in profile.registered_courses and r.semester != profile.current_semester)
               or (profile.registered_courses and r.course not in profile.registered_courses
                   and r.semester == profile.current_semester) for r in denied):
            rule = f"SEMESTER_REGISTRATION, {rule}"
        asked = ", ".join(f"{r.course} in semester {r.semester}" for r in denied)
        nearest = self._nearest_placement(self.store.profile(sid), states, old, requests[0]) \
            if len(requests) == 1 else None
        details = " ".join(dict.fromkeys([*result.rule_refs, *reasons]))
        return blocked_answer(rule, f"The plan cannot place {asked}. {details}".strip(), nearest)

    def _nearest_placement(self, profile: StudentProfile, states: dict[str, SkillKTState], old: dict,
                           asked: macro.Request) -> str | None:
        course = self.kg.courses[asked.course]
        terms = sorted(macro.semesters(profile), key=lambda s: (abs(s - asked.semester), s))
        for term in terms:
            if term == asked.semester or not macro.allowed_in(course, term, profile.current_semester):
                continue
            try:
                result = self._solve(profile, states, [macro.Request(asked.course, term)])
            except macro.RulesInfeasible:
                continue
            except macro.PlanningTimeout:
                return None  # a closer term is still unresolved
            if asked.course in result.semesters.get(term, []):
                proposed = profile.model_copy(update={"placement_requests": {**profile.placement_requests,
                                                                               asked.course: term}})
                plan = self._macro_plan(proposed, states, old, result)
                if self.valid_candidate(plan, proposed, states):
                    verb = "stays in" if asked.course in old.get("semesters", {}).get(str(term), []) else "in"
                    return f"{asked.course} {verb} semester {term}"
        return None

    def preview_goal(self, sid: str, goal_id: str) -> dict:
        goal = self.kg.goals.get(goal_id)
        if goal is None:
            return missing_rule("this goal")
        profile = self.store.profile(sid)
        states = self.store.planning_states(sid)
        proposed = profile.model_copy(update={"goal_id": goal_id})
        try:
            plan, result = self._solve_profile(proposed, states)
        except macro.PlanningTimeout as error:
            return planning_answer(error)
        except macro.RulesInfeasible as error:
            return planning_answer(error, self._keep_goal(profile, states))
        # Without a goal map, a feasible catalogue plan can still record unfilled programme slots.
        has_goal_map = goal.courses or goal.targets or self.kg.ext_goal_targets.get(goal_id)
        if has_goal_map and plan["coverage"]["level"] == "none" and not plan["week"].get("self_study") and not any(
            states[t].proficiency_demonstrated for t in goal.targets
        ):
            refusal = self._horizon_refusal(proposed, plan, states)
            coverage_rules = [limit["reason"] for limit in plan["coverage"]["limits"]] or result.mus
            missing = [reason for reason in coverage_rules if reason.startswith(MISSING_SOURCE)]
            unpublished_map = any(note["rule"] == GOAL_PLANNING_MAP for note in plan.get("notes", []))
            if refusal is None and (coverage_rules or not unpublished_map):
                refusal = (blocked_answer(MISSING_SOURCE, " ".join(missing)) if missing else
                           blocked_answer(", ".join(coverage_rules) or "GOAL_COVERAGE",
                                          f"The available plan cannot cover {goal.name}."))
            if refusal is not None:
                refusal["detail"]["nearest"] = self._keep_goal(profile, states)
                return refusal
        if not self.valid_candidate(plan, proposed, states):
            return blocked_answer("plan_invalid", "The proposed goal plan failed verification.",
                                  self._keep_goal(profile, states))
        return {"plan": plan, "mus": result.mus}

    def _keep_goal(self, profile: StudentProfile, states: dict[str, SkillKTState]) -> str | None:
        latest = self.store.latest_plan(profile.student_id)
        if latest and self.valid_candidate(latest[1], profile, states):
            return f"Keep {self._goal(profile).name}"
        return None

    def change_goal(self, sid: str, goal_id: str, *, require_route: bool = False) -> dict:
        if require_route:
            out = self.preview_goal(sid, goal_id)
            if "error" in out:
                return out
            profile = self.store.profile(sid)
            old = profile.goal_id
            self.store.update_profile(profile.model_copy(update={"goal_id": goal_id}))
            plan = out["plan"]
            try:
                if self.store.latest_plan(sid) is None:
                    applied = self.save_initial_plan(sid, plan)
                else:
                    previous = self.kg.goals[old].name if old in self.kg.goals else old
                    applied = self._finish(sid, plan, triggers.T6,
                                           f"goal changed from {previous} to {self.kg.goals[goal_id].name}",
                                           None, {}, out["mus"])
            except PlanInvalid:
                self.store.update_profile(profile)
                raise
            if notes := plan.get("notes"):
                return {**applied, "plan": plan, "notes": notes}
            return applied
        if goal_id not in self.kg.goals:
            raise KeyError(goal_id)
        p = self.store.profile(sid)
        old = p.goal_id
        p.goal_id = goal_id
        self.store.update_profile(p)  # skill states are untouched: everything learned carries over
        try:
            if self.store.latest_plan(sid) is None:
                out = self.initial_plan(sid)
                if "error" in out:
                    self.store.update_profile(p.model_copy(update={"goal_id": old}))
                return out
            return self._replan_macro(sid, triggers.T6, f"goal changed from {old} to {goal_id}")
        except (PlanInvalid, macro.RulesInfeasible, macro.PlanningTimeout):
            self.store.update_profile(p.model_copy(update={"goal_id": old}))
            raise

    def admin_edit_score(self, sid: str, event_id: int, new_score: float) -> dict:
        before = self.store.planning_states(sid)
        after = self.store.admin_edit_and_replay(sid, event_id, new_score)
        changed = {
            k: _kt_change(before[k], after[k]) for k in sorted(after) if before[k].model_dump() != after[k].model_dump()
        }
        old = self._current(sid)
        remediation = _prune_remediation(old.get("remediation", {}), after)
        # a score edit can undo or create a struggle: same T2 predicate as a live event, on the latest result
        for k in changed:
            if triggers.struggling(after[k], after[k].last_y_eff, self._unit(sid, k, after)):
                remediation[k] = micro.remediation_path(k, self.kg, after, self.method)["path"]
            else:
                remediation.pop(k, None)
        plan = self._compose(sid, self._macro(sid), remediation, old.get("decisions", {}))
        return self._finish(sid, plan, triggers.T7, f"admin set event {event_id} to {new_score}", event_id, changed, [])

    def admin_add_course(self, course: dict, sids: list[str]) -> dict[str, dict]:
        c = Course(**course)
        self.kg.courses[c.code] = c
        self.kg.rebuild()
        self.store.log_admin("add_course", course)
        return {s: self._replan_macro(s, triggers.T7, f"admin added {c.code}") for s in sids}

    def admin_change_rule(self, key: str, value, sids: list[str]) -> dict[str, dict]:
        _check_rule(key, value)
        self.rules[key] = value
        self.store.log_admin("change_rule", {key: value})
        return {s: self._replan_macro(s, triggers.T7, f"admin set {key} = {value}") for s in sids}


def _check_rule(key: str, value) -> None:
    if key not in DEFAULT_RULES:
        raise KeyError(f"unknown rule {key!r}; have {sorted(DEFAULT_RULES)}")
    if key == "t3_unlock" and value not in T3_UNLOCK_MODES:
        raise ValueError(f"t3_unlock must be one of {T3_UNLOCK_MODES}")
    if key in ("max_total_credits_per_sem", "max_contact_hours_per_sem") and value is not None and not value > 0:
        raise ValueError(f"{key} must be above 0, or None for no limit")
    if key == "max_credits_per_sem" and value is not None and (not isinstance(value, int) or value < 0):
        raise ValueError("max_credits_per_sem must be a whole number, 0 or more, or None for no cap")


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


# plan fields that the delta shows through a field of its own; any other change goes to other_changes
_SHOWN = {"semesters", "week", "options", "decisions", "coverage", "standing"}
_WEEK_SHOWN = {"blocks", "held", "unverified", "minutes"}


def diff(
    old: dict,
    new: dict,
    v_from: int,
    v_to: int,
    trig: str,
    reason: str,
    kt_changes: dict,
    mus: list[str],
    option_details: dict | None = None,
) -> PlanDelta:
    """Everything that differs between two plans. No field of a plan changes without showing up here."""

    def placed(p):
        return {c for cs in p.get("semesters", {}).values() for c in cs}

    def blocks(p):
        return {(b["micro"], b["reason"]): b for b in p.get("week", {}).get("blocks", [])}

    def mins(b):
        return sum(i["minutes"] for i in b["items"])

    ob, nb = blocks(old), blocks(new)
    ow, nw = old.get("week", {}), new.get("week", {})
    updated = []
    for key in nb:
        if key in ob and ob[key] != nb[key]:
            u = {"micro": key[0], "reason": key[1], "minutes_from": mins(ob[key]), "minutes_to": mins(nb[key])}
            if "checks_left" in nb[key]:
                u["checks_left"] = nb[key]["checks_left"]
            updated.append(u)
    old_held = {h["micro"]: h for h in ow.get("held", [])}
    new_held = {h["micro"]: h for h in nw.get("held", [])}
    lessons = {m for m, r in nb if r in ("GOAL_PATH", "COURSE_PATH")}
    deferred_study = []
    old_budget, new_budget = ow.get("budget_minutes"), nw.get("budget_minutes")
    if old_budget is not None and new_budget is not None and new_budget < old_budget:
        deferred = set(nw.get("deferred", ())) - {micro for micro, _ in nb}
        deferred_study = [
            {"micro": micro, "minutes": mins(block)}
            for (micro, _), block in sorted(ob.items()) if micro in deferred
        ]
    oo, no = old.get("options", {}), new.get("options", {})

    def where(p):
        return {c: int(s) for s, cs in p.get("semesters", {}).items() for c in cs}

    was, now = where(old), where(new)
    moved = [{"course": c, "from": was[c], "to": now[c]} for c in sorted(was) if c in now and was[c] != now[c]]
    other = []
    if v_from:  # the first plan has no earlier version to differ from
        other = sorted(k for k in set(old) | set(new) if k not in _SHOWN and old.get(k) != new.get(k))
        other += sorted(f"week.{k}" for k in set(ow) | set(nw) if k not in _WEEK_SHOWN and ow.get(k) != nw.get(k))
    delta = PlanDelta(
        version_from=v_from,
        version_to=v_to,
        trigger_code=trig,
        trigger_reason=reason,
        kt_changes=copy.deepcopy(kt_changes),
        added_courses=sorted(placed(new) - placed(old)),
        removed_courses=sorted(placed(old) - placed(new)),
        moved_courses=moved,
        inserted_micro_bundles=[
            {"micro": m, "reason": r, "minutes": mins(nb[(m, r)])} for (m, r) in nb if (m, r) not in ob
        ],
        pruned_micro_bundles=sorted(f"{m} ({r})" for (m, r) in ob if (m, r) not in nb),
        deferred_study=deferred_study,
        updated_micro_bundles=updated,
        mus_conflicts=mus,
        unverified=sorted(set(nw.get("unverified", [])) - set(ow.get("unverified", []))),
        held=[new_held[k] for k in sorted(new_held) if old_held.get(k) != new_held[k]],
        # released means its lesson actually opened: a topic that left the hold for another queue, or for a
        # remediation path, is not "open"
        released=sorted(k for k in old_held if k not in new_held and k in lessons),
        options={k: copy.deepcopy((option_details or {}).get(k, no[k])) for k in sorted(no) if oo.get(k) != no[k]},
        options_withdrawn=sorted(set(oo) - set(no)),
        decisions={k: v for k, v in sorted(new.get("decisions", {}).items()) if old.get("decisions", {}).get(k) != v},
        coverage=copy.deepcopy(new.get("coverage")) if new.get("coverage") != old.get("coverage") else None,
        standing=copy.deepcopy(new["standing"]) if new.get("standing") and new.get("standing") != old.get("standing") else None,
        other_changes=other,
    )
    if v_from and not delta.shows_a_plan_change():
        # structural fallback: the plans differ, so name every key that does, whatever the lists above say
        delta.other_changes = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
        delta.other_changes += sorted(f"week.{k}" for k in set(ow) | set(nw) if ow.get(k) != nw.get(k))
    return delta
