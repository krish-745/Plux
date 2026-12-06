"""p1.1 D1: simulated students who behave. One persona, one seed, one student copy: same inputs, same run.

A SimStudent holds the simulator's own truth: a latent ability per topic (generated here from the profile, the persona
and the seed; the eval students' hidden truth is never read), a learning gain per practised question and forgetting
while away. Each day it decides whether to study, opens the planned blocks in plan order, answers the plan's real
questions through the engine's normal path (World.submit_block, so evidence, beliefs, proofs and re-plans happen as for
a real student) and writes the matching behaviour events at the simulated time. Whether an answer is right comes only
from the latent ability, never from the engine's beliefs.

Nothing here edits another module. It calls World.submit_block / set_clock / latest / states and behaviour.record.
"""

from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field

from prototype.api import behaviour, db, kg_read, views
from prototype.api.engine import ACTIVITY_SIGNAL, World

TAG = "Simulated"
GUESS = 0.25  # chance of a right answer on a pure guess (mostly multiple choice)
MAX_BLOCKS_DAY = 5
STEEP = 7.0  # how sharply right-ness follows ability minus difficulty


@dataclass(frozen=True)
class Persona:
    key: str
    name: str
    plain: str  # one line for the console
    kind: str  # schedule: daily | burst | away | slow
    study_p: float  # chance she studies on a day she is around
    budget: float  # share of an even day's minutes (weekly hours / 7) she does when she studies
    gain: float  # learning per practised question, as a share of what is left to learn
    forget_days: float  # what she learned fades with this time constant while away
    secs: float  # median seconds per answer
    hint_rate: float
    dont_know_rate: float
    hour: float  # usual hour of day
    shift: float  # ability shift against the profile-based mean
    mix: float = 1.0  # 1 = answers from what she knows; lower = part guessing
    claims: str = "honest"  # honest | over


PERSONAS: dict[str, Persona] = {p.key: p for p in [
    Persona("steady", "Steady", "Studies most days, a normal amount, answers at a normal pace.",
            "daily", 0.85, 1.0, 0.030, 40, 45, 0.05, 0.03, 19.0, 0.0),
    Persona("crammer", "Crammer", "Nothing for days, then a long burst the day before it matters.",
            "burst", 0.9, 4.0, 0.030, 12, 40, 0.05, 0.03, 23.0, 0.0),
    Persona("struggling", "Struggling", "Studies often, but most answers are hard going and she asks for hints.",
            "daily", 0.6, 0.8, 0.012, 18, 75, 0.40, 0.20, 21.0, -0.22),
    Persona("away", "Away then back", "Studies for a week, disappears for two, then comes back.",
            "away", 0.85, 1.0, 0.030, 25, 45, 0.05, 0.03, 18.0, 0.0),
    Persona("overclaimer", "Overclaimer", "Says she knows topics she doesn't. Her claims are high, her answers aren't.",
            "daily", 0.7, 1.0, 0.020, 25, 40, 0.10, 0.05, 20.0, -0.08, 1.0, "over"),
    Persona("fast_guesser", "Fast guesser", "Answers in a couple of seconds, mostly guessing, almost never asks for a hint.",
            "daily", 0.8, 1.0, 0.010, 25, 3, 0.0, 0.0, 22.0, 0.0, 0.3),
    Persona("strong", "Strong and honest", "Studies nearly every day, knows more than most, claims only what she has.",
            "daily", 0.92, 1.2, 0.045, 60, 35, 0.02, 0.01, 17.0, 0.25),
    Persona("slow", "Studies slowly", "Takes her time on every answer, so a week holds fewer questions.",
            "slow", 0.85, 1.0, 0.030, 40, 130, 0.15, 0.05, 19.0, -0.05),
]}
AWAY_FROM, AWAY_UNTIL = 7, 21  # the "away" persona's gap, in days from the start


def persona_for(profile, sid: str, seed: int) -> str:
    """"As profile": one persona per student by a plain code rule (no hidden data)."""
    h = int(hashlib.sha256(f"{sid}:{seed}".encode()).hexdigest(), 16)
    claims = len(profile.self_declared_skills)
    cg = profile.cgpa if profile.cgpa_known else 6.5
    if claims >= 8 and cg < 7.5:
        return "overclaimer"
    if cg >= 8.5:
        return "strong"
    if 0 < cg < 6.0:
        return "struggling"
    if profile.weekly_hours_available < 4:
        return "crammer"
    return ("steady", "away", "fast_guesser", "slow")[h % 4]


