"""Shared fail-closed runner for the lab and mechanism-map commands."""

from __future__ import annotations

import argparse
import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from evals import bundle, suites
from evals.agent.rows import ROWS

STATUSES = {"PASS", "FAIL", "NOT_BUILT", "NOT_IMPLEMENTED", "SKIPPED", "MISSING_LABELS"}
ALIASES = {"SKIP": "SKIPPED", "NO_CASES": "MISSING_LABELS", "LIVE_ONLY": "NOT_BUILT", "BLOCKED": "FAIL"}
REQUIRED = {"mechanisms", "plux", "ps_bundle", "qgen"}
DETAILED = {"mechanisms", "plux", "metamorphic"}
FIXTURES = {
    "changelog": ("evals/changelog/golden_log.json",),
    "context_scope": ("evals/context_scope/cases.jsonl",),
    "metamorphic": ("evals/metamorphic/relations.yaml", "evals/students/profiles/*.yaml",
                    "evals/students/named/*.yaml", "evals/students/cohort150/profiles/*.yaml",
                    "evals/students/cohort150/named/*.yaml"),
    "plux": (
        "evals/plux/cases/*.jsonl", "engine/data/cards.sample.json",
        "seed_data/kg/*/kg_nodes.json", "seed_data/kg/*/kg_skills.json", "seed_data/kg/*/kg_edges.json",
    ),
    "ps_bundle": ("evals/ps_bundle/fixtures/*.json", "seed_data/kg/cs/kg_courses.json"),
    "qgen": ("evals/qgen/gold.py", "evals/qgen/mutants.py"),
    "retrieval_port": ("evals/retrieval_port/*topic*.jsonl", "evals/retrieval_port/gold*.jsonl"),
    "routing": ("evals/routing/cases.jsonl",),
}


@dataclass(frozen=True)
class Gate:
    id: str
    run: Callable[[], dict]
    required: bool
    call_type: str
    fixtures: tuple[str, ...]
    tier: str
    skip_reason: str | None = None
    blocking: bool = False
    parent: str | None = None


def _metamorphic() -> dict:
    # Explicit selection can exercise the existing local Postgres integration.
    # Reject remote DSNs and connection options that could redirect the client.
    dsn = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL")
    if dsn:
        parsed = urlsplit(dsn)
        if parsed.scheme not in {"postgres", "postgresql"} or parsed.hostname not in {"127.0.0.1", "::1"} or parsed.query:
            return {"status": "SKIP", "summary": "Metamorphic requires a loopback Postgres DSN"}
    return suites.SUITES["metamorphic"](detailed=True)


def _declared_gates() -> dict[str, Gate]:
    gates = {}
    for name, run in suites.SUITES.items():
        fixtures = FIXTURES.get(name, ())
        skip = "Requires a database or vectors in the legacy suite"
        tier, call_type = "integration", "code"
        if name in REQUIRED:
            tier = "code"
            skip = None
        if name in {"mechanisms", "plux"}:
            call_type = "scripted_agent"
        if name in DETAILED:
            run = partial(run, detailed=True)
        if name == "metamorphic":
            run = _metamorphic
            skip = "Long integration suite. Select --suite metamorphic to run it"
        if name == "professor_gold":
            tier, skip = "code", None
        gates[name] = Gate(name, run, name in REQUIRED, call_type, fixtures, tier, skip)
    for row in ROWS:
        name = f"mechanisms/{row.name}"
        fixtures = () if row.stub else (f"evals/agent/cases/{row.name}.jsonl",)
        gates[name] = Gate(name, gates["mechanisms"].run, True, "scripted_agent", fixtures, "code",
                           blocking=row.blocking, parent="mechanisms")
    return gates


REGISTRY = _declared_gates()


def normalize(result: dict | str) -> str:
    raw = result if isinstance(result, str) else result.get("status")
    status = ALIASES.get(raw, raw)
    return status if status in STATUSES else "FAIL"


def aggregate(rows: Iterable[dict]) -> bool:
    required = [row for row in rows if row["required"]]
    return bool(required) and all(row["status"] == "PASS" for row in required)


