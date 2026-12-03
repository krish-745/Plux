"""Fit and tune Improved Prototype_2 IRT + FSRS strictly on the 4x development split."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from engine.fsrs import DEFAULT_WEIGHTS
from experiments.prototype_2 import calibrate, item_params, memory
from experiments.prototype_2.benchmark_sim.arms import IntegrationCode
from experiments.prototype_2.benchmark_sim.tune_irt_release import fit_format
from experiments.prototype_2.config import Config
from experiments.prototype_2.simulated_learner_suite_4x.benchmark_4x import (
    RELEASE_DIR,
    SUITE_DIR,
    IrtArm4x,
    Release4x,
    fit_fsrs_on_dev,
    group,
    parse_utc,
    read_jsonl,
    run_arms_parallel,
    summarize_arm,
)


class DevTraceArm(IrtArm4x):
    def __init__(self, graph, case, cfg, weights, calibrated_b=None, use_topic_claims=False):
        super().__init__(graph, case, cfg, weights, calibrated_b=calibrated_b, use_topic_claims=use_topic_claims)
        self.practice_rows = {}

    def apply_answer(self, skill, event):
        row = super().apply_answer(skill, event)
        if event.question_id not in self.seen and not event.not_covered:
            if row["independent_recall"] and row["weight"] > 0:
                self.practice_rows[event.event_id] = row
        return row


def replay_dev_practice(release: Release4x, dev_ids: list[str], cfg: Config, weights: tuple, calibrated_b=None):
    sessions = group(read_jsonl(RELEASE_DIR / "sessions.jsonl"), "case_id")
    opportunities = group(read_jsonl(RELEASE_DIR / "opportunities.jsonl"), "session_id")
    events = group(read_jsonl(RELEASE_DIR / "events.jsonl"), "opportunity_id")

    practice_answers = defaultdict(list)
    format_obs = defaultdict(list)

    for cid in dev_ids:
        arm = DevTraceArm(release.graph, release.cases[cid], cfg, weights, calibrated_b=calibrated_b, use_topic_claims=True)
        entries = iter(sorted(release.entries[cid], key=lambda e: e["entered_at"]))
        entry = next(entries, None)
        for ses in sorted(sessions[cid], key=lambda s: s["started_at"]):
            if ses["kind"] != "study":
                continue
            for opp in sorted(opportunities[ses["session_id"]], key=lambda o: o["presented_at"]):
                while entry is not None and entry["entered_at"] <= opp["presented_at"]:
                    arm.enter([entry])
                    entry = next(entries, None)
                qid = opp["question_id"]
                q = release.bank.question_by_id[qid]
                evts = sorted(events.get(opp["opportunity_id"], ()), key=lambda e: e["event_index"])
                arm.grade(
                    q["skill_id"],
                    SimpleNamespace(opportunity=opp, events=evts, closed_at=parse_utc(opp["closed_at"])),
                    release.expected[qid],
                )
        for row in arm.practice_rows.values():
            var = memory.var_eff(row["var_before"], row["recall_before"], cfg) + cfg.process_noise
            practice_answers[row["question_id"]].append(
                calibrate.Answer(row["theta_before"], var, row["y"], row["weight"], row["a"], row["c"])
            )
            fmt = release.graph.items[row["question_id"]]["format"]
            format_obs[fmt].append((row["theta_before"] - row["b"], row["c"], row["y"], row["weight"]))

    return practice_answers, format_obs


def score_candidate(summary: dict) -> float:
    """Balanced composite score on development split (higher is better)."""
    interim = summary["assessment"]["interim"]["accuracy"] or 0.0
    final = summary["assessment"]["final"]["accuracy"] or 0.0
    delayed = summary["assessment"]["delayed"]["accuracy"] or 0.0
    false_rate = summary["proofs"]["false_rate"] or 1.0
    genuine = summary["proofs"]["genuine"] or 0
    mae_avg = sum(summary["mastery_mae"].values()) / max(1, len(summary["mastery_mae"]))
    ll = summary["heldout_logloss"] or 1.0
    # Prioritize held-out accuracy, low false proof rate, healthy genuine proof throughput, low MAE & log-loss
    return (
        2.5 * interim
        + 2.5 * final
        + 2.5 * delayed
        - 1.20 * false_rate
        + 0.00012 * genuine
        - 1.20 * mae_avg
        - 0.30 * ll
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integration-root", type=Path, default=Path("/tmp/funda-new-sim-integration"))
    parser.add_argument("--out", type=Path, default=RELEASE_DIR / "tuned_irt_config.json")
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()

    release = Release4x()
    base_cfg = Config()
    code = IntegrationCode(args.integration_root)
    cap = code.settings.REVIEW_CAP_PER_WEEK

    partitions = group(release.cases.values(), "learner_id")
    dev_ids = [c["case_id"] for lid, part in partitions.items() if release.learners[lid] == "development" for c in part]

    print(f"Step 1: Fitting FSRS weights on {len(dev_ids)} dev cases...", flush=True)
    fsrs = fit_fsrs_on_dev(release, base_cfg, dev_ids, cap)
    weights = fsrs["active"]
    print(f"FSRS {fsrs['action']} ({fsrs['reviews']})", flush=True)

    print("Step 2: Fitting format parameters (a_by_format, guess_odds_by_format) & item difficulties on dev traces...", flush=True)
    p_ans, fmt_obs = replay_dev_practice(release, dev_ids, base_cfg, weights)
    fmt_fits = {fmt: fit_format(rows, base_cfg.a_default, fit_a=True, fit_c=True) for fmt, rows in sorted(fmt_obs.items())}
    a_by_fmt = {fmt: round(v["a"], 4) for fmt, v in fmt_fits.items()}
    c_odds_by_fmt = {fmt: round(v["guess_odds_multiplier"], 4) for fmt, v in fmt_fits.items()}

    # Calibrate per-item b across dev practice answers
    seeds = {qid: item_params.to_b(q["difficulty"], base_cfg) for qid, q in release.graph.items.items()}
    raw_cal = {
        qid: calibrate.item_update(b0, base_cfg.item_var0, p_ans[qid], base_cfg)[0]
        for qid, b0 in seeds.items()
        if qid in p_ans
    }
    mean_shift = (sum(raw_cal[q] - seeds[q] for q in raw_cal) / len(raw_cal)) if raw_cal else 0.0
    calibrated_b = {
        qid: round((raw_cal[qid] - mean_shift) if qid in raw_cal else seeds[qid], 4)
        for qid in seeds
    }
    print(f"Format fits: a={a_by_fmt}, guess_odds={c_odds_by_fmt}, calibrated_items={len(calibrated_b)}", flush=True)

    # Regularize format discrimination moderately toward 0.80 so Fisher info keeps theta responsive
    a_by_fmt_reg = {fmt: round(0.55 * v["a"] + 0.45 * 1.0, 4) for fmt, v in fmt_fits.items()}
    a_eff_ref = round(sum(a_by_fmt_reg.values()) / len(a_by_fmt_reg), 4)

    # Step 3: Principled candidate sweep strictly on the 192-case development split
    s72_cfg = replace(
        base_cfg,
        sigma_pop=0.72,
        var_max=0.5184,
        var_floor_prior=0.23,
        diag_stop_var=0.34,
        claim_confident_var=0.46,
        claim_rusty_var=0.41,
        claim_never_var=0.26,
        max_step=2.0,
        forget_kappa=1.0,
        process_noise=0.045,
        forget_theta_beta=0.85,
        marginalize_var=True,
        desired_retention=0.86,
        lcb_z=0.80,
        proven_bar=0.80,
        proven_min_items=3,
    )
    s70_cfg = replace(
        base_cfg,
        sigma_pop=0.70,
        var_max=0.49,
        var_floor_prior=0.22,
        diag_stop_var=0.32,
        claim_confident_var=0.44,
        claim_rusty_var=0.39,
        claim_never_var=0.24,
        max_step=2.0,
        forget_kappa=1.0,
        process_noise=0.045,
        forget_theta_beta=0.85,
        marginalize_var=True,
        desired_retention=0.86,
        lcb_z=0.80,
        proven_bar=0.80,
        proven_min_items=3,
    )

    candidates: dict[str, tuple[Config, tuple, dict | None, bool]] = {
        "cand_coldstart_v1": (base_cfg, DEFAULT_WEIGHTS, None, False),
        "cand_v1_stricter_bar": (
            replace(base_cfg, lcb_z=0.72, proven_bar=0.82),
            DEFAULT_WEIGHTS,
            None,
            False,
        ),
        "cand_v1_guess_fmt_claims": (
            replace(base_cfg, guess_odds_by_format=c_odds_by_fmt, claims_pull=True),
            DEFAULT_WEIGHTS,
            None,
            True,
        ),
        "cand_v1_dev_fsrs": (
            replace(base_cfg, forget_theta_beta=0.55),
            weights,
            None,
            False,
        ),
        "cand_s72_balanced": (s72_cfg, DEFAULT_WEIGHTS, None, False),
        "cand_s70_low_false": (s70_cfg, DEFAULT_WEIGHTS, None, False),
        "cand_s72_guess_claims": (
            replace(s72_cfg, guess_odds_by_format=c_odds_by_fmt, claims_pull=True),
            DEFAULT_WEIGHTS,
            None,
            True,
        ),
    }

    arm_specs = {
        name: ("irt", cfg, w_tup, cal_b, use_top, cap)
        for name, (cfg, w_tup, cal_b, use_top) in candidates.items()
    }
    print(f"Step 3: Evaluating {len(arm_specs)} improved candidates on {len(dev_ids)} dev cases...", flush=True)
    raw = run_arms_parallel(dev_ids, arm_specs, args.integration_root, workers=args.workers)

    scored = []
    for name, rows in raw.items():
        s = summarize_arm(rows)
        sc = score_candidate(s)
        scored.append((sc, name, s))
        print(
            f"  {name:24s} score={sc:.4f} "
            f"int={s['assessment']['interim']['accuracy']:.4f} "
            f"fin={s['assessment']['final']['accuracy']:.4f} "
            f"del={s['assessment']['delayed']['accuracy']:.4f} "
            f"gen={s['proofs']['genuine']:4d} "
            f"false_r={s['proofs']['false_rate']:.4f} "
            f"mae_del={s['mastery_mae']['delayed']:.4f} "
            f"ll={s['heldout_logloss']:.4f}",
            flush=True,
        )

    scored.sort(key=lambda x: x[0], reverse=True)
    best_sc, best_name, best_summary = scored[0]
    best_cfg, best_weights, best_cal_b, best_use_top = candidates[best_name]
    print(f"\nBest dev candidate: {best_name} (score={best_sc:.4f})", flush=True)

    payload = {
        "best_candidate": best_name,
        "score": best_sc,
        "config": best_cfg.to_json(),
        "fsrs_weights": list(best_weights),
        "calibrated_b": best_cal_b,
        "use_topic_claims": best_use_top,
        "format_fits": fmt_fits,
        "dev_summary": best_summary,
    }
    args.out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
