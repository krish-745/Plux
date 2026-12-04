"""Due-only, equal-available-budget review simulations and observational recall fits.

Run with ``python -m experiments.knowledge_tracing_study.retention_matrix``.
Synthetic results are not evidence of student learning. Real observations are
accepted only through the explicit, caller-verified API, never inferred from IDs,
row order, or response durations.
"""

import argparse
import json
from dataclasses import asdict, dataclass
from statistics import mean

from experiments.knowledge_tracing_study import memory_models
from experiments.knowledge_tracing_study.review_benchmark import POLICIES, Scheduler
from experiments.knowledge_tracing_study.review_extra import DueReview, allocate_due
from experiments.knowledge_tracing_study.worlds import LIMITATIONS, Action, Item, World


@dataclass(frozen=True)
class Config:
    skills: int = 12
    days: int = 30
    budget_per_day: int = 2
    delay: int = 14
    assessment_items: int = 3

    def __post_init__(self):
        if any(type(v) is not int or v <= 0 for v in asdict(self).values()):
            raise ValueError("configuration values must be positive integers")


def run_arm(policy, seed, family="continuous", memory="power", config=Config()):
    skills = tuple(f"skill-{i:03d}" for i in range(config.skills))
    world = World(
        family,
        seed,
        "learner",
        {s: 0.3 + 0.4 * i / max(1, config.skills - 1) for i, s in enumerate(skills)},
        memory=memory,
    )
    scheduler = Scheduler(policy, skills)
    practice = {s: Item(f"practice-{s}", s, "practice") for s in skills}
    trace, daily = [], []
    # Round robin is an always-due control: its own choices, not the other
    # policies' deadlines, determine its eligibility.
    for day in range(config.days):
        candidates = [DueReview(s, scheduler.due[s]) for s in skills]
        if policy == "round_robin":
            candidates = [DueReview(s, 0) for s in skills]
            candidates.sort(key=lambda r: (skills.index(r.item) - scheduler.count) % len(skills))
        chosen = allocate_due(candidates, day, config.budget_per_day)
        due_before = sum(r.due <= day for r in candidates)
        for slot, review in enumerate(chosen):
            obs, _ = world.step(Action(practice[review.item], day, f"practice-{day}-{slot}"))
            scheduler.observe(review.item, obs.first_correct, day)
            trace.append(
                {"day": day, "slot": slot, "skill": review.item, "due": review.due, "correct": obs.first_correct}
            )
        daily.append(
            {
                "day": day,
                "available_budget": config.budget_per_day,
                "spent": len(chosen),
                "unused": config.budget_per_day - len(chosen),
                "due_before": due_before,
                "backlog": due_before - len(chosen),
            }
        )
    assessment = []
    for skill in skills:
        for index in range(config.assessment_items):
            item = Item(f"assessment-{skill}-{index}", skill, "assessment")
            action = Action(item, config.days - 1 + config.delay, item.id, feedback=False, practice=False)
            obs, truth = world.probe(action)
            assessment.append(
                {
                    "item": item.id,
                    "skill": skill,
                    "correct": obs.first_correct,
                    "probability": truth.success_probability,
                }
            )
    return {
        "policy": policy,
        "seed": seed,
        "family": family,
        "memory": memory,
        "available_budget": config.days * config.budget_per_day,
        "spent": len(trace),
        "unused": config.days * config.budget_per_day - len(trace),
        "final_backlog": daily[-1]["backlog"],
        "daily": daily,
        "trace": trace,
        "assessment": assessment,
        "fresh_accuracy": mean(a["correct"] for a in assessment),
        "fresh_expected_accuracy": mean(a["probability"] for a in assessment),
    }


def benchmark(
    seeds=(1, 2, 3),
    families=("continuous", "competency", "memorizer", "no_learning"),
    memories=("power", "mixture"),
    policies=POLICIES,
    config=Config(),
):
    seeds, families, memories, policies = map(tuple, (seeds, families, memories, policies))
    for values in (seeds, families, memories, policies):
        if not values or len(set(values)) != len(values):
            raise ValueError("matrix axes must be nonempty and unique")
    runs = [
        run_arm(policy, seed, family, memory, config)
        for family in families
        for memory in memories
        for seed in seeds
        for policy in policies
    ]
    paired = []
    for start in range(0, len(runs), len(policies)):
        group = runs[start : start + len(policies)]
        for arm in group[1:]:
            paired.append(
                {
                    "seed": arm["seed"],
                    "family": arm["family"],
                    "memory": arm["memory"],
                    "policy": arm["policy"],
                    "baseline": group[0]["policy"],
                    "fresh_accuracy_difference": arm["fresh_accuracy"] - group[0]["fresh_accuracy"],
                    "fresh_expected_accuracy_difference": arm["fresh_expected_accuracy"]
                    - group[0]["fresh_expected_accuracy"],
                }
            )
    return {
        "config": asdict(config),
        "policies": list(policies),
        "runs": runs,
        "paired_differences": paired,
        "observational_recall": {"status": "not supplied"},
        "limitations": [
            LIMITATIONS,
            (
                "Available time is matched; spent time can differ. One r"
                "eview costs one unit; unused capacity is not forced."
            ),
            "Backlog counts due items left after each day; one review per skill per day.",
            (
                "Round robin is always due; other policies use their own"
                " due dates. HLR assumes a fixed seven-day half-life; FS"
                "RS uses stock weights."
            ),
            (
                "Fresh delayed items are cloned probes, never feedback. "
                "World noise is keyed by opportunity and item; different"
                " selected items need not share draws."
            ),
            (
                "Worlds and repetition effects are hand-specified, not v"
                "alidated spacing effects. Paired results are descriptiv"
                "e, not causal evidence."
            ),
        ],
    }


def compare_observed(train_histories, test_histories, *, verified_time_provenance=False):
    """Compare fitted recall models on learner-disjoint verified timed histories.

    The caller must verify consistent event boundaries, timezone, deduplication,
    first-response semantics and provenance. This function does not certify them.
    """
    if verified_time_provenance is not True:
        raise ValueError("verified time provenance required")
    train = [list(h) for h in train_histories]
    test = [list(h) for h in test_histories]
    # Validate all histories jointly, including cross-split learner overlap.
    memory_models.examples(train + test)
    models = {kind: memory_models.fit(train, kind) for kind in ("hlr", "time_logistic")}
    return {
        "status": "evaluated",
        "train_repeats": len(memory_models.examples(train)),
        "scores": memory_models.compare(models, test),
        "limitations": (
            "Observational repeat prediction only; selection and uno"
            "bserved practice confound elapsed gaps. No scheduling o"
            "r causal claim."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    args = parser.parse_args()
    print(json.dumps(benchmark(seeds=args.seeds), indent=2))


if __name__ == "__main__":
    main()
