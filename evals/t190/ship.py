"""Release only code-passing T190 drafts approved by every assigned human rater."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

from evals.labels.schema import (
    VERSION, encode, read_jsonl, validate_batch, validate_item, validate_rating,
)
from .draft_quality import identity, read_drafts


SET = "T190"
KIND = "question_draft"
RUBRIC = "t190-question-draft-v1"


def _jsonl_bytes(rows: list[dict]) -> bytes:
    return "".join(encode(row) + "\n" for row in rows).encode("utf-8")


def _read_checker(results: Path) -> tuple[list[object], list[dict], dict]:
    drafts_raw = (results / "drafts.jsonl").read_bytes()
    verdict_raw = (results / "verdicts.jsonl").read_bytes()
    receipt = json.loads((results / "summary.json").read_bytes())
    if (hashlib.sha256(drafts_raw).hexdigest() != receipt["draft_sha256"]
            or hashlib.sha256(verdict_raw).hexdigest() != receipt["verdicts_sha256"]):
        raise ValueError("checker receipt hash mismatch")
    drafts = read_drafts(drafts_raw)
    verdicts = [json.loads(line) for line in verdict_raw.splitlines() if line.strip()]
    if len(drafts) != receipt["draft_count"] or len(verdicts) != len(drafts):
        raise ValueError("checker receipt count mismatch")
    counts = {name: 0 for name in ("pass", "fix", "drop")}
    for line, (raw, verdict) in enumerate(zip(drafts, verdicts), 1):
        graph, draft = identity(raw)
        draft_id = draft.get("id") if draft else None
        if (not isinstance(verdict, dict) or verdict.get("line") != line
                or verdict.get("graph") != graph or verdict.get("draft_id") != draft_id):
            raise ValueError(f"checker verdict identity mismatch at line {line}")
        status = verdict.get("verdict")
        if status not in counts:
            raise ValueError(f"invalid checker verdict at line {line}")
        if not isinstance(verdict.get("reasons"), list):
            raise ValueError(f"invalid checker reasons at line {line}")
        counts[status] += 1
    if receipt.get("verdict_counts") != counts:
        raise ValueError("checker receipt verdict counts mismatch")
    return drafts, verdicts, receipt


def _load_pack(pack: Path) -> tuple[dict[str, dict], dict[str, set[str]], list[dict]]:
    items = read_jsonl(pack / "tune" / "items.jsonl")
    batches = read_jsonl(pack / "tune" / "batches.jsonl")
    sources = read_jsonl(pack / "coordinator" / "source-map.jsonl")
    ratings = read_jsonl(pack / "tune" / "ratings.jsonl")
    if not items or not batches or not sources:
        raise ValueError("review pack is incomplete")
    by_item: dict[str, dict] = {}
    for item in items:
        validate_item(item)
        if (item["set_id"], item["type"], item["split"], item["rubric_version"]) != (
                SET, KIND, "tune", RUBRIC):
            raise ValueError("unexpected review item metadata")
        if item["item_id"] in by_item:
            raise ValueError("duplicate review item")
        by_item[item["item_id"]] = item
    assigned: dict[str, set[str]] = {}
    batch_for_item: dict[str, str] = {}
    batch_ids: set[str] = set()
    for batch in batches:
        validate_batch(batch)
        if (batch["set_id"], batch["type"], batch["split"], batch["rubric_version"]) != (
                SET, KIND, "tune", RUBRIC):
            raise ValueError("unexpected review batch metadata")
        if batch["batch_id"] in batch_ids:
            raise ValueError("duplicate review batch")
        batch_ids.add(batch["batch_id"])
        if not batch["rater_handles"]:
            raise ValueError("review batch has no assigned raters")
        for item_id in batch["item_ids"]:
            if item_id not in by_item or item_id in assigned:
                raise ValueError("batch inventory does not match review items")
            assigned[item_id] = set(batch["rater_handles"])
            batch_for_item[item_id] = batch["batch_id"]
    if set(assigned) != set(by_item):
        raise ValueError("review batch inventory is incomplete")
    source_by_item = {}
    for source in sources:
        item_id = source.get("item_id")
        if item_id in source_by_item:
            raise ValueError("duplicate source-map item")
        if (source.get("set_id"), source.get("type")) != (SET, KIND):
            raise ValueError("unexpected source-map metadata")
        if (type(source.get("source_line")) is not int or source["source_line"] < 1
                or not isinstance(source.get("source_row"), str)
                or not isinstance(source.get("source_ref"), str) or not source["source_ref"]):
            raise ValueError("invalid source-map locator")
        source_by_item[item_id] = source
    if set(source_by_item) != set(by_item):
        raise ValueError("source map does not cover the review pack")
    return source_by_item, assigned, batch_for_item, ratings


def build(results: Path, pack: Path, out: Path) -> dict:
    """Write approved practice rows only after validating all checker and rater inputs."""
    drafts, verdicts, receipt = _read_checker(results)
    source_map, assigned, batch_for_item, ratings = _load_pack(pack)
    if any("locator_audit_pending" in verdict.get("reasons", []) for verdict in verdicts):
        raise ValueError("locator audit pending")
    source_lines: dict[int, tuple[str, str]] = {}
    by_item = {}
    for item_id, source in source_map.items():
        line = source["source_line"]
        if line in source_lines:
            raise ValueError("multiple pack items map to one draft line")
        source_lines[line] = (item_id, source["source_row"])
        by_item[item_id] = source
    pass_lines = set()
    for line, verdict in enumerate(verdicts, 1):
        if verdict["verdict"] == "pass":
            if not verdict["draft_id"] or verdict["reasons"]:
                raise ValueError(f"invalid passing draft at line {line}")
            pass_lines.add(line)
    if set(source_lines) != pass_lines:
        raise ValueError("pack source map does not exactly cover code-pass drafts")
    for line, (item_id, draft_id) in source_lines.items():
        verdict = verdicts[line - 1]
        if verdict["draft_id"] != draft_id:
            raise ValueError(f"source map draft identity mismatch at line {line}")
        if "locator_audit_pending" in verdict["reasons"] or item_id not in assigned:
            raise ValueError(f"locator audit pending or item unassigned at line {line}")

    seen: dict[str, set[str]] = {item_id: set() for item_id in by_item}
    decisions: dict[str, list[str]] = {item_id: [] for item_id in by_item}
    for rating in ratings:
        validate_rating(rating)
        if (rating["set_id"], rating["type"], rating["split"], rating["rubric_version"]) != (
                SET, KIND, "tune", RUBRIC):
            raise ValueError("rating metadata does not match the T190 rubric")
        item_id, rater = rating["item_id"], rating["rater_handle"]
        if item_id not in source_map:
            raise ValueError("rated item is not in the source map")
        if rater not in assigned[item_id]:
            raise ValueError("rating is outside the assigned rater roster")
        if rating["batch_id"] != batch_for_item[item_id]:
            raise ValueError("rating batch does not match the assigned batch")
        if rater in seen[item_id]:
            raise ValueError("duplicate item/rater rating")
        if rating["label"] not in {"approve", "reject"}:
            raise ValueError("T190 decision must be approve or reject")
        seen[item_id].add(rater)
        decisions[item_id].append(rating["label"])
    for item_id, roster in assigned.items():
        if seen[item_id] != roster:
            raise ValueError("ratings are missing or partial")
    rows = []
    for item_id, source in source_map.items():
        if all(label == "approve" for label in decisions[item_id]):
            rows.append({
                "draft_id": source["source_row"],
                "source_line": source["source_line"],
                "rater_count": len(seen[item_id]),
                "use": "practice",
                "proof_eligible": False,
            })
    rows.sort(key=lambda row: row["source_line"])
    payload = _jsonl_bytes(rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=out.parent, prefix=f".{out.name}.", delete=False) as handle:
            temp_path = Path(handle.name)
            handle.write(payload)
        os.replace(temp_path, out)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()
    return {
        "draft_count": receipt["draft_count"],
        "reviewed_count": len(source_map),
        "shipped_count": len(rows),
        "out": str(out),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        print(encode(build(args.results, args.pack, args.out)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"T190 ship list unavailable: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
