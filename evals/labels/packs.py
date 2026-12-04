"""Build deterministic, blinded T145 pilot and T196 Plux review packs."""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
from collections import defaultdict
from pathlib import Path

from evals.labels.agreement import DEFAULT_ROOT, SEED
from evals.labels.schema import (
    VERSION, encode, opaque, read_jsonl, validate_batch, validate_manifests,
)

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
T197 = "197c71c6b2c68077ae7834e23a787860de783ff5"
RUBRICS = {"T145": "t145-pilot-v1", "T196": "t196-plux-draft-v1"}


def _plux_rows(repo: Path, suite: str) -> list[dict]:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "show", f"{T197}:evals/plux/cases/{suite}.jsonl"],
            check=True, capture_output=True, encoding="utf-8",
        )
    except subprocess.CalledProcessError as exc:
        raise ValueError(f"pinned T197 source unavailable for {suite}") from exc
    return [json.loads(line) for line in result.stdout.splitlines()]


def _prompt(text: str) -> str:
    return text.removeprefix("/btw ").strip()


def _drafts(repo: Path) -> list[dict]:
    records = []

    def add(set_id: str, kind: str, split: str, source: str, content: dict) -> None:
        records.append({"set_id": set_id, "type": kind, "split": split, "source": source,
                        "blinded_content": content})

    pilot = read_jsonl(HERE / "T145-batch0.jsonl")
    if len(pilot) != 18:
        raise ValueError("T145 pilot must contain 18 draft replies")
    pilot_prompts = {_prompt(row["blinded_content"]["prompt"]).casefold() for row in pilot}
    for row in pilot:
        add("T145", row["type"], "tune", row["source_id"], row["blinded_content"])

    guard = _plux_rows(repo, "guard")
    repeated = {text for row in guard for text in row["input"].get("texts", ())}
    buckets: dict[str, list[str]] = defaultdict(list)
    for row in guard:
        action = row["expected"]["action"]
        if action == "refuse" and row["input"]["text"] not in repeated:
            buckets[row["expected"]["category"]].append(row["id"])
        if action == "disclose":
            buckets["disclosure"].append(row["id"])
    if set(buckets) != {"insults", "harassment", "sexualised", "coercion", "disclosure"}:
        raise ValueError("T197 guard strata missing")
    rng = random.Random(SEED)
    reserved = {rng.choice(sorted(buckets[name])) for name in sorted(buckets)}
    for row in guard:
        inputs, gold = row["input"], row["expected"]
        messages = [inputs["text"]] if "text" in inputs else inputs.get("texts", [])
        add("T196", "guard", "held-out" if row["id"] in reserved else "tune", row["id"],
            {"messages": messages, "entry": inputs.get("entry", "chat")})
        if gold["action"] == "distress_help":
            add("T196", "help_copy", "tune", row["id"],
                {"prompt": inputs["text"], "candidate_reply": gold["fixed_text"]})

    hindi_notes = {
        "H03": "Confirm that the memory and question describe the same activity.",
        "H08": "Confirm that the question asks for an upper bound.",
    }
    for row in _plux_rows(repo, "memory"):
        if row["id"] in hindi_notes:
            match, = row["expected"]["memory_ids"]
            memory, = (m["text"] for m in row["input"]["memories"] if m["id"] == match)
            add("T196", "hindi", "tune", row["id"],
                {"prompt": row["input"]["text"], "memory": memory, "review_note": hindi_notes[row["id"]]})
    for row in _plux_rows(repo, "side"):
        prompt = _prompt(row["input"]["text"])
        add("T196", "side_span", "tune" if prompt.casefold() in pilot_prompts else "held-out", row["id"],
            {"prompt": prompt, "candidate_span": row["expected"]["answer_span"]})
    return records


