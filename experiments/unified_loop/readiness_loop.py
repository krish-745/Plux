"""Cold LKT with a per-skill handoff to IRT when evidence and item supply are ready."""

from collections import Counter, defaultdict
from dataclasses import replace
from datetime import timedelta

from experiments.prototype_2 import item_params
from experiments.prototype_2.engine import Core
from experiments.unified_loop.diagnostic_models import Counts
from experiments.unified_loop.pipeline import Offer
from experiments.unified_loop.simulate import SimulatedLoop

RELEASE_DAY = 7
MIN_CLEAN_CALIBRATED = 4
MIN_FRESH_CALIBRATED = 3
MAX_ABILITY_VARIANCE = 0.40


class StagedLoop(SimulatedLoop):
    """Adopt a versioned item snapshot and rebuild ability without replaying side effects."""

    def __init__(self, *args, snapshot, **kwargs):
        super().__init__(*args, **kwargs)
        self.core.items.on_missing = lambda _q: 0.0
        bank = item_params.ItemBank(2, snapshot, {}, lambda _q: 0.0)
        self._warm_core = Core(self.graph, self.cfg, self.core.weights, bank)
        self._release_at = self.started_at + timedelta(days=RELEASE_DAY)
        self._history = defaultdict(list)
        self._initial = {}
        self._audit = Counter()

    @property
    def calibrated(self):
        return self.core is self._warm_core

    def _adopt(self, at):
        if not self.calibrated and at >= self._release_at:
            self.core = self._warm_core
            self._items.clear()
            self._audit["published_snapshots"] += 1

    def _rebuild(self, skill):
        if not self.calibrated or skill not in self._initial:
            return
        prior = self._initial.pop(skill)
        history = self._history.pop(skill, ())
        current = self.states.get(skill)
        if current is None:
            return
        b_ref = self.core.b_ref(skill)
        state = replace(prior, theta=prior.theta - prior.b_ref + b_ref, b_ref=b_ref)
        for at, observation in history:
            b = self.core.items.b(observation.question_id)
            state, _ = self.core.step(state, replace(observation, b=b), at, True, self.fsrs)
        self.states[skill] = replace(current, theta=state.theta, var=state.var, b_ref=b_ref)
        self._audit["reestimated_skills"] += 1
        self._audit["reestimated_answers"] += len(history)

    def _ability_state(self, skill, at):
        self._rebuild(skill)
        return super()._ability_state(skill, at)

    def _question_params(self, question):
        qid = question["id"]
        if qid in self.graph.items:
            return self._item_parameters(qid)
        params = item_params.item_params(qid, question["difficulty"], question["format"],
                                       len(question["options"] or ()), self.cfg)
        return replace(params, b=self.core.items.b(qid))

    def recommend(self, at, remaining_seconds, **kwargs):
        self._adopt(at)
        return super().recommend(at, remaining_seconds, **kwargs)

    def predict_prob(self, question, at):
        state = self._ability_state(question["skill_id"], at)
        return self._probability(self.core.view(state, at, 1.0), self._question_params(question))

    def _observations(self, row):
        for answer, weight in zip(row.answers, row.weights, strict=True):
            if not weight:
                continue
            reveals = [at for at in (row.revealed_at, answer.revealed_at) if at is not None]
            actual = replace(answer, expected_time_s=row.offer.expected_seconds,
                             hint_events=row.hints or answer.hint_events,
                             revealed_at=min(reveals, default=None))
            observation, = self.core.observations(actual)
            yield answer.at, observation

    def record(self, opportunity_id, offer, closed_at, answers=(), **kwargs):
        if opportunity_id in self.ledger:
            return super().record(opportunity_id, offer, closed_at, answers, **kwargs)
        self._adopt(offer.at)
        skill = offer.skill_id
        before = self._ability_state(skill, offer.at)
        row = super().record(opportunity_id, offer, closed_at, answers, **kwargs)
        if not self.calibrated and any(row.weights):
            self._initial.setdefault(skill, before)
            self._history[skill].extend(self._observations(row))
        return row


def ready_for_irt(available, clean, filtered_variance, snapshot):
    return (
        filtered_variance <= MAX_ABILITY_VARIANCE
        and sum(q in snapshot for q in clean) >= MIN_CLEAN_CALIBRATED
        and sum(q in snapshot for q in available) >= MIN_FRESH_CALIBRATED
    )


