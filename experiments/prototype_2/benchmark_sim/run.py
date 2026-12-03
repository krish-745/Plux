"""Paired closed-loop benchmark of mastery updates and review scheduling."""

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from random import Random
from statistics import fmean

from engine.fsrs import DEFAULT_WEIGHTS, adopt_if_better, fit_pooled
from experiments.prototype_2.config import Config
from experiments.prototype_2.tuner import held_out

from .arms import Integration, IntegrationCode, LabGraph, Prototype2
from .build import BANK, DAYS, RESPONSE_SEEDS, WORLDS
from .responses import Cohort, draw

FRESH_BAR = 0.80
FALSE_LIMIT = 0.05
CHECKPOINTS = (28, 56, 84, 112, 140, 167)
CONFIGS = {
    "stock_irt": Config(),
    "three_passes": replace(Config(), proven_min_items=3),
    "cautious_irt": replace(Config(), proven_min_items=3, lcb_z=1.282),
    "weak_prior": replace(Config(), proven_min_items=3, lcb_z=1.282,
                          rho_self_all=0.15, rho_self_area=0.25, rho_pre_up=0.10),
    "higher_proof_bar": replace(Config(), proven_min_items=3, lcb_z=1.282, proven_bar=0.86),
}


def fsrs_fit(cohort, graph, ids):
    fit, validate = [], []
    for learner in ids:
        seed, world = RESPONSE_SEEDS[0], WORLDS[0]
        run = cohort.new_run(learner, seed, world)
        profile = run.public_profile()
        arm = Prototype2(graph, profile, CONFIGS["stock_irt"], DEFAULT_WEIGHTS, collect_history=True)
        # Use a common fixed calibration calendar across learners. Each student does six cards.
        skills = sorted(graph.skills, key=lambda s: draw("calibration-skill", learner, s))[:6]
        schedule = profile["available_minutes_by_day"]
        available = [minutes*60 for minutes in schedule]
        day = 0
        for j, target in enumerate((0, 3, 13, 35)):
            day = max(day + int(j > 0), target)
            for n, skill in enumerate(skills):
                question = graph.by_skill[skill][(j * 5 + n) % 18]
                while round(run.practice_minutes(question, day)*60) > available[day]:
                    day += 1
                available[day] -= round(run.practice_minutes(question, day)*60)
                arm.observe(skill, run.practice(question, day), j*len(skills)+n)
        group = validate if held_out(learner, arm.cfg.tune_held_out_share) else fit
        group.extend(arm.history.values())
    counts = {"fit": sum(map(len, fit)), "validation": sum(map(len, validate))}
    assert sum(counts.values()) >= CONFIGS["stock_irt"].tune_min_reviews and all(counts.values()), counts
    print(f"FSRS batch logs ready {counts}", flush=True)
    fitted = fit_pooled(fit)
    guard = adopt_if_better(fitted["weights"], validate)
    return {
        "counts": counts, "guard": guard, "candidate_weights": fitted["weights"],
        "active_weights": fitted["weights"] if guard["adopt"] else DEFAULT_WEIGHTS,
        "weights_at_bounds": fitted["edge"], "scope": "pooled weights on development learners only",
    }


def fresh_check(cohort, run, day):
    return fmean(run.probe(q, day).correct for q in cohort.heldout_ids())


