"""Benchmark the belief-update variants (kt_variants.py) against the audit's findings.

    python -m experiments.prototype_1_3.kt_bench                       # engine scenarios B1-B4 (seconds)
    python -m experiments.prototype_1_3.kt_bench --cohort --seeds 0,1,2   # B5: real-data closed loop (minutes)

B1 ratchet      a 0.9 then five 0.1: does the belief fall? (`app/student_state.py` keeps the 0.9)
B2 floors       ten misses, ten passes: where does the belief stop?
B3 idle         five passes, then a gap: does the belief fall, and does it track a forgetting truth?
B4 tracking     300 simulated students with learning, forgetting and gaps: error, false-proven, found masters
B5 cohort       the 21 real-data students with a plan, in a closed loop, steady and gappy

The truth in B3-B5 is this file's own model (sim-1's answer rule; exponential forgetting toward a floor), not stream 2's
simulator. Read the numbers as a comparison between variants, not as a score for any one of them.
"""

from __future__ import annotations

import argparse
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

from experiments.prototype_1_3 import kt_variants as V
from experiments.prototype_1_3.real_run import TRUTH_FLOOR, decay_truth, p_correct
from experiments.prototype_1_3.schemas import Calibration

CAL = Calibration()
WEIGHT = 1.2  # a quiz item
IDLE_GAPS = (30, 53, 100, 400, 1500)
FORGET_HALF_LIVES = (30, 90, 180)
LEARN = 0.10
N_STUDENTS, N_ATTEMPTS = 300, 12
ATTEMPT_GAPS = (1, 3, 7, 21, 60)
TRACK_H = 90.0


def feed(cfg: V.Config, scores: list[float], gap: float = 1.0):
    s, t = V.init_skill(cfg, "x", CAL), 0.0
    for y in scores:
        t += gap
        s = V.update_skill(cfg, s, y, WEIGHT, None, t, CAL)
    return s


def b1_ratchet(cfg: V.Config) -> dict:
    s = feed(cfg, [0.9] + [0.1] * 5)
    return {"mean": s.predicted_mean, "p_mastery": s.p_mastery, "lcb": s.lcb_25}


def b2_floors(cfg: V.Config) -> dict:
    lo, hi = feed(cfg, [0.0] * 10), feed(cfg, [1.0] * 10)
    return {
        "p_mastery_after_10_misses": lo.p_mastery,
        "mean_after_10_misses": lo.predicted_mean,
        "mean_after_10_passes": hi.predicted_mean,
    }


def truth_idle(d: float, half_life: float, start: float = 0.9) -> float:
    return TRUTH_FLOOR + (start - TRUTH_FLOOR) * 0.5 ** (d / half_life)


def b3_idle(cfg: V.Config) -> dict:
    base = feed(cfg, [1.0] * 5)
    out: dict = {}
    for h in FORGET_HALF_LIVES:
        errs = []
        for d in IDLE_GAPS:
            p = V.project_state_at(cfg, base, base.last_timestamp_days + d, CAL)
            errs.append(abs(p.predicted_mean - truth_idle(d, h)))
        out[f"err_h{h}"] = statistics.fmean(errs)
    seq = [V.project_state_at(cfg, base, base.last_timestamp_days + d, CAL) for d in (53, 400, 1500)]
    out["mean_53_400_1500"] = tuple(round(p.predicted_mean, 3) for p in seq)
    out["pl_53_400_1500"] = tuple(round(p.p_mastery, 3) for p in seq)
    out["strictly_falls"] = all(a.predicted_mean > b.predicted_mean for a, b in zip(seq, seq[1:], strict=False))
    return out


def b4_tracking(cfg: V.Config, seed: int = 0) -> dict:
    rng = random.Random(f"track-{seed}")
    err_end, err_idle, fp, masters, found, low_pl = [], [], 0, 0, 0, []
    proficient = 0
    for _ in range(N_STUDENTS):
        m = rng.uniform(0.1, 0.95)
        s, t = V.init_skill(cfg, "x", CAL), 0.0
        for _a in range(N_ATTEMPTS):
            gap = rng.choice(ATTEMPT_GAPS)
            t += gap
            m = decay_truth({"x": m}, gap, TRACK_H)["x"]
            right = rng.random() < p_correct(m, 0.5)
            m += (1.0 - m) * LEARN * (1.0 if right else 0.4)
            s = V.update_skill(cfg, s, 1.0 if right else 0.0, WEIGHT, None, t, CAL)
        err_end.append(abs(s.predicted_mean - m))
        later = V.project_state_at(cfg, s, t + 60, CAL)
        err_idle.append(abs(later.predicted_mean - decay_truth({"x": m}, 60, TRACK_H)["x"]))
        proficient += s.proficiency_demonstrated
        fp += s.proficiency_demonstrated and m < 0.6
        if m >= 0.8:
            masters += 1
            found += s.proficiency_demonstrated
        if m < 0.5:
            low_pl.append(s.p_mastery)
    return {
        "mae_end": statistics.fmean(err_end),
        "mae_after_60_idle_days": statistics.fmean(err_idle),
        "proven": proficient,
        "false_proven_lt_0.6": fp,
        "masters_found": found / masters if masters else float("nan"),
        "p_mastery_of_weak_lt_0.5": statistics.fmean(low_pl) if low_pl else float("nan"),
    }


