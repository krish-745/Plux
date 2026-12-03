"""E3: revision inside a weekly time budget, on a prerequisite graph. Writes out/planner.json.

60 topics in syllabus order, each with 1-2 earlier prerequisites. 14 weeks of 300 minutes. New topic 45 min, a revision
check 6 min (+10 min of re-study on a fail). A new topic starts weaker when its prerequisites have faded (S0 scaled by
0.4 + 0.6 x mean true recall of them). Score = expected 4-option exam mark over all 60 topics (unlearned topics score the
guess floor), taken at the end of week 14 and again 45 days later with no study (the delayed exam is where revision pays).
"""
from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass
from pathlib import Path

from experiments.retention.memory import (GUESS, S0_DAYS, SHAPES, FSRSK, Ladder, SM2P, grow, p_correct, r_true)

OUT = Path(__file__).parent / "out"
N, WEEKS, BUDGET, LEARN, REV, RESTUDY, DELAY = 60, 14, 300, 45, 6, 10, 45
SEEDS = list(range(1, 11))


@dataclass(frozen=True)
class Policy:
    share: float = 0.2  # share of weekly minutes reserved for revision (0 = no revision at all)
    order: str = "R"  # R = lowest bucket level first, fifo = oldest due first, crit = prerequisites of the next topics first
    gate: str = "none"  # none | soft (quick check of faded prerequisites, then go on) | hard (a failed check defers the topic)
    trigger: float | None = None  # None = the scheduler's due date; else due when bucket level < trigger
    sched: str = "ladder"  # ladder | sm2 | fsrs


POLICIES = {
    "no_revision": Policy(share=0.0),
    "share10": Policy(0.1), "share20": Policy(0.2), "share30": Policy(0.3), "share40": Policy(0.4), "share60": Policy(0.6),
    "fifo20": Policy(0.2, order="fifo"),
    "crit20": Policy(0.2, order="crit"),
    "crit20_soft_gate": Policy(0.2, order="crit", gate="soft"),
    "crit20_hard_gate": Policy(0.2, order="crit", gate="hard"),
    "crit20_trig80": Policy(0.2, order="crit", trigger=0.80),
    "crit20_trig85": Policy(0.2, order="crit", trigger=0.85),
    "crit20_trig90": Policy(0.2, order="crit", trigger=0.90),
    "crit20_trig95": Policy(0.2, order="crit", trigger=0.95),
    "crit40": Policy(0.4, order="crit"),
    "crit40_trig80": Policy(0.4, order="crit", trigger=0.80),
    "crit40_trig85": Policy(0.4, order="crit", trigger=0.85),
    "crit40_trig90": Policy(0.4, order="crit", trigger=0.90),
    "crit40_trig95": Policy(0.4, order="crit", trigger=0.95),
    "crit20_sm2": Policy(0.2, order="crit", sched="sm2"),
    "crit20_fsrs": Policy(0.2, order="crit", sched="fsrs"),
}
MAKE = {"ladder": Ladder, "sm2": SM2P, "fsrs": FSRSK}


def run_semester(pol, shape, seed, speed=1.0):
    kind, spacing = SHAPES[shape]
    rng = random.Random(seed * 104729 + sum(map(ord, shape)))
    prereq = [[] if i == 0 else sorted(rng.sample(range(max(0, i - 8), i), min(i, rng.choice([1, 2])))) for i in range(N)]
    noise = [math.exp(rng.gauss(0, 0.3)) for _ in range(N)]
    stu = math.exp(rng.gauss(0, 0.4))
    S, last, sch = [0.0] * N, [0.0] * N, [None] * N
    learned = 0  # topics learned so far, in syllabus order
    rev_min = rev_n = gate_checks = 0

    def rt(i, t):
        return r_true(kind, t - last[i], S[i])

    def review(i, t):
        nonlocal rev_min, rev_n
        r = rt(i, t)
        ok = rng.random() < p_correct(r)
        S[i], last[i] = grow(S[i], r, ok, spacing), t
        sch[i].record(t, ok)
        cost = REV + (0 if ok else RESTUDY)
        rev_min += cost
        rev_n += 1
        return ok, cost

    for w in range(WEEKS):
        t, left = 7.0 * w + 3, BUDGET
        rev_left = BUDGET * pol.share
        nxt = list(range(learned, min(N, learned + 4)))
        crit = {p for j in nxt for p in prereq[j]}
        due = [i for i in range(learned)
               if (sch[i].predict(t) < pol.trigger if pol.trigger is not None else sch[i].next_day() <= t + 3)]
        if pol.order == "R":
            due.sort(key=lambda i: sch[i].predict(t))
        elif pol.order == "fifo":
            due.sort(key=lambda i: sch[i].next_day())
        else:
            due.sort(key=lambda i: (i not in crit, sch[i].predict(t)))
        for i in due:
            if rev_left < REV or left < REV:
                break
            _, c = review(i, t)
            rev_left -= c
            left -= c
        while learned < N and left >= LEARN:
            j = learned
            if pol.gate != "none":
                weak = [p for p in prereq[j] if sch[p].predict(t) < 0.85]
                failed = False
                for p in weak:
                    if left < REV + LEARN:
                        break
                    ok, c = review(p, t)
                    left -= c
                    gate_checks += 1
                    failed |= not ok
                if pol.gate == "hard" and failed:
                    break  # defer the topic until next week
                if left < LEARN:
                    break
            rm = sum(rt(p, t) for p in prereq[j]) / len(prereq[j]) if prereq[j] else 1.0
            S[j], last[j] = S0_DAYS * speed * stu * noise[j] * (0.4 + 0.6 * rm), t
            sch[j] = MAKE[pol.sched]()
            sch[j].start(t)
            learned += 1
            left -= LEARN

        if pol.share > 0:  # syllabus done early: spare minutes go to revision, not to waste
            for i in due:
                if left < REV:
                    break
                if last[i] < t:  # not already reviewed this week
                    _, c = review(i, t)
                    left -= c

    def exam(t):
        return sum(p_correct(rt(i, t)) if i < learned else GUESS for i in range(N)) / N

    t_end = 7.0 * WEEKS
    return {"exam_end": exam(t_end), "exam_delayed": exam(t_end + DELAY), "learned": learned,
            "rev_min": rev_min, "rev_n": rev_n, "gate_checks": gate_checks}


def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    for shape in SHAPES:
        for speed in (0.5, 1.0, 2.0):
            for name, pol in POLICIES.items():
                for seed in SEEDS:
                    rows.append({"shape": shape, "speed": speed, "policy": name, "seed": seed,
                                 **run_semester(pol, shape, seed, speed)})
    (OUT / "planner.json").write_text(json.dumps(rows))
    print("wrote", len(rows))


if __name__ == "__main__":
    main()
