"""The batch FSRS tuner on Postgres: it waits for enough reviews; a new weight set goes live only through the guard."""

from __future__ import annotations

import json
import random
from datetime import timedelta

from experiments.prototype_2 import store, tuner
from experiments.prototype_2.config import Config
from experiments.prototype_2.engine import Engine
from experiments.prototype_2.evidence import AnswerEvent

from .conftest import T0


def _use_config(pg, **changes):
    store.active_config(pg)
    pg.execute("UPDATE p2_config SET active = false WHERE active")
    pg.execute("""INSERT INTO p2_config (active, note, "values") VALUES (true, 'test', %s)""",
               (json.dumps({**Config().to_json(), **changes}),))
    pg.commit()


def _reviews(eng, bank, students=12, days=20, seed=3):
    rnd = random.Random(seed)
    n = 0
    for s in range(students):
        at = T0
        for d in range(days):
            at += timedelta(days=rnd.choice([1, 2, 4, 7]))
            q = bank["open"][d % len(bank["open"])]
            eng.on_event(AnswerEvent(f"t{s}-{d}", f"stu{s}", q, rnd.random() < 0.8, at))
            n += 1
    return n


def test_below_the_threshold_nothing_changes(pg, bank):
    eng = Engine(pg)
    _reviews(eng, bank, students=2, days=3)
    out = tuner.tune(pg)
    assert out["action"] == "skipped" and out["reviews"] == 6
    assert pg.execute("SELECT count(*) FROM p2_fsrs_params").fetchone()[0] == 1


def test_a_fit_goes_live_only_through_the_guard_and_scales_are_set(pg, bank):
    _use_config(pg, tune_min_reviews=50, tune_held_out_share=0.3)
    eng = Engine(pg)
    n = _reviews(eng, bank)
    out = tuner.tune(pg)
    assert out["reviews"] == n and out["action"] in ("adopted", "kept")
    rows = pg.execute("SELECT version, active, meta FROM p2_fsrs_params ORDER BY version").fetchall()
    if out["action"] == "adopted":
        assert [r[1] for r in rows] == [False, True] and rows[1][2]["verdict"]["adopt"] is True
    else:
        assert [r[1] for r in rows] == [True]
    scales = [r[0] for r in pg.execute("SELECT fsrs_scale FROM p2_student")]
    assert len(scales) == 12 and all(0.2 < s < 5 for s in scales)


def test_held_out_split_is_stable():
    picks = [tuner.held_out(f"stu{i}", 0.25) for i in range(400)]
    assert picks == [tuner.held_out(f"stu{i}", 0.25) for i in range(400)]
    assert 60 < sum(picks) < 140
