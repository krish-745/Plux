"""Pick a winner among the arms of one experiment, by the rules in evals/plans/scorecard.yaml.

    python -m evals.scorecard <results.json> [--config evals/plans/scorecard.yaml] [--json]

A results file holds one experiment:

    {"experiment": "A1", "stage": "mastery", "baseline": "prd_bar", "harness": "sim-1@<commit>",
     "arms": {"prd_bar":  {"complexity": 1, "metrics": {"false_proven": [0.08, 0.09, 0.07], ...}},
              "beta_lcb": {"complexity": 2, "metrics": {...}}}}

`stage` is personalisation, adaptation, mastery, or "all" (a full pipeline, scored per stage and combined with the
stage weights). Each metric is a number or a list of per-seed numbers.

The rules, in order:
1. Gates: an arm that fails one is out. An unreported gate makes the result provisional.
2. Score: each metric against the baseline, as direction * (arm - baseline) / scale, clipped to [-1, 1].
   A difference inside the seed-to-seed spread is a tie (0). Missing metrics are listed, and their weight is left out.
3. Veto: an arm at least veto_score below the baseline on a metric weighted >= veto_weight cannot win.
4. Winner: the highest positive score. Within tie_margin of it, the simplest arm wins. None positive: the baseline.
5. Sensitivity: each weight moved by +-sensitivity. If the winner flips, it is the leads' call, not the metric's.
"""
from __future__ import annotations

import argparse
import json
import operator
import statistics
import sys
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parent / "plans" / "scorecard.yaml"
OPS = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}


def load_config(path=CONFIG):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _values(v):
    return [float(x) for x in v] if isinstance(v, list) else [float(v)]


def _mean(v):
    return statistics.fmean(_values(v))


def _spread(v):
    vals = _values(v)
    return statistics.stdev(vals) if len(vals) > 1 else 0.0


def gate_check(arm, base, cfg):
    """(failures, unchecked) for one arm's metrics."""
    failures, unchecked = [], []
    for g in cfg.get("gates", []):
        if not _has(arm, g["metric"]):
            unchecked.append(g["metric"])
        elif not OPS[g["op"]](_mean(arm[g["metric"]]), g["value"]):
            failures.append(f"{g['metric']} {_mean(arm[g['metric']]):g} (needs {g['op']} {g['value']})")
    for g in cfg.get("relative_gates", []):
        m = g["metric"]
        if _has(arm, m) and _has(base, m) and _mean(arm[m]) - _mean(base[m]) > g["max_increase"]:
            failures.append(f"{m} +{_mean(arm[m]) - _mean(base[m]):g} over baseline (limit +{g['max_increase']})")
    return failures, unchecked


def metric_score(arm_v, base_v, spec):
    """Score of one metric against the baseline, in [-1, 1]; 0 when the gap is inside the noise."""
    sign = 1 if spec["better"] == "higher" else -1
    diff = sign * (_mean(arm_v) - _mean(base_v))
    if abs(diff) <= max(_spread(arm_v), _spread(base_v)):
        return 0.0
    return max(-1.0, min(1.0, diff / spec["scale"]))


def _has(doc, name):
    v = doc.get(name)
    return v is not None and (not isinstance(v, list) or (v and all(x is not None for x in v)))


def stage_score(arm, base, specs, weights, missing_penalty=None):
    """(weighted score, per-metric scores, missing metric names) for one stage.

    A metric neither side reports is left out. One the baseline reports and the arm doesn't scores missing_penalty,
    so an arm can't escape a metric by never reaching it (I-502: "never say Proven" had no checks_to_proven).
    """
    scores, missing = {}, []
    for name, spec in specs.items():
        if _has(arm, name) and _has(base, name):
            scores[name] = metric_score(arm[name], base[name], spec)
        elif _has(base, name) and missing_penalty is not None:
            scores[name] = float(missing_penalty)
            missing.append(name)
        else:
            missing.append(name)
    total = sum(weights[n] for n in scores)
    weighted = sum(weights[n] * s for n, s in scores.items()) / total if total else 0.0
    return weighted, scores, missing


