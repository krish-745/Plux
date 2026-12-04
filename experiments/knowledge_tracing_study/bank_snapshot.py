"""Construct offline initialization arms for every item in a cached fixed bank."""

import argparse
import hashlib
import json
from pathlib import Path

from experiments.prototype_2.config import Config
from experiments.prototype_2.item_params import item_params

from .bank_inventory import inventory


def create(root):
    root = Path(root)
    source = inventory(root)
    if source["missing_ids"] or source["duplicate_id_rows"]:
        raise ValueError("bank identifiers missing or duplicated")
    cfg = Config()
    tags = {}
    edge_hashes = {}
    for path in sorted(root.glob("*/kg_edges.json")):
        raw = path.read_bytes()
        edge_hashes[str(path.relative_to(root))] = hashlib.sha256(raw).hexdigest()
        for edge in json.loads(raw):
            if edge.get("type") == "tests" and edge.get("src") and edge.get("dst"):
                tags.setdefault(edge["src"], []).append({"skill_id": edge["dst"], "weight": edge.get("w")})
    result = []
    for path in sorted(root.glob("*/kg_questions.json")):
        for item in json.loads(path.read_text()):
            value = item.get("difficulty")
            if value is not None and (type(value) not in (int, float) or not 1 <= value <= 10):
                raise ValueError(f"invalid authored difficulty on {item['id']}")
            # The local question table does not carry MCQ option counts: default
            # guessing floor is retained and explicitly marked unverified.
            params = item_params(item["id"], value, item.get("format"), None, cfg)
            result.append(
                {
                    "id": item["id"],
                    "source_file": str(path.relative_to(root)),
                    "format": item.get("format"),
                    "authored_difficulty": value,
                    "source_stem_id": item.get("stem_id"),
                    "skill_tags": sorted(tags.get(item["id"], []), key=lambda tag: str(tag["skill_id"])),
                    "initial_b": {
                        "neutral": 0.0,
                        "prototype_seed": params.b,
                        "illustrative_weak_prior": 0.25 * params.b,
                    },
                    "a": params.a,
                    "c": params.c,
                    "calibration_status": "unverified",
                    "option_count": None,
                }
            )
    result.sort(key=lambda row: row["id"])
    return {
        "bank_hashes": source["file_sha256"],
        "edge_hashes": edge_hashes,
        "item_count": len(result),
        "snapshot_version": "offline-fixed-bank-v1",
        "items": result,
        "limitations": [
            "offline local snapshot; active production item versions are not inspected",
            "weak prior scale is illustrative and not validated",
            "format-specific option counts are unavailable in question table",
            "no empirical difficulty, proof eligibility or readiness is asserted",
        ],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bank-root", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    result = create(a.bank_root)
    encoded = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode()
    Path(a.output).write_bytes(encoded)
    print(
        json.dumps(
            {"items": result["item_count"], "sha256": hashlib.sha256(encoded).hexdigest(), "output": a.output}, indent=2
        )
    )


if __name__ == "__main__":
    main()