class Episode:
    """One engine and one independent learner under the shared lab dispatcher."""

    def __init__(self, cohort, graph, factory, learner, seed, world, review_cap, evaluation):
        self.cohort, self.graph = cohort, graph
        self.learner, self.seed, self.world = learner, seed, world
        self.run = cohort.new_run(learner, seed, world)
        profile = self.run.public_profile()
        self.arm = factory(graph, profile)
        self.schedule = profile["available_minutes_by_day"]
        self.order = {s: draw("skill-order", learner, s) for s in graph.skills}
        self.attempts, self.formats = Counter(), Counter()
        self.first, self.fresh = {}, {}
        self.questions = self.reviews = self.right = self.study_seconds = self.week_reviews = 0
        self.review_cap = review_cap
        self.evaluation = evaluation
        self.proof_pool = "holdout" if evaluation else "practice"

    def start_day(self, day):
        self.day = day
        if day in CHECKPOINTS:
            self.fresh[str(day)] = (fresh_check(self.cohort, self.run, day) if self.evaluation else
                                    fmean(self.run.expected_fresh_accuracy(s, day, "practice")
                                          for s in self.graph.skills))
        if day % 7 == 0:
            self.week_reviews = 0
        self.remaining = self.schedule[day] * 60 if day < DAYS-1 else 0
        if self.remaining:
            self.used, self.reviewed, self.blocked = set(), set(), set()
            self.unproven = {s for s in self.graph.skills if not self.arm.proven(s)}
            self.current_due = {s: d for s in self.graph.skills
                                if (d := self.arm.due(s)) is not None and d <= day}

    def offer(self):
        while self.remaining > 0:
            due = self.current_due.keys() - self.reviewed - self.blocked
            if due and self.week_reviews < self.review_cap:
                skill = min(due, key=lambda s: (self.current_due[s], self.order[s]))
                is_review = True
            elif choices := self.unproven - self.blocked:
                skill = min(choices, key=lambda s: (self.attempts[s], self.order[s]))
                is_review = False
            else:
                return None
            qid = self.arm.pick(skill, self.day, self.used)
            if qid is None or (cost := round(self.run.practice_minutes(qid, self.day)*60)) > self.remaining:
                self.blocked.add(skill)
                continue
            return skill, qid, cost, is_review
        return None

    def accept(self, offer):
        skill, qid, cost, is_review = offer
        response = self.run.practice(qid, self.day)
        assert cost == round(response.minutes*60) and cost <= self.remaining
        self.questions += 1
        self.right += response.correct
        self.remaining -= cost
        self.study_seconds += cost
        self.used.add(qid)
        self.attempts[skill] += 1
        self.formats[self.graph.items[qid]["format"]] += 1
        self.arm.observe(skill, response, self.questions)
        if self.arm.proven(skill):
            self.unproven.discard(skill)
            if skill not in self.first:
                genuine = self.run.expected_fresh_accuracy(skill, self.day, self.proof_pool) >= FRESH_BAR
                self.first[skill] = (genuine, self.attempts[skill], self.day)
        else:
            self.unproven.add(skill)
        if is_review:
            self.reviews += 1
            self.week_reviews += 1
            self.reviewed.add(skill)

    def result(self):
        return {
            "learner": self.learner, "seed": self.seed, "world": self.world,
            "first_proven": len(self.first), "first_genuine": sum(ok for ok, _, _ in self.first.values()),
            "checks_per_genuine": [n for ok, n, _ in self.first.values() if ok],
            "checks_per_false": [n for ok, n, _ in self.first.values() if not ok],
            "days_to_genuine": [d for ok, _, d in self.first.values() if ok],
            "final_proven": sum(self.arm.proven(s) for s in self.graph.skills),
            "final_fresh": self.fresh[str(DAYS-1)], "fresh_by_day": self.fresh,
            "minutes": self.study_seconds/60, "reviews": self.reviews, "questions": self.questions,
            "correct": self.right, "formats": dict(self.formats),
        }


def exercise(cohort, graph, make_arm, learner, seed, world, review_cap, evaluation):
    episode = Episode(cohort, graph, make_arm, learner, seed, world, review_cap, evaluation)
    for day in range(DAYS):
        episode.start_day(day)
        while (offer := episode.offer()) is not None:
            episode.accept(offer)
    return episode.result()


def aggregate(rows):
    awarded = sum(r["first_proven"] for r in rows)
    genuine = sum(r["first_genuine"] for r in rows)
    n = len(rows)
    durations = [x for row in rows for x in row["days_to_genuine"]]
    checks = [x for row in rows for x in row["checks_per_genuine"]]
    false_checks = [x for row in rows for x in row["checks_per_false"]]
    return {
        "runs": n, "proofs": awarded, "genuine": genuine, "false": awarded-genuine,
        "false_proven_rate": (awarded-genuine)/awarded if awarded else None,
        "mean_genuine": genuine/n, "mean_proven_at_end": fmean(r["final_proven"] for r in rows),
        "checks_per_genuine": fmean(checks) if checks else None,
        "first_proofs_by_attempt_limit": {
            str(limit): {"genuine": sum(count <= limit for count in checks),
                         "false": sum(count <= limit for count in false_checks)}
            for limit in (5, 10, 15)
        },
        "days_to_genuine": fmean(durations) if durations else None,
        "mean_questions": fmean(r["questions"] for r in rows),
        "mean_study_minutes": fmean(r["minutes"] for r in rows),
        "mean_due_reviews": fmean(r["reviews"] for r in rows),
        "final_fresh": fmean(r["final_fresh"] for r in rows),
        "fresh_by_day": {str(d): fmean(r["fresh_by_day"][str(d)] for r in rows) for d in CHECKPOINTS},
    }


def tuning_key(metrics):
    false = metrics["false_proven_rate"]
    ok = bool(metrics["genuine"]) and false is not None and false <= FALSE_LIMIT
    early = metrics["first_proofs_by_attempt_limit"]["15"]["genuine"]
    if ok:
        return (2, early, metrics["mean_genuine"], metrics["final_fresh"])
    if false is not None and metrics["genuine"]:
        return (1, -false, early, metrics["mean_genuine"], metrics["final_fresh"])
    return (0, metrics["final_fresh"])


