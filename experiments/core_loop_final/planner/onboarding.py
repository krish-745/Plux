"""Stage A of onboarding, end to end up to the first plan's input (ONBOARDING.md 1, 2, 3, 7).

    ob = Onboarding(engine)
    ob.save_facts(student, at, programme="cse", year=2, semester=3, goals=[("goal_software_engineer", True)],
                  claims={"CSX02": "confident"}, grades=[...], hours_per_week=8)
    pick = ob.next_question(student, at)                  # None when the check is over
    ob.answer(student, pick.question_id, correct=True, at=at, time_spent_s=40)
    ob.answer(student, q, correct=False, at=at, not_covered=True)   # "I haven't covered this"
    maps = ob.skill_maps(student, at)                    # one per goal: Proven, Probably known, Ready, Locked
    ob.reveal(maps)                                       # "You're N skills from Software engineer"

Everything saved is a raw fact with its source and when we learned it; answers take the normal answer path.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from experiments.core_loop_final.planner import store
from experiments.core_loop_final.planner.diagnostic import Diagnostic, Pick, Status
from experiments.core_loop_final.planner.engine import Engine, View, utc
from experiments.core_loop_final.planner.evidence import AnswerEvent, Hint
from experiments.core_loop_final.planner.mastery import DUE, PROVEN
from experiments.core_loop_final.planner.prior import CourseGrade

PROVEN_G, KNOWN_G, READY_G, LOCKED_G = "proven", "probably_known", "ready", "locked"
GROUPS = (PROVEN_G, KNOWN_G, READY_G, LOCKED_G)


@dataclass(frozen=True)
class Entry:
    skill_id: str
    group: str
    weight: float
    view: View
    waiting_on: tuple[str, ...] = ()  # for Locked: the prerequisites not yet known


@dataclass(frozen=True)
class SkillMap:
    goal_id: str
    goal_name: str
    mapped: bool  # False: the goal has no skill map in the graph yet
    entries: tuple[Entry, ...]

    def group(self, name: str) -> tuple[Entry, ...]:
        return tuple(e for e in self.entries if e.group == name)

    @property
    def to_go(self) -> int:
        """Skills between the student and the goal: Ready plus Locked (ONBOARDING.md 7.1)."""
        return sum(e.group in (READY_G, LOCKED_G) for e in self.entries)


class Onboarding:
    def __init__(self, engine: Engine):
        self.eng = engine
        self.diag = Diagnostic(engine)
        self._ids = itertools.count()

    # -- Stage A facts (2) -----------------------------------------------------------------------------------------

    def save_facts(self, student: str, at: datetime, *, programme: str | None = None, year: int | None = None,
                   semester: int | None = None, not_passed: list[str] | None = None,
                   goals: list[tuple[str, bool]] | None = None, claims: dict[str, str] | None = None,
                   grades: list[CourseGrade] | None = None, grade_source: str = "you_said",
                   hours_per_week: float | None = None, session_minutes: float | None = None,
                   constraints: dict | None = None) -> None:
        """Save what the student told us, each fact stamped `at` with its source. Fields left None are not touched."""
        at = utc(at)
        conn = self.eng.conn
        known = set(self.eng.kg.goals())
        with conn.transaction():
            store.ensure_student(conn, student)
            if any(x is not None for x in (programme, year, semester, not_passed, hours_per_week, session_minutes,
                                           constraints)):
                store.set_profile(conn, student, at, programme, year, semester, not_passed, hours_per_week,
                                  session_minutes, constraints)
            for goal_id, leading in goals or []:
                if goal_id not in known:
                    raise KeyError(f"unknown goal {goal_id!r}; the graph has {sorted(known)}")
                store.set_goal(conn, student, goal_id, at, leading)
            for target, level in sorted((claims or {}).items()):
                store.set_claim(conn, student, target, level, at)
            if grades:
                store.set_grades(conn, student, grades, grade_source, at)

    # -- the check (3, 5) ------------------------------------------------------------------------------------------

    def semester_plan(self, student: str, at: datetime, *, placements: dict[str, int] | None = None) -> dict:
        """Generate a verified course schedule from the student's current facts."""
        from experiments.core_loop_final.planner.semester import semester_plan

        return semester_plan(self, student, at, placements=placements)

    def weekly_plan(self, student: str, at: datetime) -> dict:
        """Build and save the current study week. Identical plans share one version."""
        from experiments.core_loop_final.planner.weekly import plan_week

        return plan_week(self, student, at)

    def set_minor_academic_focus(self, student: str, at: datetime, *, enabled: bool) -> dict:
        """Save the student's answer to the academic-focus offer and rebuild their week."""
        at = utc(at)
        conn = self.eng.conn
        with conn.transaction():
            store.lock_week_student(conn, student)
            profile = store.profile_at(conn, student, at)
            options = {**profile.constraints.get("semester_plan", {}), "minor_academic_focus": enabled}
            store.set_profile(conn, student, at, constraints={**profile.constraints, "semester_plan": options})
            return self.weekly_plan(student, at)

    def weekly_answer(self, answer: AnswerEvent) -> dict:
        """Apply a graded weekly practice answer and rebuild the affected plan."""
        from experiments.core_loop_final.planner.weekly import answer_week

        return answer_week(self, answer)

    def weekly_history(self, student: str, at: datetime) -> list[dict]:
        """Read the saved versions for the calendar week containing at."""
        from experiments.core_loop_final.planner.weekly import week_start

        return store.week_history(self.eng.conn, student, week_start(at))

    def transcripts(self, student: str, at: datetime) -> dict:
        """Return separate major and minor transcript records."""
        from experiments.core_loop_final.planner.semester import transcripts

        at = utc(at)
        profile = store.profile_at(self.eng.conn, student, at)
        return transcripts(self.eng.conn, student, at, profile.programme)

    def record_repeat_result(self, student: str, at: datetime, *, course: str, term: int,
                             route: Literal["summer", "regular"], passed: bool, next_semester: int,
                             grade: float | None = None) -> dict:
        """Record a backlog result and immediately regenerate the semester plan."""
        from experiments.core_loop_final.planner.semester import record_repeat_result

        return record_repeat_result(self, student, at, course=course, term=term, route=route,
                                    passed=passed, next_semester=next_semester, grade=grade)

    def next_question(self, student: str, at: datetime) -> Pick | None:
        return self.diag.next(student, at)

    def status(self, student: str, at: datetime) -> Status:
        return self.diag.done(student, at)

    def answer(self, student: str, question_id: str, correct: bool, at: datetime, *, time_spent_s: float | None = None,
               expected_time_s: float | None = None, hints: int = 0, not_covered: bool = False,
               event_id: str | None = None, attempt: int = 1, session_id: str | None = None,
               hint_events: tuple[Hint, ...] = (), revealed_at: datetime | None = None):
        """One onboarding answer through the normal answer path, tagged `onboarding`."""
        eid = event_id or f"onb-{student}-{question_id}-{utc(at).isoformat()}"
        return self.eng.on_event(AnswerEvent(eid, student, question_id, correct and not not_covered, at, hints=hints,
                                             time_spent_s=time_spent_s, expected_time_s=expected_time_s,
                                             not_covered=not_covered, context="onboarding", attempt=attempt,
                                             session_id=session_id, hint_events=hint_events, revealed_at=revealed_at))

    # -- the first plan's input (7.1) ------------------------------------------------------------------------------

    def skill_maps(self, student: str, now: datetime) -> list[SkillMap]:
        """One map per goal (leading first). Only Engine.read is used: no planner reads raw answers."""
        now = utc(now)
        conn, kg, cfg = self.eng.conn, self.eng.kg, self.eng.cfg
        names = dict(conn.execute("SELECT id, name FROM kg_goals").fetchall())
        out = []
        for g in store.goals_at(conn, student, now):
            needs = kg.goal_needs(g.goal_id)
            if not needs:
                out.append(SkillMap(g.goal_id, names.get(g.goal_id, g.goal_id), False, ()))
                continue
            skills = sorted(set(needs) | {p for k in needs for p in kg.prereqs(k)})
            views = dict(zip(skills, self.eng.read_many(student, skills, now), strict=True))

            def proven(k: str, views=views) -> bool:
                return views[k].status in (PROVEN, DUE)

            def known(k: str, views=views) -> bool:
                return proven(k, views) or views[k].cautious >= cfg.known_cautious

            entries = []
            for k in sorted(needs):
                v = views[k]
                if proven(k):
                    group, waits = PROVEN_G, ()
                elif known(k):
                    group, waits = KNOWN_G, ()
                else:
                    waits = tuple(p for p in kg.prereqs(k) if not known(p))
                    group = LOCKED_G if waits else READY_G
                entries.append(Entry(k, group, needs[k], v, waits))
            out.append(SkillMap(g.goal_id, names.get(g.goal_id, g.goal_id), True, tuple(entries)))
        return out

    @staticmethod
    def reveal(maps: list[SkillMap]) -> list[str]:
        """The reveal's line per goal (ONBOARDING.md 7.1, ONB-10)."""
        out = []
        for m in maps:
            if not m.mapped:
                out.append(f"{m.goal_name} has no skill map yet, so we'll plan from your courses for now.")
            else:
                n = m.to_go
                out.append(f"You're {n} skill{'s' if n != 1 else ''} from {m.goal_name}.")
        return out