def _u(*parts) -> float:
    """A deterministic number in [0, 1) from the parts."""
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16) / 16 ** 12


def _clamp(x: float, lo: float = 0.02, hi: float = 0.98) -> float:
    return max(lo, min(hi, x))


def initial_abilities(profile, topics: list[str], persona: Persona, seed: int, sid: str) -> tuple[dict, dict]:
    """(latent ability per topic, the claims that go on the copy's profile). The simulator's own truth."""
    cg = profile.cgpa / 10.0 if profile.cgpa_known and profile.cgpa > 0 else 0.6
    mu = 0.28 + 0.34 * cg + persona.shift
    claims = dict(profile.self_declared_skills)
    if persona.claims == "over":
        rng = random.Random(f"{sid}-{seed}-claims")
        pool = [t for t in topics if t not in claims]
        for t in rng.sample(pool, min(10, len(pool))):
            claims[t] = 0.85
    ab: dict[str, float] = {}
    for t in topics:
        noise = (_u(seed, sid, t, "ab") - 0.5) * 0.30
        if t in claims and persona.claims == "over":
            ab[t] = _clamp(0.12 + (_u(seed, sid, t, "lo")) * 0.20)  # claims high, knows little
        elif t in claims:
            ab[t] = _clamp(claims[t] + (_u(seed, sid, t, "hi") - 0.5) * 0.10 + persona.shift * 0.3)  # honest
        else:
            ab[t] = _clamp(mu + noise)
    return ab, claims


@dataclass
class SimStudent:
    sid: str  # the copy's id
    persona: Persona
    seed: int
    anchor: dict[str, float]  # what she knew at the start (the latent truth)
    learned: dict[str, float] = field(default_factory=dict)  # what practice added; it fades while away
    last: dict[str, float] = field(default_factory=dict)  # day a topic was last practised
    opened: set = field(default_factory=set)  # (week, topic) non-assessed items already counted
    start: float = 0.0

    def ability(self, topic: str) -> float:
        return _clamp(self.anchor.get(topic, 0.4) + self.learned.get(topic, 0.0))

    def forget(self, day: float) -> None:
        """Forgetting: the part she learned fades with the days since she last practised the topic."""
        for t, last in self.last.items():
            gap = day - last
            if gap > 0 and self.learned.get(t, 0) > 0:
                self.learned[t] *= math.exp(-gap / self.persona.forget_days)
                self.last[t] = day

    def studies_today(self, d: int, rng: random.Random) -> bool:
        p, k = self.persona, self.persona.kind
        if k == "burst":
            return d % 10 in (8, 9) and rng.random() < p.study_p
        if k == "away":
            return (d < AWAY_FROM or d >= AWAY_UNTIL) and rng.random() < p.study_p
        return rng.random() < p.study_p

    def p_right(self, topic: str, item_id: str) -> float:
        a = self.ability(topic)
        pub = kg_read.item_public(item_id)
        diff = pub["difficulty"] if pub else None
        if diff is None:
            know = a  # no difficulty on record: ability alone
        else:
            dn = 0.2 + 0.6 * (min(max(float(diff), 1.0), 10.0) - 1.0) / 9.0
            know = 1.0 / (1.0 + math.exp(-STEEP * (a - dn)))
        p = GUESS + (1 - GUESS) * know
        return self.persona.mix * p + (1 - self.persona.mix) * 0.3

    def practise(self, topic: str, day: float, hints: int) -> None:
        a = self.ability(topic)
        self.learned[topic] = self.learned.get(topic, 0.0) + self.persona.gain * (1 - a) * (1 + 0.3 * min(hints, 2))
        self.last[topic] = day


def _proven(w: World, sid: str) -> set[str]:
    return {t for t, s in w.store.states(sid).items() if s.proficiency_demonstrated}


