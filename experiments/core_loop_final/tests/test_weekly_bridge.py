from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from experiments.core_loop_final.core import Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.store import MemoryStore


def test_preview_uses_real_chooser_without_recording_exposure():
    store = MemoryStore()
    loop = CoreLoop(store)
    loop.register_items([Item("q1", "s", "f", "numeric", None, 5)])

    a = loop.preview_question("learner", "s", datetime(2026, 12, 1, tzinfo=UTC))
    b = loop.preview_question("learner", "s", datetime(2026, 12, 1, tzinfo=UTC))

    assert a == b and a.item_id == "q1"
    assert store.load_skill("learner", "s") is None
    assert store.log == []
    assert store.read_learner("learner").n == 0


def test_weekly_plan_event_retry_is_stable_and_versions_snapshot(monkeypatch):
    from experiments.core_loop_final.planner import weekly

    def build(onboarding, learner, at, term_plan=None, **kwargs):  # same signature as prototype_2.weekly._build
        assert kwargs["learning"].snapshot(learner, ["s"], at)["s"]["status"] == "new"
        return {"budget_minutes": 90, "spent_minutes": 10, "blocks": [{"skill_id": "s", "minutes": 30}],
                "split": {"academic_minutes": 30, "goal_minutes": 0}}  # real _build always returns a split

    monkeypatch.setattr(weekly, "_build", build)
    monkeypatch.setattr(weekly.store, "profile_at", lambda *args: SimpleNamespace(
        hours_per_week=6, constraints={"weekly_plan": {}}))
    store = MemoryStore()
    loop = CoreLoop(store)
    at = datetime(2026, 12, 1, 9, tzinfo=UTC)

    onboarding = SimpleNamespace(eng=SimpleNamespace(conn=None))
    saved = loop.plan_week(onboarding, "learner", at, event_id="availability-1",
                           event={"type": "session_completed", "availability": 90})
    retried = loop.plan_week(onboarding, "learner", at, event_id="availability-1",
                             event={"type": "session_completed", "availability": 90})

    assert saved == retried
    assert saved["version"] == 1
    assert saved["snapshot"]["remaining_minutes"] == 80
    assert saved["versions"]["engine"] == loop.v.item_version
    assert len(store.week_events) == 1

    with pytest.raises(ValueError, match="different weekly planning inputs"):
        loop.plan_week(onboarding, "learner", at, event_id="availability-1",
                       event={"type": "session_completed", "availability": 60})
