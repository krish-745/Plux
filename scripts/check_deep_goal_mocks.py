"""Read-only check of dynamically built GATE and Quant mocks.

Run from the repository root: python -m scripts.check_deep_goal_mocks
Exit 1 means at least one checked format or item gate is unmet. This check
does not run a student session or independently solve any questions.
"""
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.mocks.build import build_form
from bank.mocks.gate import TECH_SECTIONS, _load_technical_pool
from bank.mocks.supply import load_supply
from kg.release import judge, read

ROOT = Path(__file__).resolve().parents[1]
FORMATS = {"mcq", "msq", "numeric"}  # numeric is GATE's NAT
KEY_RULES = {"mcq_key", "msq_key", "numeric_answer"}
GATE_PATTERN = "https://gate2026.iitg.ac.in/question-paper-pattern.html"
GATE_SYLLABUS = "https://gate2026.iitg.ac.in/doc/GATE2026_Syllabus/CS_2026_Syllabus.pdf"


def gate_report(form, release, disputes):
    sections = {section["name"]: section["items"] for section in form["sections"]}
    ga = sections.get("General Aptitude", [])
    technical = sections.get("Technical", [])
    items = ga + technical
    section_counts = Counter(item.get("section") for item in technical)
    math_marks = sum(item["marks"] for item in technical if item.get("section") == "Engineering Mathematics")
    formats = Counter(item["format"] for item in items)
    marks = sum(item["marks"] for item in items)
    missing_sections = [name for name in TECH_SECTIONS if not section_counts[name]]
    invalid_scoring = [
        item["id"] for item in items
        if item["marks"] not in (1, 2)
        or item["negative"] != (round(item["marks"] / 3, 4) if item["format"] == "mcq" else 0)
    ]
    layout_pass = (
        list(sections) == ["General Aptitude", "Technical"]
        and len(ga) == 10 and sum(item["marks"] for item in ga) == 15
        and len(technical) == 55 and marks == form["total_marks"] == 100
        and set(formats) == FORMATS and not invalid_scoring
    )
    ids = [item["id"] for item in items]
    missing_from_release = [item_id for item_id in ids if item_id not in release]
    mismatched_formats = [
        item["id"] for item in items
        if item["id"] in release and release[item["id"]][0]["format"] != item["format"]
    ]
    g1_failures = {item_id: release[item_id][1] for item_id in ids if item_id in release and release[item_id][1]}
    disputed = [item_id for item_id in ids if item_id in disputes]
    tiers = Counter(release[item_id][4] for item_id in ids if item_id in release)
    return {
        "format": {
            "layout_pass": layout_pass,
            "questions": len(items),
            "marks": marks,
            "engineering_mathematics_marks": math_marks,
            "expected_engineering_mathematics_marks": 13,
            "missing_syllabus_sections": missing_sections,
            "item_formats": formats,
            "invalid_scoring": invalid_scoring,
            "pass": layout_pass and math_marks == 13 and not missing_sections,
        },
        "items": {
            "missing_from_cse_release": missing_from_release,
            "formats_differing_from_cse_release": mismatched_formats,
            "g1_failures": g1_failures,
            "g1_key_shape_failures": sum(bool(KEY_RULES.intersection(rules)) for rules in g1_failures.values()),
            "g3_recorded_passes": sum(release[item_id][3] for item_id in ids if item_id in release),
            "g3_recorded_disputes": disputed,
            "g4_code_key_provenance": sum(release[item_id][2] for item_id in ids if item_id in release),
            "release_tiers": tiers,
            "pass": (
                len(ids) == len(set(ids)) == tiers["machine-checked"] and not disputed and not mismatched_formats
            ),
        },
    }


