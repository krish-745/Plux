"""Narrow in-memory adapters for the two existing mastery engines."""

import importlib
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import experiments

from engine.review import Review
from experiments.prototype_2.config import Config
from experiments.prototype_2.diagnostic import Diagnostic
from experiments.prototype_2.engine import Core, StudentContext
from experiments.prototype_2.evidence import AnswerEvent
from experiments.prototype_2.item_params import ItemBank, to_b
from experiments.prototype_2.mastery import PROVEN
from experiments.prototype_2.memory import Fsrs
from experiments.prototype_2.store import Facts

from .responses import MINUTES

EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)
CLAIM = {"new": "never", "beginner": "rusty", "intermediate": "rusty", "advanced": "confident"}


class LabGraph:
    """Only the pinned practice questions and skill links are visible to either engine."""

    def __init__(self, skills, items):
        self.skills = {s["skill_id"]: s for s in skills}
        self.items = {q["id"]: q for q in items}
        grouped = defaultdict(list)
        for q in sorted(items, key=lambda item: item["id"]):
            grouped[q["skill_id"]].append(q["id"])
        self.by_skill = dict(grouped)
        by_course = defaultdict(list)
        for q in self.items.values():
            by_course[q["course_id"]].append(q["id"])
        self.by_course = dict(by_course)
        self._dependents = defaultdict(list)
        for skill, row in self.skills.items():
            for prerequisite in row["prerequisites"]:
                self._dependents[prerequisite].append(skill)

    def question(self, item):
        q = self.items[item]
        return q["difficulty"], q["format"], len(q["options"] or ())

    def tags(self, item):
        return {self.items[item]["skill_id"]: 1.0}

    def skill_questions(self, skill):
        return self.by_skill[skill]

    def course_questions(self, skill):
        return self.by_course[self.skills[skill]["course_id"]]

    def courses(self, skill):
        return {self.skills[skill]["course_id"]}

    def prereqs(self, skill):
        return self.skills[skill]["prerequisites"]

    def core_courses(self):
        # Neither lab course is assumed passed. The cohort has no transcript.
        return {}

    def within(self, skill, hops, up):
        distances = {}
        queue = deque([(skill, 0)])
        while queue:
            node, depth = queue.popleft()
            if node in distances:
                continue
            distances[node] = depth
            if depth < hops:
                neighbors = self.prereqs(node) if up else self._dependents[node]
                queue.extend((p, depth + 1) for p in neighbors)
        distances.pop(skill)
        return distances


class Prototype2:
    def __init__(self, graph, profile, cfg, weights, collect_history=False):
        self.graph = graph
        self.profile = profile
        self.cfg = cfg
        bank = ItemBank(1, {}, {q: to_b(graph.question(q)[0], cfg) for q in graph.items}, lambda q: 0.0)
        self.core = Core(graph, cfg, weights, bank)
        self.fsrs = Fsrs(weights)
        self.states = {}
        self.seen = set()
        self.context = StudentContext(
            Facts(claims={c: CLAIM[r] for c, r in profile["course_self_ratings"].items()}),
            self.states.get, lambda: self.states, [],
        )
        self.picker = Diagnostic(SimpleNamespace(core=self.core, cfg=cfg, kg=graph))
        self.history = defaultdict(list) if collect_history else None

    def proven(self, skill):
        state = self.states.get(skill)
        return state is not None and state.status == PROVEN

    def due(self, skill):
        state = self.states.get(skill)
        return (state.due_at - EPOCH).days if state is not None and state.due_at else None

    def pick(self, skill, day, excluded):
        candidates = [q for q in self.graph.by_skill[skill] if q not in excluded]
        fresh = [q for q in candidates if q not in self.seen] or candidates
        if not fresh:
            return None
        state = self.states.get(skill)
        if state is None:
            state = self.core.new_state(self.profile["id"], skill, EPOCH + timedelta(days=day), self.context, self.fsrs)
        options = [(q, self.graph.items[q]["format"]) for q in fresh]
        return self.picker._best_question(self.profile["id"], state.theta, options)[0]

    def observe(self, skill, response, number):
        qid, at = response.question_id, EPOCH + timedelta(days=response.day)
        # Each offer is a new first submission. Repeat exposure stays visible to the synthetic learner.
        event = AnswerEvent(str(number), self.profile["id"], qid, response.correct, at,
                            time_spent_s=response.minutes * 60,
                            expected_time_s=MINUTES[self.graph.items[qid]["band"]] * 60)
        states, logs = self.core.apply(event, self.context, 1.0)
        self.states[skill], = states
        row, = logs
        self.seen.add(qid)
        if self.history is not None and row["fsrs_review"]:
            self.history[skill].append(Review(at, response.correct, "answer", row["fsrs_grade"], str(number)))


