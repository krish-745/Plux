from dataclasses import replace
from decimal import Decimal

import numpy as np

from .ablation_followup import bootstrap, item_counts, item_split, learner_split, make_rows, prepare
from .forget_se import Event


def identifier(fn, group):
    return next(str(i) for i in range(10000) if fn(str(i)) == group)


def event(learner, item, row, outcome):
    return Event(row, learner, item, "token", row, Decimal(outcome))


def test_item_statistics_exclude_held_items_and_nontraining_learners():
    train, dev, test = (identifier(learner_split, p) for p in ("train", "dev", "test"))
    warm, cold = (identifier(item_split, p) for p in ("train", "test"))
    rows = {
        train: [event(train, warm, 1, 1), event(train, cold, 2, 0)],
        dev: [event(dev, warm, 3, 0)],
        test: [event(test, warm, 4, 0)],
    }
    expected = dict(item_counts(rows))
    changed = {
        u: [replace(e, score=1 - e.score) if u != train or e.item == cold else e for e in events]
        for u, events in rows.items()
    }
    assert dict(item_counts(changed)) == expected
    assert cold not in expected


def test_features_precede_outcome_and_ignore_other_reserved_items():
    dev = identifier(learner_split, "dev")
    warm, held = (identifier(item_split, p) for p in ("train", "test"))
    first, second = event(dev, held, 1, 1), event(dev, warm, 2, 0)
    a = make_rows({dev: [first, second]})["dev"]
    b = make_rows({dev: [replace(first, score=Decimal(0)), replace(second, score=Decimal(1))]})["dev"]
    assert a[0]["x"] == b[0]["x"]
    assert a[0]["horizon"] == 0


def test_prepare_excludes_ambiguous_and_repeated_items():
    u = identifier(learner_split, "test")
    a, b = (identifier(item_split, p) for p in ("train", "test"))
    histories, excluded = prepare([event(u, a, 1, 1), event(u, a, 2, 0), event(u, b, 3, "0.5")])
    assert len(histories[u]) == 1
    assert excluded == {"repeated_item": 1, "partial_score": 1}


def test_bootstrap_uses_paired_clusters():
    rows = [{"learner": "u"}, {"learner": "u"}, {"learner": "v"}]
    p = np.array([0.5, 0.6, 0.7])
    result = bootstrap(rows, np.array([1, 0, 1]), {"full": p, "other": p}, draws=30)
    assert result["other"]["delta_brier_vs_full"] == [0, 0]
    assert bootstrap([], np.array([]), {}, draws=5) == {}
