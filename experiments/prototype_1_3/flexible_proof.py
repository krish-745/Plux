"""Lab: the flexible proof rule (confident_elo) against d017 and d019, on simulated students only.

    python -m experiments.prototype_1_3.flexible_proof [--seeds 0,1,2,3,4] [--topics 2000]

Every arm watches the identical answer stream per (student type, topic, seed): practice never stops for a Proven
call, so the comparison is paired. The answer rule is sim-1's (real_run.p_correct), with two noisier student types
added. Seed 99 is held out and never run here.

Measured per arm, at the moment a topic first shows Proven: was the student's true mastery under 0.8 or under 0.6
(false Proven), and how many checks it took. Also: topics a bank this thin can never prove (under 2 questions),
and topics the student had really learned (true mastery >= 0.8 at the end) that never showed Proven.

These are simulated students. None of this is real learning.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
from pathlib import Path

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration

HELD_OUT_SEED = 99
MAX_CHECKS = 30
LEARN = 0.10  # sim-1: one attempt closes 10% of the gap to 1.0, 40% of that on a miss
HINT_P = 0.15  # chance an answer was given after a hint
HINTED_PASS = 0.60  # a hinted right answer, after the engine's penalty: under the pass line (settings.PASS_AT)
CAL = Calibration()

# (guess, ceiling, spread) of P(right) = guess + ceiling * Phi((mastery - difficulty) / spread)
STUDENTS = {
    "consistent": (0.20, 0.75, 0.15),  # sim-1 as written
    "erratic": (0.20, 0.75, 0.40),  # same average, answers much less tied to what they know
    "guesser": (0.40, 0.55, 0.15),  # MCQ guessing: lucky right answers are common
}

# Questions per topic. "real" follows the 15 Nov graph count D019 quotes: 61% of goal topics have no quick
# question and only 27% have two or more. "full" gives every topic ten, to see each rule apart from the bank.
BANKS = {
    "real": [(0, 0.61), (1, 0.12), (2, 0.09), (3, 0.06), (5, 0.06), (10, 0.06)],
    "full": [(10, 1.0)],
}

ARMS: dict[str, dict] = {
    "d017 (live: bar + Elo 0.85)": {"preset": "d017"},
    "d019 (fast K, 0.85)": {"preset": "d019"},
}
for bar in (0.75, 0.80, 0.85):
    for z, conf in ((0.84, 80), (1.28, 90)):
        ARMS[f"confident {conf}% >= {bar:.2f}"] = {"preset": "confident", "bar": bar, "z": z}


def difficulty_of(item_id: str, lo: float = 0.3, hi: float = 0.7) -> float:
    """real_run.difficulty_of, copied so this lab runs without the planner's solver installed."""
    u = int(hashlib.sha256(item_id.encode()).hexdigest()[:8], 16) / 2**32
    return lo + (hi - lo) * u


def p_right(kind: str, mastery: float, difficulty: float) -> float:
    guess, ceil, spread = STUDENTS[kind]
    return guess + ceil * 0.5 * (1.0 + math.erf((mastery - difficulty) / spread / math.sqrt(2.0)))


def bank_size(rng: random.Random, bank: str) -> int:
    u, acc = rng.random(), 0.0
    for n, share in BANKS[bank]:
        acc += share
        if u < acc:
            return n
    return BANKS[bank][-1][0]


def stream(kind: str, topic: int, seed: int, bank: str) -> dict:
    """One topic's answers: (item, y_eff, true mastery before the answer). Learning moves the truth."""
    rng = random.Random(f"{kind}-{topic}-{seed}-{bank}")
    n = bank_size(rng, bank)
    m = rng.uniform(0.2, 0.95)
    out = {"n_items": n, "start": m, "answers": []}
    if n == 0:
        out["end"] = m
        return out
    items = [f"{kind}-{topic}-q{i}" for i in range(n)]
    for k in range(MAX_CHECKS):
        it = items[k % n]
        right = rng.random() < p_right(kind, m, difficulty_of(it))
        hinted = rng.random() < HINT_P
        y = (HINTED_PASS if hinted else 1.0) if right else 0.0
        out["answers"].append((it, y, m))
        m += (1.0 - m) * LEARN * (1.0 if right else 0.4)
    out["end"] = m
    return out


