"""Apply an offline T126 review export to the proposal files.

The default mode only prints a plan. Pass ``--write`` to update files. The
``--root`` option is intended for isolated copies and tests.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
FORMAT = "T126-review-decisions-v1"
SUMMARY_PATH = Path("kg/node_summaries/summaries.jsonl")
PREREQUISITE_PATH = Path("kg/me/prerequisite_proposals.jsonl")
REJECTED_PATH = Path("kg/me/rejected_prerequisites.jsonl")
GOAL_PATHS = (Path("kg/cs/goals.json"), Path("kg/common/goals.json"))


class Refusal(ValueError):
    """An export cannot be safely applied."""


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], bool]:
    text = _read_text(path)
    rows = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise Refusal(f"{path}:{line_no}: invalid JSON: {exc}") from exc
        if not isinstance(row, dict):
            raise Refusal(f"{path}:{line_no}: expected a JSON object")
        rows.append(row)
    return rows, text.endswith("\n")


def _write_jsonl(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return ""
    return "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n"


def _load_export(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".csv":
        return {"reviewer_handle": "", "decisions": list(csv.DictReader(text.splitlines()))}
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise Refusal(f"export is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise Refusal(f"expected JSON export format {FORMAT}")
    if not isinstance(data.get("decisions"), list):
        raise Refusal("export decisions must be an array")
    return data


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _goal_id(decision: dict[str, Any]) -> str:
    goal_id = _text(decision.get("required_skill_id") or decision.get("goal_id") or decision.get("context")).strip()
    # The original review page omitted the ID on its single Quant row.
    if goal_id == "Quant" and decision.get("goal") == "Quant":
        return "goal_quant"
    return goal_id


def _review(status: str, handle: str, reason: str) -> dict[str, str]:
    result = {"status": status, "by": handle}
    if status == "rejected":
        result["reason"] = reason
    return result


def _dump_json(data: Any) -> str:
    # The goal source files use one-space indentation and a final newline.
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def plan_apply(root: Path, export: dict[str, Any]) -> dict[str, Any]:
    """Validate an export and return the complete proposed file contents."""
    root = Path(root)
    export_handle = _text(export.get("reviewer_handle")).strip()
    decisions = export.get("decisions")
    if not isinstance(decisions, list):
        raise Refusal("export decisions must be an array")
    if export.get("format") not in (None, FORMAT):
        raise Refusal(f"expected export format {FORMAT}")
    if not export_handle and not any(_text(d.get("verdict")).strip() for d in decisions if isinstance(d, dict)):
        raise Refusal("export is missing reviewer_handle")

    summary_path = root / SUMMARY_PATH
    prerequisite_path = root / PREREQUISITE_PATH
    rejected_path = root / REJECTED_PATH
    goal_paths = [root / rel for rel in GOAL_PATHS]

    summary_rows, summary_newline = _read_jsonl(summary_path)
    prerequisite_rows, prerequisite_newline = _read_jsonl(prerequisite_path)
    rejected_rows, rejected_newline = _read_jsonl(rejected_path)
    goals_by_path: dict[Path, list[dict[str, Any]]] = {}
    original_text: dict[Path, str] = {}
    for path in (summary_path, prerequisite_path, rejected_path, *goal_paths):
        original_text[path] = _read_text(path)
    for path in goal_paths:
        try:
            goals = json.loads(original_text[path])
        except json.JSONDecodeError as exc:
            raise Refusal(f"{path}: invalid JSON: {exc}") from exc
        if not isinstance(goals, list):
            raise Refusal(f"{path}: expected a JSON array")
        goals_by_path[path] = goals

    summaries: dict[tuple[str, str], dict[str, Any]] = {}
    for row in summary_rows:
        key = (_text(row.get("graph")), _text(row.get("id")))
        if key in summaries:
            raise Refusal(f"duplicate summary id {key[0]}:{key[1]}")
        summaries[key] = row

    prerequisite_by_id: dict[str, dict[str, Any]] = {}
    for row in prerequisite_rows:
        row_id = _text(row.get("id"))
        if row_id in prerequisite_by_id:
            raise Refusal(f"duplicate prerequisite source id {row_id}")
        if not isinstance(row.get("requires"), list):
            raise Refusal(f"prerequisite row {row_id} has no requires array")
        prerequisite_by_id[row_id] = row

    rejected_by_edge: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rejected_rows:
        rejected_by_edge[(_text(row.get("id")), _text(row.get("requires")))] = row

    weights: dict[tuple[str, str, str], tuple[Path, dict[str, Any], dict[str, Any]]] = {}
    for path, goals in goals_by_path.items():
        goal_graph = path.parent.name
        for goal in goals:
            goal_id = _text(goal.get("id"))
            for link in goal.get("skills", []):
                key = (goal_id, _text(link.get("skill")), _text(link.get("graph", goal_graph)))
                if key in weights:
                    raise Refusal(f"duplicate goal weight {key[0]}:{key[1]}:{key[2]}")
                weights[key] = (path, goal, link)

    # A dictionary is used instead of treating a row-level review as applying
    # to every prerequisite in its requires list. Several source rows contain
    # multiple independently reviewable prerequisite edges.
    touched: dict[Path, list[str]] = {}
    unsure: list[str] = []
    counts: Counter[str] = Counter()
    seen: dict[tuple[str, str, str], str] = {}
    pending: list[tuple[dict[str, Any], str, str]] = []

    for number, decision in enumerate(decisions, 1):
        if not isinstance(decision, dict):
            raise Refusal(f"decision {number} is not an object")
        verdict = _text(decision.get("verdict")).strip().lower()
        if not verdict:
            continue
        if verdict not in {"approved", "rejected", "unsure"}:
            raise Refusal(f"decision {number} has unknown verdict {verdict!r}")
        handle = _text(decision.get("reviewer_handle")).strip() or export_handle
        if not handle:
            raise Refusal(f"decision {number} is missing reviewer_handle")
        if export_handle and _text(decision.get("reviewer_handle")).strip() and handle != export_handle:
            raise Refusal(f"decision {number} reviewer_handle differs from export reviewer_handle")
        reason = _text(decision.get("reason"))
        if verdict == "rejected" and not reason.strip():
            raise Refusal(f"rejected decision {number} requires a reason")

        kind = _text(decision.get("kind")).strip()
        graph = _text(decision.get("graph")).strip()
        item_id = _text(decision.get("id")).strip()
        if kind == "summary":
            if (graph, item_id) not in summaries:
                raise Refusal(f"unknown summary id {graph}:{item_id}")
            key = (kind, graph, item_id)
        elif kind == "prerequisite":
            required_id = _text(decision.get("required_skill_id")).strip()
            row = prerequisite_by_id.get(item_id)
            present = row is not None and required_id in row["requires"]
            previously_rejected = (item_id, required_id) in rejected_by_edge
            if not present and not (verdict == "rejected" and previously_rejected):
                raise Refusal(f"unknown prerequisite edge {item_id} -> {required_id}")
            key = (kind, item_id, required_id)
        elif kind == "weight":
            goal_id = _goal_id(decision)
            weight_key = (goal_id, item_id, graph)
            if weight_key not in weights:
                raise Refusal(f"unknown goal weight {goal_id}:{item_id}:{graph}")
            key = (kind, goal_id, item_id + ":" + graph)
        else:
            raise Refusal(f"decision {number} has unknown kind {kind!r}")

        if key in seen and seen[key] != verdict:
            raise Refusal(f"conflicting decisions for {kind} {item_id}")
        seen[key] = verdict
        if verdict == "unsure":
            unsure.append(f"{kind} {graph + ':' if graph else ''}{item_id}" + (f" -> {required_id}" if kind == "prerequisite" else ""))
            continue
        if kind == "summary" and verdict == "approved":
            candidate = _text(decision.get("edited"))
            if not candidate:
                candidate = _text(decision.get("proposed"))
            if not candidate.strip():
                raise Refusal(f"approved summary {graph}:{item_id} would be empty")
        if kind == "weight":
            raw_weight = _text(decision.get("edited_weight") or decision.get("edited"))
            if raw_weight:
                try:
                    value = Decimal(raw_weight)
                except InvalidOperation as exc:
                    raise Refusal(f"invalid weight for {goal_id}:{item_id}: {raw_weight!r}") from exc
                if not value.is_finite() or value < 0 or value > 1:
                    raise Refusal(f"weight for {goal_id}:{item_id} must be within 0..1")
        pending.append((decision, verdict, handle))
        counts[f"{kind}:{verdict}"] += 1

    # Apply only after every active row has passed validation.
    for decision, verdict, handle in pending:
        kind = _text(decision.get("kind")).strip()
        graph = _text(decision.get("graph")).strip()
        item_id = _text(decision.get("id")).strip()
        reason = _text(decision.get("reason"))
        if kind == "summary":
            row = summaries[(graph, item_id)]
            if verdict == "approved":
                candidate = _text(decision.get("edited")) or _text(decision.get("proposed"))
                row["summary"] = candidate
                row.pop("reason", None)
            else:
                row["reason"] = reason
            row["status"] = verdict
            row["by"] = handle
            touched.setdefault(summary_path, []).append(f"{graph}:{item_id} {verdict}")
        elif kind == "prerequisite":
            required_id = _text(decision.get("required_skill_id")).strip()
            row = prerequisite_by_id[item_id]
            edge = (item_id, required_id)
            if verdict == "approved":
                reviews = row.setdefault("edge_reviews", {})
                reviews[required_id] = _review(verdict, handle, reason)
                if edge in rejected_by_edge:
                    rejected_rows.remove(rejected_by_edge[edge])
                    del rejected_by_edge[edge]
            else:
                row["requires"] = [value for value in row["requires"] if value != required_id]
                row.get("edge_reviews", {}).pop(required_id, None)
                rejection = {"id": item_id, "requires": required_id, "review": _review(verdict, handle, reason)}
                previous = rejected_by_edge.get(edge)
                if previous is not None:
                    previous.update(rejection)
                else:
                    rejected_rows.append(rejection)
                    rejected_by_edge[edge] = rejection
                touched.setdefault(rejected_path, []).append(f"{item_id} -> {required_id} rejected")
            touched.setdefault(prerequisite_path, []).append(f"{item_id} -> {required_id} {verdict}")
        else:
            goal_id = _goal_id(decision)
            weight_key = (goal_id, item_id, graph)
            path, _goal, link = weights[weight_key]
            if verdict == "approved":
                raw_weight = _text(decision.get("edited_weight") or decision.get("edited"))
                if raw_weight:
                    link["w"] = float(Decimal(raw_weight))
                link.pop("reason", None)
            link["review"] = _review(verdict, handle, reason)
            touched.setdefault(path, []).append(f"{goal_id}:{item_id} {verdict}")

    rendered: dict[Path, str] = dict(original_text)
    if summary_path in touched:
        rendered[summary_path] = _write_jsonl(summary_rows) if summary_rows else ""
    if prerequisite_path in touched:
        rendered[prerequisite_path] = _write_jsonl(prerequisite_rows) if prerequisite_rows else ""
    if rejected_path in touched:
        rendered[rejected_path] = _write_jsonl(rejected_rows) if rejected_rows else ""
    for path, goals in goals_by_path.items():
        if path in touched:
            rendered[path] = _dump_json(goals)

    changed = {path: text for path, text in rendered.items() if text != original_text[path]}
    return {
        "changed": changed,
        "touched": touched,
        "counts": dict(counts),
        "unsure": unsure,
        "summary_newline": summary_newline,
        "prerequisite_newline": prerequisite_newline,
        "rejected_newline": rejected_newline,
    }


def apply_export(root: Path, export: dict[str, Any], write: bool = False) -> dict[str, Any]:
    plan = plan_apply(root, export)
    if write:
        for path, content in plan["changed"].items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
    return plan


def _print_plan(plan: dict[str, Any], write: bool) -> None:
    print("Decision counts:")
    if plan["counts"]:
        for key, count in sorted(plan["counts"].items()):
            print(f"  {key}: {count}")
    else:
        print("  no approved or rejected decisions")
    print("Per-file changes:")
    if plan["touched"]:
        for path, details in sorted(plan["touched"].items(), key=lambda item: item[0].as_posix()):
            state = "write" if path in plan["changed"] else "already applied"
            print(f"  {path.as_posix()}: {len(details)} decision(s), {state}")
            for detail in details:
                print(f"    {detail}")
    else:
        print("  none")
    if plan["unsure"]:
        print("Unsure decisions left untouched:")
        for item in plan["unsure"]:
            print(f"  {item}")
    if write:
        print(f"Wrote {len(plan['changed'])} changed file(s).")
    else:
        print("Dry run only; pass --write to apply.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path, help="T126 review JSON or CSV export")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: this checkout)")
    parser.add_argument("--write", action="store_true", help="write the validated changes")
    args = parser.parse_args(argv)
    try:
        plan = apply_export(args.root, _load_export(args.export), write=args.write)
    except (OSError, Refusal) as exc:
        print(f"Refused: {exc}", file=sys.stderr)
        return 2
    _print_plan(plan, args.write)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
