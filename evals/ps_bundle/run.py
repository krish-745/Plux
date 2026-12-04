"""Run the pinned PS cases twice and report stable evidence for the lab bundle."""

from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from evals.plux.port import NotBuilt
from evals.ps_bundle import checks

FIXTURES = Path(__file__).with_name("fixtures")
STATUS = "draft, product lead to check"
CHECKS = {
    "command": checks.command,
    "injection": checks.injection,
    "provider": checks.provider,
    "quiz_fork": checks.quiz_fork,
    "side_return": checks.side_return,
    "signal": checks.signal,
    "trigger": checks.trigger,
    "unknown_plan_course": checks.unknown_plan_course,
    "unknown_reply_course": checks.unknown_reply_course,
    "week": checks.week,
}


def _extra_checks() -> None:
    """Lane modules `checks_<lane>.py` export CHECKS = {name: fn}; they join the table."""
    import importlib
    import pkgutil
    import evals.ps_bundle as package
    for info in pkgutil.iter_modules(package.__path__):
        if info.name.startswith("checks_"):
            CHECKS.update(importlib.import_module(f"evals.ps_bundle.{info.name}").CHECKS)


def _overlay(rows: list[dict], name: str) -> list[dict]:
    """`fixtures/extra_<lane>.json` rows replace the same-id row; each row says which fixture file it belongs to."""
    by_id = {}
    for path in sorted(FIXTURES.glob("extra_*.json")):
        for row in json.loads(path.read_text(encoding="utf-8")).get("cases", []):
            if row.get("fixture", f"{name}.json") == f"{name}.json":
                by_id[row["id"]] = row
    return [by_id.pop(row["id"], row) for row in rows] + list(by_id.values())


def load_cases() -> list[dict]:
    _extra_checks()
    cases = []
    ids = set()
    for name in ("journeys", "personas", "robustness"):
        path = FIXTURES / f"{name}.json"
        fixture = json.loads(path.read_text(encoding="utf-8"))
        if fixture.get("status") != STATUS or not fixture.get("cases"):
            raise ValueError(f"Missing draft status or cases in {path.name}")
        for row in _overlay(fixture["cases"], name):
            row = {k: v for k, v in row.items() if k != "fixture"}
            case_id = row["id"]
            if not case_id or case_id in ids or not row.get("expected") or not row.get("input"):
                raise ValueError(f"Missing or duplicate case data in {path.name}: {case_id}")
            if row["check"] not in CHECKS and not (row["check"] == "unbuilt" and row.get("reason")):
                raise ValueError(f"No check or missing NOT_BUILT reason for {case_id}")
            inputs = dict(row["input"])
            profile_ref = inputs.pop("profiles_ref", None)
            if profile_ref:
                profiles = fixture.get(profile_ref) or []
                if len({profile["id"] for profile in profiles}) != 10:
                    raise ValueError(f"The grounding roster needs ten distinct profiles: {case_id}")
                inputs["profiles"] = profiles
            cases.append({**row, "input": inputs, "fixture": path.name})
            ids.add(case_id)
    return cases


def _once(case: dict) -> dict:
    if case["check"] == "unbuilt":
        return {"status": "NOT_BUILT", "summary": case["reason"]}
    try:
        ok, observed = CHECKS[case["check"]](case["input"])
    except NotBuilt:
        return {"status": "NOT_BUILT", "summary": "The Plux side-return port is unavailable."}
    except Exception as error:  # one failure must not discard the other rows or leak environment data
        return {"status": "FAIL", "summary": f"Check raised {type(error).__name__}."}
    return {"status": "PASS" if ok else "FAIL", "summary": case["expected"], "observed": observed}


def run() -> dict:
    fixtures = load_cases()
    cases = []
    with patch.dict(os.environ, {"LLM_FAKE": "1", "LLM_MODEL": "", "LLM_API_KEY": "",
                                 "FUNDA_TRACING": "off", "EMBEDDING_MODEL": ""}):
        for case in fixtures:
            runs = [_once(case), _once(case)]
            same = runs[0] == runs[1]
            cases.append({"id": case["id"], "fixture": case["fixture"], "expected": case["expected"],
                          "status": runs[0]["status"] if same else "FAIL",
                          "summary": runs[0]["summary"] if same else "Repeat results differ.",
                          "identical": same, "runs": runs})
    totals = Counter(case["status"] for case in cases)
    counts = {status: totals[status] for status in ("PASS", "FAIL", "NOT_BUILT")}
    status = "FAIL" if counts["FAIL"] else "NOT_BUILT" if counts["NOT_BUILT"] else "PASS"
    return {"status": status, "counts": counts, "cases": cases, "numerator": counts["PASS"],
            "denominator": len(cases), "identical": all(case["identical"] for case in cases),
            "summary": " / ".join(f"{count} {label}" for label, count in counts.items())}
