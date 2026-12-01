from __future__ import annotations

import os
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from itertools import product
from statistics import fmean

BANDS = {"current": (7, 11), "wider_hard": (6, 10), "narrower_hard": (8, 12)}
LEVELS = ("beginner", "intermediate", "advanced")
PROOF_ARMS = ("b", "c", "d")
WINDOW_DAYS = 14
FALSE_PROVEN = 0.80
FALSE_ADVANCED = 0.90
TIMED_PROXY_MINUTES = 10
EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class Setting:
    bands: str
    passes: int
    hard: int
    variant: str

    @property
    def key(self):
        return f"{self.bands}/passes{self.passes}/hard{self.hard}/{self.variant}"


SETTINGS = tuple(Setting(*row) for row in product(BANDS, (1, 2, 3), (1, 2), ("03", "04e")))


@dataclass(frozen=True)
class Crossing:
    checks: int
    truth: float


def summarise(rows, threshold=None):
    rows = list(rows)
    result = dict(topics=len(rows), mean_checks=round(fmean(row.checks for row in rows), 3) if rows else None)
    if threshold is not None:
        false = sum(row.truth < threshold for row in rows)
        result.update(false=false, false_rate=false / len(rows) if rows else None)
    return result


def advanced(passes, variant, hard_needed, hard_minimum, day):
    recent = {q: (score, timed) for q, (when, score, timed) in passes.items() if day - when <= WINDOW_DAYS}
    hard = {q for q, (score, _) in recent.items() if score >= hard_minimum}
    timed = {q for q, (_, under_pressure) in recent.items() if under_pressure}
    if len(hard) < hard_needed:
        return False
    if variant == "04e":
        return bool(hard & timed)
    return any(hard - {q} for q in timed)


@lru_cache(maxsize=None)
def question_score(question):
    from experiments.prototype_1.real_run import difficulty_of

    # e12 uses hash difficulty because the graph has no rubric ratings. Score the source once across copies.
    return round(4 + 12 * (difficulty_of(question) - 0.3) / 0.4)


def coverage(kg):
    questions = defaultdict(set)
    for resource in kg.resources.values():
        if resource.activity == "quiz_item":
            questions[resource.micro].add(resource.source)

    def counts(nodes, easy, medium):
        result = dict(easy=0, medium=0, hard=0, any_question_band=0)
        for node in nodes:
            scores = [question_score(q) for q in questions[node]]
            short = (sum(s <= easy for s in scores) < 2,
                     sum(easy < s <= medium for s in scores) < 2,
                     sum(medium < s for s in scores) < 2)
            for name, blocked in zip(("easy", "medium", "hard"), short, strict=True):
                result[name] += blocked
            result["any_question_band"] += any(short)
        return {"topics": len(nodes), "not_checkable_yet": result}

    return {name: {"all_topics": counts(kg.micro, easy, medium),
                   "per_goal": {gid: counts(goal.targets, easy, medium) for gid, goal in kg.goals.items()}}
            for name, (easy, medium) in BANDS.items()}


@lru_cache(maxsize=1)
def _tag_weights(graph_ref):
    from experiments.t020.e12_proof import load_graph

    weights = defaultdict(float)
    for edge in load_graph(graph_ref)["edges"]:
        if edge["type"] == "tests":
            weights[(f"kg:{edge['from']}", edge["to"])] += edge.get("w", 1.0)
    return dict(weights)