class ReadinessLoop(StagedLoop):
    """Keep LKT on unfamiliar items and promote eligible skills to calibrated IRT."""

    def __init__(self, *args, fitted, handoff="precision", **kwargs):
        super().__init__(*args, **kwargs)
        self._coefficients = fitted
        self._handoff = handoff
        self._counts = {}
        self._clean = defaultdict(set)
        self._switched = set()
        self._routes = {}
        self._after_switch = Counter()
        self.forecasts = defaultdict(Counter)

    def _lkt(self, skill):
        model = self._counts.get(skill)
        version = "calibrated" if self.calibrated else "neutral"
        if model is None:
            model = Counts(self._coefficients[version], recent=True)
            self._counts[skill] = model
        else:
            model.coefficients = self._coefficients[version]
        return model

    def _pick(self, skill, at, seconds, excluded, intent):
        candidates = [q for q in self._bank[skill] if q not in self.notebook and q not in excluded]
        affordable = [q for q in candidates if self.expected[q] <= seconds]
        available = [q for q in affordable if q not in self.seen]
        review = intent in {"review", "follow_up"}
        if not available and intent == "review" and affordable and all(q in self.seen for q in candidates):
            oldest = min(self.seen[q] for q in affordable)
            available = [q for q in affordable if self.seen[q] == oldest]
        if not available:
            return None
        params = {q: self._item_parameters(q) for q in available}
        warm = self.core.items.calibrated
        state = self._ability_state(skill, at)
        view = self.core.view(state, at, 1.0)
        variance = view.var if self._handoff == "precision" else 0.0
        switching = (self._handoff != "off" and not review and skill not in self._switched and self.calibrated
                     and ready_for_irt(available, self._clean[skill], variance, warm))
        eligible = [q for q in available if q in warm]
        use_irt = bool(eligible) and (switching or skill in self._switched)
        pool = eligible if use_irt else available
        model = self._lkt(skill)
        predict = (lambda q: self._probability(view, params[q])) if use_irt else (lambda q: model.predict(params[q]))
        target = {q: (1.0 + params[q].c) / 2.0 if intent == "diagnose" else 0.85 if review else 0.75 for q in pool}
        chances = {q: predict(q) for q in pool}
        nearest = min(abs(chances[q] - target[q]) for q in pool)
        q = min((q for q in pool if abs(chances[q] - target[q]) <= nearest + 0.05),
                key=lambda q: (self.expected[q], abs(chances[q] - target[q]), q))
        offer = Offer(skill, q, intent, at, self.expected[q], chances[q])
        phase = "irt" if use_irt else "warm_lkt" if self.calibrated else "cold_lkt"
        self._routes[offer] = (phase, switching, model.predict(params[q]), self._probability(view, params[q]))
        return offer

    def predict_prob(self, question, at):
        q = question["id"]
        skill = question["skill_id"]
        if skill in self._switched and q in self.core.items.calibrated:
            return super().predict_prob(question, at)
        return self._lkt(skill).predict(self._question_params(question))

    def record(self, opportunity_id, offer, closed_at, answers=(), **kwargs):
        if opportunity_id in self.ledger:
            return super().record(opportunity_id, offer, closed_at, answers, **kwargs)
        row = super().record(opportunity_id, offer, closed_at, answers, **kwargs)
        route = self._routes.pop(offer, None)
        skill = offer.skill_id
        if route:
            phase, switching, lkt, irt = route
            self._audit[phase + "_offers"] += 1
            if switching:
                self._switched.add(skill)
                clean = self._clean[skill]
                self._audit["switched_skills"] += 1
                self._audit["clean_at_switch_total"] += sum(q in self.core.items.calibrated for q in clean)
                self._audit["days_at_switch_total"] += (offer.at - self.started_at).total_seconds() / 86400
        for _, observation in self._observations(row):
            if not observation.memory_event or row.answers[0].not_covered:
                continue
            q = observation.question_id
            self._clean[skill].add(q)
            self._lkt(skill).observe(self._item_parameters(q), observation.y > 0.5, observation.w)
            if route and offer.intent in {"practice", "diagnose", "prerequisite_check"}:
                if phase == "irt":
                    self._after_switch[skill] += 1
                    position = self._after_switch[skill]
                    phase = "irt_1" if position == 1 else "irt_2_4" if position <= 4 else "irt_5_plus"
                self.forecasts[phase].update(n=1, lkt=(lkt-observation.y)**2, irt=(irt-observation.y)**2)
        # Pending offers can be discarded when a lesson or a window end takes precedence.
        self._routes.clear()
        return row
