"""Compare cold-start belief and selection models on paired synthetic diagnostic probes."""

import argparse
import json
import multiprocessing
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import timedelta
from math import log
from pathlib import Path
from random import Random
from statistics import fmean, median

from engine.cards import card_state
from engine.types import CardDef, Evidence
from experiments.prototype_2 import belief, item_params, prior
from experiments.prototype_2.config import Config
from experiments.prototype_2.simulated_learner_suite_4x import benchmark_4x as lab
from experiments.prototype_2.simulated_learner_suite_4x.learner_model import (
    advance_decay, init_skill_states, reference_mastery_prob,
)
from experiments.unified_loop import calibration, diagnostic_models as models, simulate, simulate_cold_start

CHECKS = (0, 1, 2, 4, 8, 12)
HANDOFF = 4
FIXED_ARMS = ("laplace", "laplace_wide", "grid", "grid_to_irt", "fast_elo", "guess_elo", "steady_elo",
              "bkt", "pfa", "lkt", "fast_elo_to_irt", "guess_elo_to_irt", "bkt_to_irt", "lkt_to_irt")
PANELS = ("fixed", "adaptive", "mcq_adaptive", "noisy_adaptive", "neutral_adaptive", "calibrated_adaptive")
PROOF_ARMS = ("bar_only", "steady_elo", "fast_elo", "guess_elo")
_STATE = None


def collect(task):
    release = _STATE[0]
    case_id, n = task
    candidates = []
    for entry in release.entries[case_id]:
        for skill in release.bank.skills_by_course[entry["course_id"]]:
            candidates.append((skill, lab.parse_utc(entry["entered_at"])))
    candidates.sort(key=lambda row: calibration.stable_order("skill", case_id, row[0]))
    chosen = dict(candidates[:n])
    times = dict(candidates)
    needed = {p for s in chosen for p in release.graph.prereqs(s) if p in times and times[p] <= chosen[s]}
    questions = {}
    assignments = []
    for skill, at in (chosen | {p: times[p] for p in sorted(needed - chosen.keys())}).items():
        pool = sorted(release.graph.by_skill[skill], key=lambda q: calibration.stable_order("panel", case_id, q))
        cutoff = 3 if skill in chosen else len(pool) - 4
        questions[skill] = pool
        assignments.append((skill, at, pool[cutoff:], pool[:cutoff] if skill in chosen else ()))
    _, probed = simulate_cold_start.pilot_case((case_id, assignments))
    outcomes = {s: dict((*refs, *targets)) for s, refs, targets in probed}
    profile, starts, courses, seed = release.env.profiles_by_case[case_id]
    states = init_skill_states(profile, release.bank, courses, starts, seed)
    panels = []
    for skill, at in sorted(chosen.items(), key=lambda row: row[1]):
        advance_decay(states, profile, at)
        truth = reference_mastery_prob(states, profile, release.bank, skill)
        context = tuple((p, tuple((q, outcomes[p].get(q)) for q in questions[p][:4]))
                        for p in release.graph.prereqs(skill) if p in outcomes and times[p] <= at)
        panels.append((skill, questions[skill], outcomes[skill], context, truth))
    return case_id, release.cases[case_id]["learner_id"], panels


def make_model(name, theta, variance, cfg, fitted):
    irt = models.Laplace(theta, variance if name != "laplace_wide" else 1.0,
                         cfg if name != "laplace_wide" else replace(cfg, var_max=1.0))
    if name.startswith("laplace"):
        return irt
    simple = name.removesuffix("_to_irt")
    if simple == "grid":
        starter = models.Grid(theta, variance, cfg.process_noise)
    elif simple.endswith("elo"):
        starter = models.Elo(theta, fast=simple != "steady_elo", guess_aware=simple == "guess_elo")
    elif simple == "bkt":
        starter = models.Bkt()
    else:
        starter = models.Counts(fitted[simple], recent=simple == "lkt")
    if name.endswith("_to_irt"):
        return models.Handoff(starter, irt, HANDOFF, project_grid=simple == "grid")
    return starter


def rank(model, candidates, params):
    active = model.active if isinstance(model, models.Handoff) else model
    if isinstance(active, models.Grid):
        return max(candidates, key=lambda q: active.score(params[q]))
    return min(candidates, key=lambda q: abs(model.predict(params[q]) - (1 + params[q].c) / 2))


def losses(model, targets, outcomes, params):
    total = Counter()
    for q in targets:
        correct = outcomes.get(q)
        if correct is not None:
            p = min(1 - 1e-6, max(1e-6, model.predict(params[q])))
            total.update(n=1, brier=(p - correct) ** 2, logloss=-log(p if correct else 1 - p))
    return total


