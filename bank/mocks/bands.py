"""Release supply receipts and a replay of the recommended Advanced rule."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from .supply import BLUEPRINTS, Supply, load_supply, read_json

BANDS = ("easy", "medium", "hard")


def level_policy():
    return {name: field["value"] for name, field in read_json(BLUEPRINTS / "_levels.json").items()}


def band_of(rank, crosswalk):
    if rank is None or not crosswalk["rank_min"] <= rank <= crosswalk["rank_max"]:
        return None
    b = (rank - crosswalk["rank_center"]) / crosswalk["rank_scale"]
    raw = crosswalk["raw_center"] + b * crosswalk["raw_scale"]
    raw = min(max(raw, crosswalk["raw_min"]), crosswalk["raw_max"])
    if raw <= crosswalk["easy_max"]:
        return "easy"
    return "medium" if raw <= crosswalk["medium_max"] else "hard"


def band_receipts(supply: Supply, policy=None):
    """Compute the support for every needs edge from unique eligible question IDs."""
    policy = level_policy() if policy is None else policy
    by_unit = defaultdict(Counter)
    for qid, item in supply.items.items():
        band = band_of(item.rank, policy["crosswalk"])
        if band:
            for unit in supply.tests.get(qid, ()):
                by_unit[unit][band] += 1

    goals = {}
    for goal in sorted(supply.goals):
        units = {}
        for unit, weight in sorted(supply.needs.get(goal, {}).items()):
            counts = {band: by_unit[unit][band] for band in BANDS}
            minimums = policy["goal_weight_minimums"]
            target = max((name for name in minimums if weight >= minimums[name]),
                         key=minimums.get, default="read_only")
            minimum = policy["minimum_distinct_items"]
            allowed = {
                level: target != "read_only" and sum(counts[b] for b in supporting) >= minimum
                for level, supporting in policy["level_bands"].items()
            }
            units[unit] = {
                "weight": weight,
                "target_level": target,
                "counts": counts,
                "band_allowed": {band: count >= minimum for band, count in counts.items()},
                "levels_allowed": allowed,
                "level_allowed": allowed.get(target, False),
            }
        goals[goal] = {"units": units, "units_level_allowed": sum(u["level_allowed"] for u in units.values())}
    return {"bank_sha": supply.bank_sha, "goals": goals}


def advanced_allowed(passes, *, intermediate, unit_receipt, policy=None):
    """Replay counted in-window passes. Callers resolve pass bands for this release."""
    if not intermediate or not unit_receipt["levels_allowed"]["advanced"]:
        return False
    policy = level_policy() if policy is None else policy
    rule = policy["advanced"]
    hard, timed = set(), set()
    for attempt in passes:
        if not (attempt.correct and attempt.weight > 0 and attempt.in_window):
            continue
        if attempt.band == "hard":
            hard.add(attempt.question_id)
        if (attempt.modality in rule["timed_modalities"]
                and rule["timed_band"] in ("any", attempt.band)):
            timed.add(attempt.question_id)
    return len(hard) >= rule["hard_passes"] and len(timed) >= rule["timed_passes"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path)
    args = parser.parse_args()
    print(json.dumps(band_receipts(load_supply(args.release)), indent=2))


if __name__ == "__main__":
    main()