class Prototype2:
    """Use the production prototype's pure event update on the selected leaf of each paired answer."""

    def __init__(self, kg, profile):
        from engine.fsrs import DEFAULT_WEIGHTS
        from experiments.t020.common import harness
        from experiments.prototype_2.config import Config
        from experiments.prototype_2.engine import Core
        from experiments.prototype_2.memory import Fsrs

        self.kg, self.profile = kg, profile
        self.cfg = Config()
        self.core = Core(None, self.cfg, DEFAULT_WEIGHTS, None)
        self.fsrs = Fsrs(DEFAULT_WEIGHTS)
        self.tag_weights = _tag_weights(os.environ.get("E12_GRAPH_REF"))
        self.to_elo = harness(include_hidden=False).to_elo
        self.states = {}

    def observe(self, node, resource, obs, source_event):
        from experiments.prototype_1.real_run import difficulty_of
        from experiments.prototype_2 import evidence, item_params, mastery, prior

        at = EPOCH + timedelta(days=obs.day)
        q = resource.source
        item = replace(item_params.item_params(q, None, resource.format, None, self.cfg), b=obs.b)
        state = self.states.get(node)
        if state is None:
            course_ids = self.kg.courses_teaching(node)
            grades = [prior.CourseGrade(c, self.profile["completed_courses"][c], EPOCH)
                      for c in course_ids if c in self.profile["completed_courses"]]
            prereqs = [self.states[n].theta for n in self.kg.micro[node]["requires"] if n in self.states]
            questions = {}
            for r in self.kg.resources_for(node):
                if not r.passive and (r.activity == "quiz_item" or r.source not in questions):
                    # A source that appears as both an exercise and a quiz uses its quiz copy for the reference.
                    questions[r.source] = self.to_elo(difficulty_of(r.id))
            b_ref = item_params.b_ref(list(questions.values()), [])
            ablate = os.environ.get("E12_ARMD_PRIOR")
            # Post-hoc ablations (added after the corrected arm d run): drop the grade and/or prerequisite prior.
            if ablate in ("flat", "nogrades"):
                grades = []
            if ablate in ("flat", "noprereqs"):
                prereqs = []
            start = prior.initial(b_ref, grades, prereqs, at, self.cfg)
            state = mastery.SkillState(self.profile["student_id"], node, start.theta, start.var, b_ref)
        event = evidence.AnswerEvent(str(source_event.event_id), state.student_id, q, obs.correct, at, hints=0,
                                     attempt=1 if obs.unseen else 2,
                                     time_spent_s=60 * source_event.time_spent_mins,
                                     expected_time_s=60 * source_event.expected_time_mins)
        observation, = evidence.from_answer(event, item, {node: self.tag_weights[(q, node)]}, self.cfg)
        state, _ = self.core.step(state, observation, at, True, self.fsrs)
        self.states[node] = state
        return state.status == mastery.PROVEN


class ProofDWatcher:
    def __init__(self, kg, profile):
        self.prototype2 = Prototype2(kg, profile)
        self.proof_d = {}

    def observe(self, node, resource, obs, checks, truth, fast_k, source_event):
        if node not in self.proof_d and self.prototype2.observe(node, resource, obs, source_event):
            self.proof_d[node] = Crossing(checks, truth)

    def result(self):
        return {}, self.proof_d


class SweepWatcher(ProofDWatcher):
    def __init__(self, kg, profile):
        super().__init__(kg, profile)
        self.passes = defaultdict(dict)
        self.strong = defaultdict(set)
        self.levels = {s.key: {level: {} for level in LEVELS} for s in SETTINGS}

    def observe(self, node, resource, obs, checks, truth, fast_k, source_event):
        super().observe(node, resource, obs, checks, truth, fast_k, source_event)
        crossing = Crossing(checks, truth)
        passes = self.passes[node]
        if obs.kind == "check" and obs.correct:
            passes[resource.source] = (obs.day, question_score(resource.source), resource.minutes >= TIMED_PROXY_MINUTES)
        if obs.strong:
            self.strong[node].add(resource.source)
        proven = fast_k.proven
        for setting in SETTINGS:
            levels = self.levels[setting.key]
            if len(passes) < setting.passes:
                continue
            levels["beginner"].setdefault(node, crossing)
            if not proven or len(self.strong[node]) < setting.passes:
                continue
            levels["intermediate"].setdefault(node, crossing)
            hard_cut = BANDS[setting.bands][1] + 1
            if advanced(passes, setting.variant, setting.hard, hard_cut, obs.day):
                levels["advanced"].setdefault(node, crossing)

    def result(self):
        return self.levels, self.proof_d
