"""Cohen and Fleiss κ and exact human agreement for blinded packs."""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

from evals.labels.schema import (
    CORE, VERSION, encode, opaque, read_jsonl, validate_batch, validate_manifests, validate_rating,
)

SEED = 145196
DEFAULT_ROOT = Path(__file__).resolve().parents[1] / "out" / "label_packs"


def _cohen(first: list[str], second: list[str]) -> float | None:
    if len(first) != len(second) or not first:
        return None
    n = len(first)
    observed = sum(a == b for a, b in zip(first, second)) / n
    c1, c2 = Counter(first), Counter(second)
    labels = set(c1) | set(c2)
    expected = sum((c1[label] / n) * (c2[label] / n) for label in labels)
    return None if math.isclose(expected, 1.0) else (observed - expected) / (1.0 - expected)


def _fleiss(items: list[list[str]]) -> float | None:
    if not items:
        return None
    counts_per_item = [Counter(labels) for labels in items]
    raters_per_item = {sum(counts.values()) for counts in counts_per_item}
    if len(raters_per_item) != 1:
        return None
    n_raters = next(iter(raters_per_item))
    if n_raters < 2:
        return None
    categories = set().union(*(set(counts) for counts in counts_per_item))
    p_item = [
        (sum(count * count for count in counts.values()) - n_raters)
        / (n_raters * (n_raters - 1))
        for counts in counts_per_item
    ]
    p_bar = sum(p_item) / len(p_item)
    total = len(items) * n_raters
    p_category = {
        category: sum(counts[category] for counts in counts_per_item) / total
        for category in categories
    }
    p_expected = sum(value * value for value in p_category.values())
    return None if math.isclose(p_expected, 1.0) else (p_bar - p_expected) / (1.0 - p_expected)


def _summarize(items: dict[str, dict[str, str]], roster: set[str], minimum_items: int,
               minimum_raters: int) -> dict:
    base = {"items": len(items), "raters": len(roster), "statistic": None,
            "kappa": None, "exact_agreement_pct": None, "status": "INSUFFICIENT"}
    if len(items) < minimum_items:
        return {**base, "reason": f"need {minimum_items} items, found {len(items)}"}
    if len(roster) < minimum_raters:
        return {**base, "reason": f"need {minimum_raters} assigned raters, found {len(roster)}"}
    if any(set(ratings) != roster or not all(ratings.values()) for ratings in items.values()):
        return {**base, "reason": "missing rater or label, or unequal rating counts"}

    labels = [[ratings[role] for role in sorted(roster)] for _, ratings in sorted(items.items())]
    exact = sum(len(set(values)) == 1 for values in labels)
    if len(roster) == 2:
        first, second = zip(*labels)
        kappa = _cohen(list(first), list(second))
        statistic = "cohen"
    else:
        kappa = _fleiss(labels)
        statistic = "fleiss"
    result = {**base, "statistic": statistic, "exact_matches": exact,
              "exact_agreement_pct": round(exact / len(items) * 100, 4)}
    if kappa is None:
        return {**result, "reason": "κ undefined because expected agreement is 1"}
    return {**result, "status": "SCORED", "kappa": round(kappa, 6), "reason": None}


def _label(value: str | int | float) -> str:
    # Preserve the distinction between a numeric category and a string with the same glyphs.
    if isinstance(value, str):
        return encode(value.strip()) if value.strip() else ""
    return encode(value)


def score_rows(rows: list[dict], *, batches: list[dict] | None = None,
               minimum_items: int = 50, minimum_raters: int = 2) -> dict:
    if type(minimum_items) is not int or type(minimum_raters) is not int or minimum_items < 1 or minimum_raters < 2:
        raise ValueError("invalid minimum item or rater count")

    groups: dict[tuple, dict[str, dict[str, str]]] = defaultdict(dict)
    assigned: dict[tuple, set[str]] = {}
    roster_by_group: dict[tuple, set[str]] = defaultdict(set)
    pilot_by_group: dict[tuple, bool] = {}
    seen_batches = set()
    seen_items = set()
    for batch in batches or []:
        validate_batch(batch)
        key = _key(batch)
        if batch["batch_id"] in seen_batches or seen_items.intersection(batch["item_ids"]):
            raise ValueError("duplicate batch or item assignment")
        seen_batches.add(batch["batch_id"])
        seen_items.update(batch["item_ids"])
        groups[key] = {item_id: {} for item_id in batch["item_ids"]}
        assigned[key] = set(batch["rater_handles"])
        pilot_by_group[key] = batch["pilot"]

    for row in rows:
        validate_rating(row)
        key = _key(row)
        item_id, rater = row["item_id"], row["rater_handle"]
        if batches is not None and (key not in assigned or item_id not in groups[key] or rater not in assigned[key]):
            raise ValueError("rating outside the approved batch, item inventory or roster")
        ratings = groups[key].setdefault(item_id, {})
        if rater in ratings:
            raise ValueError("duplicate item and rater assignment")
        ratings[rater] = _label(row["label"])
        roster_by_group[key].add(rater)

    cells = []
    types: dict[tuple, dict] = defaultdict(dict)
    rosters: dict[tuple, set[str]] = defaultdict(set)
    scopes: dict[tuple, list[dict]] = defaultdict(list)
    for key, items in sorted(groups.items()):
        set_id, split, kind, version, batch_id = key
        roster = assigned.get(key, roster_by_group[key])
        cell = {"set_id": set_id, "split": split, "type": kind, "rubric_version": version,
                "batch_id": batch_id, "pilot": pilot_by_group.get(key, set_id == "T145"),
                **_summarize(items, roster, minimum_items, minimum_raters)}
        cells.append(cell)
        type_key = key[:-1]
        types[type_key].update({(batch_id, item): ratings for item, ratings in items.items()})
        rosters[type_key].update(roster)
        scopes[(set_id, split)].append(cell)

    per_type = [{"set_id": set_id, "split": split, "type": kind, "rubric_version": version,
                 **_summarize(items, rosters[(set_id, split, kind, version)], minimum_items, minimum_raters)}
                for (set_id, split, kind, version), items in sorted(types.items())]
    per_set = []
    for (set_id, split), cells_for_set in sorted(scopes.items()):
        strata = [cell for cell in per_type if (cell["set_id"], cell["split"]) == (set_id, split)]
        status = _status(cells_for_set)
        items = sum(cell["items"] for cell in cells_for_set)
        exact = sum(cell["exact_matches"] for cell in cells_for_set) if status == "SCORED" else None
        # Only a single comparable type and rubric defines a set-wide κ.
        comparable = strata[0] if status == "SCORED" and len(strata) == 1 else {}
        per_set.append({"set_id": set_id, "split": split, "batches": len(cells_for_set), "status": status,
                        "items": items, "exact_matches": exact,
                        "exact_agreement_pct": round(exact / items * 100, 4) if exact is not None else None,
                        "statistic": comparable.get("statistic"), "kappa": comparable.get("kappa"),
                        "type_strata": strata})
    return {"status": _status(cells), "minimum_items": minimum_items, "minimum_raters": minimum_raters,
            "by_batch_and_type": cells, "per_type": per_type, "per_set": per_set}


