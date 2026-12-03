"""T138: plan order follows checked prerequisite edges and exam dates; explain_path is gated until edges are checked."""

import copy

from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.micro import exam_order, explain_path, order_week_by_interest, prereqs_first


def kg_with(checked, exams=None):
    seed = copy.deepcopy(mock_seed()[0])
    seed["checked_edges"] = [list(e) for e in checked]
    for c in seed["courses"]:
        if exams and c["code"] in exams:
            c["exam_day"] = exams[c["code"]]
    return KnowledgeGraph(seed)


def blocks(*micros, course=None):
    return [{"micro": m, "items": [], **({"course": course[m]} if course else {})} for m in micros]


def names(bs):
    return [b["micro"] for b in bs]


def test_an_edge_defaults_to_unchecked():
    seed = copy.deepcopy(mock_seed()[0])
    seed.pop("checked_edges", None)
    kg = KnowledgeGraph(seed)
    assert not kg.edge_checked("micro_arrays", "micro_pointers")
    assert kg.checked_prereqs("micro_pointers") == []


def test_an_unchecked_edge_still_orders_the_plan_and_gates_the_walk_back():
    given = blocks("micro_pointers", "micro_arrays")
    for kg in (kg_with([]), kg_with([("micro_arrays", "micro_pointers")])):
        assert names(prereqs_first(given, kg)) == ["micro_arrays", "micro_pointers"]
    unchecked = kg_with([])
    assert explain_path(unchecked, "micro_pointers")["status"] == "gated"
    assert explain_path(kg_with([("micro_arrays", "micro_pointers")]), "micro_pointers")["status"] == "ok"


def test_prerequisites_are_followed_through_a_chain():
    kg = kg_with([("micro_arrays", "micro_pointers"), ("micro_pointers", "micro_call_stack")])
    out = prereqs_first(blocks("micro_call_stack", "micro_pointers", "micro_arrays"), kg)
    assert names(out) == ["micro_arrays", "micro_pointers", "micro_call_stack"]


def test_walk_back_is_gated_until_its_edges_are_checked():
    gated = explain_path(kg_with([("micro_arrays", "micro_pointers")]), "micro_call_stack")
    assert gated["status"] == "gated"
    assert gated["reason"]
    assert ["micro_pointers", "micro_call_stack"] in gated["unchecked"]
    ok = explain_path(
        kg_with([("micro_arrays", "micro_pointers"), ("micro_pointers", "micro_call_stack")]), "micro_call_stack"
    )
    assert ok["status"] == "ok"
    assert ok["path"] == ["micro_arrays", "micro_pointers", "micro_call_stack"]


def test_walk_back_of_a_topic_with_no_prerequisites_is_just_itself():
    assert explain_path(kg_with([]), "micro_arrays") == {
        "status": "ok", "target": "micro_arrays", "path": ["micro_arrays"], "edges": []}


def test_walk_back_of_an_unknown_topic_is_an_error():
    assert "error" in explain_path(kg_with([]), "micro_nope")


EDGES = [("micro_arrays", "micro_pointers"), ("micro_sets_logic", "micro_probability")]


def test_the_earlier_exam_goes_first_and_prerequisites_hold():
    course = {"micro_pointers": "CS101", "micro_arrays": "CS101", "micro_probability": "ST202",
              "micro_sets_logic": "MA204"}
    kg = kg_with(EDGES, {"CS101": 40, "ST202": 20, "MA204": 90})
    out = exam_order(blocks("micro_pointers", "micro_arrays", "micro_probability", "micro_sets_logic",
                            course=course), kg)
    got = names(out)
    # ST202 (day 20) ahead of CS101 (day 40); sets_logic is a checked prerequisite of probability so it comes before it
    assert got.index("micro_probability") < got.index("micro_arrays")
    assert got.index("micro_sets_logic") < got.index("micro_probability")
    assert got.index("micro_arrays") < got.index("micro_pointers")


def test_swapping_the_dates_swaps_the_courses():
    course = {"micro_pointers": "CS101", "micro_probability": "ST202"}
    given = blocks("micro_pointers", "micro_probability", course=course)
    early_cs = names(exam_order(given, kg_with([], {"CS101": 10, "ST202": 30})))
    early_st = names(exam_order(given, kg_with([], {"CS101": 30, "ST202": 10})))
    assert early_cs == ["micro_pointers", "micro_probability"]
    assert early_st == ["micro_probability", "micro_pointers"]


def test_no_exam_dates_leaves_the_order_alone_and_it_is_repeatable():
    given = blocks("micro_probability", "micro_pointers", course={"micro_probability": "ST202",
                                                                   "micro_pointers": "CS101"})
    kg = kg_with([])
    assert names(exam_order(given, kg)) == ["micro_probability", "micro_pointers"]
    kg2 = kg_with(EDGES, {"CS101": 40, "ST202": 20})
    assert names(exam_order(given, kg2)) == names(exam_order(copy.deepcopy(given), kg2))


def test_declared_interest_respects_earlier_exams_and_can_break_ties():
    course = {"micro_pointers": "CS101", "micro_probability": "ST202"}
    scheduled = blocks("micro_probability", "micro_pointers", course=course)
    for block in scheduled:
        block["reason"] = "COURSE_PATH"
    week = {"blocks": scheduled}
    interests = ["micro_pointers"]
    dated = kg_with([], {"CS101": 30, "ST202": 10})
    tied = kg_with([], {"CS101": 10, "ST202": 10})

    result = order_week_by_interest(week, dated, interests)
    assert result["blocks"] == scheduled
    assert result["interest"]["moved_earlier"] == []

    result = order_week_by_interest(week, tied, interests)
    assert result["blocks"] == list(reversed(scheduled))
    assert result["interest"]["moved_earlier"] == interests
    assert order_week_by_interest(result, tied, [])["blocks"] == scheduled
