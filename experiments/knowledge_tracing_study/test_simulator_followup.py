from decimal import Decimal

import pytest

from experiments.knowledge_tracing_study import empirical_world, forget_se
from experiments.knowledge_tracing_study import simulator_followup as study


def events():
    rows = []
    for split in ("train", "development", "test"):
        ids = [str(i) for i in range(1000) if empirical_world.split(str(i)) == split][:6]
        for i, learner in enumerate(ids):
            for j in range(4):
                rows.append(forget_se.Event(0, learner, str(j % 3), "skill", j, Decimal((i + j) % 2)))
    return rows


def test_partitions_are_disjoint_and_require_all_groups():
    groups = study.partitions(events())
    ids = [{e.learner for e in group} for group in groups.values()]
    assert all(not ids[i] & ids[j] for i in range(3) for j in range(i))
    with pytest.raises(ValueError):
        study.partitions(groups["train"])


def test_test_outcomes_do_not_change_fitting_or_selection():
    data = events()
    first = study.evaluate(data)
    altered = [
        forget_se.Event(
            e.source_row,
            e.learner,
            e.item,
            e.skill,
            e.source_order_token,
            Decimal(1) if empirical_world.split(e.learner) == "test" else e.score,
        )
        for e in data
    ]
    second = study.evaluate(altered)
    assert first["development"] == second["development"]
    assert first["selected_generator"] == second["selected_generator"]
    assert first["test"] != second["test"]
    assert "not validated" in first["status"]


def test_cooccurrence_metric_detects_dependence_and_missing_support():
    def row(learner, item):
        return forget_se.Event(0, learner, item, "s", 0, Decimal(1))

    reference = [row("a", "x"), row("a", "y"), row("b", "z"), row("b", "w")]
    candidate = [row("c", "x"), row("c", "z"), row("d", "y"), row("d", "w")]
    result = study.metrics(reference, candidate)
    assert result["pair_occurrence_tv"] == 0
    assert result["cooccurrence_occurrence_tv"] == 1
    assert result["cooccurrence_occurrence_coverage"] == 0
    assert result["cooccurrence_prevalence_weighted_mae"] == 0.5


def test_undefined_selection_metric_never_passes():
    rows = [forget_se.Event(0, str(i), "item", "s", 0, Decimal("0.5")) for i in range(3)]
    assert study.selection_score(study.metrics(rows, rows)) is None
    with pytest.raises(ValueError):
        study.evaluate(events(), seeds=(1, 1, 2))
