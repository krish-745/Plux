"""E5: aggregate raw_<tag>.json into the results table (markdown printed, JSON saved)."""
import json
import statistics as S
import sys
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out" / "e5"


def main(tag="main"):
    raw = json.loads((OUT / f"raw_{tag}.json").read_text())
    by = defaultdict(list)
    for r in raw["runs"]:
        by[r["arm"]].append(r)
    ctrl = {(r["sid"], r["seed"]): r for r in by.get("control", [])}
    rows = {}
    for arm, rs in by.items():
        done = [w for r in rs for w in r["week_rows"] if not w["skipped"]]
        rev_min = S.fmean(w["review"] for w in done)
        budget = S.fmean(w["budget"] for w in done)
        share_w = [w["review"] / w["budget"] for w in done]
        learn = S.fmean(w["total"] - w["review"] for w in done)
        pushed = []
        for r in rs:
            c = ctrl.get((r["sid"], r["seed"]))
            if c and arm != "control":
                a = [w["total"] - w["review"] for w in r["week_rows"] if not w["skipped"]]
                b = [w["total"] - w["review"] for w in c["week_rows"] if not w["skipped"]]
                pushed.append(S.fmean(b) - S.fmean(a))
        revs = [v for r in rs for v in r["reviews"]]
        fades = [v for v in revs if v["true"] < 0.70]
        rows[arm] = dict(
            runs=len(rs), proven_ever=S.fmean(r["proven_ever"] for r in rs), reviews_per_run=S.fmean(len(r["reviews"]) for r in rs),
            review_min_per_week=round(rev_min, 2), budget_min=round(budget, 1),
            review_share_mean=round(S.fmean(share_w), 4), review_share_max=round(max(share_w), 4),
            learning_min_per_week=round(learn, 1),
            learning_pushed_out_vs_control=round(S.fmean(pushed), 2) if pushed else None,
            reviews=len(revs), review_fail_rate=round(sum(not v["passed"] for v in revs) / max(1, len(revs)), 3),
            fades_total=len(fades), fades_caught=sum(not v["passed"] for v in fades),
            passed_while_faded=sum(v["passed"] for v in fades),
            failed_while_ok=sum((not v["passed"]) and v["true"] >= 0.70 for v in revs),
            lapsed_days=round(S.fmean(r["lapsed_days"] for r in rs), 1), proven_end=round(S.fmean(r["proven_end"] for r in rs), 2),
            proven_end_lapsed=round(S.fmean(r["proven_end_lapsed"] for r in rs), 2),
            review_due=round(S.fmean(r["review_due"] for r in rs), 2), demotions=round(S.fmean(r["demotions"] for r in rs), 2),
            targets_ok=round(S.fmean(r["targets_ok"] for r in rs), 2), targets=round(S.fmean(r["targets"] for r in rs), 1),
            target_mean=round(S.fmean(r["target_mean"] for r in rs), 4),
            skipped_weeks=round(S.fmean(sum(w["skipped"] for w in r["week_rows"]) for r in rs), 2),
            invalid=sum(w.get("invalid", 0) for r in rs for w in r["week_rows"]),
            reviews_skipped_by_time_or_cap=sum(w["review_skipped"] for r in rs for w in r["week_rows"]),
        )
    # per-week curve of review share, all review arms
    (OUT / f"summary_{tag}.json").write_text(json.dumps(dict(provenance=raw["provenance"], params=raw["params"], arms=rows), indent=1))
    print(json.dumps(rows, indent=1))
    # worst cases: biggest review share in a week, a fade the review missed, a demoted topic
    worst = []
    for r in raw["runs"]:
        for w in r["week_rows"]:
            if not w["skipped"] and w["budget"]:
                worst.append((w["review"] / w["budget"], r["arm"], r["sid"], r["seed"], w["week"], w["review"]))
    print("top review-share weeks", sorted(worst, reverse=True)[:3])
    miss = [(v["true"], r["arm"], r["sid"], r["seed"], v["week"], v["node"]) for r in raw["runs"] for v in r["reviews"] if v["passed"] and v["true"] < 0.70]
    print("faded but passed", sorted(miss)[:3])
    bad = [(r["lapsed_days"], r["arm"], r["sid"], r["seed"]) for r in raw["runs"]]
    print("most lapsed days", sorted(bad, reverse=True)[:3])


if __name__ == "__main__":
    main(*sys.argv[1:])
