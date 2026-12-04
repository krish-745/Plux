"""A session-level learning loop over a trusted, objectively graded question bank."""

from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from graphlib import TopologicalSorter
from hashlib import sha256
from math import isfinite
from types import SimpleNamespace

from engine.fsrs import DEFAULT_WEIGHTS
from experiments.prototype_2 import belief, item_params, memory
from experiments.prototype_2.config import Config
from experiments.prototype_2.engine import Core, StudentContext
from experiments.prototype_2.evidence import AnswerEvent, Hint
from experiments.prototype_2.store import Facts

CLAIMS = {"beginner": "never", "intermediate": "rusty", "advanced": "confident"}
INTEGRATION_CLAIMS = {"beginner": 0.25, "intermediate": 0.55, "advanced": 0.85}
FORMATS = {"mcq", "msq", "numeric", "short"}
FSRS_MIN_RECALLS = 2  # At least one observed interval on the skill before using FSRS dates.
FAST_ELO_DIFFICULTY_WEIGHT = 0.65  # Conservative shrinkage for authored, uncalibrated item difficulties.
FAST_ELO_STRONG_DIFFICULTY = 6.5  # On the bank's 1–10 scale, the strong check should exceed the reference item.


@dataclass(frozen=True)
class Offer:
    skill_id: str
    question_id: str
    intent: str
    at: datetime
    expected_seconds: float
    predicted_success: float


@dataclass(frozen=True)
class Schedule:
    at: datetime
    scheduler: str


@dataclass(frozen=True)
class Observation:
    offer: Offer
    closed_at: datetime
    answers: tuple[AnswerEvent, ...]
    close_reason: str
    hints: tuple[Hint, ...]
    revealed_at: datetime | None
    weights: tuple[float, ...]
    proof_updated: bool
    proven: bool
    scheduler: str | None