def study_day(w: World, sim: SimStudent, d: int, rng: random.Random) -> dict:
    """One simulated day on the copy. Returns what happened: answers, right, minutes, whether she studied."""
    sid, p = sim.sid, sim.persona
    day0 = sim.start + d
    sim.forget(day0)
    out = {"studied": False, "answers": 0, "right": 0, "minutes": 0.0}
    if not sim.studies_today(d, rng):
        with w.lock:
            w.set_clock(sid, max(w.clock(sid), day0 + 1.0))
        return out
    hours = w.profile(sid).weekly_hours_available
    budget = hours * 60.0 / 7.0 * p.budget * (0.6 + 0.8 * rng.random())
    from prototype.api import calendar_student
    with w.lock:
        w.set_clock(sid, max(w.clock(sid), day0))
        context = calendar_student.week(w, sid)
    targets = calendar_student.day_budgets(context, int(hours * 60))
    target = next((day["minutes"] for day in targets if day["on"] == context["today"]), 0)
    today = next((day for day in context["days"] if day["on"] == context["today"]), {})
    holiday = today.get("holiday")
    if holiday and not context["study_holidays"]:
        target = 0
    if target <= 0:
        with w.lock:
            w.set_clock(sid, max(w.clock(sid), day0 + 1.0))
        return out
    budget = min(max(budget, 10.0), target)
    session = f"sim-{sid}-{d}"[:64]
    spent = 0.0
    with w.lock:
        w.set_clock(sid, day0 + min(0.99, max(0.0, (p.hour + rng.uniform(-1.5, 1.5)) / 24.0)))
        behaviour.record(sid, "session_started", session, planned_minutes=round(budget, 1))
        skipped: set[str] = set()
        for _ in range(MAX_BLOCKS_DAY):  # blocks opened in a day (each one re-plans, which is what costs time)
            _, plan = w.latest(sid)
            done = views.answered_this_week(w, sid)
            pick = None
            blocks, _ = w.calendar_blocks(sid, w.week_of(sid, plan))
            for b in blocks:
                todo = [it for it in b["items"] if it["activity"] in ACTIVITY_SIGNAL
                        and not views.is_done(it["id"], done) and it["id"] not in skipped]
                if todo:
                    pick = (b, todo)
                    break
            if pick is None or spent >= budget:
                break
            b, todo = pick
            topic = b["micro"]
            week = views.week_start(w.clock(sid))
            if (week, topic) not in sim.opened:  # the reading and watching in the block, counted once
                sim.opened.add((week, topic))
                spent += sum(i["minutes"] for i in b["items"] if i["activity"] not in ACTIVITY_SIGNAL)
            graded, seen_q = [], set()
            for it in todo:
                if spent >= budget:
                    break
                qid = kg_read.question_id(it["id"])
                pub = kg_read.item_public(it["id"])
                if qid in seen_q or not (pub and pub["gradable"]):
                    skipped.add(it["id"])
                    continue
                seen_q.add(qid)
                pr = sim.p_right(topic, it["id"])
                dont_know = pr < 0.4 and rng.random() < p.dont_know_rate
                correct = (not dont_know) and rng.random() < pr
                hints = (1 + int(rng.random() < 0.4)) if (pr < 0.6 and rng.random() < p.hint_rate) else 0
                secs = max(1.0, p.secs * math.exp(rng.gauss(0, 0.35)) * (1.0 + 0.4 * hints)
                           * (1.0 + 0.5 * (1 - pr)) * (0.3 if dont_know else 1.0))
                behaviour.record(sid, "answer_given", session, item=it["id"], correct=correct, seconds=round(secs, 1),
                                 attempts=1 + hints, hints=hints, dont_know=dont_know, shown=False)
                graded.append({"item": it, "correct": correct, "attempts": 1 + hints, "minutes": round(secs / 60.0, 2)})
                spent += secs / 60.0
                sim.practise(topic, day0, hints)
            if not graded:
                continue
            w.submit_block(sid, topic, graded, source="simulator")
            out["answers"] += len(graded)
            out["right"] += sum(1 for g in graded if g["correct"])
        behaviour.record(sid, "session_ended", session, planned_minutes=round(budget, 1), minutes=round(spent, 1))
        with db.cursor() as cur:
            cur.execute("INSERT INTO p1_sessions (id, student_id, planned_minutes) VALUES (%s,%s,%s) "
                        "ON CONFLICT (id) DO NOTHING", (session, sid, round(budget, 1)))
        w.set_clock(sid, max(w.clock(sid), day0 + 1.0))
    out["studied"] = True
    out["minutes"] = round(spent, 1)
    return out
