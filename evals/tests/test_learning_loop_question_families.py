import json
import re
import socket
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

import pytest

from bank import common
from evals.learning_loop import question_families as families
from kg import hint_check
from kg.gates.g1_shape import check as g1
from prototype.api.grading import grade, parse_key

ROOT = Path(__file__).resolve().parents[2]
PINS = ROOT / "evals" / "learning_loop" / "fixtures" / "normal_shear_seed_keys.json"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def deny(*args, **kwargs):
        raise OSError("network access during QB-01 candidate evaluation")

    monkeypatch.setattr(socket, "getaddrinfo", deny)
    monkeypatch.setattr(socket, "create_connection", deny)
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)
    monkeypatch.setitem(common.FAMILY_GRAPH, families.FAMILY, "me")


def _format_key(item):
    if item["format"] == "mcq":
        return f"{item['answer']}|{item['options']['ABCD'.index(item['answer'])]}"
    return item["answer"]


def _quantities(text):
    return tuple(Fraction(part) for part in re.findall(r"-?[0-9]+(?:\.[0-9]+)?", text))


def _check_rendered_problem(item, value):
    """Independently model resultants from the quantities a learner sees."""
    data = _quantities(item["question_text"])
    match item["reasoning_form"]:
        case "section_components":
            area, inward, sideways = data
            return value[0] < 0 < value[1] and tuple(abs(v) * area for v in value) == (
                1000 * inward,
                1000 * sideways,
            )
        case "pin_plane_comparison":
            load, area = data
            return all(stress * area * planes == 1000 * load for planes, stress in enumerate(value, 1))
        case "resized_axial_section":
            old_width, thickness, original_stress, new_width = data
            # Equal-width slices carry equal axial force; the two sets of slices must sum to the same load.
            old_strip_n = thickness * original_stress
            new_strip_n = thickness * value[0]
            return sum([old_strip_n] * int(old_width)) == sum([new_strip_n] * int(new_width))
        case "bonded_overlap":
            width, length, preload, limit = data
            # Sum the force on unit-width strips rather than constructing a single area.
            adhesive_force_n = sum([length * limit] * int(width))
            return 1000 * (value[0] + preload) == adhesive_force_n
        case "eccentric_pin_pair":
            load, from_left, from_right, area = data
            # Virtual work for a unit upward displacement at the right support about the fixed left end.
            load_point_displacement = from_left / (from_left + from_right)
            right_pin_work_n = 2 * value[0] * area
            return right_pin_work_n == 1000 * load * load_point_displacement
        case "series_capacity":
            link_area, normal_limit, pin_area, shear_limit = data
            # The load sits on the upper boundary of one feasible force interval and inside the other.
            force_n = 1000 * value[0]
            allowed = (2 * link_area * normal_limit, 2 * pin_area * shear_limit)
            return force_n in allowed and all(0 < force_n <= bound for bound in allowed)
    raise AssertionError(item["reasoning_form"])


@pytest.mark.parametrize("seed", range(20))
def test_twenty_seed_key_pins(seed):
    pins = json.loads(PINS.read_text(encoding="utf-8"))
    assert tuple(pins["forms"]) == tuple(sorted(families.FORMS))
    assert len(pins["keys"]) == 20
    assert [_format_key(families.candidate(form, seed)) for form in pins["forms"]] == pins["keys"][seed]


@pytest.mark.parametrize("form", sorted(families.FORMS))
def test_thousand_seeds_against_rendered_equilibrium(form):
    for seed in range(1000):
        item = families.candidate(form, seed, quick_only=True)
        key_index = "ABCD".index(item["answer"])
        values = [_quantities(option) for option in item["options"]]
        assert [_check_rendered_problem(item, v) for v in values] == [index == key_index for index in range(4)], item[
            "id"
        ]


