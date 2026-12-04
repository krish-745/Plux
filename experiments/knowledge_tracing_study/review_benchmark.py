"""Matched-slot synthetic review experiment. Run with python -m ...review_benchmark.

All arms spend the same one-unit slots, including early reviews when nothing is
due. A common, fresh, delayed assessment is evaluated on clones and is never
fed back to a scheduler. These are stress tests, not evidence of student learning.
"""

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from statistics import mean

from experiments.knowledge_tracing_study.review import SM2, Ladder, Leitner
from experiments.knowledge_tracing_study.review_extra import HLR, ResetLadder
from experiments.knowledge_tracing_study.worlds import LIMITATIONS, Action, Item, World
from experiments.prototype_2.memory import AGAIN, GOOD, Fsrs

# Frozen stock FSRS-6 defaults from engine/fsrs.py; importing engine loads app dependencies.
DEFAULT_WEIGHTS = (
    0.212,
    1.2931,
    2.3065,
    8.2956,
    6.4133,
    0.8334,
    3.0194,
    0.001,
    1.8722,
    0.1666,
    0.796,
    1.4835,
    0.0614,
    0.2629,
    1.6483,
    0.6014,
    1.8729,
    0.5425,
    0.0912,
    0.0658,
    0.1542,
)

POLICIES = ("round_robin", "ladder", "reset_ladder", "leitner", "sm2", "fsrs", "hlr_assumed")
EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class Config:
    skills: int = 6
    days: int = 30
    slots_per_day: int = 2
    delay: int = 14
    assessment_items: int = 3

    def __post_init__(self):
        if any(type(x) is not int or x <= 0 for x in asdict(self).values()):
            raise ValueError("all configuration values must be positive integers")
        if self.slots_per_day > self.skills:
            raise ValueError("slots_per_day cannot exceed skills (one review per skill per day)")


class Scheduler:
    """Only observable binary answers enter these independent per-skill cards."""

    def __init__(self, policy, skills):
        if policy not in POLICIES:
            raise ValueError("unknown policy")
        self.policy = policy
        self.skills = tuple(skills)
        self.due = dict.fromkeys(self.skills, 0.0)
        self.cards = (
            {
                s: {
                    "ladder": Ladder,
                    "reset_ladder": ResetLadder,
                    "leitner": Leitner,
                    "sm2": SM2,
                    "hlr_assumed": lambda: HLR(7.0),
                }[policy]()
                for s in skills
            }
            if policy in ("ladder", "reset_ladder", "leitner", "sm2", "hlr_assumed")
            else {}
        )
        self.fsrs = Fsrs(DEFAULT_WEIGHTS) if policy == "fsrs" else None
        self.states = {}
        self.count = 0

    def choose(self, available):
        if self.policy == "round_robin":
            for offset in range(len(self.skills)):
                skill = self.skills[(self.count + offset) % len(self.skills)]
                if skill in available:
                    return skill
        return min(available, key=lambda s: (self.due[s], s))

    def observe(self, skill, correct, now):
        self.count += 1
        if self.policy == "round_robin":
            return
        if self.policy != "fsrs":
            self.due[skill] = self.cards[skill].observe(correct, now)
            return
        at = EPOCH + timedelta(days=now)
        grade = GOOD if correct else AGAIN
        state = self.states.get(skill)
        state = self.fsrs.review(state, grade, at) if state else self.fsrs.start(grade, at)
        self.states[skill] = state
        self.due[skill] = (self.fsrs.due_at(state, 0.9) - EPOCH).total_seconds() / 86400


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
    practice_items = {s: Item(f"practice-{s}", s, "practice") for s in skills}
    trace = []
    for day in range(config.days):
        available = set(skills)
        for slot in range(config.slots_per_day):
            skill = scheduler.choose(available)
            available.remove(skill)
            # Slot IDs are fixed independently of the policy; world noise also keys on item.
            obs, _ = world.step(Action(practice_items[skill], day, f"practice-{day}-{slot}"))
            scheduler.observe(skill, obs.first_correct, day)
            trace.append({"day": day, "slot": slot, "skill": skill, "correct": obs.first_correct})
    assessment = []
    for skill in skills:
        for index in range(config.assessment_items):
            item = Item(f"assessment-{skill}-{index}", skill, "assessment")
            action = Action(
                item, config.days - 1 + config.delay, f"assessment-{skill}-{index}", feedback=False, practice=False
            )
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
        "review_count": len(trace),
        "review_time_units": len(trace),
        "trace": trace,
        "assessment": assessment,
        "fresh_accuracy": mean(a["correct"] for a in assessment),
        "fresh_expected_accuracy": mean(a["probability"] for a in assessment),
    }


def benchmark(
    seeds=(1, 2, 3),
    families=("continuous", "competency", "memorizer", "no_learning"),
    memories=("power", "mixture"),
    config=Config(),
):
    seeds, families, memories = tuple(seeds), tuple(families), tuple(memories)
    if (
        not seeds
        or not families
        or not memories
        or len(set(seeds)) != len(seeds)
        or len(set(families)) != len(families)
        or len(set(memories)) != len(memories)
    ):
        raise ValueError("seeds, families and memories must be nonempty and unique")
    runs = [
        run_arm(p, seed, family, memory, config)
        for family in families
        for memory in memories
        for seed in seeds
        for p in POLICIES
    ]
    paired = []
    for i in range(0, len(runs), len(POLICIES)):
        group = runs[i : i + len(POLICIES)]
        baseline = group[0]
        for arm in group[1:]:
            paired.append(
                {
                    "seed": arm["seed"],
                    "family": arm["family"],
                    "memory": arm["memory"],
                    "policy": arm["policy"],
                    "baseline": baseline["policy"],
                    "fresh_accuracy_difference": arm["fresh_accuracy"] - baseline["fresh_accuracy"],
                    "fresh_expected_accuracy_difference": arm["fresh_expected_accuracy"]
                    - baseline["fresh_expected_accuracy"],
                }
            )
    return {
        "config": asdict(config),
        "policies": list(POLICIES),
        "runs": runs,
        "paired_differences": paired,
        "limitations": [
            LIMITATIONS,
            (
                "Each review costs one time unit; assessment time is exc"
                "luded. Fixed slots force early reviews when none is due"
                "."
            ),
            "Practice uses one repeated item per skill; fresh assessment items are never practiced or fed back.",
            "World noise is keyed by slot and item, so different selected items do not share the same practice draw.",
            "FSRS uses stock weights, binary Again/Good grades and 90% retention; policies are not tuned.",
            (
                "HLR uses a fixed assumed 7-day half-life; it is not fit"
                "ted or personalised. Reset ladder shares rung values an"
                "d reset behavior with D017, not its full eligibility po"
                "licy."
            ),
            (
                "The worlds have hand-specified learning and repetition "
                "effects, not validated spacing effects; results cannot "
                "establish real-world superiority."
            ),
            "Paired differences are descriptive; no uncertainty interval or statistical significance is claimed.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    args = parser.parse_args()
    print(json.dumps(benchmark(seeds=args.seeds), indent=2))


if __name__ == "__main__":
    main()