def _counts(result: dict) -> tuple[int | None, int | None]:
    numerator, denominator = result.get("numerator"), result.get("denominator")
    if numerator is None and denominator is None:
        if "pass^3" in result and result["pass^3"] is not None:
            denominator = result["cases"]
            numerator = round(result["pass^3"] * denominator)
        elif "passes" in result and "cases" in result:
            numerator, denominator = result["passes"], result["cases"]
        elif "applicable" in result:
            numerator, denominator = result["passed"], result["applicable"]
        elif "good_items" in result:
            denominator = result["good_items"] + sum(result["mutant_counts"].values())
            numerator = denominator - len(result["good_failures"]) - len(result["missed"])
        elif isinstance(result.get("cases"), dict):
            summary = result.get("summary", "")
            match = re.match(r"(\d+) of (\d+) (?:pass\^3|identical)", summary)
            claim = re.search(r"caught (\d+) of (\d+).*false-blocked (\d+) of (\d+)", summary)
            if match:
                numerator, denominator = map(int, match.groups())
            elif claim:
                caught, planted, false_blocks, good = map(int, claim.groups())
                numerator, denominator = caught + good - false_blocks, planted + good
            elif "sizes" in result:
                checks = [check.rsplit(": ", 1)[-1] for check in summary.split("; ")]
                if checks and all(check in {"ok", "MISS"} for check in checks):
                    numerator, denominator = checks.count("ok"), len(checks)
    if type(numerator) is int and type(denominator) is int and 0 <= numerator <= denominator and denominator > 0:
        return numerator, denominator
    return None, None


def _row(gate: Gate, result: dict) -> dict:
    status = normalize(result)
    numerator, denominator = _counts(result)
    summary = str(result.get("summary", ""))
    if status == "PASS" and gate.required and denominator is None:
        status = "MISSING_LABELS"
        summary = (summary + " Missing numerator or denominator.").strip()
    row = {
        "id": gate.id, "status": status, "raw_status": result.get("status"),
        "required": gate.required, "blocking": gate.blocking, "call_type": gate.call_type, "tier": gate.tier,
        "model": "fake", "cost": 0.0, "numerator": numerator, "denominator": denominator,
        "summary": summary, "fixtures": bundle.fixture_hashes(gate.fixtures),
    }
    if gate.id == "ps_bundle" and "cases" in result:
        row.update(cases=result["cases"], counts=result["counts"], identical=result["identical"])
    return row


def _execute(gate: Gate, explicit: bool) -> dict:
    if gate.skip_reason and not (gate.id == "metamorphic" and explicit):
        return {"status": "SKIP", "summary": gate.skip_reason}
    try:
        result = gate.run()
        if not isinstance(result, dict) or not isinstance(result.get("status"), str):
            raise ValueError("invalid result")
        return result
    except ModuleNotFoundError as error:
        return {"status": "SKIP", "summary": f"Module unavailable: {error.name}", "missing_dependency": True}
    except Exception as error:
        # Exception bodies can contain fixture values or connection credentials.
        return {"status": "FAIL", "summary": f"Gate raised {type(error).__name__}"}


def _children(gate: Gate, result: dict, registry: dict[str, Gate]) -> list[dict]:
    if gate.id == "mechanisms" and "rows" in result:
        by_name = {row["row"]: row for row in result["rows"]}
        return [
            _row(child, by_name.get(child.id.split("/", 1)[1], {
                "status": "MISSING_LABELS", "summary": "Mechanism row missing from suite result",
            }))
            for child in registry.values() if child.parent == gate.id
        ]
    if gate.id == "plux" and "rows" in result:
        return [
            _row(Gate(f"plux/{row['suite']}", gate.run, gate.required, gate.call_type,
                      (f"evals/plux/cases/{row['suite']}.jsonl",) if row["suite"] != "budgets" else (), gate.tier), row)
            for row in result["rows"]
        ]
    rows = []
    for name, lever in result.get("levers", {}).items():
        data = {**lever, "summary": lever["lever"]}
        if lever["status"] == "PASS":
            if lever["not_implemented"]:
                data["status"] = "NOT_IMPLEMENTED"
            elif lever["skipped"]:
                data["status"] = "SKIP"
        row = _row(Gate(f"{gate.id}/{name}", gate.run, gate.required, gate.call_type, gate.fixtures, gate.tier), data)
        row["raw_status"] = lever["status"]
        rows.append(row)
    return rows


