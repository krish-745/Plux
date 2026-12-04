"""Streaming extended factorial in uncalibrated toy worlds.

Run: python -m experiments.knowledge_tracing_study.extended_factorial --slots 9
The report contains aggregates only. Each arm uses the same seed/world pairs.
"""

import argparse
import itertools
import json
import math
from dataclasses import asdict, dataclass
from statistics import mean

from . import gates, gates_extra, gates_more, predictors, worlds
from .integrated_factorial import (
    CALIBRATION,
    ROUTING,
    SKILLS,
    VERSION,
    bank,
    choose_item,
    development_coefficients,
)
from .review_benchmark import POLICIES, Scheduler

BELIEF = ("elo", "grid", "pfa", "lkt", "laplace_v055", "laplace_v1", "bkt_default")
REVIEW = POLICIES
PROOF = (
    "fixed",
    "streak",
    "grid",
    "elo",
    "guess_aware_elo",
    "sprt",
    "mixture_e",
    "beta_binomial",
    "wilson",
    "hoeffding",
    "bernoulli_e",
    "two_state",
    "glr",
    "parallel_elo",
    "conservative_elo",
)
FAMILIES = ("continuous", "competency", "memorizer", "no_learning")
MEMORIES = ("power", "mixture")


@dataclass(frozen=True)
class Arm:
    routing: str
    belief: str
    calibration: str
    proof: str
    review: str

    def __post_init__(self):
        if any(
            v not in options
            for v, options in zip(asdict(self).values(), (ROUTING, BELIEF, CALIBRATION, PROOF, REVIEW), strict=True)
        ):
            raise ValueError("unknown component")


def arms():
    return tuple(Arm(*v) for v in itertools.product(ROUTING, BELIEF, CALIBRATION, PROOF, REVIEW))


def make_gate(name):
    """Existing ledger-compatible algorithms with fixed illustrative settings."""
    version, families = VERSION, ("f0", "f1")
    factories = {
        "fixed": lambda: gates.FixedRule(version, families, 2, 3),
        "streak": lambda: gates.FixedRule(version, families, 4, 4, streak=True),
        "grid": lambda: gates.GridIRT(version, families, (-2, -1, 0, 1, 2), (1,) * 5, 0, 0.7),
        "elo": lambda: gates.Elo(version, families, 0, 1, 1),
        "guess_aware_elo": lambda: gates.Elo(version, families, 0, 1, 1, True),
        "sprt": lambda: gates.SPRT(version, families, 0.5, 1.5, math.log(20)),
        "mixture_e": lambda: gates.MixtureEProcess(version, families, 0.5, (1, 1.5, 2), (1, 1, 1), 0.05),
        "beta_binomial": lambda: gates_extra.BetaBinomial(version, families, 1, 1, 0.6, 0.95),
        "wilson": lambda: gates_extra.WilsonLowerBound(version, families, 0.6, 0.05),
        "hoeffding": lambda: gates_extra.HoeffdingConfidenceSequence(version, families, 0.6, 0.05),
        "bernoulli_e": lambda: gates_extra.BernoulliMixtureE(version, families, 0.6, (0.7, 0.8, 0.9), (1, 1, 1), 0.05),
        "two_state": lambda: gates_extra.TwoStateBayes(version, families, 0.5, 0.25, 0.1, 0.95),
        "glr": lambda: gates_more.SequentialGLR(version, families, 0.5, (-2, -1, 0, 0.5), (1, 2, 3), math.log(20)),
        "parallel_elo": lambda: gates_more.ParallelElo(version, families, 0, 1, 1, True),
        "conservative_elo": lambda: gates_more.ConservativeElo(version, families, 0, 1, 0.5, 1, 1.96, True),
    }
    if name not in factories:
        raise ValueError("unknown gate")
    return factories[name]()


