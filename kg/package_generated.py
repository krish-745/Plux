"""Package checked question families into the existing JSON seed without a database export."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from stat import S_IMODE
from tempfile import NamedTemporaryFile

from bank.common import check_item, check_spread, graph_of
from kg import hint_check, load_pg, release
from kg.course_notes import additions
from kg.gates.keygates import family_items, receipt_matches, stored

KEYS = {
    "kg_nodes": ("id",),
    "kg_questions": ("id",),
    "kg_answers": ("question_id",),
    "kg_answer_grading": ("question_id",),
    "kg_hints": ("question_id",),
    "kg_edges": ("src", "dst", "type"),
}


def checked_items(family):
    items = stored(family)
    fresh = family_items(family)
    if not items or sorted(items, key=lambda i: i["id"]) != sorted(fresh, key=lambda i: i["id"]):
        raise ValueError(f"{family}: regenerate the stored questions and run the family checks")
    errors = [error for item in items for error in check_item(item)]
    errors.extend(check_spread(items, need=1 if family.startswith("core_") else 2))
    if errors:
        raise ValueError(f"{family}: {errors[:5]}")
    return items


def family_rows(items, graph, bands):
    rows = {table: [] for table in KEYS}
    for item in items:
        question_id = item["id"]
        question = {
            "id": question_id, "kind": "question", "source": "generated", "format": item["format"],
            "question_text": item["question_text"], "difficulty": bands[question_id], "stem_id": None,
        }
        answer = {
            "question_id": question_id, "options": item.get("options"),
            "answer": item["answer"], "solution": item["solution"],
        }
        structural_errors = release.g1(question, answer)
        if structural_errors:
            raise ValueError(f"{question_id}: {structural_errors}")
        hints = item["hint"]
        for rung in ("nudge", "step"):
            leaks = hint_check.leaks(item["format"], item["answer"], item.get("options"), hints[rung])
            if leaks:
                raise ValueError(f"{question_id} {rung}: {leaks}")
        rows["kg_nodes"].append({"id": question_id, "kind": "question", "origin": "internal", "graph": graph})
        rows["kg_questions"].append(question)
        rows["kg_answers"].append(answer)
        rows["kg_answer_grading"].append({
            "question_id": question_id, "tolerance": item.get("tolerance"),
            "log_tolerance": item.get("log_tolerance"), "distractor_reasons": item.get("distractor_reasons"),
            "checked_by": item["checked_by"], "source": item.get("source"), "signals": item.get("signals"),
        })
        rows["kg_hints"].append({"question_id": question_id, "nudge": hints["nudge"], "step": hints["step"]})
        rows["kg_edges"].extend(
            {"src": question_id, "dst": link["skill"], "type": "tests", "w": link["w"]}
            for link in item["tests"]
        )
    return rows


def pending_rows(families, verified_only=False):
    by_graph = defaultdict(list)
    held = load_pg.held_generated_ids()
    for family in sorted(set(families)):
        graph = graph_of(family)
        items = [item for item in checked_items(family) if item["id"] not in held]
        if verified_only:
            receipts = release.g3_receipts(graph)
            items = [
                item for item in items
                if item["checked_by"] != "anchor"
                or receipt_matches(
                    {**item, "kind": "question", "source": "generated"},
                    item, None, receipts.get(item["id"]), None,
                )
            ]
        by_graph[graph].extend(items)

    existing_ids = {}
    prompts = {}
    for folder in sorted(release.SEED.iterdir()):
        if not folder.is_dir():
            continue
        for row in release.read(folder.name, "kg_questions"):
            existing_ids[row["id"]] = folder.name
            if row["kind"] == "question":
                prompts[row["question_text"]] = row["id"]

    all_new_ids = set()
    pending = {}
    for graph, items in by_graph.items():
        for item in items:
            item_id = item["id"]
            if item_id in all_new_ids or existing_ids.get(item_id, graph) != graph:
                raise ValueError(f"{item_id}: duplicate question ID")
            if prompts.get(item["question_text"], item_id) != item_id:
                raise ValueError(f"{item_id}: duplicate question text")
            all_new_ids.add(item_id)
            prompts[item["question_text"]] = item_id
        target = release.SEED / graph
        # The normal loader ranks against the available ratings and all generated items in the graph.
        raw = dict(load_pg.ratings()) if graph == load_pg.GRAPH else {}
        for path in sorted(load_pg.BANK.glob("*.jsonl")):
            if graph_of(path.stem) == graph:
                raw.update({item["id"]: item["difficulty_raw"] for item in stored(path.stem) if item["id"] not in held})
        bands = load_pg.frozen_ranks(raw)
        for table, rows in family_rows(items, graph, bands).items():
            path = target / f"{table}.json"
            pending[path] = additions(path, rows, KEYS[table])
    return pending


def synchronize(families, check=False, verified_only=False):
    pending = pending_rows(families, verified_only)
    for path, rows in pending.items():
        if rows and not check:
            prefix = path.read_text(encoding="utf-8").rstrip().removesuffix("]").rstrip()
            separator = "\n" if prefix == "[" else ",\n"
            payload = ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temp:
                temp.write(f"{prefix}{separator}{payload}\n]\n")
            temporary = Path(temp.name)
            temporary.chmod(S_IMODE(path.stat().st_mode))
            temporary.replace(path)
    print("Pending generated seed rows" if check else "Generated seed rows added",
          {f"{path.parent.name}/{path.stem}": len(rows) for path, rows in pending.items()})
    return int(check and any(pending.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("families", nargs="+", help="generated family names from bank/out")
    parser.add_argument("--check", action="store_true", help="report pending rows without modifying the seed")
    parser.add_argument("--verified-only", action="store_true",
                        help="package only executable keys and items with matching blind-solve evidence")
    args = parser.parse_args()
    if any(not family.isidentifier() for family in args.families):
        parser.error("expected a Python identifier for each family name")
    return synchronize(args.families, args.check, args.verified_only)


if __name__ == "__main__":
    raise SystemExit(main())
