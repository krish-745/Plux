"""E6: does pooled FSRS-6, a per-student scale and graph features beat the ladder's bucket level, and how many answers does it take?

Uses the engine's own modules (engine/fsrs.py, engine/personal.py) on simulated students whose hidden memory differs by
student (speed) and by topic (a difficulty feature and a faded-prerequisite feature, both visible to the app). Reviews are
driven by the ladder, as in the live app. Score: log loss of predicted recall on test students' answers after day 60,
against what they answered. Run with the project venv: `.venv/bin/python -m experiments.retention.e6_personal`.
"""
from __future__ import annotations

import json
import math
import random
import statistics as st
from datetime import datetime, timedelta
from pathlib import Path

from engine.fsrs import FsrsScheduler, adopt_if_better, fit_pooled, log_loss, p_correct
from engine.personal import fit_topic_coeffs, student_scale
from engine.review import LADDER, Review
from experiments.retention.memory import S0_DAYS, SHAPES, grow, r_true

T0 = datetime(2026, 1, 1, 9, 0)
CUT = T0 + timedelta(days=60)
OUT = Path(__file__).parent / "out"


def make_students(n, seed, shape="power_spacing", days=120, n_topics=8, diff_effect=1.2, fade_effect=0.7):
    """[(student_id, [(difficulty, prereq_fading, history)])] with ladder-driven reviews."""
    kind, spacing = SHAPES[shape]
    rng, out = random.Random(seed), []
    for sid in range(n):
        speed = math.exp(rng.gauss(0, 0.4))
        cards = []
        for _ in range(n_topics):
            diff, fade = rng.random(), rng.random()
            s = S0_DAYS * speed * math.exp(-diff_effect * diff - fade_effect * fade) * math.exp(rng.gauss(0, 0.2))
            h, last = [Review(T0, True, "check", 3, "a")], 0.0
            while True:
                due = LADDER.due(h)
                # students are not on time: they review at the ladder gap times a lognormal factor (at least a day)
                gap = max(1.0, (due - h[-1].at).days * math.exp(rng.gauss(0, 0.6)))
                due = h[-1].at + timedelta(days=gap)
                day = (due - T0).total_seconds() / 86400
                if day > days:
                    break
                r = r_true(kind, day - last, s)
                ok = rng.random() < p_correct(r)
                s, last = grow(s, r, ok, spacing), day
                h.append(Review(due, ok, "review", 3 if ok else 1, f"r{len(h)}"))
            cards.append((diff, fade, h))
        out.append((sid, cards))
    return out


def ladder_loss(histories, since):
    tot = n = 0.0
    for h in histories:
        for i in range(1, len(h)):
            if h[i].at < since or h[i].at.date() == h[i - 1].at.date():
                continue
            p = min(max(p_correct(LADDER.level(h[:i], h[i].at)), 1e-4), 1 - 1e-4)
            tot += -math.log(p if h[i].passed else 1 - p)
            n += 1
    return tot / n


def constant_loss(histories, since):
    """The best single guess for every answer: the pass rate, ignoring everything else. A model that cannot beat this
    has learned nothing about timing."""
    ok = n = 0
    for h in histories:
        for i in range(1, len(h)):
            if h[i].at >= since and h[i].at.date() != h[i - 1].at.date():
                ok, n = ok + h[i].passed, n + 1
    p = ok / n
    return -(p * math.log(p) + (1 - p) * math.log(1 - p))


def run(seed, n_train, train_pool, test):
    train = train_pool[:n_train]
    hs = [h for _, cards in train for _, _, h in cards]
    answers = sum(len(h) - 1 for h in hs)
    fit = fit_pooled(hs)
    w = fit["weights"]
    items = [(d, f, h) for _, cards in train for d, f, h in cards]
    coeffs = fit_topic_coeffs(items, w)
    test_h = [h for _, cards in test for _, _, h in cards]
    res = {"train_answers": answers, "edge": len(fit["edge"]), "coeffs": [coeffs.difficulty, coeffs.prereq_fading],
           "constant": constant_loss(test_h, CUT), "ladder": ladder_loss(test_h, CUT), "fsrs_default": log_loss(test_h, FsrsScheduler, since=CUT),
           "pooled": log_loss(test_h, lambda: FsrsScheduler(w), since=CUT)}
    d, p, t = [], [], []
    for _, cards in test:
        early = [[r for r in h if r.at < CUT] for _, _, h in cards]
        k = student_scale(early, w)
        for diff, fade, h in cards:
            d.append((h, k))
            m = coeffs.multiplier(diff, fade)
            t.append((h, k, m))
    res["pooled_student"] = _mean_loss([(h, FsrsScheduler(w, scale=k)) for h, k in d])
    res["pooled_student_topic"] = _mean_loss([(h, FsrsScheduler(w, scale=k, topic_mult=m)) for h, k, m in t])
    res["guard"] = adopt_if_better(w, test_h)["adopt"]
    return res