def quant_report(form, scenarios):
    sections = {section["name"]: section for section in form["sections"]}
    names = ("Mental Maths Sprint", "Probability and Expected Value", "Sequences", "Market-Making Round")
    counts = {name: len(section["items"]) for name, section in sections.items()}
    sprint_seconds = sections.get(names[0], {}).get("time_limit_s")
    market = sections.get(names[3], {})
    scenario = scenarios.get(market.get("scenario_ref"), {})
    turns = scenario.get("turns", 0)
    market_bound = market.get("modality") == "market_game" and turns == 60
    return {
        "section_items": counts,
        "sprint_seconds": sprint_seconds,
        "market_making_scenario_bound": market_bound,
        "market_making_turns": turns,
        "pass": (
            tuple(sections) == names and sprint_seconds == 480
            and counts[names[0]] == 80 and counts[names[1]] == 15 and counts[names[2]] == 10
            and market_bound
        ),
    }


def runtime_gate_report(form, supply):
    sections = form["sections"]
    counts = [(s["name"], len(s["items"]), sum(i["marks"] for i in s["items"])) for s in sections]
    rows = [item for section in sections for item in section["items"]]
    format_pass = (
        [name for name, _, _ in counts] == ["General Aptitude", "Engineering Mathematics", "Technical"]
        and counts[0][1:] == (10, 15)
        and counts[1][2] == 13 and counts[2][2] == 72
        and len(rows) == 65
        and form["max_marks"] == form["available_marks"] == 100
        and form["time_limit_s"] == 180 * 60
        and all(
            item["format"] in FORMATS
            and item["marks"] in {1, 2}
            and Fraction(item["negative"]) == (Fraction(item["marks"], 3) if item["format"] == "mcq" else 0)
            for item in rows
        )
    )
    items = runtime_items(form, supply)
    return {"format": {"questions": len(rows), "sections": counts, "pass": format_pass},
            "items": items, "short_slots": form["short_slots"]}


def runtime_items(form, supply):
    rows = [item for section in form["sections"] for item in section["items"]]
    invalid = [
        item["id"] for item in rows if item["id"] not in supply.items
        or supply.items[item["id"]].format != item["format"]
        or not supply.items[item["id"]].key.gradable
    ]
    return {"invalid": invalid, "pass": not invalid and len(rows) == len({item["id"] for item in rows})}


def main():
    supply = load_supply()
    release = {row[0]["id"]: row for row in judge("cs")}
    compiler_pool = {
        marks: Counter(release[item["id"]][4] for item in items if item["id"] in release)
        for (section, marks), items in _load_technical_pool().items() if section == "Compiler Design"
    }
    scenario_bank = ROOT / "bank" / "games" / "market_making" / "scenarios.json"
    scenarios = {
        scenario["description"]: scenario
        for scenario in json.loads(scenario_bank.read_text(encoding="utf-8"))
    }
    gate_forms = {}
    quant_forms = {}
    for index in range(1, 4):
        gate_forms[f"gate_form_{index}"] = runtime_gate_report(build_form("goal_gate_cs", index - 1, supply), supply)
        form = build_form("goal_quant", index - 1, supply)
        quant_forms[f"quant_form_{index}"] = (
            quant_report(form, scenarios) | {"items": runtime_items(form, supply), "short_slots": form["short_slots"]}
        )
    print(json.dumps({
        "bank_sha": supply.bank_sha,
        "gate": {
            "pattern_source": GATE_PATTERN,
            "syllabus_source": GATE_SYLLABUS,
            "compiler_design_pool_tiers_by_marks": compiler_pool,
            "forms": gate_forms,
            "items": sum(form["format"]["questions"] for form in gate_forms.values()),
        },
        "quant": quant_forms,
    }, indent=2))
    return int(not (
        all(form["format"]["pass"] and form["items"]["pass"] and not form["short_slots"] for form in gate_forms.values())
        and all(form["pass"] and form["items"]["pass"] and not form["short_slots"] for form in quant_forms.values())
    ))


if __name__ == "__main__":
    raise SystemExit(main())