class IntegrationCode:
    def __init__(self, root: Path):
        # Materialize the namespace path so changes to sys.path during test collection do not drop the archive.
        experiments.__path__ = [*experiments.__path__, str(root / "experiments")]
        planner = importlib.import_module("app.planner")
        planner.__path__.insert(0, str(root / "app" / "planner"))
        module = "experiments.prototype_1_3"
        self.kt = importlib.import_module(f"{module}.kt_variants")
        self.settings = importlib.import_module(f"{module}.settings")
        self.schemas = importlib.import_module(f"{module}.schemas")
        self.micro = importlib.import_module(f"{module}.micro")
        self.normalize = importlib.import_module(f"{module}.normalizer").normalize_signal
        self.settings.use("d017")
        self.variant = self.kt.VARIANTS["V7_floor_decay"]
        self.calib = self.schemas.Calibration()


class Integration:
    def __init__(self, graph, profile, code):
        self.code = code
        self.graph = graph
        self.profile = code.schemas.StudentProfile(
            student_id=profile["id"], programme="cse", year=1, cgpa=0, cgpa_known=False, goal_id="lab40",
            self_declared_skills={
                s: {"new": 0.0, "beginner": 0.25, "intermediate": 0.55, "advanced": 0.85}[
                    profile["course_self_ratings"][row["course_id"]]]
                for s, row in graph.skills.items() if profile["course_self_ratings"][row["course_id"]] != "new"
            },
        )
        self.states = {}
        self.resources = {
            s: [SimpleNamespace(id=q, activity="quiz_item", passive=False, format=graph.items[q]["format"],
                                minutes=MINUTES[graph.items[q]["band"]], time_basis="lab_bank")
                for q in questions]
            for s, questions in graph.by_skill.items()
        }

    def proven(self, skill):
        return skill in self.states and self.states[skill].proficiency_demonstrated

    def due(self, skill):
        return self.states[skill].next_review_day if skill in self.states else None

    def _state(self, skill):
        if skill not in self.states:
            self.states[skill] = self.code.kt.init_skill(
                self.code.variant, skill, self.code.calib, self.profile,
            )
        return self.states[skill]

    def pick(self, skill, day, excluded):
        resources = [r for r in self.resources[skill] if r.id not in excluded]
        bank = SimpleNamespace(resources_for=lambda _: resources)
        bridge = self.code.micro.bridge(skill, bank, self._state(skill))
        return bridge["items"][0]["id"] if bridge["items"] else None

    def observe(self, skill, response, number):
        qid = response.question_id
        event = self.code.schemas.EvidenceEvent(
            event_id=number, student_id=self.profile.student_id, node_id=skill, item_id=qid,
            signal_type="diagnostic_quiz", raw_score=100 if response.correct else 0,
            attempts=1, timestamp_days=response.day, time_spent_mins=response.minutes,
            expected_time_mins=MINUTES[self.graph.items[qid]["band"]],
        )
        score, weight, _ = self.code.normalize(event)
        self.states[skill] = self.code.kt.update_skill(
            self.code.variant, self._state(skill), score, weight, qid, response.day, self.code.calib,
        )
