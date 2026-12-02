"""The nightly starting-guess fit (ONBOARDING.md 4.6): it waits for data, adopts only through the held-out guard as a
new version, and never changes how earlier answers replay."""

from __future__ import annotations

import json
from datetime import timedelta

import psycopg
import pytest

from experiments.prototype_2 import prior_fit, store
from experiments.prototype_2.config import Config
from experiments.prototype_2.engine import Engine, replay
from experiments.prototype_2.evidence import AnswerEvent

from .conftest import T0


def _use_config(pg, **changes):
    store.active_config(pg)
    pg.execute("UPDATE p2_config SET active = false WHERE active")
    pg.execute("""INSERT INTO p2_config (active, note, "values") VALUES (true, 'test', %s)""",
               (json.dumps({**Config().to_json(), **changes}),))
    pg.commit()


@pytest.fixture(scope="session")
def easy_firsts(pg_url) -> list[str]:
    """One middling open question on each of 12 skills, each testing only its skill."""
    with psycopg.connect(pg_url) as c:
        rows = c.execute("""SELECT DISTINCT ON (e.dst) e.src FROM kg_edges e JOIN kg_questions q ON q.id = e.src
                            WHERE e.type = 'tests' AND q.format IN ('numeric', 'short') AND q.difficulty BETWEEN 4 AND 6
                              AND e.src IN (SELECT src FROM kg_edges WHERE type = 'tests' GROUP BY src
                                            HAVING count(*) = 1)
                            ORDER BY e.dst, e.src LIMIT 12""").fetchall()
    return [r[0] for r in rows]


def _cohort(eng, qs, n, right):
    at = T0
    for s in range(n):
        for i, q in enumerate(qs):
            eng.on_event(AnswerEvent(f"f{s}-{i}", f"stu{s}", q, right(s, i), at + timedelta(minutes=i)))


def test_below_the_threshold_nothing_changes(pg, easy_firsts):
    eng = Engine(pg)
    _cohort(eng, easy_firsts[:3], 2, lambda s, i: True)
    out = prior_fit.fit(pg)
    assert out["action"] == "skipped" and store.active_config(pg)[0] == eng.config_version


def test_a_cohort_stronger_than_the_start_raises_mu_pop_through_the_guard(pg, easy_firsts):
    _use_config(pg, prior_fit_min_first=100, prior_fit_min_gain=0.001)
    eng = Engine(pg)
    _cohort(eng, easy_firsts, 24, lambda s, i: (s + i) % 10 != 0)  # 90% right on first sight
    before = {s: replay(pg, s) for s in ("stu0", "stu5")}
    out = prior_fit.fit(pg)
    assert out["action"] == "adopted", out
    assert out["held_out_after"] < out["held_out_before"]
    assert out["changes"]["mu_pop"][1] > out["changes"]["mu_pop"][0]
    v, cfg = store.active_config(pg)
    assert v == out["new_version"] and cfg.mu_pop > 0 and cfg.var_max == pytest.approx(cfg.sigma_pop ** 2)
    for s, st in before.items():
        assert replay(pg, s) == st  # earlier answers keep the version they were logged with