@pytest.mark.parametrize("quick_only", [False, True])
def test_bank_shape_hints_and_grading(quick_only):
    rows = families.generate(quick_only=quick_only)
    assert len(rows) == 12
    assert Counter(row["reasoning_form"] for row in rows) == dict.fromkeys(families.FORMS, 2)
    assert Counter(row["format"] for row in rows) == ({"mcq": 12} if quick_only else {"mcq": 10, "numeric": 2})
    assert common.check_spread(rows) == []
    for item in rows:
        assert common.check_item(item) == []
        assert g1({**item, "kind": "question"}, item) == []
        assert item["graph"] == "me"
        assert item["tests"] == [{"skill": "normal_shear_stress", "w": 1.0}]
        assert item["source"]["reasoning_form"] == item["reasoning_form"]
        assert not {"bank_version", "trust", "trust_status", "gate_status"} & item.keys()
        options = item.get("options")
        key = parse_key(item["format"], item["answer"], options)
        assert key.gradable
        assert grade(key, None) is None
        for hint in item["hint"].values():
            assert not hint_check.leaks(item["format"], item["answer"], options, hint)
        if options:
            assert [grade(key, i) for i in range(4)] == [c == item["answer"] for c in "ABCD"]
            assert grade(key, 4) is False
            assert len(set(item["distractor_reasons"])) == 4
        else:
            assert _check_rendered_problem(item, (Fraction(item["answer"]),))
            assert grade(key, item["answer"]) is True
            assert grade(key, str(-item["answer_value"])) is False
            assert grade(key, "unknown") is False


def _normalize(text):
    return " ".join(text.casefold().split())


@pytest.mark.parametrize("quick_only", [False, True])
def test_no_id_or_stem_collisions_with_checkout(quick_only):
    rows = families.generate(quick_only=quick_only)
    ids = {row["id"] for row in rows}
    stems = {_normalize(row["question_text"]) for row in rows}
    assert len(ids) == len(stems) == 12
    assert len({row["source"]["variant_id"] for row in rows}) == 12
    stored = [
        json.loads(line)
        for path in sorted(common.OUT.glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for path in sorted((ROOT / "seed_data" / "kg").glob("*/kg_questions.json")):
        stored.extend(json.loads(path.read_text(encoding="utf-8")))
    assert stored
    assert ids.isdisjoint(row["id"] for row in stored)
    assert stems.isdisjoint(_normalize(row["question_text"]) for row in stored if row.get("question_text"))


def test_cli_is_byte_stable_and_holds_out_whole_forms():
    command = [sys.executable, "-m", "evals.learning_loop.question_families", "--quick-only"]
    all_bytes = subprocess.check_output(command, cwd=ROOT)
    assert all_bytes == subprocess.check_output(command, cwd=ROOT)
    assert [json.loads(line) for line in all_bytes.splitlines()] == families.generate(quick_only=True)
    held_out = ("bonded_overlap", "eccentric_pin_pair")
    subset_bytes = subprocess.check_output(
        [*command, "--exclude-form", held_out[0], "--exclude-form", held_out[1]],
        cwd=ROOT,
    )
    assert subset_bytes == b"".join(
        line for line in all_bytes.splitlines(keepends=True) if json.loads(line)["reasoning_form"] not in held_out
    )
    assert len(subset_bytes.splitlines()) == 8
    with pytest.raises(ValueError, match="Unknown reasoning forms"):
        families.generate(exclude_forms=("missing",))


def test_series_capacity_export_has_both_governing_limits():
    governed_by_links = []
    for item in families.generate():
        if item["reasoning_form"] == "series_capacity":
            link_area, normal_limit, pin_area, shear_limit = _quantities(item["question_text"])
            governed_by_links.append(link_area * normal_limit < pin_area * shear_limit)
    assert governed_by_links == [False, True]


def test_serializer_preserves_me_edges_and_provenance():
    from kg.package_generated import family_rows

    items = families.generate()
    rows = family_rows(items, "me", {item["id"]: 5 for item in items})
    assert {len(table) for table in rows.values()} == {12}
    assert {node["graph"] for node in rows["kg_nodes"]} == {"me"}
    assert rows["kg_edges"] == [{"src": item["id"], "dst": families.SKILL, "type": "tests", "w": 1.0} for item in items]
    assert [row["source"] for row in rows["kg_answer_grading"]] == [item["source"] for item in items]
    assert all("trust" not in row and "bank_version" not in row for row in rows["kg_questions"])