class UnifiedLoop:
    """One learner's study state. The caller supplies trusted bank IDs and deterministic grades."""

    def __init__(self, graph, expected_seconds: Mapping[str, float], trusted: Collection[str], integration,
                 student_id: str, started_at: datetime, *, config: Config | None = None,
                 weights: tuple[float, ...] = DEFAULT_WEIGHTS, calibrated_b: Mapping[str, float] | None = None,
                 review: str = "fsrs"):
        if review not in {"fsrs", "ladder"} or started_at.utcoffset() is None:
            raise ValueError("use fsrs or ladder with a timezone-aware start")
        self.graph, self.expected, self.integration = graph, expected_seconds, integration
        self.student_id, self.started_at = student_id, started_at
        self.review = review
        # Integration is the only badge authority. Core still updates ability and skill memory.
        self.cfg = replace(config or Config(), proven_bar=1.0, attempt_evidence=True)
        self.fast_proof = integration.settings.ACTIVE["proof_rule"] == "trusted_fast_elo"
        self.proof_calibration = integration.calib
        if self.fast_proof:
            # Integration's sign convention is positive for easier items. Preserve measured difficulties.
            authored = {q: -FAST_ELO_DIFFICULTY_WEIGHT * item_params.to_b(row["difficulty"], self.cfg)
                        for q, row in graph.items.items()}
            self.proof_calibration = integration.calib.model_copy(
                update={"item_difficulty": {**authored, **integration.calib.item_difficulty}},
            )
        params = item_params.ItemBank(1, dict(calibrated_b or {}), {},
                                      lambda q: item_params.to_b(graph.question(q)[0], self.cfg))
        self.core = Core(graph, self.cfg, weights, params)
        self.fsrs = memory.Fsrs(weights)
        self.states, self.proof_states = {}, {}
        self.context = StudentContext(Facts(), self.states.get, lambda: self.states, [])
        self.profile = integration.schemas.StudentProfile(
            student_id=student_id, programme="unspecified", year=1, cgpa=0, cgpa_known=False, goal_id="study",
        )
        self.active_courses, self.completed, self.notebook = set(), set(), set()
        self.seen: dict[str, datetime] = {}
        self.presentations, self.memory_observations = Counter(), Counter()
        self.scheduled: dict[str, Schedule] = {}
        self.ledger: dict[str, Observation] = {}
        self._answer_ids: set[str] = set()
        self._last_closed = started_at
        self._prereqs = {s: tuple(row["prerequisites"]) for s, row in graph.skills.items()}
        if any(p not in graph.skills for prereqs in self._prereqs.values() for p in prereqs):
            raise ValueError("all prerequisites must be present in the skill graph")
        self._topo = tuple(TopologicalSorter(self._prereqs).static_order())
        self._graph_for_gates = SimpleNamespace(direct_prereqs=self._prereqs.__getitem__)
        self._order = {s: sha256(f"{student_id}/{s}".encode()).digest() for s in graph.skills}
        self._bank = {
            s: tuple(q for q in graph.by_skill.get(s, ()) if q in trusted
                     and graph.items[q]["format"] in FORMATS and not graph.items[q].get("needs_figure")
                     and (seconds := expected_seconds.get(q)) is not None and isfinite(seconds) and seconds > 0)
            for s in graph.skills
        }
        self._items = {}

    def enter(self, courses: Iterable[dict], *, completed_skills: Iterable[str] = ()) -> None:
        """Activate courses and store self-reports. Completion can trigger Integration's prerequisite check."""
        courses, completed = tuple(courses), set(completed_skills)
        if not completed <= self.graph.skills.keys():
            raise ValueError("unknown completed skill")
        unknown = {c["course_id"] for c in courses} - {s["course_id"] for s in self.graph.skills.values()}
        if unknown:
            raise ValueError(f"unknown courses: {sorted(unknown)}")
        for entry in courses:
            course, report = entry["course_id"], entry.get("self_report")
            self.active_courses.add(course)
            if report in CLAIMS:
                self.context.facts.claims[course] = CLAIMS[report]
            topics = entry.get("topic_self_reports") or {}
            for skill, data in self.graph.skills.items():
                if data["course_id"] != course:
                    continue
                level = topics.get(data.get("l2_id"))
                if level in CLAIMS:
                    self.context.facts.claims[skill] = CLAIMS[level]
                level = level if level in CLAIMS else report
                if level in INTEGRATION_CLAIMS:
                    self.profile.self_declared_skills[skill] = INTEGRATION_CLAIMS[level]
        self.completed.update(completed)
        for skill in completed & self.proof_states.keys():
            self.proof_states[skill].module_completed = True

    def proven(self, skill: str) -> bool:
        state = self.proof_states.get(skill)
        return state is not None and state.proficiency_demonstrated

    def due_at(self, skill: str) -> datetime | None:
        state = self.states.get(skill)
        if state and state.follow_up_at is not None:
            return state.follow_up_at
        scheduled = self.scheduled.get(skill)
        return scheduled.at if scheduled else None

    def _proof_state(self, skill: str):
        state = self.proof_states.get(skill)
        if state is None:
            code = self.integration
            state = code.kt.init_skill(code.variant, skill, code.calib, self.profile)
            state.module_completed = skill in self.completed
        return state

    def waiting(self) -> dict[str, list[str]]:
        """Integration's reasons for holding a dependent skill behind a completed prerequisite check."""
        if not self.completed:
            return {}
        states = {s: self._proof_state(s) for s in self._topo}
        return self.integration.micro.t3_holds(self._graph_for_gates, states, self._topo, "routine")

    def _ability_state(self, skill: str, at: datetime):
        state = self.states.get(skill)
        return state if state else self.core.new_state(self.student_id, skill, at, self.context, self.fsrs)

    def _probability(self, view, p: item_params.ItemParams) -> float:
        theta = view.theta - self.cfg.forget_theta_beta * (1 - view.recall)
        return belief.p_right(theta, p.a, p.b, p.c, view.var if self.cfg.marginalize_var else 0.0)

    def _item_parameters(self, question_id):
        if question_id not in self._items:
            params = item_params.item_params(question_id, *self.graph.question(question_id), self.cfg)
            self._items[question_id] = replace(params, b=self.core.items.b(question_id))
        return self._items[question_id]

    def predict_prob(self, question: dict, at: datetime) -> float:
        state = self._ability_state(question["skill_id"], at)
        qid = question["id"]
        if qid in self.graph.items:
            params = self._item_parameters(qid)
        else:
            params = item_params.item_params(qid, question["difficulty"], question["format"],
                                             len(question["options"] or ()), self.cfg)
        return self._probability(self.core.view(state, at, 1.0), params)

    def predict_skill_mastery(self, skill: str, at: datetime) -> float:
        return self.core.view(self._ability_state(skill, at), at, 1.0).mastery

    def needs_fresh_practice(self) -> set[str]:
        """Eligible, unproven skills to revisit after instruction or when fresh questions arrive."""
        return {
            s for s, row in self.graph.skills.items()
            if row["course_id"] in self.active_courses and not self.proven(s)
            and not any(q not in self.seen and q not in self.notebook for q in self._bank[s])
        } - self.waiting().keys()

    def _pick(self, skill: str, at: datetime, seconds: float, excluded, intent: str) -> Offer | None:
        available = [q for q in self._bank[skill] if q not in excluded and q not in self.notebook]
        pool = [q for q in available if self.expected[q] <= seconds]
        fresh = [q for q in pool if q not in self.seen]
        if fresh:
            pool = fresh
        elif intent == "review" and pool and all(q in self.seen for q in available):
            # A scheduled recall can use the least recently shown item when the bank has no new one.
            oldest = min(self.seen[q] for q in pool)
            pool = [q for q in pool if self.seen[q] == oldest]
        else:
            return None
        state = self._ability_state(skill, at)
        view = self.core.view(state, at, 1.0)
        if intent == "diagnose" and not self.cfg.claims_pull:
            course = self.graph.skills[skill]["course_id"]
            claims = self.context.facts.claims
            claim = claims.get(skill, claims.get(course))
            shift = {"never": self.cfg.claim_never_mu, "rusty": self.cfg.claim_rusty_mu,
                     "confident": self.cfg.claim_confident_mu}.get(claim, 0)
            view = replace(view, theta=view.theta + shift)
        target = 0.85 if intent in {"review", "follow_up"} else 0.75
        ranked = []
        for q in pool:
            params = self._item_parameters(q)
            # Early diagnostic aims nearer the informative middle, adjusted for chance guessing.
            desired = (1 + params.c) / 2 if intent == "diagnose" else target
            chance = self._probability(view, params)
            ranked.append((abs(chance - desired), self.expected[q], q, chance))
        nearest = min(x[0] for x in ranked)
        _, duration, qid, chance = min((x for x in ranked if x[0] <= nearest + 0.05), key=lambda x: (x[1], x[0], x[2]))
        return Offer(skill, qid, intent, at, duration, chance)

    def recommend(self, at: datetime, remaining_seconds: float, *, excluded: Collection[str] = (),
                  reviewed: Collection[str] = (), reviews_left: bool = True) -> Offer | None:
        """Select a skill and question from the current plan, within the study window."""
        eligible = {s for s, row in self.graph.skills.items()
                    if row["course_id"] in self.active_courses and s not in reviewed}
        holds = self.waiting()
        eligible.difference_update(holds)
        if reviews_left:
            due = [(when, self._order[s], s) for s in eligible if (when := self.due_at(s)) and when <= at]
            for _, _, skill in sorted(due):
                follow_up = skill in self.states and self.states[skill].follow_up_at is not None
                scheduled = self.scheduled.get(skill)
                # An assisted follow-up must not hide an already-due recall on a Proven skill.
                if scheduled and scheduled.at <= at:
                    follow_up = False
                offer = self._pick(skill, at, remaining_seconds, excluded, "follow_up" if follow_up else "review")
                if offer:
                    return offer
        practise = eligible - {s for s in eligible if self.proven(s)}
        for skill in sorted(practise, key=lambda s: (self.presentations[s], self._order[s])):
            if any(not self.presentations[p] and self._bank[p] for p in self._prereqs[skill] if p in practise):
                continue
            if skill in self.completed:
                intent = "prerequisite_check"
            else:
                intent = "practice" if skill in self.states else "diagnose"
            offer = self._pick(skill, at, remaining_seconds, excluded, intent)
            if offer:
                return offer
        return None

    def _review_schedule(self, proof, state, recalls, at):
        if self.review == "fsrs" and state.memory and recalls >= FSRS_MIN_RECALLS:
            interval = self.fsrs.interval_days(state.memory, self.cfg.desired_retention)
            return Schedule(at + timedelta(days=interval), "fsrs")
        return Schedule(self.started_at + timedelta(days=proof.next_review_day), "ladder")

    def _proof_evidence(self, offer: Offer, schedule: Schedule | None, at: datetime):
        if not self.fast_proof:
            return None
        qid = offer.question_id
        unseen = qid not in self.seen
        # A repeat can settle an actual due review. It cannot help earn a first or replacement badge.
        due_review = offer.intent == "review" and schedule is not None and schedule.at <= at
        strong = unseen and self.graph.items[qid]["difficulty"] >= FAST_ELO_STRONG_DIFFICULTY
        return self.integration.schemas.AssessmentProof(
            question_id=qid, trust="machine-checked", eligible=unseen or due_review, strong=strong, unseen=unseen,
        )

    def record(self, opportunity_id: str, offer: Offer, closed_at: datetime,
               answers: Iterable[AnswerEvent] = (), *, close_reason: str = "answered",
               hints: Iterable[Hint] = (), revealed_at: datetime | None = None) -> Observation:
        """Record raw answer evidence once, then atomically commit the derived state for this skill."""
        answers, hints = tuple(answers), tuple(hints)
        if previous := self.ledger.get(opportunity_id):
            if (previous.offer, previous.closed_at, previous.answers, previous.close_reason,
                previous.hints, previous.revealed_at) != (
                offer, closed_at, answers, close_reason, hints, revealed_at
            ):
                raise ValueError("opportunity already recorded with different content")
            return previous
        skill, qid = offer.skill_id, offer.question_id
        if (offer.at.utcoffset() is None or closed_at.utcoffset() is None
                or not self._last_closed <= offer.at <= closed_at):
            raise ValueError("opportunities must be recorded in time order")
        help_dates = [h.at for h in hints]
        if revealed_at is not None:
            help_dates.append(revealed_at)
        if any(at.utcoffset() is None or not offer.at <= at <= closed_at for at in help_dates):
            raise ValueError("help events must belong to the opportunity")
        if (qid not in self._bank.get(skill, ()) or qid in self.notebook
                or self.graph.skills[skill]["course_id"] not in self.active_courses or skill in self.waiting()):
            raise ValueError("question is unavailable for this skill")
        answer_ids = {a.event_id for a in answers}
        if len(answer_ids) != len(answers) or answer_ids & self._answer_ids:
            raise ValueError("duplicate answer event")
        last = offer.at
        for attempt, answer in enumerate(answers, 1):
            duration = answer.time_spent_s
            if (answer.question_id != qid or answer.student_id != self.student_id or answer.at.utcoffset() is None
                    or not last <= answer.at <= closed_at or answer.attempt != attempt
                    or (duration is not None and (not isfinite(duration) or duration < 0))):
                raise ValueError("answer does not match the open opportunity")
            last = answer.at

        state = self.states.get(skill)
        scored_answers = () if offer.intent == "calibration" else answers
        proof = self._proof_state(skill) if scored_answers else self.proof_states.get(skill)
        schedule = self.scheduled.get(skill)
        recalls = self.memory_observations[skill]
        accepted, proof_observed = False, False
        weights = [0.0] * len(answers) if not scored_answers else []
        for answer in scored_answers:
            reveal = answer.revealed_at
            if revealed_at is not None and (reveal is None or revealed_at < reveal):
                reveal = revealed_at
            answer = replace(answer, expected_time_s=self.expected[qid], hint_events=hints or answer.hint_events,
                             revealed_at=reveal)
            obs, = self.core.observations(answer)
            weights.append(obs.w)
            if not obs.w:
                continue
            was = state if state else self._ability_state(skill, answer.at)
            state, log = self.core.step(was, obs, answer.at, True, self.fsrs)
            recalls += log["fsrs_review"]
            if obs.memory_event:
                code = self.integration
                spent = answer.time_spent_s if answer.time_spent_s is not None else self.expected[qid]
                event = code.schemas.EvidenceEvent(
                    event_id=len(self.ledger) + 1, student_id=self.student_id, node_id=skill, item_id=qid,
                    signal_type="diagnostic_quiz", raw_score=100 if answer.correct else 0,
                    time_spent_mins=spent / 60,
                    expected_time_mins=self.expected[qid] / 60,
                    timestamp_days=(answer.at - self.started_at).total_seconds() / 86400,
                )
                y, weight, _ = code.normalize(event)
                evidence = self._proof_evidence(offer, schedule, answer.at)
                proof = code.kt.update_skill(code.variant, proof, y, weight, qid, event.timestamp_days,
                                             self.proof_calibration, proof=evidence)
                proof_observed = True
                accepted = evidence is None or evidence.eligible
                if not accepted:
                    continue
                if not proof.proficiency_demonstrated:
                    schedule = None
                elif schedule is None or (schedule.at <= answer.at and
                                          (schedule.scheduler == "ladder" or log["fsrs_review"])):
                    schedule = self._review_schedule(proof, state, recalls, answer.at)
            elif (obs.assisted_success and schedule and state.follow_up_at and
                  answer.at < schedule.at < state.follow_up_at):
                state = replace(state, follow_up_at=schedule.at)

        if state is not None:
            self.states[skill] = state
        if proof_observed:
            self.proof_states[skill] = proof
        if schedule is None:
            self.scheduled.pop(skill, None)
        else:
            self.scheduled[skill] = schedule
        row = Observation(offer, closed_at, answers, close_reason, hints, revealed_at, tuple(weights), accepted,
                          self.proven(skill), schedule.scheduler if schedule else None)
        self.ledger[opportunity_id] = row
        self._last_closed = closed_at
        self._answer_ids.update(answer_ids)
        self.seen[qid] = offer.at
        self.presentations[skill] += 1
        self.memory_observations[skill] = recalls
        return row