def _fmt(x) -> str:
    if isinstance(x, float):
        return f"{x:.3f}"
    return str(x)


def table(title: str, rows: dict[str, dict], extra: dict[str, dict] | None = None) -> None:
    print(f"\n### {title}")
    keys = list(next(iter(rows.values())).keys())
    print("| variant | " + " | ".join(keys) + " |")
    print("|---|" + "---|" * len(keys))
    for name, r in rows.items():
        print(f"| {name} | " + " | ".join(_fmt(r[k]) for k in keys) + " |")
    for name, r in (extra or {}).items():
        print(f"| {name} | " + " | ".join(_fmt(r.get(k, "")) for k in keys) + " |")


def engine_scenarios() -> None:
    names = list(V.VARIANTS)
    table(
        "B1 ratchet: a 0.9, then five 0.1 (truth is low)",
        {n: b1_ratchet(V.VARIANTS[n]) for n in names},
        {"app max rule": {"mean": V.appmax_estimate([0.9] + [0.1] * 5)}},
    )
    table("B2 floors: ten misses, ten passes", {n: b2_floors(V.VARIANTS[n]) for n in names})
    table(
        "B3 idle: five passes, then a gap (error against a forgetting truth, averaged over gaps 30-1500 days)",
        {n: b3_idle(V.VARIANTS[n]) for n in names},
    )
    seeds = (0, 1, 2)
    rows = {}
    for n in names:
        rs = [b4_tracking(V.VARIANTS[n], s) for s in seeds]
        rows[n] = {k: statistics.fmean(r[k] for r in rs) for k in rs[0]}
    priors_scenario()
    table(
        f"B4 tracking: {N_STUDENTS} students x {len(seeds)} seeds, {N_ATTEMPTS} attempts, gaps {ATTEMPT_GAPS} days",
        rows,
    )


def priors_scenario() -> None:
    """B6: prior from several completed courses on real data. Only topics with 2+ differing grades can differ."""
    from experiments.prototype_1_3 import realdata as R
    from experiments.prototype_1_3.real_run import make_world
    from experiments.prototype_1_3.stats import clip

    kg, c2l = make_world()
    leaves = sorted(kg.micro)
    best_cfg, wtd_cfg = V.VARIANTS["V0_baseline"], V.VARIANTS["V4_weighted_prior"]
    rows = {"V0_baseline (best grade)": [], "V4_weighted_prior": []}
    spread, multi, total = [], 0, 0
    for sid in R.student_ids():
        p, h = R.read_student(sid)
        prof = R.profile_dict(p, kg, c2l)
        truth = R.leaf_truth(h, c2l, leaves, 0)
        for m in leaves:
            pairs = [
                (g, kg.courses[c].teaches[m])
                for c, g in sorted(prof["completed_courses"].items())
                if g is not None and c in kg.courses and kg.courses[c].teaches.get(m, 0) >= 0.5
            ]
            if not pairs:
                continue
            total += 1
            if len({g for g, _ in pairs}) < 2:
                continue
            multi += 1
            best, wtd = V.combine_grades(best_cfg, pairs), V.combine_grades(wtd_cfg, pairs)
            spread.append(best - wtd)
            for name, g in zip(rows, (best, wtd), strict=True):
                rows[name].append(abs(0.5 * clip(g) + 0.5 * CAL.cohort_mean - truth[m]))
    print("\n### B6 prior from several completed courses (real students and catalogue)")
    print(f"{total} student-topic pairs have a prior from a course; {multi} have 2+ courses with different grades.")
    if multi:
        print(f"On those, the best grade is {statistics.fmean(spread):.3f} above the weighted mean on average.")
        print("| variant | prior error against the hidden truth, on those pairs |\n|---|---|")
        for name, errs in rows.items():
            print(f"| {name} | {statistics.fmean(errs):.3f} |")


