from datetime import UTC, datetime, timedelta

from prototype.api.engine2 import store, triggers

NOW = datetime(2026, 12, 1, tzinfo=UTC)


def test_trigger_row_lists_inputs(shadow_db):
    store.migrate(shadow_db)
    inputs = triggers.Inputs(at=NOW, p=.9, y=0, cusum=1.25)
    triggers.record(shadow_db, "test-student", "test-unit", inputs)
    listed, fired, action = shadow_db.execute(
        """SELECT inputs, fired_at, action FROM p2_trigger_log WHERE trigger = 'surprise'"""
    ).fetchone()
    assert listed == {"p": .9, "y": 0, "previous_s": 1.25, "s": 2.05, "k": .1, "h": 1.5,
                      "event_id": None, "suppressed": False}
    assert fired == NOW and action == "mini_check_3"


def test_cusum_fires_on_sim_case():
    cusum = 0.0
    fired = []
    for i, y in enumerate([1, 1, 0, 0, 1]):
        surprise = triggers.evaluate(triggers.Inputs(at=NOW, p=.9, y=y, cusum=cusum))[0]
        cusum = surprise.inputs["s"]
        if surprise.action:
            fired.append(i)
    assert fired == [3]


def test_declared_exam_week_fires_nothing():
    inputs = triggers.Inputs(NOW, p=.9, y=0, cusum=1.3, in_plan=True, ladder_recall=.5,
                             last_answer_at=NOW - timedelta(days=25), exam_week=True,
                             slow_z=(2, 2, 2), risk=(.8, .9), exam_at=NOW, review_due_at=NOW)
    assert all(check.action is None for check in triggers.evaluate(inputs))