def run_arm(arm, seed, family="continuous", memory="power", slots=30, delay=14, gate_factory=make_gate):
    if type(seed) is not int or type(slots) is not int or slots < 3 or type(delay) is not int or delay < 1:
        raise ValueError("seed, slots >= 3 and delay >= 1 must be integers")
    public, hidden, probes = bank(slots)
    world = worlds.World(family, seed, "learner", dict(zip(SKILLS, (0.3, 0.5, 0.7), strict=True)), memory=memory)
    pfa, lkt = development_coefficients(seed) if arm.belief in ("pfa", "lkt") else (None, None)
    factories = {
        "elo": predictors.Elo,
        "grid": predictors.GridIRT,
        "pfa": lambda: predictors.Counts(pfa),
        "lkt": lambda: predictors.Counts(lkt, True),
        "laplace_v055": lambda: predictors.LaplaceIRT(0.55),
        "laplace_v1": lambda: predictors.LaplaceIRT(1.0),
        "bkt_default": predictors.BKT,
    }
    models = {s: factories[arm.belief]() for s in SKILLS}
    proof = {s: gate_factory(arm.proof) for s in SKILLS}
    scheduler = Scheduler(arm.review, SKILLS)
    used, proven, trace, first_proofs = set(), set(), [], []
    for slot in range(slots):
        now = float(slot)
        kind = ("practice", "proof", "review")[slot % 3]
        # Proof decisions affect future scheduling; after all skills pass, keep
        # spending the fixed budget rather than terminate early.
        if kind == "review":
            eligible = proven or set(SKILLS)
            skill = scheduler.choose(eligible)
            pool_kind = "practice"
        else:
            eligible = set(SKILLS) - proven or set(SKILLS)
            skill = min(eligible, key=lambda s: (sum(t["skill"] == s and t["kind"] == kind for t in trace), s))
            pool_kind = kind
        pool = [c for c in public if c.skill == skill and c.id.startswith(pool_kind + "-") and c.id not in used]
        item = choose_item(pool, models[skill], arm.routing, arm.calibration)
        used.add(item.id)
        b = item.authored if arm.calibration == "authored" else 0.0
        prediction = models[skill].predict(b, 0.0)
        obs, truth = world.step(
            worlds.Action(hidden[item.id], now, f"slot-{slot}", feedback=kind != "proof", practice=kind != "proof")
        )
        if isinstance(models[skill], predictors.Counts):
            models[skill].observe(int(obs.first_correct))
        else:
            models[skill].observe(int(obs.first_correct), b, 0.0)
        if kind == "proof":
            if (
                obs.item != item.id
                or obs.skill != skill
                or obs.family != item.family
                or obs.opportunity != f"slot-{slot}"
                or obs.help_requested
                or obs.assisted_correct is not None
                or type(obs.first_correct) is not bool
            ):
                raise ValueError("invalid independent proof observation")
            gate_item = gates.Item(item.id, item.family, VERSION, b)
            event = gates.Response(f"slot-{slot}", gate_item, obs.first_correct, True, True, True, True, True)
            assert proof[skill].update(event)
            if proof[skill].decision() == "PROVEN" and skill not in proven:
                proven.add(skill)
                # Evaluator-only toy cutoff; never used by a selector or gate.
                first_proofs.append(
                    {
                        "skill": skill,
                        "slot": slot,
                        "toy_strength": truth.skill_strength,
                        "below_toy_cutoff": truth.skill_strength < 0.6,
                    }
                )
        else:
            scheduler.observe(skill, obs.first_correct, now)
        trace.append(
            {
                "slot": slot,
                "kind": kind,
                "skill": skill,
                "item": item.id,
                "correct": obs.first_correct,
                "prediction": prediction,
                "proven": sorted(proven),
            }
        )
    results = []
    for item in probes:
        # Same fixed probe IDs and opportunities across arms; clone per probe.
        obs, truth = world.probe(
            worlds.Action(item, slots - 1 + delay, f"probe-{item.id}", feedback=False, practice=False)
        )
        results.append(
            {
                "item": item.id,
                "skill": item.skill,
                "correct": obs.first_correct,
                "probability": truth.success_probability,
                "strength": truth.skill_strength,
            }
        )
    return {
        "arm": asdict(arm),
        "seed": seed,
        "family": family,
        "memory": memory,
        "slots": slots,
        "trace": trace,
        "probes": results,
        "proven": sorted(proven),
        "first_proofs": first_proofs,
        "fresh_accuracy": mean(x["correct"] for x in results),
        "fresh_expected_accuracy": mean(x["probability"] for x in results),
        "online_brier": mean((t["prediction"] - t["correct"]) ** 2 for t in trace),
    }