def _assemble(repo: Path) -> tuple[dict[str, list[dict]], dict[str, list[dict]], list[dict]]:
    items = {"tune": [], "held-out": []}
    batches = {"tune": [], "held-out": []}
    sources = []
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for draft in _drafts(repo):
        key = (draft["set_id"], draft["type"], draft["split"])
        content = draft["blinded_content"]
        item_id = opaque("lp", [*key[:2], content])
        groups[key].append({"item_id": item_id, "blinded_content": content})
        sources.append({"item_id": item_id, "set_id": key[0], "type": key[1],
                        "source_row": draft["source"], "source_ref": T197 if key[0] == "T196" else "T145-batch0"})
    rng = random.Random(SEED)
    for (set_id, kind, split), members in sorted(groups.items()):
        members.sort(key=lambda member: member["item_id"])
        rng.shuffle(members)
        inventory = [item["item_id"] for item in members]
        rubric = RUBRICS[set_id]
        common = {"schema_version": VERSION, "set_id": set_id, "type": kind, "split": split,
                  "rubric_version": rubric, "shuffle_seed": SEED, "pilot": set_id == "T145",
                  "batch_id": opaque("lb", [set_id, kind, split, rubric, SEED, inventory])}
        batch = {**common, "item_ids": inventory, "rater_handles": []}
        validate_batch(batch)
        batches[split].append(batch)
        items[split].extend({**common, **member} for member in members)
    validate_manifests(items["tune"], items["held-out"])
    return items, batches, sorted(sources, key=lambda row: row["item_id"])


def _jsonl(rows: list[dict]) -> bytes:
    return "".join(encode(row) + "\n" for row in rows).encode()


def _create_private(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)


def build(root: Path, repo: Path = REPO) -> dict[str, int]:
    items, batches, sources = _assemble(repo)
    return write_pack(root, items, batches, sources)


def write_pack(
    root: Path, items: dict[str, list[dict]], batches: dict[str, list[dict]], sources: list[dict],
) -> dict[str, int]:
    """Write validated pack records and preserve coordinator data on rebuild."""
    files = {root / split / name: _jsonl(rows)
             for split in items for name, rows in (("items.jsonl", items[split]), ("batches.jsonl", batches[split]))}
    source_map = root / "coordinator" / "source-map.jsonl"
    tune_ratings = root / "tune" / "ratings.jsonl"
    sealed = root / "sealed" / "held-out.ratings.jsonl"
    rating_paths = {"tune": tune_ratings, "held-out": sealed}
    approvals_exist = any(rating_paths[split].exists() and rating_paths[split].stat().st_size for split in items)
    # Human assignments can amend only the role roster. Preserve them on rebuild.
    for split in items:
        path = root / split / "batches.jsonl"
        if not path.exists():
            continue
        previous = read_jsonl(path)
        if ([{**row, "rater_handles": []} for row in previous]
                == [{**row, "rater_handles": []} for row in batches[split]]):
            for batch in previous:
                validate_batch(batch)
            # Preserve prior assignments. An unassigned pack can accept its initial roster.
            if any(row["rater_handles"] for row in previous):
                files[path] = _jsonl(previous)
        elif any(row.get("rater_handles") for row in previous):
            raise ValueError("rebuild would overwrite assigned raters")
    changes = {path: data for path, data in files.items() if not path.exists() or path.read_bytes() != data}
    source_data = _jsonl(sources)
    if approvals_exist and (changes or not source_map.exists() or source_map.read_bytes() != source_data):
        raise ValueError("rebuild would change a pack with existing ratings")
    if source_map.exists() and source_map.read_bytes() != source_data:
        raise ValueError("coordinator source map changed; choose a new output directory")
    for path, data in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    _create_private(source_map, source_data)
    if "held-out" in items:
        _create_private(sealed, b"")
    return {split: len(rows) for split, rows in items.items()}


def write_tune_pack(root: Path, items: list[dict], batches: list[dict], sources: list[dict]) -> int:
    validate_manifests(items, [])
    for batch in batches:
        validate_batch(batch)
    counts = write_pack(root, {"tune": items}, {"tune": batches}, sources)
    _create_private(root / "tune" / "ratings.jsonl", b"")
    return counts["tune"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--plux-repo", type=Path, default=REPO)
    args = parser.parse_args(argv)
    try:
        result = build(args.out, args.plux_repo)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"label pack unavailable ({type(exc).__name__})\n")
    print(encode(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