def replay(model, items, targets, outcomes, params, panel):
    available = list(items)
    rows = {0: losses(model, targets, outcomes, params)}
    for index in range(1, min(len(items), max(CHECKS)) + 1):
        if panel == "fixed":
            q = available[0]
        else:
            pool = available
            if panel == "mcq_adaptive" and index <= HANDOFF:
                pool = [q for q in available if params[q].format == "mcq"] or available
            q = rank(model, pool, params)
        available.remove(q)
        outcome = outcomes.get(q)
        if outcome is not None:
            model.observe(params[q], outcome)
        if index in CHECKS:
            rows[index] = losses(model, targets, outcomes, params)
    return rows


def proof_ablation(skill, questions, outcomes, params, theta, truth):
    card = CardDef(skill, skill, (), frozenset({skill}), ())
    at = lab.parse_utc("2026-01-01T00:00:00Z")
    evidence = []
    trackers = {name: models.Elo(theta, fast=name != "steady_elo", guess_aware=name == "guess_elo")
                for name in PROOF_ARMS if name != "bar_only"}
    first = {}
    for n, q in enumerate(questions, 1):
        correct = outcomes.get(q)
        if correct is None:
            continue
        event = Evidence(str(n), skill, correct, "strong", at + timedelta(seconds=n),
                         item_id=q, unseen=True, alone=True)
        evidence.append(event)
        for tracker in trackers.values():
            tracker.observe(params[q], correct)
        if card_state(card, evidence).proof == "proven":
            first.setdefault("bar_only", (n, truth >= lab.TRUE_BAR))
            for name, tracker in trackers.items():
                if belief.sigmoid(tracker.theta - theta) >= 0.85:
                    first.setdefault(name, (n, truth >= lab.TRUE_BAR))
    return first


def score_case(case):
    release, cfg, parameter_sets, fitted = _STATE
    _, learner, panels = case
    scores, contextual = defaultdict(Counter), defaultdict(Counter)
    proof = defaultdict(list)
    for skill, questions, outcomes, context, truth in panels:
        targets, items = questions[:3], questions[3:]
        for scenario in PANELS:
            params = parameter_sets.get(scenario, parameter_sets["fixed"])
            if scenario == "mcq_adaptive" and sum(params[q].format == "mcq" for q in items) < HANDOFF:
                continue
            theta = median(params[q].b for q in questions) + cfg.mu_pop
            for name in FIXED_ARMS:
                model = make_model(name, theta, cfg.sigma_pop ** 2, cfg, fitted[scenario])
                for n, result in replay(model, items, targets, outcomes, params, scenario).items():
                    scores[scenario, name, n].update(result)
            if scenario == "fixed":
                tested = []
                for prerequisite, history in context:
                    b_ref = median(params[q].b for q in release.graph.by_skill[prerequisite])
                    model = models.Laplace(b_ref + cfg.mu_pop, cfg.sigma_pop ** 2, cfg)
                    observed = [(q, y) for q, y in history if y is not None]
                    for q, y in observed:
                        model.observe(params[q], y)
                    if observed:
                        tested.append(prior.Tested(prerequisite, model.theta - b_ref, model.variance))
                if tested:
                    p = prior.initial(prior.Inputs(theta - cfg.mu_pop, prereqs=tuple(tested)), cfg)
                    for name, model in (("laplace", models.Laplace(theta, cfg.sigma_pop ** 2, cfg)),
                                        ("laplace_kg", models.Laplace(p.theta, p.var, cfg))):
                        for n, result in replay(model, items, targets, outcomes, params, scenario).items():
                            contextual[name, n].update(result)
        authored = parameter_sets["fixed"]
        start = median(authored[q].b for q in questions)
        for name, value in proof_ablation(skill, questions, outcomes, authored, start, truth).items():
            proof[name].append(value)
    return learner, scores, contextual, proof, len(panels), sum(p[-1] >= lab.TRUE_BAR for p in panels)


def summary(counter):
    n = counter["n"]
    return {"n": n, "brier": lab.ratio(counter["brier"], n), "logloss": lab.ratio(counter["logloss"], n)}


