"""The reviewed crosswalk raises card coverage on the demo students' goals (course targets and outside skills).
Graph-only (no World, no reset)."""

from __future__ import annotations

import os

import psycopg
import pytest

from prototype.api import card_ids


@pytest.fixture(scope="module")
def world():
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as c:
            if not c.execute("SELECT to_regclass('kg_courses')").fetchone()[0]:
                pytest.skip("the test database has no graph yet: run the API test suite once")
    except psycopg.OperationalError:
        pytest.skip("Postgres not running")
    from prototype.api import pg_graph, programmes

    programmes.install()
    return pg_graph.make_world()


def _coverage(kg, c2l, goal_id):
    from prototype.api.explain import topic_name

    member = card_ids.membership(c2l)
    topics = list(kg.goals[goal_id].targets) + list(kg.ext_goal_targets.get(goal_id, {}))
    return sum(1 for t in topics if card_ids.card_for(t, topic_name(t), member)), len(topics)


@pytest.mark.parametrize("goal_id", ["GOAL_SDE", "GOAL_QUANT", "GOAL_FOUNDER"])  # N01, C011, S037
def test_reviewed_crosswalk_raises_coverage(world, goal_id, monkeypatch):
    kg, c2l = world
    after, total = _coverage(kg, c2l, goal_id)
    monkeypatch.setattr(card_ids, "reviewed", lambda: {})
    before, _ = _coverage(kg, c2l, goal_id)
    assert after > before, (goal_id, before, after, total)
    assert after >= total // 2, (goal_id, after, total)
