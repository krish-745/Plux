from collections import Counter
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from kg import release
from prototype.api import grading

from bank.scripts.framing_cases.check import load_cases, reference_answer
from bank.mocks.bands import advanced_allowed, band_of, band_receipts, level_policy
from bank.mocks.build import _grade_item, _match, build_form, grade_form, load_blueprint
from bank.mocks.supply import BLUEPRINTS, Item, _blocked_ids, _item, load_supply


@pytest.fixture(scope="module")
def supply():
    return load_supply()


def test_release_forms(supply):
    declared = set(supply.goals)
    assert declared == {p.stem for p in BLUEPRINTS.glob("goal_*.json")}
    assert supply.bank_sha == json.loads(release.latest()[1].read_text())["bank_sha"]
    for goal in declared:
        blueprint = load_blueprint(goal)
        form = build_form(goal, 0, supply)
        assert form == build_form(goal, 0, supply)
        assert form["bank_sha"] == supply.bank_sha
        assert form["time_limit_s"] == blueprint["time_limit_s"]
        assert form["practice"] == blueprint["practice"]
        if not blueprint["level_bearing"]:
            assert form["status"] == "practice_only"
        if form["short_slots"]:
            assert form["status"] == "short_slots"
            assert not form["level_bearing"]
        else:
            assert form["status"] == ("full" if blueprint["level_bearing"] else "practice_only")

        seen = set()
        for section, spec in zip(form["sections"], blueprint["sections"], strict=True):
            assert section["name"] == spec["name"]
            items = section["items"]
            missing = [s for s in form["short_slots"] if s["section"] == section["name"]]
            market_items = int("scenario_ref" in section)
            slots = [rule for rule in spec["slots"] for _ in range(rule["item_count"])]
            if section["modality"] == "practice":
                assert not items and not missing
                continue
            assert len(items) + len(missing) + market_items == len(slots)
            assert section["max_marks"] == sum(s["marks"] for s in slots)
            if section["band_quotas"]:
                assert Counter(s["band"] for s in items + missing) == section["band_quotas"]
            if section["topic_quotas"] and not market_items:
                assert Counter(s["topic"] for s in items + missing) == section["topic_quotas"]
            assert sum(s["marks"] for s in items + missing) == section["max_marks"]
            for slot in missing:
                rule = slots[slot["slot"] - 1]
                assert slot["marks"] == rule["marks"] and slot["formats"] == rule["formats"]
            for row in items:
                qid = row["id"]
                assert qid not in seen
                seen.add(qid)
                fields = {"id", "slot", "format", "band", "topic", "marks", "negative"}
                if goal == "goal_designer":
                    fields |= {"goal_ids", "skill_ids"}
                    assert row["goal_ids"] == [goal] and row["skill_ids"]
                assert set(row) == fields
                if section["modality"] != "framing":
                    item = supply.items[qid]
                    assert item.key.gradable
                    assert row["format"] == item.format
                rule = slots[row["slot"] - 1]
                assert row["format"] in rule["formats"] and row["marks"] == rule["marks"]
                assert Fraction(row["negative"]) == Fraction(rule["negative_fraction_by_format"][row["format"]]) * row["marks"]


def test_canvas_blueprints_reference_goal_linked_tasks():
    registry = Path(__file__).resolve().parents[1] / "scripts" / "design_ranges" / "tasks.json"
    tasks = {task["id"]: task for task in json.loads(registry.read_text(encoding="utf-8"))}
    for path in sorted(BLUEPRINTS.glob("goal_*.json")):
        declarations = load_blueprint(path.stem).get("canvas_range_checks", [])
        if path.stem == "goal_designer":
            assert declarations
        seen = set()
        for entry in declarations:
            task_id = entry["id"]
            assert task_id in tasks and task_id not in seen
            assert tasks[task_id]["skill_ids"] and path.stem in tasks[task_id]["goal_ids"]
            assert type(entry["marks"]) is int and entry["marks"] > 0
            seen.add(task_id)


