"""Score the frozen independent handoff release with cold and empirical item parameters."""

import argparse
from collections import Counter, defaultdict
from dataclasses import replace
import gzip
import json
from math import log
from pathlib import Path
from statistics import median

from experiments.prototype_2 import belief, item_params
from experiments.prototype_2.benchmark_sim.arms import LabGraph
from experiments.prototype_2.config import Config
from experiments.prototype_2.engine import Core
from experiments.prototype_2.evidence import AnswerEvent
from experiments.prototype_2.mastery import SkillState
from experiments.prototype_2.memory import Fsrs
from experiments.prototype_2.simulated_learner_suite_4x.generator import sha256_file
from experiments.prototype_2.simulated_learner_suite_4x.learner_model import parse_utc
from experiments.unified_loop import calibration, diagnostic_models

SUITE = Path(__file__).resolve().parents[1] / "prototype_2" / "simulated_learner_suite_4x"
HANDOFF = 4


def load_release(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    out = {}
    for filename, receipt in manifest["files"].items():
        path = directory / filename
        if sha256_file(path) != receipt["sha256"]:
            raise ValueError(f"Trace changed after generation: {filename}")
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            rows = list(map(json.loads, stream))
        if len(rows) != receipt["rows"]:
            raise ValueError(f"Trace row count differs: {filename}")
        out[filename.split(".")[0]] = rows
    learning = {r["learner"] for r in out["development"]}
    evaluating = {r["learner"] for r in out["evaluation"]}
    if learning & evaluating or not {r["learner"] for r in out["calibration"]} <= learning:
        raise ValueError("Calibration, training, and held-out learner split failed")
    for row in (*out["development"], *out["evaluation"]):
        history = row["history"]
        ids = {record["question"] for record in history}
        if len(ids) != len(history) or any(
            point["attempts"] > len(history) or any(q in ids for q, _, _ in point["responses"])
            for point in row["probes"]
        ):
            raise ValueError("History and independent probes overlap")
    return manifest, out


def fit_bank(rows, parameters, bank, cfg):
    train = defaultdict(list)
    validate = defaultdict(list)
    learners = sorted({row["learner"] for row in rows}, key=lambda u: calibration.stable_order("audit", u))
    reserved = set(learners[::4])
    for row in rows:
        (validate if row["learner"] in reserved else train)[row["skill"]].append(row["responses"])
    fits = {}
    audit = Counter()
    for skill, observations in train.items():
        estimates = calibration.fit_pilot([tuple(r.items()) for r in observations], parameters, cfg)
        ready = {q: e for q, e in estimates.items() if e.ready()}
        fits.update(ready)
        practice = sorted((q for q in ready if bank[q]["split"] == "practice"),
                          key=lambda q: calibration.stable_order("reference", q))
        references = set(practice[:8])
        for row in validate[skill]:
            reference = tuple((q, row[q]) for q in references if q in row)
            if len(reference) < 4:
                continue
            ref_order = sorted(reference)
            empirical = calibration.ability(ref_order, ready, parameters)
            authors = {q: calibration.Estimate(parameters[q].b, 0.0, 0) for q, _ in ref_order}
            authored = calibration.ability(ref_order, authors, parameters)
            for q, y in row.items():
                if q not in ready or q in references:
                    continue
                p = parameters[q]
                a = belief.p_right(empirical[0], p.a, ready[q].difficulty, p.c, empirical[1])
                b = belief.p_right(authored[0], p.a, p.b, p.c, authored[1])
                n = belief.p_right(empirical[0], p.a, 0.0, p.c, empirical[1])
                audit.update(n=1, empirical=(a - y) ** 2, authored=(b - y) ** 2, neutral=(n - y) ** 2)
    return fits, {
        "fit_learners": len(learners) - len(reserved), "calibration_audit_learners": len(reserved),
        "ready_practice": sum(bank[q]["split"] == "practice" for q in fits),
        "ready_holdout": sum(bank[q]["split"] == "holdout" for q in fits),
        "common_audit_responses": audit["n"],
        "audit_brier": {name: audit[name] / audit["n"] for name in ("authored", "neutral", "empirical")},
    }


def track(losses, variant, panel, estimates, core, params, weights, fitted):
    cfg = core.cfg
    skill = panel["skill"]
    start = parse_utc(panel["start"])
    theta = median(params[q].b for q in core.kg.skill_questions(skill)) + cfg.mu_pop
    state = SkillState(panel["learner"], skill, theta, cfg.sigma_pop ** 2, theta - cfg.mu_pop, updated_at=start)
    fsrs = Fsrs(weights)
    lkt = diagnostic_models.Counts(fitted, recent=True)
    advanced = 0
    for point in panel["probes"]:
        while advanced < point["attempts"]:
            row = panel["history"][advanced]
            at = parse_utc(row["at"])
            qid = row["question"]
            answer = AnswerEvent(f"{panel['case']}/{skill}/{advanced}", panel["learner"], qid, bool(row["correct"]),
                                 at, time_spent_s=row["active_ms"] / 1_000 if row["active_ms"] else None,
                                 session_id=row["session"])
            # The panel has an already-validated, independent first attempt at every history row.
            observation, = core.observations(answer)
            state, _ = core.step(state, observation, at, True, fsrs)
            lkt.observe(params[qid], bool(row["correct"]), observation.w)
            advanced += 1
        view = core.view(state, parse_utc(point["at"]), 1.0)
        for q, group, y in point["responses"]:
            if group == "cold" and q in estimates:
                raise ValueError("A cold item leaked into calibration")
            if group == "warm" and q not in estimates:
                group = "warm_unready"
            p = params[q]
            theta_eff = view.theta - cfg.forget_theta_beta * (1.0 - view.recall)
            variance = view.var if cfg.marginalize_var else 0.0
            irt = belief.p_right(theta_eff, p.a, p.b, p.c, variance)
            counts = lkt.predict(p)
            hybrid = counts if advanced < HANDOFF else irt
            for name, predicted in (("irt_fsrs", irt), ("lkt_only", counts), ("lkt_to_irt", hybrid)):
                predicted = min(1 - 1e-6, max(1e-6, predicted))
                for stratum in ("all", group):
                    losses[variant, name, point["label"], stratum].update(
                        n=1, brier=(predicted-y) ** 2, logloss=-log(predicted if y else 1-predicted),
                        predicted=predicted, correct=y)
            if advanced == HANDOFF and point["label"] == str(HANDOFF):
                losses[variant, "handoff_jump", point["label"], group].update(
                    n=1, brier=(irt-y) ** 2 - (counts-y) ** 2, logloss=0.0,
                    predicted=abs(irt-counts), correct=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=SUITE / "release_handoff_v1")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest, data = load_release(args.data)
    bank_path = SUITE / "expanded_bank"
    source_path = SUITE / "release_durable_recall" / "manifest.json"
    if sha256_file(source_path) != manifest["source_manifest_sha256"]:
        raise ValueError("Source suite manifest differs")
    source = json.loads(source_path.read_text())
    for name, meta in source["reference_files"].items():
        if sha256_file(bank_path / name) != meta["sha256"]:
            raise ValueError(f"Public question bank changed: {name}")
    bank = {q["id"]: q for q in map(json.loads, (bank_path / "questions.jsonl").read_text().splitlines())}
    skills = json.loads((bank_path / "skills.json").read_text())
    graph = LabGraph(skills, list(bank.values()))
    tuned_path = SUITE / "release" / "tuned_irt_config.json"
    tuned = json.loads(tuned_path.read_text())
    cfg = replace(Config.from_json(tuned["config"]), attempt_evidence=True)
    weights = tuple(tuned["fsrs_weights"])
    authored = {q: item_params.item_params(q, *graph.question(q), cfg) for q in bank}
    estimates, audit = fit_bank(data["calibration"], authored, bank, cfg)
    parameters = {
        "authored": authored,
        "neutral": {q: replace(p, b=0.0) for q, p in authored.items()},
        "calibrated": {q: replace(p, b=estimates[q].difficulty if q in estimates else 0.0)
                       for q, p in authored.items()},
    }
    losses = defaultdict(Counter)
    coefficients = {}
    for version, params in parameters.items():
        items = item_params.ItemBank(1, {q: p.b for q, p in params.items()}, {}, lambda q: params[q].b)
        core = Core(graph, cfg, weights, items)
        histories = [[(params[row["question"]], row["correct"]) for row in panel["history"]]
                     for panel in data["development"]]
        fitted = diagnostic_models.fit_counts(histories, recent=True)
        coefficients[version] = fitted
        for panel in data["evaluation"]:
            track(losses, version, panel, estimates, core, params, weights, fitted)
        print(f"Scored {version} on {len(data['evaluation'])} frozen panels", flush=True)
    scores = {}
    jumps = {}
    for (variant, model, step, group), counts in losses.items():
        n = counts["n"]
        if model == "handoff_jump":
            jumps.setdefault(variant, {})[group] = {
                "n": n, "brier_irt_minus_lkt": counts["brier"] / n,
                "mean_absolute_probability_change": counts["predicted"] / n,
            }
            continue
        scores.setdefault(variant, {}).setdefault(model, {}).setdefault(step, {})[group] = {
            "n": n, "brier": counts["brier"] / n, "logloss": counts["logloss"] / n,
            "mean_prediction": counts["predicted"] / n, "observed_rate": counts["correct"] / n,
        }
    result = {
        "manifest_sha256": sha256_file(args.data / "manifest.json"),
        "irt_config_sha256": sha256_file(tuned_path), "quality": manifest["quality"],
        "calibration": audit, "handoff_after_attempts": HANDOFF,
        "evaluation_learners": len({row["learner"] for row in data["evaluation"]}),
        "evaluation_cases": len({row["case"] for row in data["evaluation"]}),
        "evaluation_panels": len(data["evaluation"]), "count_coefficients": coefficients, "scores": scores,
        "handoff_jump": jumps,
        "item_snapshot": {q: {"difficulty": e.difficulty, "variance": e.variance, "responses": e.n}
                          for q, e in sorted(estimates.items())},
    }
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