def _with_children(gate: Gate, result: dict, registry: dict[str, Gate]) -> list[dict]:
    children = _children(gate, result, registry)
    if not children:
        return [_row(gate, result)]
    measured = [row for row in children if row["denominator"] is not None]
    statuses = {row["status"] for row in children}
    statuses.add(normalize(result))
    status = next((s for s in ("FAIL", "NOT_IMPLEMENTED", "NOT_BUILT", "SKIPPED", "MISSING_LABELS") if s in statuses),
                  "PASS")
    parent = _row(gate, {
        **result,
        "status": status,
        "numerator": sum(row["numerator"] for row in measured),
        "denominator": sum(row["denominator"] for row in measured),
    })
    parent["raw_status"] = result["status"]
    parent["summarizes"] = [row["id"] for row in children]
    return [parent, *children]


def run(*, command: str, selected: list[str] | None, out: Path) -> int:
    from evals.baseline.run import comparison

    registry = REGISTRY
    if selected is None:
        selected_ids = [
            gate.id for gate in registry.values()
            if gate.parent is None and (command == "lab" or gate.id == "mechanisms")
        ]
    else:
        selected_ids = list(dict.fromkeys(selected))
    by_parent: dict[str, list[dict]] = {}
    rows = []
    emitted: set[str] = set()
    blocked = False
    with patch.dict(os.environ, {"LLM_FAKE": "1", "FUNDA_TRACING": "off", "LLM_MODEL": "",
                                 "LLM_API_KEY": "", "EMBEDDING_MODEL": ""}):
        for name in selected_ids:
            gate = registry[name]
            parent = registry[gate.parent] if gate.parent else gate
            if parent.id not in by_parent:
                result = _execute(parent, selected is not None)
                if result.get("missing_dependency") and not parent.required:  # a required gate with a missing dependency stays required, so it is non-green
                    optional = replace(parent, required=False)
                    by_parent[parent.id] = [_row(optional, result), *[
                        _row(replace(child, required=False), result)
                        for child in registry.values() if child.parent == parent.id
                    ]]
                else:
                    try:
                        by_parent[parent.id] = _with_children(parent, result, registry)
                    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
                        by_parent[parent.id] = [_row(replace(parent, fixtures=()), {
                            "status": "FAIL", "summary": f"Invalid gate result or fixtures ({type(error).__name__})",
                        })]
                # A single selected row must not inherit a sibling's blocking failure.
                blocked |= parent.id == "mechanisms" and parent.id in selected_ids and result.get("verdict") == "BLOCKED"
            available = by_parent[parent.id]
            if gate.parent:
                available = [row for row in available if row["id"] == gate.id] or [_row(gate, {
                    "status": "FAIL", "summary": "Mechanisms suite could not return the requested row",
                })]
            rows.extend(row for row in available if row["id"] not in emitted)
            emitted.update(row["id"] for row in available)
        baselines = comparison(rows)
    blocked |= any(row["blocking"] and row["status"] == "FAIL" for row in rows)
    code = 2 if blocked else 0 if aggregate(rows) else 1
    output = bundle.write_bundle({
        "command": command, "status": "PASS" if code == 0 else "BLOCKED" if code == 2 else "FAIL",
        "exit_code": code, "gates": rows, "selected_suite_ids": selected_ids, **baselines,
    }, out)
    for row in rows:
        print(f"{row['status']:16} {row['id']}: {row['summary']}")
    print(f"Aggregate {'PASS' if code == 0 else 'BLOCKED' if code == 2 else 'FAIL'} (exit {code})")
    print(f"Bundle: {output}")
    return code


def main(command: str, argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog=f"python -m evals {command}", description=__doc__)
    parser.add_argument("--out", type=Path, default=bundle.OUT, help="root directory for run bundles")
    if command == "lab":
        parser.add_argument("--suite", action="append", choices=sorted(REGISTRY), help="select a gate by ID")
    args = parser.parse_args(argv)
    return run(command=command, selected=getattr(args, "suite", None), out=args.out)