def _mean_loss(pairs):
    tot = n = 0.0
    for h, s in pairs:
        pts = s.replay(h, predict=True)[3]
        for r, rec in pts:
            if r.at < CUT:
                continue
            p = min(max(p_correct(rec), 1e-4), 1 - 1e-4)
            tot += -math.log(p if r.passed else 1 - p)
            n += 1
    return tot / n


class EngineAdapter:
    """Lets an engine Scheduler drive memory.run_cohort (which counts in float days)."""

    def __init__(self, sched):
        self.sched = sched

    def start(self, day):
        self.h = [Review(T0 + timedelta(days=day), True, "check", 3, "a")]

    def next_day(self):
        return (self.sched.due(self.h) - T0).total_seconds() / 86400

    def record(self, day, passed):
        self.h.append(Review(T0 + timedelta(days=day), passed, "review", 3 if passed else 1, f"r{len(self.h)}"))

    def predict(self, day):
        return self.sched.level(self.h, T0 + timedelta(days=day))


def to_reviews(hist):
    return [[Review(T0, True, "check", 3, "a")] + [Review(T0 + timedelta(days=d), ok, "review", 3 if ok else 1, f"r{i}")
                                                    for i, (d, ok) in enumerate(rows)] for _, rows in hist]


def schedule_check():
    """Prediction is not scheduling: drive the cohort with the engine's FSRS (default and pooled-fitted) and compare the
    schedules it produces with the ladder's, on the hidden true recall."""
    from experiments.retention.memory import Ladder, run_cohort
    rows = []
    for shape in SHAPES:
        for speed in (0.5, 1.0, 2.0):
            pilot = to_reviews(run_cohort(Ladder, shape, speed, 99, n_students=60)["histories"])
            w = fit_pooled(pilot)["weights"]
            for name, mk in (("ladder", Ladder), ("fsrs_default", lambda: EngineAdapter(FsrsScheduler())),
                             ("fsrs_pooled", lambda w=w: EngineAdapter(FsrsScheduler(w)))):
                for seed in (1, 2, 3):
                    r = run_cohort(mk, shape, speed, seed)
                    rows.append({"shape": shape, "speed": speed, "arm": name, "seed": seed, "reviews": r["reviews_per_card"],
                                 "ret85": r["retained"], "mean_r": r["mean_r"]})
    lines = ["| speed | arm | reviews/card | ret85 | mean recall |", "|---|---|---|---|---|"]
    for speed in (0.5, 1.0, 2.0):
        for arm in ("ladder", "fsrs_default", "fsrs_pooled"):
            rs = [r for r in rows if r["speed"] == speed and r["arm"] == arm]
            lines.append(f"| {speed} | {arm} | {st.mean(r['reviews'] for r in rs):.2f} | {st.mean(r['ret85'] for r in rs):.3f} | "
                         f"{st.mean(r['mean_r'] for r in rs):.3f} |")
    return rows, lines


def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    for seed in (1, 2, 3):
        pool = make_students(80, seed * 100)
        test = make_students(25, seed * 100 + 50)
        for n_train in (4, 12, 30, 80):
            rows.append({"seed": seed, "n_train": n_train, **run(seed, n_train, pool, test)})
            print(rows[-1])
    (OUT / "e6.json").write_text(json.dumps(rows))
    lines = ["| students in pool | answers in pool | best constant | ladder | FSRS defaults | pooled FSRS | + per-student | + topic features | guard says adopt |", "|---|---|---|---|---|---|---|---|---|"]
    for n in (4, 12, 30, 80):
        rs = [r for r in rows if r["n_train"] == n]
        m = lambda k: st.mean(r[k] for r in rs)
        lines.append(f"| {n} | {m('train_answers'):.0f} | {m('constant'):.4f} | {m('ladder'):.4f} | {m('fsrs_default'):.4f} | {m('pooled'):.4f} | "
                     f"{m('pooled_student'):.4f} | {m('pooled_student_topic'):.4f} | {sum(r['guard'] for r in rs)}/{len(rs)} |")
    (OUT / "e6.md").write_text("# E6: held-out log loss by pool size (lower is better; mean of 3 seeds)\n\n" + "\n".join(lines) + "\n")
    print("\n".join(lines))
    srows, slines = schedule_check()
    (OUT / "e6_schedule.json").write_text(json.dumps(srows))
    (OUT / "e6_schedule.md").write_text("# E6b: schedules the engine's FSRS produces, against the hidden truth (mean of 4 shapes x 3 seeds)\n\n" + "\n".join(slines) + "\n")
    print("\n".join(slines))


if __name__ == "__main__":
    main()
