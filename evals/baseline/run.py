"""Compare on a small frozen sample, with unavailable measurements left null."""

from __future__ import annotations

import csv
import json
import os
import time
from collections import defaultdict
from unittest.mock import patch

from evals.baseline.freeze import CASES, FROZEN, ROOT, snapshot

COLUMNS = ("ours", "plain_model", "no_model", "rule_aware")


def _csv(name: str) -> list[dict]:
    with (ROOT / "seed" / f"{name}.csv").open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(line for line in source if not line.startswith("#")))


def _rule_aware(case: dict) -> list[str]:
    courses = {row["code"]: row for row in _csv("course")}
    offerings = {
        row["course_code"]: row["timeslot_id"] for row in _csv("offering")
        if int(row["term"]) == case["term"]
    }
    weights = {
        row["skill_id"]: int(row["weight"]) for row in _csv("goal_skill") if row["goal_id"] == case["goal"]
    }
    relevance: dict[str, float] = defaultdict(float)
    for row in _csv("course_skill"):
        relevance[row["course_code"]] += weights.get(row["skill_id"], 0) * float(row["confidence"])
    prerequisites: dict[str, set[str]] = defaultdict(set)
    for row in _csv("course_prereq"):
        prerequisites[row["course_code"]].add(row["prereq_code"])
    rules = {
        row["kind"]: json.loads(row["params"])["value"] for row in _csv("rule")
        if row["scope"] == "institute" or row["student_id"] == case["student_id"]
    }
    supported = {"max_credits_per_term", "min_credits_per_term", "max_online_credits", "max_courses_per_term"}
    if rules.keys() - supported:
        raise ValueError("unsupported rule in the frozen catalogue")

    completed, slots = set(case["completed"]), set()
    picked = []
    credits = hours = online = 0
    for code in sorted(offerings, key=lambda code: (-relevance[code], code)):
        course = courses[code]
        if (not relevance[code] or code in completed or not prerequisites[code] <= completed
                or course["programme"] not in {"", case["programme"]}
                or float(course["min_cgpa"] or 0) > case["cgpa"]
                or int(course["min_year"] or 0) > case["year"]):
            continue
        slot = offerings[code]
        new_credits = credits + int(course["credits"])
        new_hours = hours + int(course["weekly_hours"])
        new_online = online + (int(course["credits"]) if course["format"] == "online" else 0)
        if (new_credits > rules["max_credits_per_term"] or new_hours > case["hours"]
                or new_online > rules["max_online_credits"] or slot in slots
                or len(picked) >= rules.get("max_courses_per_term", len(courses))):
            continue
        picked.append(code)
        if slot:
            slots.add(slot)
        credits, hours, online = new_credits, new_hours, new_online
    return sorted(picked) if credits >= rules["min_credits_per_term"] else []


def _engine():
    from evals.adapters import engine

    with patch.dict(os.environ, {"ENGINE_PATH": os.environ.get("ENGINE_PATH") or str(ROOT)}):
        return engine.load()


def _diagnose(case: dict, engine: dict) -> str | None:
    types = engine["types"]
    card = types.CardDef("synthetic", "Synthetic", (), frozenset({"leaf"}), ())
    items = {
        name: types.Item(name, {"leaf": 1.0}, difficulty) for name, difficulty in case["items"].items()
    }
    answers = [types.Answer(name, True) for name in case["answers"]]
    return engine["diagnose"].diagnose(card, answers, items, mode="placement").next_item


def _cell(status: str, reason: str) -> dict:
    return {
        "status": status, "summary": reason, "expected": None, "observed": None,
        "valid": None, "invalid": None, "partial": None, "diagnostic_burden": None,
        "judge_task_success": None, "latency_ms": None, "cost": None,
    }


def _measure(cases: list[dict], run, *, diagnosis: bool = False) -> dict:
    try:
        start = time.perf_counter()
        observed = {case["id"]: run(case) for case in cases}
        elapsed = (time.perf_counter() - start) * 1000
    except Exception as error:
        return _cell("FAIL", f"Baseline raised {type(error).__name__}")
    expected = {case["id"]: case["expected"] for case in cases}
    valid = sum(observed[key] == value for key, value in expected.items())
    partial = 0 if diagnosis else sum(
        observed[key] != value and bool(set(observed[key]) & set(value)) for key, value in expected.items()
    )
    return {
        **_cell("PASS" if valid == len(cases) else "FAIL", "Frozen synthetic cases"),
        "expected": expected, "observed": observed, "valid": valid,
        "invalid": len(cases) - valid - partial, "partial": partial,
        "diagnostic_burden": sum(len(case["answers"]) for case in cases) if diagnosis else None,
        "latency_ms": round(elapsed, 3), "cost": 0.0,
    }


def comparison(gates: list[dict]) -> dict:
    columns = {name: {"required": False} for name in COLUMNS}
    plain = _cell("NOT_BUILT", "Requires a live model")
    code = {row["id"]: row["status"] for row in gates if row["tier"] == "code" and "/" not in row["id"]}
    ours = {**_cell("NOT_BUILT", "No shared labelled baseline cases for this column"),
            "observed": code or None, "cost": 0.0 if code else None}
    planning = _cell("NOT_BUILT", "No frozen sample results")
    diagnosis = planning
    hashes = {}
    try:
        hashes = snapshot()
        frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
        if hashes != frozen:
            raise ValueError("fixture drift")
        cases = json.loads((ROOT / CASES).read_text(encoding="utf-8"))
        planning = _measure(cases["planning"], _rule_aware)
        try:
            engine = _engine()
        except (ImportError, OSError):
            engine = None
        if engine is not None:
            diagnosis = _measure(cases["diagnosis"], lambda case: _diagnose(case, engine), diagnosis=True)
        else:
            diagnosis = _cell("NOT_BUILT", "Engine adapter could not load the diagnostic engine")
    except (KeyError, OSError, ValueError) as error:
        planning = diagnosis = _cell("NOT_BUILT", f"Baseline freeze or fixtures invalid ({type(error).__name__})")
    return {
        "columns": columns,
        "baseline_fixture_hashes": hashes,
        "tiers": {
            "code": {"ours": ours, "plain_model": plain, "no_model": diagnosis, "rule_aware": planning},
            "live": {name: _cell("NOT_BUILT", "No live benchmark measurements in fake mode") for name in COLUMNS},
        },
    }
