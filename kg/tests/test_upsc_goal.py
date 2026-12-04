"""T245: the UPSC goal is a standalone goal graph (like founder and design) that a student can plan, study and test."""
import json
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPSC = ROOT / "kg" / "upsc"
SEED = ROOT / "seed_data" / "kg" / "upsc"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def skills():
    return {s["id"] for s in read(SEED / "kg_skills.json")}


def test_tree_goal_and_seed_agree():
    goal = read(UPSC / "goals.json")[0]
    assert goal["id"] == "goal_upsc" and len(goal["skills"]) == 80
    assert {s["skill"] for s in goal["skills"]} == skills()
    assert all(s.startswith("ups_") for s in skills())
    assert [g["id"] for g in read(SEED / "kg_goals.json")] == ["goal_upsc"]
    areas = read(UPSC / "ext" / "areas.json")
    assert {k.split("_")[0] for k in areas} == {f"G{n}" for n in range(1, 14)}
    assert {s for a in areas.values() for s in a["skills"]} == skills()


def test_held_sources_are_licensed_and_never_noncommercial_by_accident():
    sources = read(UPSC / "ext" / "sources.json")
    assert len(sources) >= 582 and len({s["id"] for s in sources}) == len(sources)
    for s in sources:
        assert s["status"] in {"ship", "ship_nc"} and s["licence_id"]
        assert s["nc"] == ("NC" in s["licence_id"]) and (s["status"] == "ship_nc") == s["nc"]


def test_planner_maps_the_civil_services_goal_to_the_upsc_graph():
    import sys
    sys.path.insert(0, str(ROOT / "prototype" / "api"))
    from goal_graphs import GOAL_GRAPHS
    assert GOAL_GRAPHS["upsc"] == {"goal_upsc": "GOAL_CIVIL_SERVICES"}


def test_csat_items_belong_to_the_upsc_graph_and_are_keyed_by_code():
    from bank.common import check_item, item_graph
    items = [json.loads(l) for l in (ROOT / "bank" / "out" / "csat_numeric.jsonl").read_text().splitlines()]
    assert len(items) >= 48
    assert all(item_graph(i) == "upsc" and not check_item(i) for i in items)
    receipts = read(ROOT / "kg" / "gates" / "g4_receipts.json")
    assert all(i["id"] in receipts for i in items)


def test_prelims_blueprint_matches_the_official_pattern():
    from bank.mocks.build import load_blueprint
    pattern = read(UPSC / "data" / "exam_pattern.json")["preliminary"]["papers"]
    bp = load_blueprint("goal_upsc")
    for section, paper in zip(bp["sections"], pattern):
        slot = section["slots"][0]
        assert slot["item_count"] == paper["question_count"]["value"]
        assert slot["item_count"] * slot["marks"] == paper["max_marks"]["value"]
        assert Fraction(slot["negative_fraction_by_format"]["mcq"]) == Fraction(paper["negative_marking"]["fraction_of_question_marks"])
        assert section["time_limit_s"] == paper["duration_minutes"]["value"] * 60


def test_optionals_and_dates_carry_their_sources():
    optionals = read(UPSC / "optionals.json")
    assert len(optionals) == 48 and all(o["source_url"].startswith("https://www.upsc.gov.in/") for o in optionals)
    real_code = __import__("re").compile(r"\b(?:CE|CH|CS|EE|HS|MA|ME|PH|EC|CB)\d{4}\b")
    assert not real_code.search((UPSC / "optionals.json").read_text())
    rows = [json.loads(l) for l in (ROOT / "seed" / "dated" / "exams_upsc.jsonl").read_text().splitlines()]
    assert {r["id"] for r in rows} >= {"upsc-cse-2027-prelims", "upsc-cse-2027-mains"}
    assert all(r["goal_ids"] == ["goal_upsc"] and r["source_url"].startswith("https://www.upsc.gov.in/") for r in rows)


def test_tagged_resources_reach_most_skills_and_keep_licences():
    rows = read(SEED / "kg_resources.json")
    held = {s["sha256"]: s for s in read(UPSC / "ext" / "sources.json")}
    assert len(rows) >= 500
    edges = read(SEED / "kg_edges.json")
    covered = {e["dst"] for e in edges if e["type"] == "covers"}
    assert covered >= skills()  # every skill has at least one resource
    for r in rows:
        if r.get("sha256") in held:
            assert r.get("licence") in (None, held[r["sha256"]]["licence_id"]) or r.get("licence_id") == held[r["sha256"]]["licence_id"]


def test_hand_written_items_carry_two_blind_solve_receipts():
    keys = read(UPSC / "keys.json")
    for family, least in (("upsc_gs_mcq", 100), ("csat_verbal", 40)):
        items = [json.loads(l) for l in (ROOT / "bank" / "out" / f"{family}.jsonl").read_text().splitlines()]
        assert len(items) >= least
        for i in items:
            assert keys[i["id"]]["answer"] == i["answer"] and len(set(keys[i["id"]]["solvers"])) == 2
