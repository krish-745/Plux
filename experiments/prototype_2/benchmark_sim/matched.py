"""Compare the locked engines with identical daily attempt counts."""

import argparse
import json
from collections import Counter
from pathlib import Path

from experiments.prototype_2.config import Config

from .arms import Integration, IntegrationCode, LabGraph, Prototype2
from .build import BANK, DAYS, RESPONSE_SEEDS, WORLDS
from .responses import Cohort
from .run import Episode, aggregate, paired

ATTEMPT_LIMITS = (5, 10, 15, 20, 25, 30)


def match(cohort, graph, factories, learner, seed, world, cap):
    episodes = [Episode(cohort, graph, new, learner, seed, world, cap, evaluation=True) for new in factories]
    for day in range(DAYS):
        for episode in episodes:
            episode.start_day(day)
        while True:
            offers = [episode.offer() for episode in episodes]
            if any(offer is None for offer in offers):
                break
            for episode, offer in zip(episodes, offers, strict=True):
                episode.accept(offer)
        assert episodes[0].questions == episodes[1].questions
    return [episode.result() for episode in episodes]


def summarize(rows, skill_count):
    report = aggregate(rows)
    counts = Counter()
    for row in rows:
        counts.update(row["formats"])
    report["practice_attempts_by_format"] = dict(counts)
    n = len(rows) * skill_count
    report["proof_by_attempt_limit"] = {
        str(limit): {
            "genuine": sum(a <= limit for r in rows for a in r["checks_per_genuine"]),
            "false": sum(a <= limit for r in rows for a in r["checks_per_false"]),
            "skill_opportunities": n,
        }
        for limit in ATTEMPT_LIMITS
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--integration-root", type=Path, required=True)
    parser.add_argument("--frozen", type=Path, required=True, help="Original result with the locked settings")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    frozen = json.loads(args.frozen.read_text())
    if frozen["smoke"]:
        parser.error("use the original full result to lock the settings")
    cohort = Cohort()
    if frozen["cohort"] != cohort.manifest:
        parser.error("current fixture differs from the locked result")
    revision = (args.integration_root / "commit.txt").read_text().strip()
    if revision != frozen["integration_commit"]:
        parser.error("integration archive differs from the locked result")
    graph = LabGraph(json.loads((BANK / "skills.json").read_text()), cohort.practice_items())
    integration_code = IntegrationCode(args.integration_root)
    cfg = Config.from_json(frozen["tuning"]["selected_config"])
    weights = tuple(frozen["fsrs_fit"]["active_weights"])

    def prototype2(g, profile):
        return Prototype2(g, profile, cfg, weights)

    def integration(g, profile):
        return Integration(g, profile, integration_code)

    rows = {"p2_tuned": [], "integration": []}
    ids = cohort.ids("development")[:1] if args.smoke else cohort.ids("evaluation")
    seeds = RESPONSE_SEEDS[:1] if args.smoke else RESPONSE_SEEDS
    for i, learner in enumerate(ids, 1):
        for world in WORLDS:
            for seed in seeds:
                p2, baseline = match(cohort, graph, (prototype2, integration), learner, seed, world,
                                     frozen["review_cap_per_week_per_arm"])
                rows["p2_tuned"].append(p2)
                rows["integration"].append(baseline)
        if i % 12 == 0 or i == len(ids):
            print(f"matched: {i}/{len(ids)} learners", flush=True)

    result = {
        "design": "same learner, seed, day and count of attempts; stop both arms when the first cannot fit an offer",
        "settings": frozen["tuning"]["chosen"],
        "integration_commit": revision,
        "cohort": cohort.manifest,
        "smoke": args.smoke,
        "arms": {key: summarize(value, len(graph.skills)) for key, value in rows.items()},
        "by_world": {world: {key: aggregate([r for r in value if r["world"] == world])
                             for key, value in rows.items()} for world in WORLDS},
        "tuned_minus_integration": paired(rows["p2_tuned"], rows["integration"]),
    }
    assert result["tuned_minus_integration"]["questions"]["delta"] == 0
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(f"Wrote {args.out}", flush=True)


if __name__ == "__main__":
    main()
