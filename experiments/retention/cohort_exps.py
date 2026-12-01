"""E1 scheduler comparison, E2 bucket-level calibration, E4 trigger sweep, E5 tuner under mismatch. Writes out/cohort.json."""
from __future__ import annotations

import json
from pathlib import Path

from experiments.retention.memory import (SHAPES, FSRSK, Hybrid, Ladder, SM2P, Tuner, fit_k, fit_kg, on_edge,
                                          p_correct, replay_loss, run_cohort)

SEEDS = [1, 2, 3, 4, 5]
SPEEDS = [0.5, 1.0, 2.0]  # 0.5 = the cohort forgets twice as fast as FSRS defaults assume
PILOT_SEED = 99
OUT = Path(__file__).parent / "out"


def pilot_k(shape, speed):
    """What an offline fit on a pilot of the same kind of students (other seed) would freeze into config."""
    return fit_k(run_cohort(Ladder, shape, speed, PILOT_SEED)["histories"])


def pilot_kg(shape, speed):
    return fit_kg(run_cohort(Ladder, shape, speed, PILOT_SEED)["histories"])


def _hyb(n, guard, two=False):
    def mk():
        t = Tuner(n, guard, every=14 if two else 7, two=two)
        return (lambda: Hybrid(t)), t
    return mk


def arms(shape, speed):
    k_same = pilot_k(shape, speed)
    kg = pilot_kg(shape, speed)
    k_stale = pilot_k(shape, 1.0)  # pilot came from a different population than the cohort now using it
    return {
        "ladder": lambda: (Ladder, None),
        "sm2": lambda: (SM2P, None),
        "fsrs_default": lambda: (FSRSK, None),
        "fsrs_frozen_pilot": lambda: (lambda: FSRSK(k=k_same), None),
        "fsrs_frozen_pilot_kg": lambda: (lambda: FSRSK(k=kg[0], g=kg[1]), None),
        "fsrs_frozen_stale": lambda: (lambda: FSRSK(k=k_stale), None),
        "hybrid_200": _hyb(200, True),
        "hybrid_500": _hyb(500, True),
        "hybrid_1000": _hyb(1000, True),
        "hybrid_500_kg": _hyb(500, True, two=True),
        "hybrid_200_noguard": _hyb(200, False),
    }


def e1_e5():
    rows = []
    for shape in SHAPES:
        for speed in SPEEDS:
            k_pilot_edge = {"fsrs_frozen_pilot": on_edge(pilot_k(shape, speed)),
                            "fsrs_frozen_pilot_kg": on_edge(*pilot_kg(shape, speed))}
            for name, f in arms(shape, speed).items():
                for seed in SEEDS:
                    mk, tuner = f()
                    r = run_cohort(mk, shape, speed, seed, tuner=tuner)
                    rows.append({"shape": shape, "speed": speed, "arm": name, "seed": seed,
                                 "reviews": r["reviews_per_card"], "retained": r["retained"], "mean_r": r["mean_r"],
                                 "retained70": r["retained70"], "bucket_rmse": r["bucket_rmse"], "k": r["k"],
                                 "fits": r["fits"], "edge_fits": r["edge_fits"],
                                 "pilot_k": k_pilot_edge.get(name)})
    return rows


def e4_sweep():
    """Desired-retention sweep: FSRS load/retention curve (default and pilot-fitted) against the ladder's single point."""
    rows = []
    for shape in SHAPES:
        for speed in SPEEDS:
            k_same = pilot_k(shape, speed)
            for ret in (0.75, 0.8, 0.85, 0.9, 0.95, 0.97):
                for name, k in (("fsrs_default", 1.0), ("fsrs_frozen_pilot", k_same)):
                    for seed in SEEDS:
                        r = run_cohort(lambda: FSRSK(retention=ret, k=k), shape, speed, seed)
                        rows.append({"shape": shape, "speed": speed, "arm": name, "ret": ret, "seed": seed,
                                     "reviews": r["reviews_per_card"], "retained": r["retained"], "mean_r": r["mean_r"]})
    return rows


def main():
    OUT.mkdir(exist_ok=True)
    res = {"e1_e5": e1_e5(), "e4": e4_sweep()}
    (OUT / "cohort.json").write_text(json.dumps(res))
    print("wrote", OUT / "cohort.json", {k: len(v) for k, v in res.items()})


if __name__ == "__main__":
    main()
