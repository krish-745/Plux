"""Checks for experiments/kg: the validator catches each kind of break, and every
variant builds deterministically without adding validation errors to the base.

Run: .venv/bin/python -m pytest -q experiments/kg/tests
Tests on the real graph skip until experiments/kg/pull.sh has been run.
"""

import copy
import json
import random
from collections import defaultdict

import pytest

from experiments.kg import kglib, variants
from experiments.kg.build import build

TINY = {
    "program": {"program_id": "tiny"},
    "courses": [{"course_id": "C1", "semester": 1}, {"course_id": "C2", "semester": 2}],
    "nodes": [
        {"id": "t1", "course_id": "C1", "is_leaf": False},
        {"id": "a", "course_id": "C1", "is_leaf": True},
        {"id": "b", "course_id": "C1", "is_leaf": True},
        {"id": "c", "course_id": "C2", "is_leaf": True},
        {"id": "q1", "type": "question", "course_id": "C2"},
        {"id": "n1", "type": "note", "course_id": "C1"},
    ],
    "edges": [
        {"from": "t1", "type": "part_of", "to": "C1"},
        {"from": "a", "type": "part_of", "to": "t1"},
        {"from": "b", "type": "part_of", "to": "t1"},
        {"from": "c", "type": "part_of", "to": "C2"},
        {"from": "b", "type": "requires", "to": "a"},
        {"from": "c", "type": "requires", "to": "t1"},
        {"from": "q1", "type": "tests", "to": "c", "w": 0.7},
        {"from": "q1", "type": "tests", "to": "b", "w": 0.3},
        {"from": "n1", "type": "covers", "to": "a", "w": 1.0},
    ],
}


def tiny():
    return copy.deepcopy(TINY)


def test_tiny_graph_is_valid():
    assert kglib.validate(tiny()) == []


def _with_edge(edge):
    g = tiny()
    g["edges"].append(edge)
    return g


@pytest.mark.parametrize(
    "graph, expect",
    [
        (_with_edge({"from": "a", "type": "requires", "to": "b"}), "requires cycle"),
        (_with_edge({"from": "t1", "type": "part_of", "to": "a"}), "is_leaf=True but has 1 children"),
        (_with_edge({"from": "t1", "type": "requires", "to": "a"}), "only leaf skills may require"),
        (_with_edge({"from": "q1", "type": "tests", "to": "t1", "w": 0.1}), "target must be a leaf skill"),
        (_with_edge({"from": "q1", "type": "tests", "to": "missing", "w": 0.1}), "unknown endpoint"),
        (_with_edge({"from": "n1", "type": "covers", "to": "b", "w": 0.5}), "over 1"),
        (_with_edge({"from": "a", "type": "teaches", "to": "b"}), "unknown edge type"),
        (_with_edge({"from": "b", "type": "requires", "to": "a"}), "duplicate edge"),
        (_with_edge({"from": "n1", "type": "tests", "to": "a", "w": 1.0}), "source must be a question"),
    ],
)
def test_validator_catches_each_break(graph, expect):
    errors = kglib.validate(graph)
    assert any(expect in e for e in errors), errors


def test_validator_catches_weights_and_part_of_cycle():
    g = tiny()
    g["edges"] = [e for e in g["edges"] if not (e["from"] == "q1" and e["to"] == "b")]
    assert any("sum to 0.7000" in e for e in kglib.validate(g))
    g = tiny()
    g["nodes"].append({"id": "t2", "course_id": "C1", "is_leaf": False})
    g["edges"] += [{"from": "t2", "type": "part_of", "to": "t1"}, {"from": "t1", "type": "part_of", "to": "t2"}]
    assert any("part_of cycle" in e for e in kglib.validate(g))


@pytest.mark.parametrize("name", variants.names())
def test_variants_keep_tiny_graph_valid(name):
    mod = variants.get(name)
    g = mod.apply(tiny(), random.Random(0), **mod.PARAMS)
    assert kglib.validate(g) == []


# ---- on the real graph from stream 4 ----

needs_base = pytest.mark.skipif(not (kglib.BASE / "SOURCE.json").exists(), reason="run experiments/kg/pull.sh first")


@needs_base
@pytest.mark.parametrize("program", kglib.PROGRAMS)
@pytest.mark.parametrize("name", variants.names())
def test_variant_adds_no_errors_and_is_deterministic(name, program):
    g1, m1 = build(name, program, seed=7)
    g2, _ = build(name, program, seed=7)
    assert m1["added_errors"] == []
    assert json.dumps(g1, sort_keys=True) == json.dumps(g2, sort_keys=True)


@needs_base
def test_identity_equals_base():
    g, _ = build("identity", "cse")
    assert g == kglib.load("cse")


@needs_base
def test_no_prereqs_removes_all_requires_and_nothing_else():
    base = kglib.load("cse")
    g, _ = build("no_prereqs", "cse")
    assert not any(e["type"] == "requires" for e in g["edges"])
    assert len(g["edges"]) == sum(e["type"] != "requires" for e in base["edges"])


@needs_base
def test_noisy_tags_moves_about_rate_and_keeps_weight_sums():
    base = kglib.load("cse")
    g, _ = build("noisy_tags", "cse", seed=1, params={"rate": 0.2})

    def sums(graph):
        s = defaultdict(float)
        for e in graph["edges"]:
            if e["type"] == "tests":
                s[e["from"]] += e["w"]
        return {k: round(v, 6) for k, v in s.items()}

    assert sums(g) == sums(base)
    moved = sum(bool(e.get("noised")) for e in g["edges"])
    total = sum(e["type"] == "tests" for e in base["edges"])
    assert 0.15 < moved / total < 0.25
    g_other, _ = build("noisy_tags", "cse", seed=2, params={"rate": 0.2})
    assert g_other != g