def summarize(rows):
    totals, contextual, proof = defaultdict(Counter), defaultdict(Counter), defaultdict(list)
    per_learner = defaultdict(lambda: defaultdict(Counter))
    for learner, scores, context, gates, _, _ in rows:
        for key, values in scores.items():
            totals[key].update(values)
            per_learner[learner][key].update(values)
        for key, values in context.items():
            contextual[key].update(values)
        for name, events in gates.items():
            proof[name].extend(events)
    diagnosis = {
        scenario: {name: {n: summary(totals[scenario, name, n]) for n in CHECKS} for name in FIXED_ARMS}
        for scenario in PANELS
    }
    rng = Random(251)
    learners = list(per_learner.values())
    draws = [rng.choices(range(len(learners)), k=len(learners)) for _ in range(400)]
    intervals = {}
    for scenario in PANELS:
        intervals[scenario] = {}
        for name in FIXED_ARMS:
            if name == "laplace":
                continue
            arm, base = (scenario, name, HANDOFF), (scenario, "laplace", HANDOFF)
            pairs = [(row[arm]["brier"] - row[base]["brier"], row[base]["n"]) for row in learners]
            distribution = sorted(sum(pairs[i][0] for i in sample) / n for sample in draws
                                  if (n := sum(pairs[i][1] for i in sample)))
            intervals[scenario][name] = {
                "delta": lab.ratio(sum(a for a, _ in pairs), sum(n for _, n in pairs)),
                "ci95": [distribution[int(p * (len(distribution) - 1))] for p in (0.025, 0.975)]
                if distribution else None,
            }
    return {
        "learners": len(learners), "skill_panels": sum(row[4] for row in rows),
        "already_mastered_skill_panels": sum(row[5] for row in rows),
        "diagnosis": diagnosis, "paired_brier_vs_laplace_after_4": intervals,
        "prerequisite_prior_subset": {
            name: {n: summary(contextual[name, n]) for n in CHECKS} for name in ("laplace", "laplace_kg")
        },
        "proof_gates": {
            str(limit): {
                name: {
                    "genuine": sum(genuine for n, genuine in proof[name] if n <= limit),
                    "false": sum(not genuine for n, genuine in proof[name] if n <= limit),
                    "mean_questions_per_award": fmean(awards) if (
                        awards := [n for n, _ in proof[name] if n <= limit]) else None,
                } for name in PROOF_ARMS
            } for limit in (4, 8, 18)
        },
    }


def main():
    global _STATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--skills-per-case", type=int, default=6)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if min(args.workers, args.skills_per_case, args.limit if args.limit is not None else 1) < 1:
        parser.error("counts must be positive")
    release_dir = simulate.DURABLE_RECALL_RELEASE
    release = lab.Release4x(release_dir, timeline_dir=lab.RELEASE_DIR)
    config_path = lab.RELEASE_DIR / "tuned_irt_config.json"
    cfg = Config.from_json(json.loads(config_path.read_text())["config"])
    authored = {q: item_params.item_params(q, *release.graph.question(q), cfg) for q in release.graph.items}
    noisy = {}
    for skill, items in release.graph.by_skill.items():
        order = sorted(items, key=lambda q: calibration.stable_order("rank corruption", skill, q))
        noisy.update({q: replace(authored[q], b=authored[donor].b) for q, donor in zip(items, order, strict=True)})
    forks = multiprocessing.get_context("fork")
    _STATE = simulate_cold_start._STATE = (release,)
    dev = [case["case_id"] for case in release.cases.values()
           if release.learners[case["learner_id"]] == "development"]
    evaluation = [case["case_id"] for case in release.cases.values()
                  if release.learners[case["learner_id"]] == "evaluation"][:args.limit]
    trusted = {q["id"] for q in release.bank.questions if q["split"] == "practice" and q["answer"] is not None}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=forks) as pool:
        pilot, promoted, _, receipt = simulate_cold_start.build_bank(pool, release, trusted, cfg)
        training = list(pool.map(collect, ((case, args.skills_per_case) for case in dev), chunksize=2))
        heldout = list(pool.map(collect, ((case, args.skills_per_case) for case in evaluation), chunksize=2))
    print(f"Generated paired probes for {len(heldout)} held-out cases", flush=True)
    calibrated = {q: item for q, item in pilot.items() if item.ready()} | promoted
    parameter_sets = {
        "fixed": authored, "noisy_adaptive": noisy,
        "neutral_adaptive": {q: replace(item, b=0.0) for q, item in authored.items()},
        "calibrated_adaptive": {
            q: replace(item, b=calibrated[q].difficulty if q in calibrated else 0.0) for q, item in authored.items()
        },
    }
    fitted = {}
    for scenario, parameters in parameter_sets.items():
        histories = [[(parameters[q], outcomes.get(q)) for q in questions[3:]]
                     for _, _, panels in training for _, questions, outcomes, _, _ in panels]
        fitted[scenario] = {name: models.fit_counts(histories, recent=name == "lkt") for name in ("pfa", "lkt")}
    fitted.update({name: fitted["fixed"] for name in ("adaptive", "mcq_adaptive")})
    _STATE = release, cfg, parameter_sets, fitted
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=forks) as pool:
        rows = list(pool.map(score_case, heldout, chunksize=2))
    document = {
        "dataset_version": release.manifest["dataset_version"], "manifest_sha256": lab.digest(release_dir / "manifest.json"),
        "irt_config_sha256": lab.digest(config_path), "development_cases": len(dev), "heldout_cases": len(evaluation),
        "skills_per_case": args.skills_per_case, "handoff_after_answers": HANDOFF, "calibration": receipt,
        "count_coefficients": fitted, **summarize(rows),
    }
    args.out.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n")
    print(f"Finished {len(FIXED_ARMS)} models across {len(PANELS)} scenarios", flush=True)


if __name__ == "__main__":
    main()
