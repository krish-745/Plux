"""Build a blinded, tune-only T190 pack from the passing draft verdicts."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

from evals.labels.packs import write_tune_pack
from evals.labels.schema import ROLES, VERSION, encode, opaque

from .draft_quality import identity, read_drafts
from .export_drafts import SOURCE

SET = "T190"
KIND = "question_draft"
RUBRIC = "t190-question-draft-v1"
SEED = 190
BATCH_SIZE = 25


def assemble(
    drafts: list[object], verdicts: list[dict], rater_handles: list[str]
) -> tuple[list[dict], list[dict], list[dict]]:
    if len(drafts) != len(verdicts):
        raise ValueError("verdict coverage does not match the draft input")
    common = {"schema_version": VERSION, "set_id": SET, "type": KIND, "split": "tune",
              "rubric_version": RUBRIC, "shuffle_seed": SEED, "pilot": False}
    members, source_map = [], []
    for line, (raw, verdict) in enumerate(zip(drafts, verdicts), 1):
        graph, draft = identity(raw)
        if verdict["line"] != line or verdict["graph"] != graph:
            raise ValueError(f"verdict does not match draft at line {line}")
        if verdict["verdict"] in ("fix", "drop"):
            continue
        if verdict["verdict"] != "pass" or verdict["reasons"] or draft is None:
            raise ValueError(f"invalid pass at line {line}")
        if verdict["draft_id"] != draft["id"]:
            raise ValueError(f"passing verdict has the wrong draft ID at line {line}")
        item = opaque("lp", [SET, KIND, draft["question_text"], draft["options"]])
        order = list(range(4))
        random.Random(f"{SEED}:{item}").shuffle(order)
        options = [draft["options"][index] for index in order]
        members.append({"item_id": item, "blinded_content": {"prompt": draft["question_text"], "options": options}})
        source_map.append({"item_id": item, "set_id": SET, "type": KIND, "source_row": draft["id"],
                           "source_ref": SOURCE, "source_line": line, "option_order": order})
    members.sort(key=lambda row: row["item_id"])
    random.Random(SEED).shuffle(members)
    items, batches = [], []
    for start in range(0, len(members), BATCH_SIZE):
        group = members[start : start + BATCH_SIZE]
        ids = [row["item_id"] for row in group]
        metadata = {**common, "batch_id": opaque("lb", [SET, KIND, RUBRIC, SEED, ids])}
        batches.append({**metadata, "item_ids": ids, "rater_handles": rater_handles})
        items.extend({**metadata, **row} for row in group)
    return items, batches, sorted(source_map, key=lambda row: row["item_id"])


def build(results: Path, out: Path, rater_handles: list[str]) -> dict:
    """Pack the PASS drafts. `results` holds drafts.jsonl, verdicts.jsonl and summary.json."""
    raw = (results / "drafts.jsonl").read_bytes()
    verdict_bytes = (results / "verdicts.jsonl").read_bytes()
    receipt = json.loads((results / "summary.json").read_bytes())
    if (hashlib.sha256(raw).hexdigest() != receipt["draft_sha256"]
            or hashlib.sha256(verdict_bytes).hexdigest() != receipt["verdicts_sha256"]):
        raise ValueError("pack input does not match the checker receipt")
    drafts = read_drafts(raw)
    verdicts = [json.loads(line) for line in verdict_bytes.splitlines()]
    if len(drafts) != receipt["draft_count"]:
        raise ValueError("pack draft count does not match the checker receipt")
    items, batches, sources = assemble(drafts, verdicts, rater_handles)
    if len(items) != receipt["verdict_counts"]["pass"]:
        raise ValueError("pack coverage does not match passing verdicts")
    if not items:
        raise ValueError("no passing drafts available for review")
    count = write_tune_pack(out, items, batches, sources)
    return {"items": count, "batches": len(batches), "ratings": str(out / "tune" / "ratings.jsonl")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rater-handle", choices=sorted(ROLES), action="append", default=[])
    args = parser.parse_args()
    try:
        print(encode(build(args.results,args.out, args.rater_handle)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"T190 review pack unavailable: {exc}\n")