def score_arms(results, cfg, weights=None):
    stage = results["stage"]
    stages = list(cfg["stages"]) if stage == "all" else [stage]
    weights = weights or {(st, n): s["weight"] for st in cfg["metrics"] for n, s in cfg["metrics"][st].items()}
    base = results["arms"][results["baseline"]]["metrics"]
    out = {}
    for name, arm_doc in results["arms"].items():
        arm = arm_doc["metrics"]
        failures, unchecked = gate_check(arm, base, cfg)
        per_stage, metrics, missing, veto = {}, {}, [], []
        for st in stages:
            specs = cfg["metrics"][st]
            w = {n: weights[(st, n)] for n in specs}
            s, ms, miss = stage_score(arm, base, specs, w, cfg.get("missing_penalty"))
            per_stage[st] = s
            metrics.update(ms)
            missing += miss
            veto += [n for n, v in ms.items() if v <= cfg.get("veto_score", -1e-9) and specs[n]["weight"] >= cfg["veto_weight"]]
        sw = cfg["stages"]
        score = sum(sw[st] * per_stage[st] for st in stages) / sum(sw[st] for st in stages)
        out[name] = {"score": round(score, 4), "stages": {k: round(v, 4) for k, v in per_stage.items()},
                     "metrics": {k: round(v, 4) for k, v in metrics.items()}, "missing": missing,
                     "gate_failures": failures, "gates_unchecked": unchecked, "vetoed_by": veto,
                     "complexity": arm_doc.get("complexity", 0)}
    return out


def pick(scored, baseline, tie_margin):
    eligible = {n: a for n, a in scored.items()
                if n != baseline and not a["gate_failures"] and not a["vetoed_by"] and a["score"] > 0}
    if not eligible:
        return baseline
    top = max(a["score"] for a in eligible.values())
    close = [n for n, a in eligible.items() if top - a["score"] <= tie_margin + 1e-9]
    return min(close, key=lambda n: (scored[n]["complexity"], -scored[n]["score"], n))


def sensitivity(results, cfg, winner):
    base_w = {(st, n): s["weight"] for st in cfg["metrics"] for n, s in cfg["metrics"][st].items()}
    flips = []
    for key in base_w:
        for delta in (cfg["sensitivity"], -cfg["sensitivity"]):
            w = dict(base_w)
            w[key] = max(0, w[key] + delta)
            other = pick(score_arms(results, cfg, w), results["baseline"], cfg["tie_margin"])
            if other != winner:
                flips.append({"metric": key[1], "stage": key[0], "delta": delta, "winner": other})
    return flips


def decide(results, cfg=None):
    cfg = cfg or load_config()
    scored = score_arms(results, cfg)
    winner = pick(scored, results["baseline"], cfg["tie_margin"])
    flips = sensitivity(results, cfg, winner)
    provisional = bool(scored[winner]["gates_unchecked"])
    if winner == results["baseline"]:
        verdict = "baseline, no clear winner"
    elif flips:
        verdict = "leads' call: the winner depends on the weights"
    else:
        verdict = "winner"
    return {"experiment": results.get("experiment"), "harness": results.get("harness"), "winner": winner,
            "verdict": verdict, "provisional": provisional, "flips": flips, "arms": scored,
            "config_status": cfg.get("status")}


def _print(d):
    print(f"{d['experiment']} ({d['harness']}): {d['verdict']} -> {d['winner']}"
          + (" [provisional: gates unreported]" if d["provisional"] else "") + f"  [config {d['config_status']}]")
    for name, a in sorted(d["arms"].items(), key=lambda kv: -kv[1]["score"]):
        flags = []
        if a["gate_failures"]:
            flags.append("OUT " + "; ".join(a["gate_failures"]))
        if a["vetoed_by"]:
            flags.append("veto " + ", ".join(a["vetoed_by"]))
        if a["missing"]:
            flags.append("not measured " + ", ".join(a["missing"]))
        print(f"  {name:<24} {a['score']:+.3f}  " + "  ".join(flags))
    for f in d["flips"]:
        print(f"  flip: {f['metric']} {f['delta']:+d} -> {f['winner']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("results")
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    d = decide(json.loads(Path(a.results).read_text(encoding="utf-8")), load_config(a.config))
    print(json.dumps(d, indent=2)) if a.json else _print(d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
