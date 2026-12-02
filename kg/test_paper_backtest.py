from kg.paper_signals import Item, Paper
from kg.paper_backtest import build_holdouts, chance_ratio, course_is_allowed, overall_summary


def paper(pid, year, items, total=10):
    return Paper(pid, "CSX01", "ESE", year,
                 tuple(Item(i.question_id, i.marks, total, i.tests) for i in items))


def item(qid, marks, *skills):
    return Item(qid, marks, 10, tuple((skill, 1.0) for skill in skills))


def test_training_uses_strictly_earlier_papers_only():
    papers = [paper("p1", 2020, []), paper("p2", 2021, []), paper("p3", 2021, []),
              paper("p4", 2022, [])]
    holds = build_holdouts(papers, {"topic": ("s",)})
    row = next(r for r in holds if r["paper"].paper_id == "p2")
    assert [p.paper_id for p in row["training"]] == ["p1"]
    assert all(p.year < row["paper"].year for p in row["training"])


def test_evaluability_requires_eighty_percent_marks_present():
    papers = [paper("a", 2020, []), paper("b", 2021, []),
              paper("c", 2022, [item("q1", 8)], total=10)]
    result = next(r for r in build_holdouts(papers, {"t": ("s",)}) if r["paper"].paper_id == "c")
    assert result["evaluable"] is True
    papers[-1] = paper("c", 2022, [item("q1", 7.99), item("q2", None)], total=10)
    result = next(r for r in build_holdouts(papers, {"t": ("s",)}) if r["paper"].paper_id == "c")
    assert result["evaluable"] is False
    assert result["reason"] == "marks below 80%"


def test_chance_is_exact_average_on_tiny_topic_set():
    held = paper("h", 2022, [item("q", 10, "a")])
    assert chance_ratio(held, {"ta": ("a",), "tb": ("b",)}, 1) == 0.5


def test_overall_median_and_sixty_percent_boundaries():
    rows = [{"evaluable": True, "ratio": .5 if i < 9 else .4,
             "lift": .1} for i in range(15)]
    summary = overall_summary(rows)
    assert summary["median_ratio"] == .5
    assert summary["ratio_pass_fraction"] == .6
    assert summary["passed"] is True
    rows[8]["ratio"] = .4
    assert overall_summary(rows)["passed"] is False


def test_course_allowed_requires_overall_pass():
    rows = [{"evaluable": True, "ratio": .6, "lift": .2} for _ in range(2)]
    assert course_is_allowed(rows, overall_pass=True) is True
    assert course_is_allowed(rows, overall_pass=False) is False
