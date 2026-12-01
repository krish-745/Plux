"""Aggregation and table rendering for T046 review-timing results (simulated students)."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from experiments.t046.memory import (
    FAST_RATIO,
    FEEDBACK_X,
    FEEDBACK_Y_FAILED,
    FEEDBACK_Y_RETRIEVED,
    FSRS_DEFAULT_WEIGHTS,
    FSRS_RETENTION,
    P_PASS_FAILED,
    P_PASS_RETRIEVED,
    PRIOR_SD,
    SCALE_GRID_J,
    TRACE_INIT_X,
    TRACE_INIT_Y,
)
from experiments.t046.policies import ARM_NAMES, LADDER_DAYS
from experiments.t046.profiles import StudentProfile, split_pace_halves
from experiments.t046.sim import (
    CAL_BINS,
    CAL_START_DAY,
    CARD_HL_LOG_SD,
    EVAL_DAYS,
    EVAL_WEEKS,
    GAP_BIN_NAMES,
    HOLIDAY_LENGTH,
    HOLIDAY_START_MAX,
    HOLIDAY_START_MIN,
    MISS_PROB,
    N_CAL_CARDS,
    N_EVAL_CARDS,
    STUDENT_HL_LOG_SD,
    ArmJobResult,
    CalibrationResult,
    ExperimentResult,
)


def _summarize_rows(rows: Sequence[ArmJobResult]) -> dict:
    n = len(rows)
    if n == 0:
        return {}
    cd_tot = sum(r.card_days_total for r in rows)
    cd_85 = sum(r.card_days_ge_85 for r in rows)
    cd_70 = sum(r.card_days_ge_70 for r in rows)
    revs_tot = sum(r.reviews_completed for r in rows)
    overdue_tot = sum(r.overdue_card_days for r in rows)
    avail_tot = sum(r.available_slots_total for r in rows)
    nom_tot = sum(r.nominal_slots_total for r in rows)

    actual_bins = {b: sum(r.actual_gap_bins[b] for r in rows) for b in GAP_BIN_NAMES}
    proposed_bins = {b: sum(r.proposed_gap_bins[b] for r in rows) for b in GAP_BIN_NAMES}

    recall_85 = cd_85 / cd_tot
    revs_mean = revs_tot / n
    return {
        "n_students": n,
        "card_days_total": cd_tot,
        "recall_ge_85": recall_85,
        "recall_ge_70": cd_70 / cd_tot,
        "reviews_per_student_week": float(np.mean([r.reviews_per_week for r in rows])),
        "actual_reviews_mean": revs_mean,
        "actual_reviews_total": revs_tot,
        "card_days_ge_85_per_review": cd_85 / revs_tot if revs_tot > 0 else 0.0,
        "recall_ge_85_per_review": recall_85 / revs_mean if revs_mean > 0 else 0.0,
        "overdue_card_days_mean": overdue_tot / n,
        "overdue_card_days_total": overdue_tot,
        "capacity_utilization": revs_tot / avail_tot if avail_tot > 0 else None,
        "nominal_utilization": revs_tot / nom_tot if nom_tot > 0 else None,
        "actual_gap_bins": actual_bins,
        "proposed_gap_bins": proposed_bins,
    }


def _mean_across_seeds(per_seed_dicts: Sequence[dict]) -> dict:
    k = len(per_seed_dicts)
    scalar_keys = (
        "recall_ge_85",
        "recall_ge_70",
        "reviews_per_student_week",
        "actual_reviews_mean",
        "card_days_ge_85_per_review",
        "recall_ge_85_per_review",
        "overdue_card_days_mean",
    )
    out: dict = {key: sum(d[key] for d in per_seed_dicts) / k for key in scalar_keys}
    for opt_key in ("capacity_utilization", "nominal_utilization"):
        if all(d[opt_key] is not None for d in per_seed_dicts):
            out[opt_key] = sum(d[opt_key] for d in per_seed_dicts) / k
        else:
            out[opt_key] = None
    out["card_days_per_seed"] = per_seed_dicts[0]["card_days_total"]
    out["actual_reviews_total_all_seeds"] = sum(d["actual_reviews_total"] for d in per_seed_dicts)
    out["overdue_card_days_total_all_seeds"] = sum(d["overdue_card_days_total"] for d in per_seed_dicts)
    out["actual_gap_bins_total"] = {
        b: sum(d["actual_gap_bins"][b] for d in per_seed_dicts) for b in GAP_BIN_NAMES
    }
    out["proposed_gap_bins_total"] = {
        b: sum(d["proposed_gap_bins"][b] for d in per_seed_dicts) for b in GAP_BIN_NAMES
    }
    return out


def _split_h_halves(calibrations: Sequence[CalibrationResult]) -> tuple[set[int], set[int]]:
    """Split within a single seed into lower half (fast forgetting) and upper half (slow forgetting)
    by (student_h, anon_idx)."""
    ordered = sorted(calibrations, key=lambda c: (c.student_h, c.anon_idx))
    mid = len(ordered) // 2
    fast_forgetting = {c.anon_idx for c in ordered[:mid]}
    slow_forgetting = {c.anon_idx for c in ordered[mid:]}
    return fast_forgetting, slow_forgetting


def _paired_summary(
    rows_a: dict[int, ArmJobResult], rows_b: dict[int, ArmJobResult], student_ids: Sequence[int]
) -> dict:
    d85 = np.array([rows_a[i].recall_ge_85 - rows_b[i].recall_ge_85 for i in student_ids], dtype=np.float64)
    d70 = np.array([rows_a[i].recall_ge_70 - rows_b[i].recall_ge_70 for i in student_ids], dtype=np.float64)
    drev = np.array([rows_a[i].reviews_per_week - rows_b[i].reviews_per_week for i in student_ids], dtype=np.float64)
    dov = np.array([rows_a[i].overdue_card_days - rows_b[i].overdue_card_days for i in student_ids], dtype=np.float64)
    return {
        "n_pairs": len(student_ids),
        "delta_recall_ge_85_mean": float(np.mean(d85)),
        "delta_recall_ge_85_sd": float(np.std(d85, ddof=1)) if len(d85) > 1 else 0.0,
        "delta_recall_ge_70_mean": float(np.mean(d70)),
        "delta_recall_ge_70_sd": float(np.std(d70, ddof=1)) if len(d70) > 1 else 0.0,
        "delta_reviews_per_week_mean": float(np.mean(drev)),
        "delta_reviews_per_week_sd": float(np.std(drev, ddof=1)) if len(drev) > 1 else 0.0,
        "delta_overdue_card_days_mean": float(np.mean(dov)),
    }


def _summarize_calibration(
    cals: Sequence[CalibrationResult], seeds: Sequence[int], grid_j: Sequence[int] = SCALE_GRID_J
) -> dict:
    n = len(cals)
    scales = np.array([c.fitted_scale for c in cals], dtype=np.float64)
    j_counts = {str(j): sum(1 for c in cals if c.best_j == j) for j in grid_j}
    j_min, j_max = grid_j[0], grid_j[-1]
    at_low = sum(1 for c in cals if c.best_j == j_min)
    at_high = sum(1 for c in cals if c.best_j == j_max)
    cal_bins_total = {b: sum(c.gaps_by_bin[b] for c in cals) for b in GAP_BIN_NAMES}
    cal_bins_per_seed = {
        str(s): {
            b: sum(c.gaps_by_bin[b] for c in cals if c.seed == s) for b in GAP_BIN_NAMES
        }
        for s in seeds
    }
    return {
        "reviews_per_student": N_CAL_CARDS * 3,
        "total_calibration_reviews": sum(c.review_count for c in cals),
        "n_student_seeds": n,
        "gap_bins_total": cal_bins_total,
        "gap_bins_per_seed": cal_bins_per_seed,
        "scale_distribution": {
            "counts_by_j": j_counts,
            "mean": float(np.mean(scales)),
            "median": float(np.median(scales)),
            "min": float(np.min(scales)),
            "max": float(np.max(scales)),
            "p25": float(np.percentile(scales, 25)),
            "p75": float(np.percentile(scales, 75)),
            "fraction_at_endpoints": (at_low + at_high) / n if n else 0.0,
            "fraction_at_min_endpoint": at_low / n if n else 0.0,
            "fraction_at_max_endpoint": at_high / n if n else 0.0,
        },
    }


def aggregate_results(
    exp: ExperimentResult,
    profiles: Sequence[StudentProfile],
    seeds: Sequence[int],
    arms: Sequence[str] = ARM_NAMES,
    revision_share: float = 0.10,
    unlimited: bool = False,
    grid_min: int = -6,
) -> dict:
    """Aggregate scored rows into frozen JSON structure (no raw student IDs)."""
    grid_j = tuple(range(int(grid_min), 7))
    cap_changed = bool(unlimited or not math.isclose(revision_share, 0.10, rel_tol=0.0, abs_tol=1e-12))
    grid_changed = int(grid_min) != -6
    is_post_hoc = cap_changed or grid_changed
    slow_pace_set, fast_pace_set = map(set, split_pace_halves(profiles))
    all_ids = [p.anon_idx for p in profiles]

    # Index rows by (seed, arm, anon_idx)
    by_seed_arm: dict[tuple[int, str], dict[int, ArmJobResult]] = {}
    for r in exp.rows:
        by_seed_arm.setdefault((r.seed, r.arm), {})[r.anon_idx] = r

    # Within-seed H halves
    h_halves_by_seed: dict[int, tuple[set[int], set[int]]] = {}
    for s in seeds:
        s_cals = [c for c in exp.calibrations if c.seed == s]
        h_halves_by_seed[s] = _split_h_halves(s_cals)

    slices = ("overall", "slow_learners", "fast_learners", "fast_forgetting", "slow_forgetting")
    arms_summary: dict[str, dict] = {}
    for arm in arms:
        per_seed_by_slice: dict[str, dict[str, dict]] = {sl: {} for sl in slices}
        for s in seeds:
            row_map = by_seed_arm[(s, arm)]
            fast_f_set, slow_f_set = h_halves_by_seed[s]
            slice_sets = {
                "overall": set(all_ids),
                "slow_learners": slow_pace_set,
                "fast_learners": fast_pace_set,
                "fast_forgetting": fast_f_set,
                "slow_forgetting": slow_f_set,
            }
            for sl, id_set in slice_sets.items():
                sl_rows = [row_map[i] for i in sorted(id_set)]
                per_seed_by_slice[sl][str(s)] = _summarize_rows(sl_rows)

        arms_summary[arm] = {
            sl: {
                "mean_across_seeds": _mean_across_seeds([per_seed_by_slice[sl][str(s)] for s in seeds]),
                "per_seed": per_seed_by_slice[sl],
            }
            for sl in slices
        }

    # Paired differences
    pair_specs: list[tuple[str, str, str]] = []
    if "one_rung_limit" in arms and "guarded_mix" in arms:
        pair_specs.append(("one_rung_limit_minus_guarded_mix", "one_rung_limit", "guarded_mix"))
    if "ladder" in arms:
        for arm in arms:
            if arm != "ladder":
                pair_specs.append((f"{arm}_minus_ladder", arm, "ladder"))

    paired_diffs: dict[str, dict] = {}
    for label, arm_a, arm_b in pair_specs:
        per_seed_p: dict[str, dict] = {}
        for s in seeds:
            per_seed_p[str(s)] = _paired_summary(by_seed_arm[(s, arm_a)], by_seed_arm[(s, arm_b)], all_ids)
        mean_p = {
            key: sum(per_seed_p[str(s)][key] for s in seeds) / len(seeds)
            for key in (
                "delta_recall_ge_85_mean",
                "delta_recall_ge_70_mean",
                "delta_reviews_per_week_mean",
                "delta_overdue_card_days_mean",
            )
        }
        paired_diffs[label] = {
            "arm_a": arm_a,
            "arm_b": arm_b,
            "mean_across_seeds": mean_p,
            "per_seed": per_seed_p,
        }

    mode_parts: list[str] = []
    if unlimited:
        mode_parts.append("unlimited")
    elif not math.isclose(revision_share, 0.10, rel_tol=0.0, abs_tol=1e-12):
        mode_parts.append(f"revision_share={revision_share:.2f}")
    else:
        mode_parts.append("revision_share=0.10")
    if grid_changed:
        mode_parts.append(f"grid_j=[{grid_j[0]},{grid_j[-1]}]")

    reason_parts: list[str] = []
    if grid_changed:
        reason_parts.append(
            f"Widened personal scale grid to j in [{grid_j[0]}, +{grid_j[-1]}] after seeing 25% of fits "
            "sit at the frozen grid floor j=-6."
        )
    if cap_changed:
        reason_parts.append(
            "Relaxed per-day capacity after seeing all arms budget-bound in the frozen main table "
            "(1,200-2,100 overdue card-days out of 4,032); daily attendance misses (0.15) and 14-day holiday still apply."
        )

    post_hoc_block = (
        {
            "is_post_hoc": True,
            "mode": ", ".join(mode_parts),
            "reason": "POST-HOC sensitivity: " + " ".join(reason_parts),
        }
        if is_post_hoc
        else {
            "is_post_hoc": False,
            "mode": "frozen_main_run",
            "reason": "Frozen SPEC.md protocol (revision_share=0.10, capped weekly slots, grid j=-6..+6).",
        }
    )

    return {
        "note": (
            "All results come from simulated students under the T046 protocol (experiments/t046/SPEC.md). "
            "False Proven is unmeasured here."
        ),
        "post_hoc_sensitivity": post_hoc_block,
        "protocol": {
            "seeds": list(seeds),
            "arms": list(arms),
            "n_students": len(profiles),
            "n_cal_cards": N_CAL_CARDS,
            "n_eval_cards": N_EVAL_CARDS,
            "cal_start_day": CAL_START_DAY,
            "cal_bins": [list(b) for b in CAL_BINS],
            "eval_days": EVAL_DAYS,
            "eval_weeks": EVAL_WEEKS,
            "thresholds": [0.85, 0.70],
            "memory_model": {
                "init_x": TRACE_INIT_X,
                "init_y": TRACE_INIT_Y,
                "fast_ratio": FAST_RATIO,
                "feedback_x": FEEDBACK_X,
                "feedback_y_retrieved": FEEDBACK_Y_RETRIEVED,
                "feedback_y_failed": FEEDBACK_Y_FAILED,
                "p_pass_retrieved": P_PASS_RETRIEVED,
                "p_pass_failed": P_PASS_FAILED,
                "student_hl_log_sd": STUDENT_HL_LOG_SD,
                "card_hl_log_sd": CARD_HL_LOG_SD,
            },
            "calendar": {
                "revision_share": float(revision_share),
                "unlimited_capacity": bool(unlimited),
                "miss_prob": MISS_PROB,
                "holiday_start_range": [HOLIDAY_START_MIN, HOLIDAY_START_MAX],
                "holiday_length": HOLIDAY_LENGTH,
            },
            "policies": {
                "ladder_days": list(LADDER_DAYS),
                "fsrs_retention": FSRS_RETENTION,
                "fsrs_default_weights": list(FSRS_DEFAULT_WEIGHTS),
                "scale_grid_j": list(grid_j),
                "scale_prior_sd": PRIOR_SD,
            },
        },
        "runtime": {
            "elapsed_seconds": round(exp.elapsed_seconds, 3),
            "workers": exp.workers,
            "completed_jobs": exp.completed_jobs,
            "scored_rows": len(exp.rows),
            "total_card_days": sum(r.card_days_total for r in exp.rows),
        },
        "calibration": _summarize_calibration(exp.calibrations, seeds, grid_j=grid_j),
        "arms": arms_summary,
        "paired_differences": paired_diffs,
    }


def _pct(v: float | None) -> str:
    if v is None:
        return "N/A (unlimited)"
    return f"{100.0 * v:.2f}%"


def _pp(v: float) -> str:
    return f"{100.0 * v:+.2f} pp"


def render_table_md(results: dict) -> str:
    """Render human-readable markdown tables clearly labeled as simulated students."""
    proto = results["protocol"]
    rt = results["runtime"]
    seeds = proto["seeds"]
    arms = proto["arms"]
    cal = results["calibration"]
    sd = cal["scale_distribution"]
    ph = results.get("post_hoc_sensitivity", {})
    is_post_hoc = bool(ph.get("is_post_hoc", False))

    title = (
        f"# T046 Review-Timing Results — POST-HOC Sensitivity ({ph.get('mode')}) (Simulated Students)"
        if is_post_hoc
        else "# T046 Review-Timing Results (Simulated Students)"
    )

    lines: list[str] = [
        title,
        "",
        "> **Simulated students only.** All numbers below come from the T046 two-trace memory simulation (`experiments/t046/SPEC.md`) on the 132 dev profiles. False Proven is not measured here.",
    ]
    if is_post_hoc:
        lines.extend([
            "",
            f"> **POST-HOC SENSITIVITY ({ph.get('mode')}):** {ph.get('reason')}",
        ])

    cap_desc = (
        "unlimited on active days (attendance misses & holiday still apply)"
        if proto["calendar"]["unlimited_capacity"]
        else f"revision_share = {proto['calendar']['revision_share']:.2f}"
    )
    lines.extend([
        "",
        f"- **Seeds:** {', '.join(str(s) for s in seeds)} ({proto['n_students']} simulated students x {len(seeds)} seeds = {rt['completed_jobs']} jobs, {rt['scored_rows']} scored rows, {rt['total_card_days']:,} card-days)",
        f"- **Capacity setting:** {cap_desc}",
        f"- **Runtime:** {rt['elapsed_seconds']:.2f} s wall time on {rt['workers']} worker processes",
        f"- **Calibration cost (common pre-day-0 exercise, reported separately):** {cal['reviews_per_student']} reviews/student ({cal['total_calibration_reviews']:,} total across {cal['n_student_seeds']} student-seeds)",
        "",
        "## Overall Summary — 3-Seed Mean (Simulated Students)",
        "",
        "| Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Matched-load: p >= 0.85 per review (cd/rev) | Overdue card-days / student | Capacity util. |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])

    for arm in arms:
        m = results["arms"][arm]["overall"]["mean_across_seeds"]
        lines.append(
            f"| `{arm}` | {_pct(m['recall_ge_85'])} | {_pct(m['recall_ge_70'])} | "
            f"{m['reviews_per_student_week']:.2f} | {m['actual_reviews_mean']:.1f} | "
            f"{100.0 * m['recall_ge_85_per_review']:.3f}% ({m['card_days_ge_85_per_review']:.2f}) | "
            f"{m['overdue_card_days_mean']:.1f} | {_pct(m['capacity_utilization'])} |"
        )

    lines.extend([
        "",
        "## Per-Seed Breakdown (Simulated Students)",
        "",
        "| Seed | Arm | p >= 0.85 | p >= 0.70 | Reviews / student / week | Actual reviews / student | Overdue card-days / student | Capacity util. |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for s in seeds:
        for arm in arms:
            m = results["arms"][arm]["overall"]["per_seed"][str(s)]
            lines.append(
                f"| {s} | `{arm}` | {_pct(m['recall_ge_85'])} | {_pct(m['recall_ge_70'])} | "
                f"{m['reviews_per_student_week']:.2f} | {m['actual_reviews_mean']:.1f} | "
                f"{m['overdue_card_days_mean']:.1f} | {_pct(m['capacity_utilization'])} |"
            )

    lines.extend([
        "",
        "## Fast vs Slow Learners — Profile Pace Halves, 3-Seed Mean (Simulated Students)",
        "",
        "| Arm | Slow p >= 0.85 | Slow p >= 0.70 | Slow rev/wk | Fast p >= 0.85 | Fast p >= 0.70 | Fast rev/wk |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for arm in arms:
        sl = results["arms"][arm]["slow_learners"]["mean_across_seeds"]
        fa = results["arms"][arm]["fast_learners"]["mean_across_seeds"]
        lines.append(
            f"| `{arm}` | {_pct(sl['recall_ge_85'])} | {_pct(sl['recall_ge_70'])} | {sl['reviews_per_student_week']:.2f} | "
            f"{_pct(fa['recall_ge_85'])} | {_pct(fa['recall_ge_70'])} | {fa['reviews_per_student_week']:.2f} |"
        )

    lines.extend([
        "",
        "## Fast vs Slow Forgetting — Within-Seed Half-Life H Halves, 3-Seed Mean (Simulated Students)",
        "",
        "| Arm | Fast-forget (low H) p >= 0.85 | Low H p >= 0.70 | Low H rev/wk | Slow-forget (high H) p >= 0.85 | High H p >= 0.70 | High H rev/wk |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for arm in arms:
        ff = results["arms"][arm]["fast_forgetting"]["mean_across_seeds"]
        sf = results["arms"][arm]["slow_forgetting"]["mean_across_seeds"]
        lines.append(
            f"| `{arm}` | {_pct(ff['recall_ge_85'])} | {_pct(ff['recall_ge_70'])} | {ff['reviews_per_student_week']:.2f} | "
            f"{_pct(sf['recall_ge_85'])} | {_pct(sf['recall_ge_70'])} | {sf['reviews_per_student_week']:.2f} |"
        )

    lines.extend([
        "",
        "## Paired Differences on Same Student/Seed (Simulated Students)",
        "",
        "| Comparison | Scope | Delta p >= 0.85 | Delta p >= 0.70 | Delta rev/wk | Delta overdue card-days |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ])
    for label, pdata in results["paired_differences"].items():
        m = pdata["mean_across_seeds"]
        lines.append(
            f"| `{label}` | 3-seed mean | {_pp(m['delta_recall_ge_85_mean'])} | {_pp(m['delta_recall_ge_70_mean'])} | "
            f"{m['delta_reviews_per_week_mean']:+.2f} | {m['delta_overdue_card_days_mean']:+.1f} |"
        )
        for s in seeds:
            ps = pdata["per_seed"][str(s)]
            lines.append(
                f"| `{label}` | seed {s} | {_pp(ps['delta_recall_ge_85_mean'])} | {_pp(ps['delta_recall_ge_70_mean'])} | "
                f"{ps['delta_reviews_per_week_mean']:+.2f} | {ps['delta_overdue_card_days_mean']:+.1f} |"
            )

    lines.extend([
        "",
        "## Actual Gap Counts Across All Seeds (Simulated Students)",
        "",
        "| Source / Arm | 1–7 days | 8–21 days | 22–27 days | >=28 days |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| `calibration` (prescheduled) | {cal['gap_bins_total']['1-7']:,} | {cal['gap_bins_total']['8-21']:,} | {cal['gap_bins_total']['22-27']:,} | {cal['gap_bins_total']['>=28']:,} |",
    ])
    for arm in arms:
        gb = results["arms"][arm]["overall"]["mean_across_seeds"]["actual_gap_bins_total"]
        lines.append(
            f"| `{arm}` (scored actual) | {gb['1-7']:,} | {gb['8-21']:,} | {gb['22-27']:,} | {gb['>=28']:,} |"
        )

    grid_j = proto["policies"]["scale_grid_j"]
    lines.extend([
        "",
        "## Personal Scale `s` Fit Distribution (Simulated Students)",
        "",
        f"- Mean `s`: {sd['mean']:.3f}, Median: {sd['median']:.3f}, IQR: [{sd['p25']:.3f}, {sd['p75']:.3f}], Range: [{sd['min']:.3f}, {sd['max']:.3f}]",
        f"- Fraction at grid endpoints (`j in {{{grid_j[0]}, +{grid_j[-1]}}}`): {_pct(sd['fraction_at_endpoints'])} (floor `j={grid_j[0]}`: {_pct(sd['fraction_at_min_endpoint'])}, ceiling `j=+{grid_j[-1]}`: {_pct(sd['fraction_at_max_endpoint'])})",
        "",
        "| j | s = 2^(j/4) | Count |",
        "| ---: | ---: | ---: |",
    ])
    for j in grid_j:
        lines.append(f"| {j} | {2.0 ** (j / 4.0):.4f} | {sd['counts_by_j'][str(j)]} |")

    lines.append("")
    return "\n".join(lines)
