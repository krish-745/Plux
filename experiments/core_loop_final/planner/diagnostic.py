"""The onboarding diagnostic: which question next, and when to stop (ONBOARDING.md 5).

    d = Diagnostic(engine)
    pick = d.next(student, now)          # a Pick, or None when the check is over
    d.status(student, now)               # questions asked, seconds used, done and why

The next question goes to the goal skill with the largest goal-weighted fog, at the question with the most information
at the student's current ability: quick formats only, at most `diag_per_area` questions per area (a course), within the
question and time caps. Same student, same answers, same questions: every tie is broken by a fixed hash. No graph model,
no LLM. Answers go through Engine.on_event with context "onboarding" (onboarding.py does that).
"""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass
from datetime import datetime

from experiments.core_loop_final.planner import belief, item_params, store
from experiments.core_loop_final.planner.engine import Engine, utc

PROGRAMME = "programme"  # the pool's goal id when no goal has a skill map


@dataclass(frozen=True)
class Pick:
    skill_id: str
    question_id: str
    format: str
    goal_id: str
    reason: str  # why this skill and this question, for the explanation step


@dataclass(frozen=True)
class Status:
    asked: int
    seconds: float
    done: bool
    why: str | None  # cap | time | clear | empty | None while running


def tiebreak(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


class Diagnostic:
    def __init__(self, engine: Engine, max_questions: int | None = None):
        self.eng = engine
        self.cfg = engine.cfg
        self.kg = engine.kg
        self.formats = tuple(f.strip() for f in self.cfg.diag_formats.split(",") if f.strip())
        self.max_questions = max_questions if max_questions is not None else self.cfg.diag_max_questions

    # -- the pool (5.1) --------------------------------------------------------------------------------------------

    def _askable(self, skill: str) -> bool:
        return bool(self.kg.quick_questions(skill, self.formats))

    def goal_pool(self, goal_id: str) -> dict[str, float]:
        """The goal's target skills plus their prerequisites up to diag_prereq_hops, with goal weights (a prerequisite
        gets diag_prereq_weight per hop times its dependent's weight; the larger path wins). Askable skills only."""
        needs = self.kg.goal_needs(goal_id)
        pool = dict(needs)
        for k, w in sorted(needs.items()):
            for p, h in self.kg.within(k, self.cfg.diag_prereq_hops, up=True).items():
                pool[p] = max(pool.get(p, 0.0), w * self.cfg.diag_prereq_weight ** h)
        return {k: w for k, w in sorted(pool.items()) if self._askable(k)}

    def programme_pool(self, facts: store.Facts) -> dict[str, float]:
        """No goal with a skill map: the skills of the current and next semester's compulsory courses."""
        prof = facts.profile
        if not (prof.programme and prof.semester):
            return {}
        sems = {prof.semester, prof.semester + 1}
        out: dict[str, float] = {}
        for c, (sem, progs) in sorted(self.kg.core_courses().items()):
            if sem in sems and prof.programme in progs:
                for k in self.kg.course_skills(c):
                    if self._askable(k):
                        out[k] = 1.0
        return out

    def pools(self, facts: store.Facts) -> list[tuple[str, dict[str, float]]]:
        """[(goal, pool)], the leading goal first; goals take turns question by question."""
        out = [(g.goal_id, p) for g in facts.goals if (p := self.goal_pool(g.goal_id))]
        if not out:
            p = self.programme_pool(facts)
            out = [(PROGRAMME, p)] if p else []
        return out

    # -- where the check stands (5.3) ------------------------------------------------------------------------------

    def _asked(self, student: str) -> tuple[list[str], float]:
        """Onboarding questions in the order asked, and seconds used."""
        seen, order, secs = set(), [], 0.0
        for _skill, q, *_rest, t in store.onboarding_answers(self.eng.conn, student):
            if q in seen:
                continue
            seen.add(q)
            order.append(q)
            secs += float(t or 0.0)
        return order, secs

    def status(self, student: str, now: datetime) -> Status:
        asked, secs = self._asked(student)
        why = self._stop(asked, secs)
        return Status(len(asked), secs, why is not None, why)

    def _stop(self, asked: list[str], secs: float) -> str | None:
        if len(asked) >= self.max_questions:
            return "cap"
        if secs >= self.cfg.diag_max_seconds:
            return "time"
        return None

    # -- the pick (5.2) --------------------------------------------------------------------------------------------

    def next(self, student: str, now: datetime) -> Pick | None:
        now = utc(now)
        asked, secs = self._asked(student)
        if self._stop(asked, secs):
            return None
        facts = store.facts_at(self.eng.conn, student, now)
        pools = self.pools(facts)
        if not pools:
            return None
        used = store.asked_questions(self.eng.conn, student)
        per_area = Counter()
        for q in asked:
            for a in {self.kg.area(k) for k in self.kg.tags(q)}:
                per_area[a] += 1
        claimed = set(facts.claims)
        start = len(asked) % len(pools)
        for i in range(len(pools)):
            goal_id, pool = pools[(start + i) % len(pools)]
            pick = self._pick(student, now, goal_id, pool, used, per_area, claimed)
            if pick is not None:
                return pick
        return None

    def done(self, student: str, now: datetime) -> Status:
        """The status, with "clear" (every pool skill under the fog bar) or "empty" (nothing left to ask) once next()
        has nothing to give."""
        st = self.status(student, now)
        if st.done:
            return st
        if self.next(student, now) is not None:
            return st
        facts = store.facts_at(self.eng.conn, student, utc(now))
        pools = self.pools(facts)
        skills = sorted({k for _, p in pools for k in p})
        clear = skills and all(v.var < self.cfg.diag_stop_var for v in self.eng.read_many(student, skills, now))
        return Status(st.asked, st.seconds, True, "clear" if clear else "empty")

    def _pick(self, student, now, goal_id, pool, used, per_area, claimed) -> Pick | None:
        skills = sorted(pool)
        views = dict(zip(skills, self.eng.read_many(student, skills, now), strict=True))
        cands = []
        for k in skills:
            v = views[k]
            if v.var < self.cfg.diag_stop_var:
                continue
            if per_area[self.kg.area(k)] >= self.cfg.diag_per_area:
                continue
            qs = [(q, f) for q, f in self.kg.quick_questions(k, self.formats) if q not in used]
            if not qs:
                continue
            is_claimed = k in claimed or bool(self.kg.courses(k) & claimed)
            cands.append((-pool[k] * v.var, not is_claimed, tiebreak(student, k), k, v, qs))
        if not cands:
            return None
        _, _, _, k, v, qs = min(cands)
        q, fmt = self._best_question(student, v.theta, qs)
        return Pick(k, q, fmt, goal_id, f"goal weight {pool[k]:.2f}, fog {v.var:.2f}")

    def _best_question(self, student: str, theta: float, qs: list[tuple[str, str]]) -> tuple[str, str]:
        """The most information at theta (3PL Fisher information), ties by a hash of (student, question)."""
        best = None
        for q, fmt in qs:
            diff, f, n_opt = self.kg.question(q)
            item = item_params.item_params(q, diff, f, n_opt, self.cfg)
            b = self.eng.core.items.b(q)
            _, info = belief.grad_info(theta, 1.0, 1.0, item.a, b, item.c)
            key = (-round(info, 12), tiebreak(student, q))
            if best is None or key < best[0]:
                best = (key, q, fmt)
        return best[1], best[2]