@pytest.mark.parametrize("seed", range(3))
def test_designer_mock_scores_quick_checks_and_framing(supply, seed):
    goal = "goal_designer"
    form = build_form(goal, seed, supply)
    assert form["status"] == "full" and form["short_slots"] == []
    quick, framing = form["sections"]
    assert Counter(row["band"] for row in quick["items"]) == {"medium": 6, "hard": 6}
    assert all(row["id"].startswith("g_quick_fd_") and row["format"] == "mcq" for row in quick["items"])
    prompt = framing["case"]
    assert "answer_key" not in prompt and prompt["practice"]["scored"] is False
    assert prompt["goal_ids"] == [goal]
    case = next(case for case in load_cases() if case["id"] == prompt["id"])
    reference = reference_answer(case)
    responses = {row["id"]: next(iter(supply.items[row["id"]].key.correct)) for row in quick["items"]}
    responses.update({row["id"]: reference[row["format"]] for row in framing["items"]})
    assert len(responses) == form["max_marks"] == 15
    assert grade_form(goal, seed, supply, responses)["marks"] == "15"
    assert grade_form(goal, seed, supply, {})["marks"] == "0"
    responses[framing["items"][-1]["id"]] = "Free-text rewrite"
    assert grade_form(goal, seed, supply, responses)["marks"] == "14"


def test_gate_pattern_and_quant_sprint(supply):
    gate = build_form("goal_gate_cs", 0, supply)
    assert sum(s["expected_items"] for s in gate["sections"]) == 65
    assert gate["max_marks"] == 100 and gate["time_limit_s"] == 180 * 60
    assert [(s["expected_items"], s["max_marks"]) for s in gate["sections"]] == [(10, 15), (9, 13), (46, 72)]
    for section in gate["sections"]:
        for item in section["items"]:
            assert Fraction(item["negative"]) == (Fraction(item["marks"], 3) if item["format"] == "mcq" else 0)
            assert supply.items[item["id"]].source in {"generated", "derived"}
    quant = build_form("goal_quant", 0, supply)
    assert [s["expected_items"] for s in quant["sections"]] == [80, 15, 10, 1]
    sprint = quant["sections"][0]
    assert sprint["time_limit_s"] == 480 and sprint["navigation"] == "forward_only"
    assert all(supply.items[r["id"]].option_count == 4 and Fraction(r["negative"]) == 1 for r in sprint["items"])


def test_form_changes_by_seed_and_weights(supply):
    baseline = build_form("goal_gate_cs", 0, supply)
    assert baseline["sections"] != build_form("goal_gate_cs", 1, supply)["sections"]
    assert baseline["sections"] != build_form("goal_gate_cs", 0, replace(supply, bank_sha="other"))["sections"]
    goal = "goal_quant"
    needs = {**supply.needs, goal: {**supply.needs[goal], "x_speed_arithmetic": 0.4, "x_fractions_and_percentages": 1}}
    changed = build_form(goal, 0, replace(supply, needs=needs))
    assert changed["sections"][0]["topic_quotas"] == {"x_fractions_and_percentages": 57, "x_speed_arithmetic": 23}
    assert _match({0: ["a", "b"], 1: ["a", "c"], 2: ["a", "c"]}).keys() == {0, 1, 2}


