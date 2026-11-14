"""T007 contracts on stream 4's real CSE graph and two of stream 2's students (N01 and S004, both Software engineer).

Skips unless the graph is pulled (experiments/kg/pull.sh) and the students too (experiments/prototype_1/pull_students.sh).
Students come in as the engine sees them: card claims become weak evidence on the card's leaves, and a passed course
becomes grade evidence on the leaves it teaches. Item difficulty is stream 4's `difficulty_weight` (0 to 1, 0.5 when
unknown) from questions.json, moved onto the Elo scale around 0 by ELO_SPREAD (this file's choice, not the data's).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml

from engine import diagnose, next_step
from engine.cards import CardMap, Graph, load_card_map
from engine.types import Answer, Evidence, Item, Journey, StudentSnapshot

ROOT = Path(__file__).resolve().parents[2]
GRAPH = ROOT / "experiments" / "kg" / "base" / "cs" / "cse" / "out" / "graph.json"
QUESTIONS = GRAPH.with_name("questions.json")
ELO_SPREAD = 4.0  # difficulty_weight 0..1 -> Elo -2..+2
STUDENTS = ROOT / "experiments" / "prototype_1" / "data" / "real" / "students"
ALIASES = ROOT / "experiments" / "prototype_1" / "data" / "real" / "course_alias.json"
CARDS = ROOT / "engine" / "data" / "cards.sample.json"
NOW = datetime(2026, 11, 13, 18, 0)
PASS_GRADE_POINT = 4  # ordinance 13.2: DD is the lowest pass

pytestmark = pytest.mark.skipif(not (GRAPH.exists() and (STUDENTS / "named").exists() and ALIASES.exists()),
                                reason="pull the graph and the students first")


@pytest.fixture(scope="module")
def data() -> dict:
    return json.loads(GRAPH.read_text())


@pytest.fixture(scope="module")
def graph(data) -> Graph:
    return Graph.from_graph_json(data)


@pytest.fixture(scope="module")
def cmap(graph) -> CardMap:
    return load_card_map(CARDS, graph)


def snapshot(sid: str, graph: Graph, cmap: CardMap) -> StudentSnapshot:
    sub = "named" if sid.startswith("N") else "profiles"
    p = yaml.safe_load((STUDENTS / sub / f"{sid}.yaml").read_text())
    aliases = json.loads(ALIASES.read_text())
    ev: list[Evidence] = []
    for c in p.get("skill_claims", []):
        for lf in sorted(cmap.cards[c["card"]].leaves) if c["card"] in cmap.cards else []:
            ev.append(Evidence(f"claim:{c['card']}:{lf}", lf, True, "weak", NOW - timedelta(days=30), kind="claim"))
    for c in p["courses_completed"]:
        gp, code = c.get("grade_point"), aliases.get(c["code"], c["code"])
        if gp is None or gp < PASS_GRADE_POINT or code not in graph.part_of:
            continue
        for lf in sorted(graph.leaves_under(code) & cmap.leaf_to_cards.keys()):
            ev.append(Evidence(f"grade:{code}:{lf}", lf, True, "strong", NOW - timedelta(days=200), kind="grade"))
    journey = {"sde": "sde", "startup": "founder", "product_role": "founder"}[p["goal"]["type"]]
    return StudentSnapshot(sid, (Journey(journey, lead=True),), tuple(ev), {}, NOW)


def bank(data: dict) -> dict[str, Item]:
    dw = {q["question_id"]: q["difficulty_weight"] for q in json.loads(QUESTIONS.read_text())}
    tests: dict[str, dict[str, float]] = {}
    for e in data["edges"]:
        if e["type"] == "tests":
            tests.setdefault(e["from"], {})[e["to"]] = e["w"]
    return {q: Item(q, t, ELO_SPREAD * (dw.get(q, 0.5) - 0.5)) for q, t in sorted(tests.items())}


# ---- the card map on the real graph -----------------------------------------------------------------------------

def test_every_card_topic_is_in_the_graph(data, cmap):
    ids = {n["id"] for n in data["nodes"]} | {c["course_id"] for c in data["courses"]}
    for c in cmap.cards.values():
        assert set(c.topics) <= ids, c.id
        if not c.outside:
            assert c.leaves and c.leaves <= ids, c.id  # a typo would come back as a fake leaf


def test_no_leaf_sits_in_two_cards_and_card_prerequisites_have_no_cycle(cmap):
    assert all(len(v) == 1 for v in cmap.leaf_to_cards.values())
    state: dict[str, int] = {}

    def visit(c: str) -> None:
        assert state.get(c) != 1, f"cycle through {c}"
        if state.get(c) == 2:
            return
        state[c] = 1
        for d in cmap.card_requires.get(c, ()):
            visit(d)
        state[c] = 2

    for c in cmap.cards:
        visit(c)


# ---- next_step on two real students ----------------------------------------------------------------------------

@pytest.mark.parametrize("sid", ["N01", "S004"])
def test_next_step_on_a_real_student(sid, graph, cmap):
    s = snapshot(sid, graph, cmap)
    step = next_step(s, 20, cmap)
    assert step.kind != "none" and step.card_id in cmap.cards
    assert set(step.leaves) <= cmap.cards[step.card_id].leaves
    assert 0 < step.minutes <= 20
    assert next_step(s, 20, cmap) == step  # same input, same step


# ---- diagnose with the real question bank ----------------------------------------------------------------------

@pytest.mark.parametrize("card", ["arrays", "recursion"])
def test_test_out_on_real_questions(card, data, cmap):
    b = bank(data)
    answers: list[Answer] = []
    d = diagnose(cmap.cards[card], answers, b, "test_out")
    while d.next_item:
        assert set(b[d.next_item].tests) & cmap.cards[card].leaves
        answers.append(Answer(d.next_item, True))
        d = diagnose(cmap.cards[card], answers, b, "test_out")
    assert d.proven and len(answers) == 3
    diffs = [b[a.item_id].difficulty for a in answers]
    assert diffs == sorted(diffs) and len(set(diffs)) == 3  # rising


def test_find_my_gaps_stays_within_twelve_on_real_questions(data, cmap):
    b = bank(data)
    answers: list[Answer] = []
    d = diagnose(cmap.cards["search_trees"], answers, b, "gaps")
    while d.next_item:
        answers.append(Answer(d.next_item, len(answers) % 3 != 0))
        d = diagnose(cmap.cards["search_trees"], answers, b, "gaps")
    assert d.stop in ("limit", "clear") and len(answers) <= 12


# ---- check: what the real catalogue needs from the plan schema ------------------------------------------------

def test_plan_items_cannot_carry_real_half_credits(data):
    """Known break, owned by stream 7 (app/domain.py, app/models.py): credits are int, real courses have 4.5."""
    from pydantic import ValidationError

    from app.domain import PlanItem

    half = next(c for c in data["courses"] if c["credits"] != int(c["credits"]))
    with pytest.raises(ValidationError):
        PlanItem(term=half["semester"], course_code=half["course_id"], title=half["course_name"],
                 credits=half["credits"], weekly_hours=6, format="lecture", timeslot=None, covers=[],
                 serves_goals=[], reason="goal")