def paired(left, right):
    keys = ("final_fresh", "first_genuine", "first_proven", "reviews", "minutes", "questions")
    right_index = {(r["learner"], r["seed"], r["world"]): r for r in right}
    diffs = defaultdict(list)
    for row in left:
        other = right_index[row["learner"], row["seed"], row["world"]]
        diffs[row["learner"]].append({k: row[k]-other[k] for k in keys})
    per_learner = [{k: fmean(row[k] for row in blocks) for k in keys} for blocks in diffs.values()]
    rng = Random(7231)
    boot = [rng.choices(per_learner, k=len(per_learner)) for _ in range(2000)]
    summary = {}
    for key in keys:
        estimates = sorted(fmean(r[key] for r in sample) for sample in boot)
        summary[key] = {"delta": fmean(r[key] for r in per_learner), "interval_95": [estimates[50], estimates[1949]]}
    return summary


def run_cases(cohort, graph, factory, ids, seeds, label, review_cap, evaluation=True):
    rows = []
    for i, learner in enumerate(ids, 1):
        for world in WORLDS:
            for seed in seeds:
                rows.append(exercise(cohort, graph, factory, learner, seed, world, review_cap, evaluation))
        if i == len(ids) or i % 12 == 0:
            print(f"{label}: {i}/{len(ids)} learners", flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integration-root", type=Path, required=True, help="Pinned git archive of the integration base")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true", help="Run a single learner through both engines without tuning")
    args = parser.parse_args()
    cohort = Cohort()
    graph = LabGraph(json.loads((BANK / "skills.json").read_text()), cohort.practice_items())
    code = IntegrationCode(args.integration_root)
    cap = code.settings.REVIEW_CAP_PER_WEEK
    revision = (args.integration_root / "commit.txt").read_text().strip()
    calculator = lambda cfg, weights: lambda g, p: Prototype2(g, p, cfg, weights)
    integration = lambda g, p: Integration(g, p, code)
    dev = cohort.ids("development")
    eval_ids = cohort.ids("evaluation")
    dev_cal = tuple(s for i,s in enumerate(dev) if i%9 < 6)
    dev_tune = tuple(s for i,s in enumerate(dev) if i%9 >= 6)
    result = {
        "integration_commit": revision, "preset": "d017", "integration_variant": "V7_floor_decay",
        "days": DAYS, "proof_floor": FRESH_BAR, "false_proven_target": FALSE_LIMIT,
        "review_cap_per_week_per_arm": cap, "cohort": cohort.manifest, "smoke": args.smoke,
    }
    if args.smoke:
        selected = dev[:1]
        factories = {"p2_stock": calculator(Config(), DEFAULT_WEIGHTS), "integration": integration}
        result["evaluation"] = {name: aggregate(run_cases(cohort, graph, factory, selected, RESPONSE_SEEDS[:1], name, cap))
                                for name,factory in factories.items()}
    else:
        fit = fsrs_fit(cohort, graph, dev_cal)
        result["fsrs_fit"] = fit
        print("FSRS guard", fit["guard"], flush=True)
        tuning = {}
        for name, cfg in CONFIGS.items():
            factory = calculator(cfg, fit["active_weights"])
            tuning[name] = aggregate(run_cases(
                cohort, graph, factory, dev_tune, RESPONSE_SEEDS[:1], f"development {name}", cap, evaluation=False,
            ))
            print(name, tuning[name], flush=True)
        chosen = max(tuning, key=lambda name: tuning_key(tuning[name]))
        result["tuning"] = {"candidates": tuning, "chosen": chosen,
                            "selected_config": CONFIGS[chosen].to_json(),
                            "calibration_learners": len(dev_cal), "proof_tuning_learners": len(dev_tune)}
        factories = {
            "p2_stock": calculator(Config(), DEFAULT_WEIGHTS),
            "p2_tuned": calculator(CONFIGS[chosen], fit["active_weights"]),
            "integration": integration,
        }
        evaluations = {name: run_cases(cohort, graph, factory, eval_ids, RESPONSE_SEEDS, f"evaluation {name}", cap)
                       for name,factory in factories.items()}
        result["evaluation"] = {name: aggregate(rows) for name, rows in evaluations.items()}
        result["by_world"] = {world: {name: aggregate([r for r in rows if r["world"] == world])
                                     for name, rows in evaluations.items()} for world in WORLDS}
        result["tuned_minus_integration"] = paired(evaluations["p2_tuned"], evaluations["integration"])
        result["tuned_minus_stock"] = paired(evaluations["p2_tuned"], evaluations["p2_stock"])
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(f"Wrote {args.out}", flush=True)


if __name__ == "__main__":
    main()