def _key(row: dict) -> tuple[str, ...]:
    return tuple(row[name] for name in ("set_id", "split", "type", "rubric_version", "batch_id"))


def _status(cells: list[dict]) -> str:
    return "SCORED" if cells and all(cell["status"] == "SCORED" for cell in cells) else "INSUFFICIENT"


def _synthetic_rows(seed: int, items: int, raters: int) -> list[dict]:
    rng = random.Random(seed)
    categories = ("accept", "revise", "reject")
    batch_id = opaque("lb", ["seeded-self-test", seed])
    rows = []
    for item in range(items):
        truth = rng.choice(categories)
        for rater in range(raters):
            label = truth if rng.random() < 0.82 else rng.choice(categories)
            rows.append({"schema_version": VERSION, "set_id": "T145", "item_id": opaque("lp", [seed, item]),
                         "batch_id": batch_id, "split": "tune", "type": "side_question",
                         "rubric_version": "synthetic-self-test", "rater_handle": f"tech-{rater + 1}",
                         "label": label, "label_detail": {}, "rationale": ""})
    return rows


def _read(path: Path) -> list[dict]:
    if path.suffix == ".jsonl":
        return read_jsonl(path)
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        return [{**row, "label_detail": json.loads(row["label_detail"])} for row in rows]
    raise ValueError("ratings must be JSONL or CSV")


def run(*, root: Path = DEFAULT_ROOT) -> dict:
    """Measure tune agreement when the reviewer roster and full inventory exist."""
    tune = root / "tune"
    try:
        rows = read_jsonl(tune / "ratings.jsonl")
        if not rows:
            return {"status": "INSUFFICIENT", "summary": "no tune ratings"}
        batches = read_jsonl(tune / "batches.jsonl")
        items = read_jsonl(tune / "items.jsonl")
        validate_manifests(items, read_jsonl(root / "held-out" / "items.jsonl"))
        inventory = {item["item_id"]: item for item in items}
        assigned = {}
        for batch in batches:
            validate_batch(batch)
            if batch["split"] != "tune":
                raise ValueError("registry accepts tune batches only")
            for item_id in batch["item_ids"]:
                item = inventory.get(item_id)
                matches = item is not None and all(
                    item[field] == batch[field] for field in CORE | {"shuffle_seed", "pilot"}
                )
                if not matches or item_id in assigned:
                    raise ValueError("batch inventory disagrees with the tune manifest")
                assigned[item_id] = batch
        if set(inventory) != set(assigned):
            raise ValueError("missing tune batch assignments")
        result = score_rows(rows, batches=batches)
    except FileNotFoundError:
        return {"status": "INSUFFICIENT", "summary": "no complete tune ratings and assignments"}
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        return {"status": "INSUFFICIENT", "summary": f"invalid or incomplete tune input ({type(exc).__name__})"}
    return {"status": result["status"], "summary": f"{len(rows)} ratings across "
            f"{len(result['by_batch_and_type'])} batch/type groups", "detail": result}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="human ratings CSV or JSONL")
    parser.add_argument("--batches", type=Path, help="JSONL batch inventory and assigned role handles")
    parser.add_argument("--min-items", type=int, default=50)
    parser.add_argument("--min-raters", type=int, default=2)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        cohen, fleiss = (score_rows(_synthetic_rows(SEED, 60, n))["by_batch_and_type"][0] for n in (2, 3))
        passed = round(cohen["kappa"], 3) == 0.672 and round(fleiss["kappa"], 3) == 0.649
        print(encode({"cohen": cohen, "fleiss": fleiss, "self_test": "PASS" if passed else "FAIL"}))
        return 0 if passed else 1
    if args.input is None:
        parser.error("provide --input or --self-test")
    try:
        result = score_rows(_read(args.input), batches=read_jsonl(args.batches) if args.batches else None,
                            minimum_items=args.min_items, minimum_raters=args.min_raters)
    except (OSError, KeyError, TypeError, ValueError, csv.Error):
        result = {"status": "INSUFFICIENT", "reason": "invalid or missing ratings or batch assignments"}
    print(encode(result))
    return 0 if result["status"] == "SCORED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
