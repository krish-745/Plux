from evals.retrieval_port.run import multi_metrics, off_topic_metrics, retrieval_metrics


def row(rid, expect, ids, tags=()):
    return {"id": rid, "expect": expect, "tags": list(tags),
            "cands": [{"id": i, "note": True, "cos": 1.0} for i in ids]}


def test_rank_mrr_and_recall_are_any_of():
    rows = [row("a", ["gold"], ["x", "gold"]), row("b", ["gold"], ["x", "y"])]
    got = retrieval_metrics(rows, 0.0, 0.0)
    assert got["first_gold_rank"] == {"a": 2, "b": None}
    assert got["recall"] == {"@1": 0.0, "@3": 0.5, "@5": 0.5}
    assert got["mrr"] == 0.25


def test_multi_reports_any_and_all():
    rows = [row("m", ["a", "b"], ["a", "x"], tags=("multi",))]
    got = multi_metrics(rows, 0.0, 0.0)
    assert got["any_of"]["@1"] == 1 and got["all_of"]["@1"] == 0
    assert got["any_of"]["@3"] == 1 and got["all_of"]["@3"] == 0


def test_off_topic_leaks_and_precision_are_separate():
    rows = [row("clean", [], []), row("leak", [], ["passage"])]
    got = off_topic_metrics(rows, 0.0, 0.0)
    assert got["leaks"] == ["leak"]
    assert got["precision"] == 0.5