def benchmark(seeds=(1, 2, 3), families=FAMILIES, memories=MEMORIES, slots=30, delay=14):
    """Accumulate per-arm means and paired differences without retaining runs."""
    seeds, families, memories = tuple(seeds), tuple(families), tuple(memories)
    if (
        not seeds
        or any(type(s) is not int for s in seeds)
        or any(not x or len(set(x)) != len(x) for x in (seeds, families, memories))
        or any(x not in FAMILIES for x in families)
        or any(x not in MEMORIES for x in memories)
        or type(slots) is not int
        or slots < 3
        or type(delay) is not int
        or delay < 1
    ):
        raise ValueError("invalid experiment configuration")
    matrix = arms()
    rows = [
        dict(
            arm=asdict(a),
            n=0,
            fresh_accuracy=0.0,
            fresh_expected_accuracy=0.0,
            online_brier=0.0,
            proven_skills=0.0,
            first_proofs=0,
            first_proofs_below_toy_cutoff=0,
            paired_fresh_accuracy_difference_vs_first=0.0,
        )
        for a in matrix
    ]
    for family, memory, seed in itertools.product(families, memories, seeds):
        baseline = None
        for arm, row in zip(matrix, rows, strict=True):
            run = run_arm(arm, seed, family, memory, slots, delay)
            if baseline is None:
                baseline = run["fresh_accuracy"]
            row["n"] += 1
            for key in ("fresh_accuracy", "fresh_expected_accuracy", "online_brier"):
                row[key] += run[key]
            row["proven_skills"] += len(run["proven"])
            row["first_proofs"] += len(run["first_proofs"])
            row["first_proofs_below_toy_cutoff"] += sum(p["below_toy_cutoff"] for p in run["first_proofs"])
            row["paired_fresh_accuracy_difference_vs_first"] += run["fresh_accuracy"] - baseline
    for row in rows:
        for key in (
            "fresh_accuracy",
            "fresh_expected_accuracy",
            "online_brier",
            "proven_skills",
            "paired_fresh_accuracy_difference_vs_first",
        ):
            row[key] /= row["n"]
    return {
        "label": "uncalibrated toy screening; not evidence of real learning",
        "config": {"seeds": seeds, "families": families, "memories": memories, "slots": slots, "delay": delay},
        "counts": {
            "arms": len(matrix),
            "world_seed_pairs_per_arm": len(seeds) * len(families) * len(memories),
            "runs": len(matrix) * len(seeds) * len(families) * len(memories),
        },
        "limitations": [
            worlds.LIMITATIONS,
            (
                "One learner with three fixed skills; each skill has two"
                " operational proof families. No real learner or bank co"
                "verage is established."
            ),
            (
                "Fixed practice/proof/review schedule and unit costs; pr"
                "obes are outside the budget. Authored labels and gate t"
                "hresholds are illustrative, not calibrated."
            ),
            (
                "Proof gates use independent first-attempt evidence and "
                "two correct families; assumptions for sequential guaran"
                "tees may fail under adaptive selection and learning."
            ),
            "Sealed probes run on clones; latent truth is evaluator-only. The 0.6 strength cutoff is illustrative.",
            (
                "Common seeds and opportunities pair worlds, but differe"
                "nt chosen items have different keyed noise. Results are"
                " exploratory, with no multiplicity correction or uncert"
                "ainty intervals."
            ),
        ],
        "summaries": rows,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    p.add_argument("--families", nargs="+", choices=FAMILIES, default=list(FAMILIES))
    p.add_argument("--memories", nargs="+", choices=MEMORIES, default=list(MEMORIES))
    p.add_argument("--slots", type=int, default=30)
    p.add_argument("--delay", type=int, default=14)
    args = p.parse_args()
    print(
        json.dumps(
            benchmark(args.seeds, args.families, args.memories, args.slots, args.delay), indent=2, allow_nan=False
        )
    )


if __name__ == "__main__":
    main()