def _cohort_job(weeks: int, label: str, setting: tuple, name: str, sd: int) -> dict:
    """One (setting, variant, seed) run, in a worker process (the variant patches module globals)."""
    from experiments.prototype_1_3 import realdata as R
    from experiments.prototype_1_3.real_run import make_world, run_cohort

    skip_p, forget_h = setting
    kg, c2l = make_world()
    leaves = sorted(kg.micro)
    profs = [R.profile_dict(R.read_student(s)[0], kg, c2l) for s in R.student_ids()]
    truths = {p["student_id"]: R.leaf_truth(R.read_student(p["student_id"])[1], c2l, leaves, sd) for p in profs}
    r, trig = run_cohort(kg, profs, truths, weeks, sd, name, skip_p, forget_h)
    done = [x for x in r if "mae_after" in x]
    return {
        "belief_error": statistics.fmean(x["mae_after"] for x in done),
        "no_update_error": statistics.fmean(x["mae_prior_on_same_leaves"] for x in done),
        "proven": sum(x["proven"] for x in done),
        "false_proven_lt_0.6": sum(x["false_proven_0.6"] for x in done),
        "false_proven_lt_0.8": sum(x["false_proven_0.8"] for x in done),
        "T2_struggle_events": trig["T2_MICRO_STRUGGLE"],
        "invalid_plans": sum(x["invalid_plans"] for x in r),
    }


def cohort(seeds: list[int], weeks: int = 6) -> None:
    settings = {"steady": (0.0, None), "gappy (skip 40%, forgets, half-life 60 d)": (0.4, 60.0)}
    jobs = [(lab, n, sd) for lab in settings for n in V.VARIANTS for sd in seeds]
    results: dict = {}
    with ProcessPoolExecutor(max_workers=min(len(jobs), os.cpu_count() or 1)) as ex:
        futs = {ex.submit(_cohort_job, weeks, lab, settings[lab], n, sd): (lab, n, sd) for lab, n, sd in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            results[futs[f]] = f.result()
            print(f"[{i}/{len(jobs)}] {futs[f]}", file=sys.stderr, flush=True)
    for label in settings:
        rows = {}
        for name in V.VARIANTS:
            per_seed = [results[(label, name, sd)] for sd in seeds]
            rows[name] = {k: statistics.fmean(p[k] for p in per_seed) for k in per_seed[0]}
        table(f"B5 cohort, {label}: {len(seeds)} seeds, {weeks} weeks, students with a plan", rows)


GRID_SKIP = (0.0, 0.3, 0.6)
GRID_FORGET = (None, 90.0, 30.0)
GRID_WEEKS = (6,)


def sweep(seeds: list[int]) -> None:
    """B6: every variant over a grid of gappiness x forgetting x horizon, many seeds. Reports each variant against
    V0 on the same seed (paired), so a small gain can be told from noise."""
    cells = [
        (sk, fh, wk)
        for sk in GRID_SKIP
        for fh in GRID_FORGET
        for wk in GRID_WEEKS
        if (sk, fh) != (0.0, None) or wk == 6
    ]
    jobs = [(c, n, sd) for c in cells for n in V.VARIANTS for sd in seeds]
    res: dict = {}
    with ProcessPoolExecutor(max_workers=os.cpu_count() or 1) as ex:
        futs = {ex.submit(_cohort_job, c[2], "", (c[0], c[1]), n, sd): (c, n, sd) for c, n, sd in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            res[futs[f]] = f.result()
            print(f"[{i}/{len(jobs)}]", file=sys.stderr, flush=True)
    for metric in ("belief_error", "false_proven_lt_0.6"):
        rows = {}
        for name in V.VARIANTS:
            diffs = [res[(c, name, sd)][metric] - res[(c, "V0_baseline", sd)][metric] for c in cells for sd in seeds]
            m = statistics.fmean(diffs)
            se = statistics.stdev(diffs) / len(diffs) ** 0.5 if len(diffs) > 1 else 0.0
            rows[name] = {
                f"{metric} minus V0": m,
                "paired SE": se,
                "z": m / se if se else 0.0,
                "seeds where better": sum(d < 0 for d in diffs) / len(diffs),
                "runs": len(diffs),
            }
        table(f"B6 sweep, {metric}: {len(cells)} cells x {len(seeds)} seeds, negative = better than V0", rows)
    rows = {}
    for c in cells:
        rows[f"skip={c[0]} half-life={c[1]} weeks={c[2]}"] = {
            n: statistics.fmean(res[(c, n, sd)]["belief_error"] for sd in seeds) for n in V.VARIANTS
        }
    table("B6 belief_error by cell", rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", action="store_true")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--seeds", default="0,1,2")
    a = ap.parse_args()
    if a.sweep:
        sweep([int(x) for x in a.seeds.split(",")])
    elif a.cohort:
        cohort([int(x) for x in a.seeds.split(",")])
    else:
        engine_scenarios()


if __name__ == "__main__":
    main()