def test_policy_and_distinct_support(supply):
    receipts = band_receipts(supply)
    policy = level_policy()
    assert [band_of(i, policy["crosswalk"]) for i in range(1, 11)] == ["easy"] * 3 + ["medium"] * 3 + ["hard"] * 4
    assert receipts["bank_sha"] == supply.bank_sha
    for goal, receipt in receipts["goals"].items():
        assert set(receipt["units"]) == set(supply.needs[goal])
        for unit in receipt["units"].values():
            for band, count in unit["counts"].items():
                assert unit["band_allowed"][band] == (count >= 2)
            applicable = policy["level_bands"].get(unit["target_level"], ())
            assert unit["level_allowed"] == (sum(unit["counts"][b] for b in applicable) >= 2)

    goal, unit = next((g, u) for g, needs in supply.needs.items() for u, w in needs.items() if w == 1)
    item = Item("numeric", grading.parse_key("numeric", "4", None), 10, 0, None, 0)
    one = replace(supply, items={"one": item}, tests={"one": {unit}})
    assert not band_receipts(one)["goals"][goal]["units"][unit]["level_allowed"]
    two = replace(one, items={"one": item, "two": item}, tests={"one": {unit}, "two": {unit}})
    receipt = band_receipts(two)["goals"][goal]["units"][unit]
    assert receipt["level_allowed"]

    def attempt(qid, modality="practice", band="hard", in_window=True):
        return SimpleNamespace(question_id=qid, modality=modality, band=band, in_window=in_window,
                               weight=1, correct=True)

    for passes in ([attempt("one"), attempt("two")],
                   [attempt("one"), attempt("one", "timed")],
                   [attempt("one", "timed"), attempt("two", in_window=False)],
                   [attempt("one"), attempt("two", "timed", band="medium")]):
        assert not advanced_allowed(passes, intermediate=True, unit_receipt=receipt)
    passes = [attempt("one", "mixed"), attempt("two")]
    assert advanced_allowed(passes, intermediate=True, unit_receipt=receipt)
    assert not advanced_allowed(passes, intermediate=False, unit_receipt=receipt)
    alternate = {**policy, "advanced": {**policy["advanced"], "hard_passes": 1, "timed_band": "any"}}
    assert advanced_allowed([attempt("one"), attempt("two", "timed", band="medium")],
                            intermediate=True, unit_receipt=receipt, policy=alternate)


def test_eligibility_and_explicit_tolerance(tmp_path):
    for name, qid in (("held_generated_items", "held"), ("g3_serving_quarantine", "g3")):
        (tmp_path / f"{name}.json").write_text(json.dumps({"ids": [qid]}))
    (tmp_path / "served_completeness_quarantine.json").write_text(
        json.dumps({"groups": [{"ids": ["missing"]}, {"ids": ["missing", "another"]}]}))
    assert _blocked_ids(tmp_path, {"g3_receipts": {"quarantined_item_ids": ["manifest"]}}) == {
        "held", "g3", "missing", "another", "manifest"}
    assert _item({"format": "numeric"}, {"answer": "1; 2"}, 5, {}) is None
    item = _item({"format": "numeric"}, {"answer": "100"}, 5, {"tolerance": 0.1})
    assert _grade_item(item, "100.1")
    assert not _grade_item(item, "100.11")
    assert not _grade_item(item, "100 and extra")
    log = replace(item, absolute_tolerance=None, log_tolerance=0.3)
    assert _grade_item(log, "190")
    assert not _grade_item(log, "210")
    exact = _item({"format": "numeric"}, {"answer": "1/3"}, 5, {"tolerance": 0})
    assert _grade_item(exact, "2/6")
    assert not _grade_item(exact, "0.33333")
    assert not _grade_item(exact, "1/0")
    assert not _grade_item(exact, "1/3 extra")
    rounded = replace(exact, absolute_tolerance=0.0005)
    assert _grade_item(rounded, "0.33333")
    assert not _grade_item(rounded, "0.334")


def test_server_rebuild_scores_without_client_keys(supply):
    goal = "goal_gate_cs"
    form = build_form(goal, 0, supply)
    row = next(r for s in form["sections"] for r in s["items"] if r["format"] == "mcq")
    qid = row["id"]
    right, = supply.items[qid].key.correct
    assert grade_form(goal, 0, supply, {qid: right})["marks"] == str(row["marks"])
    wrong = (right + 1) % supply.items[qid].option_count
    assert Fraction(grade_form(goal, 0, supply, {qid: wrong})["marks"]) == -Fraction(row["negative"])
    with pytest.raises(ValueError, match="outside this form"):
        grade_form(goal, 0, supply, {"not_on_form": 0})
