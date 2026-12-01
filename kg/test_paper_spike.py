from kg.paper_signals import Item, Paper
from kg.paper_spike import evaluate_course


def paper(pid, year, items, total=10):
    return Paper(pid, "CSX07", "ESE", year,
                 tuple(Item(i.question_id, i.marks, total, i.tests) for i in items))


def item(qid, marks, *skills):
    return Item(qid, marks, 10, tuple((skill, 1.0) for skill in skills))


def test_held_out_tags_do_not_change_ranking():
    older = paper("old", 2020, [item("q1", 2, "a")])
    held = paper("new", 2021, [item("q2", 10, "b")])
    topics = {f"t{i}": (f"s{i}",) for i in range(7)}
    topics["t0"] = ("a",)
    topics["t6"] = ("b",)
    result = evaluate_course("CSX07", [older, held], topics)
    assert result["top_topics"] == ("t0", "t1", "t2", "t3", "t4")


def test_multi_skill_item_cannot_exceed_its_marks():
    result = evaluate_course("CSX07", [paper("old", 2020, [item("q1", 10, "a")]),
                                          paper("new", 2021, [item("q2", 4, "a", "b")])],
                             {"ta": ("a",), "tb": ("b",)})
    assert result["covered"] <= 4


def test_exactly_fifty_percent_passes():
    result = evaluate_course("CSX07", [paper("old", 2020, [item("q1", 1, "a")]),
                                          paper("new", 2021, [item("q2", 5, "a", "b")], total=5)],
                             {"ta": ("a",)})
    assert result["ratio"] == 0.5
    assert result["state"] == "pass"


def test_ambiguous_newest_and_missing_total_are_unevaluable():
    topics = {"ta": ("a",)}
    old = paper("old", 2020, [item("q1", 1, "a")])
    assert evaluate_course("CSX07", [old, paper("n1", 2021, [], 10),
                                      paper("n2", 2021, [], 10)], topics)["state"] == "unevaluable"
    assert evaluate_course("CSX07", [old, paper("new", 2021, [], None)], topics)["state"] == "unevaluable"


def test_no_strictly_older_paper_is_unevaluable():
    result = evaluate_course("CSX07", [paper("new", 2021, [item("q1", 4, "a")])],
                             {"ta": ("a",)})
    assert result["state"] == "unevaluable"
    assert result["reason"] == "no older paper"