def run_arm(arm: dict, s: dict) -> dict:
    settings.use(arm["preset"])
    saved = (settings.CONF_BAR, settings.CONF_Z)
    if "bar" in arm:
        settings.CONF_BAR, settings.CONF_Z = arm["bar"], arm["z"]
    try:
        st = kt.init_skill("t", CAL)
        seen: set[str] = set()
        for k, (it, y, m) in enumerate(s["answers"]):
            proof = AssessmentProof(question_id=it, trust="person-checked", eligible=True, strong=True,
                                    unseen=it not in seen)
            seen.add(it)
            st = kt.update_skill(st, y, 1.2, it, float(k + 1), CAL, proof=proof)
            if st.proficiency_demonstrated:
                return {"proven": True, "checks": k + 1, "truth": m}
        return {"proven": False}
    finally:
        settings.CONF_BAR, settings.CONF_Z = saved
        settings.use("baseline")


def summarise(rows: list[tuple[dict, dict]]) -> dict:
    proven = [r for s, r in rows if r["proven"]]
    checks = [r["checks"] for r in proven]
    blocked = sum(1 for s, _ in rows if s["n_items"] < 2)
    learned = [(s, r) for s, r in rows if s["n_items"] >= 2 and s["end"] >= 0.8]
    known = [(s, r) for s, r in rows if s["n_items"] >= 2 and s["start"] >= 0.85]
    known_checks = [r["checks"] for _, r in known if r["proven"]]
    return {
        "topics": len(rows),
        "blocked_by_bank": blocked,
        "proven": len(proven),
        "false_proven_below_0.8": sum(1 for r in proven if r["truth"] < 0.8),
        "false_proven_below_0.6": sum(1 for r in proven if r["truth"] < 0.6),
        "false_proven_rate_0.8": round(sum(1 for r in proven if r["truth"] < 0.8) / len(proven), 3) if proven else None,
        "checks_mean": round(statistics.fmean(checks), 2) if checks else None,
        "checks_median": statistics.median(checks) if checks else None,
        "learned_but_never_proven": sum(1 for _, r in learned if not r["proven"]),
        "learned": len(learned),
        # topics the student already knew well at the start (true mastery >= 0.85) and the bank can prove
        "already_known": len(known),
        "already_known_proven": len(known_checks),
        "already_known_checks_median": statistics.median(known_checks) if known_checks else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2,3,4")
    ap.add_argument("--topics", type=int, default=2000, help="topics per student type, per seed, per bank")
    ap.add_argument("--out", default=str(Path(__file__).parent / "out" / "flexible_proof"))
    a = ap.parse_args()
    seeds = [int(x) for x in a.seeds.split(",")]
    assert HELD_OUT_SEED not in seeds, "seed 99 is held out"
    results: dict = {"seeds": seeds, "topics_per_cell": a.topics, "max_checks": MAX_CHECKS, "students": STUDENTS,
                     "banks": BANKS, "arms": {}}
    for bank in BANKS:
        for kind in STUDENTS:
            streams = [stream(kind, t, sd, bank) for sd in seeds for t in range(a.topics)]
            for name, arm in ARMS.items():
                rows = [(s, run_arm(arm, s)) for s in streams]
                results["arms"].setdefault(name, {}).setdefault(bank, {})[kind] = summarise(rows)
            print(f"done: {bank} bank, {kind}")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    for bank in BANKS:
        print(f"\n== {bank} bank ==")
        print(f"{'arm':34} {'type':10} {'proven':>7} {'FP<.8':>6} {'FP<.6':>6} {'FP%':>6} {'mean':>6} {'med':>5} {'missed':>7} {'known':>6} {'k_med':>6}")
        for name in ARMS:
            for kind in STUDENTS:
                r = results["arms"][name][bank][kind]
                fpr = f"{100 * r['false_proven_rate_0.8']:.1f}" if r["false_proven_rate_0.8"] is not None else "-"
                print(f"{name:34} {kind:10} {r['proven']:7} {r['false_proven_below_0.8']:6} {r['false_proven_below_0.6']:6} "
                      f"{fpr:>6} {r['checks_mean'] or '-':>6} {r['checks_median'] or '-':>5} {r['learned_but_never_proven']:7} "
                      f"{r['already_known_proven']:>3}/{r['already_known']:<3} {r['already_known_checks_median'] or '-':>5}")


if __name__ == "__main__":
    main()
