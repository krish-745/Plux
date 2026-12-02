"""Keep the proof comparison isolated and track what happens to cleared holds."""

import yaml

from evals.learning_loop.proof import _released_dependents, compare_prerequisite
from evals.metamorphic import run as meta
from evals.tests.test_learning_loop import loop_release, loop_world  # noqa: F401


def test_paired_checkpoint_preserves_the_original_snapshot(loop_world):
    sid, topic = "S026", "graph_terminology"
    path = dict(loop_world.fixtures)[sid]
    meta._ensure_student_loaded(loop_world, sid, yaml.safe_load(path.read_text(encoding="utf-8")))
    before = loop_world.latest(sid)
    paired = compare_prerequisite(loop_world, sid, topic)
    assert paired["eligible_quiz_count"] > 0
    assert paired["checkpoint_version"] == before[0]
    for policy in ("stock", "candidate"):
        arm = paired[policy]
        assert arm["error"] is None
        assert arm["submitted"] == len({row["question_id"] for row in arm["answers"]})
        assert all(row["proof"]["eligible"] and row["proof"]["unseen"] for row in arm["answers"])
    assert paired["stock"]["initial"] == paired["candidate"]["initial"]
    assert loop_world.latest(sid) == before
    assert not loop_world.store.events(sid)


def test_released_dependents_report_their_actual_plan_disposition():
    week = {
        "blocks": [{"micro": "a"}],
        "held": [
            {"micro": "b", "waiting_on": ["other"]},
            {"micro": "still_waiting", "waiting_on": ["target"]},
        ],
        "no_material": ["c"],
        "deferred": ["d"],
    }
    assert _released_dependents(week, "target", {"a", "b", "c", "d", "e", "still_waiting"}) == [
        {"skill": "a", "status": "scheduled", "waiting_on": []},
        {"skill": "b", "status": "held_by_other_prerequisite", "waiting_on": ["other"]},
        {"skill": "c", "status": "no_material", "waiting_on": []},
        {"skill": "d", "status": "deferred", "waiting_on": []},
        {"skill": "e", "status": "absent", "waiting_on": []},
    ]
