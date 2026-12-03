"""Sprint 2: graph and SQLite store."""

import networkx as nx
import pytest

from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, micro_layer_from_kg, mock_seed
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent


@pytest.fixture
def kg():
    return KnowledgeGraph(mock_seed()[0])


@pytest.fixture
def store(kg):
    s = Store(kg, Calibration())
    s.reset_all(mock_seed()[1])
    return s


def ev(student, node, score, t, item=None, **kw):
    return EvidenceEvent(
        event_id=0,
        student_id=student,
        node_id=node,
        item_id=item,
        signal_type=kw.pop("signal", "diagnostic_quiz"),
        raw_score=score,
        timestamp_days=t,
        time_spent_mins=10,
        expected_time_mins=10,
        **kw,
    )


def test_mock_seed_is_valid_and_matches_the_notes(kg):
    assert kg.validate() == []
    assert nx.is_directed_acyclic_graph(kg.G_kc)
    assert (len(kg.goals), len(kg.courses), len(kg.micro), len(kg.resources), len(kg.milestones)) == (3, 8, 15, 45, 4)


def test_distance_matrix_is_populated(kg):
    assert set(kg.kc_distance) == set(kg.micro)
    assert kg.distance("micro_recursion", "micro_call_stack") == 1
    assert kg.distance("micro_arrays", "micro_dp_memoization") == 5


def test_prereqs_are_foundations_first(kg):
    assert kg.prereqs("micro_recursion") == ["micro_arrays", "micro_pointers", "micro_call_stack"]


def test_validator_catches_a_cycle():
    seed = mock_seed()[0]
    next(m for m in seed["micro"] if m["id"] == "micro_arrays")["requires"] = ["micro_trees"]
    assert "micro prerequisite cycle" in KnowledgeGraph(seed).validate()


def test_priors_use_course_grades_and_self_claims(store):
    riya = store.states("riya")
    assert riya["micro_arrays"].alpha + riya["micro_arrays"].beta == pytest.approx(3.0)  # CS101 grade
    assert riya["micro_recursion"].alpha + riya["micro_recursion"].beta == pytest.approx(2.0)
    meher = store.states("meher")
    assert meher["micro_recursion"].predicted_mean == pytest.approx(0.85)  # self-declared
    assert store.events("meher") == []  # change 3: claims never enter the log


def _some_events(store):
    for i, (node, score) in enumerate(
        [
            ("micro_recursion", 40),
            ("micro_recursion", 35),
            ("micro_call_stack", 55),
            ("micro_arrays", 90),
            ("micro_recursion", 80),
        ]
    ):
        store.append_event(ev("riya", node, score, t=i, item=f"q{i}"))


def test_replay_reproduces_incremental_state(store):
    _some_events(store)
    incremental = {k: s.model_dump_json() for k, s in store.states("riya").items()}
    replayed = {k: s.model_dump_json() for k, s in store.replay("riya").items()}
    assert incremental == replayed


def test_noop_edit_and_replay_is_byte_identical(store):
    _some_events(store)
    before = store.dump()
    first = store.events("riya")[0]
    store.admin_edit_and_replay("riya", first.event_id, first.raw_score)
    after = store.dump()
    # only the admin log differs
    strip = lambda d: "\n".join(line for line in d.splitlines() if not line.startswith("admin_log"))  # noqa: E731
    assert strip(before) == strip(after)
    for _ in range(10):
        store.replay("riya")
    assert strip(store.dump()) == strip(before)


def test_admin_edit_changes_state(store):
    _some_events(store)
    before = store.state("riya", "micro_recursion")
    store.admin_edit_and_replay("riya", 1, 95)
    after = store.state("riya", "micro_recursion")
    assert after.predicted_mean > before.predicted_mean
    assert store.calib == Calibration()  # change 1: replay never moves the globals


def test_reset_restores_exact_initial_state(kg):
    s = Store(kg, Calibration())
    s.reset_all(mock_seed()[1])
    initial = s.dump()
    _some_events(s)
    s.save_plan("riya", {"x": 1}, "INIT", None, None)
    assert s.dump() != initial
    s.reset_all(mock_seed()[1])
    assert s.dump() == initial


def test_unknown_node_is_rejected(store):
    with pytest.raises(ValueError):
        store.append_event(ev("riya", "micro_unknown", 50, 0))


def test_micro_layer_from_kg_reads_real_shape():
    g = {
        "nodes": [
            {"id": "t", "is_leaf": False, "course_id": "C"},
            {"id": "a", "is_leaf": True, "course_id": "C"},
            {"id": "b", "is_leaf": True, "course_id": "C"},
            {"id": "c", "is_leaf": True, "course_id": "C"},
        ],
        "edges": [
            {"from": "a", "type": "part_of", "to": "t"},
            {"from": "b", "type": "part_of", "to": "t"},
            {"from": "c", "type": "requires", "to": "t"},
            {"from": "b", "type": "requires", "to": "a"},
        ],
    }
    seed = micro_layer_from_kg(g)
    reqs = {m["id"]: m["requires"] for m in seed["micro"]}
    assert reqs == {"a": [], "b": ["a"], "c": ["a", "b"]}
    assert KnowledgeGraph(seed).validate() == []


def test_micro_layer_from_real_kg_if_pulled():
    kglib = pytest.importorskip("experiments.kg.kglib", reason="experiments/kg not present")

    if not (kglib.BASE / "SOURCE.json").exists():
        pytest.skip("run experiments/kg/pull.sh")
    kg = KnowledgeGraph(micro_layer_from_kg(kglib.load("cse")))
    assert len(kg.micro) > 1000
    assert kg.validate() == []
