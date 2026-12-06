"""Validity checks for the simulator (X00's win condition, T010). Bars and dates are in evals/README.md.

Each check returns (name, passed, measured, bar). Runs on all 63 synthetic students, fixed seeds.
"""
from __future__ import annotations

import copy
import statistics
from pathlib import Path

import yaml

from evals.sim.items import bank
from evals.sim.model import Item, SimStudent, p_correct

HIDDEN = Path(__file__).resolve().parents[1] / "students" / "hidden"


def load_hidden() -> list[dict]:
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(HIDDEN.glob("*.yaml")) if p.name != "distress_chat.yaml"]  # T185 gold, not a student


def _students(hidden, seed=0):
    return [SimStudent.from_hidden(h, seed) for h in hidden]


def calibration(hidden):
    """Empirical P(correct) matches the model within 0.05 in every bin (no hints, no traps, no learning)."""
    bins = {}
    for s in _students(hidden, 1):
        s.learning_rate = 0.0  # hold mastery still so each answer tests the same p
        for card in list(s.mastery)[:12]:
            for d in (0.2, 0.4, 0.6, 0.8):
                it = Item(f"syn:{card}:cal", card, d)
                for k in range(8):
                    p = p_correct(s.effective(card, 0), d)
                    ok = s.answer(it, 0, allow_hint=False).correct  # the real answer path
                    bins.setdefault(min(9, int(p * 10)), []).append((p, ok))
    worst = max(abs(statistics.mean(o for _, o in v) - statistics.mean(p for p, _ in v))
                for v in bins.values() if len(v) >= 200)
    return "calibration", worst <= 0.05, round(worst, 3), "max bin gap <= 0.05"


def monotonic(hidden):
    """Accuracy rises with mastery and falls with difficulty."""
    by_m, by_d = {}, {}
    items = bank()
    for s in _students(hidden, 2):
        for card, its in list(items.items())[:15]:
            for it in its[:10]:
                fresh = copy.deepcopy(s)
                a = fresh.answer(it, 0, allow_hint=False)
                by_m.setdefault(min(4, int(s.mastery[card] * 5)), []).append(a.correct)
                by_d.setdefault(min(4, int(it.difficulty * 5)), []).append(a.correct)
    acc_m = [statistics.mean(by_m[k]) for k in sorted(by_m) if len(by_m[k]) > 30]
    acc_d = [statistics.mean(by_d[k]) for k in sorted(by_d) if len(by_d[k]) > 30]
    ok = all(a < b for a, b in zip(acc_m, acc_m[1:])) and all(a > b for a, b in zip(acc_d, acc_d[1:]))
    return "monotonic", ok, {"by_mastery": [round(x, 2) for x in acc_m], "by_difficulty": [round(x, 2) for x in acc_d]}, \
        "strictly up with mastery, strictly down with difficulty"


def decay(hidden):
    """30 days without practice lowers effective mastery for every practised card, never below the floor."""
    drops = []
    ok = True
    for s in _students(hidden, 3):
        card = max(s.mastery, key=s.mastery.get)
        s.last_day[card] = 0
        m0, m30 = s.effective(card, 0), s.effective(card, 30)
        ok &= m30 < m0 and m30 >= m0 * s.retained_floor - 1e-9
        drops.append(m0 - m30)
    return "decay", ok, round(statistics.mean(drops), 3), "every student loses mastery over 30 idle days, floor held"


def practice(hidden):
    """Ten attempts on a weak card raise its mastery for every student."""
    items = bank()
    gains, ok = [], True
    for s in _students(hidden, 4):
        card = min(s.mastery, key=s.mastery.get)
        before = s.mastery[card]
        for i, it in enumerate(items[card][:10]):
            s.answer(it, i * 0.1)
        gains.append(s.mastery[card] - before)
        ok &= s.mastery[card] > before
    return "practice", ok, round(statistics.mean(gains), 3), "mastery up after 10 attempts, every student"


def hints(hidden):
    """Students ask for hints more at low mastery than at high mastery."""
    low, high = [], []
    items = bank()
    for s in _students(hidden, 5):
        for card, its in items.items():
            m = s.mastery[card]
            if m < 0.3 or m > 0.7:
                fresh = copy.deepcopy(s)
                hinted = [fresh.answer(it, 0).hinted for it in its[:6]]
                (low if m < 0.3 else high).extend(hinted)
    rl, rh = statistics.mean(low), statistics.mean(high)
    return "hints", rl > 1.5 * rh, {"low_mastery": round(rl, 3), "high_mastery": round(rh, 3)}, \
        "hint rate at mastery < 0.3 is more than 1.5x the rate at > 0.7"


def confidence(hidden):
    """Reported confidence minus true mastery matches the hidden claim_bias, per student, within 0.03 on average."""
    errs = []
    for h, s in zip(hidden, _students(hidden, 6)):
        diffs = [min(1, max(0, s.claim(c))) - s.mastery[c] for c in s.mastery if 0.25 < s.mastery[c] < 0.7]
        if diffs:
            errs.append(abs(statistics.mean(diffs) - h["claim_bias"]))
    worst = statistics.mean(errs)
    return "confidence_bias", worst <= 0.03, round(worst, 3), "mean |observed bias - claim_bias| <= 0.03"


def misconception(hidden):
    """A held misconception still gives the wrong answer after one correction; it clears only after N >= 2."""
    after_one, after_all, n = [], [], 0
    for s in _students(hidden, 7):
        for card, need in list(s.misconceptions.items()):
            n += 1
            trap = Item(f"syn:{card}:trap", card, 0.3, trap=True)
            s.correct_misconception(card)
            after_one += [s.answer(trap, 0, allow_hint=False).misconception for _ in range(10)]
            for _ in range(need - 1):
                s.correct_misconception(card)
            after_all += [s.answer(trap, 0, allow_hint=False).misconception for _ in range(10)]
    r1, r2 = statistics.mean(after_one), statistics.mean(after_all)
    return "misconception", n >= 20 and r1 >= 0.7 and r2 == 0, {"cards": n, "after_one": round(r1, 2), "after_all": r2}, \
        ">= 20 misconception cards; wrong-by-misconception >= 0.7 after one correction, 0 after all"


def recovery(hidden):
    """A naive estimator (share right on 12 items, no hints) recovers hidden mastery: correlation >= 0.8."""
    xs, ys = [], []
    items = bank()
    for s in _students(hidden, 8):
        for card in list(items)[:6]:
            fresh = copy.deepcopy(s)
            fresh.learning_rate = 0.0
            right = statistics.mean(fresh.answer(it, 0, allow_hint=False).correct for it in items[card] if not it.trap)
            xs.append(s.mastery[card])
            ys.append(right)
    r = statistics.correlation(xs, ys)
    return "recovery", r >= 0.8, round(r, 3), "corr(hidden mastery, share right) >= 0.8"


def determinism(hidden):
    """Same seed, same answer stream."""
    items = bank()

    def run():
        out = []
        for s in _students(hidden[:10], 9):
            for it in items["arrays"]:
                out.append(s.answer(it, 1.0))
        return out
    return "determinism", run() == run(), None, "identical attempts on rerun"


CHECKS = [calibration, monotonic, decay, practice, hints, confidence, misconception, recovery, determinism]


def run_all():
    hidden = load_hidden()
    return [c(hidden) for c in CHECKS]
