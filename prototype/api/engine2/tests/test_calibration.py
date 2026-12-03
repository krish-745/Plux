from dataclasses import replace
from datetime import timedelta

from experiments.prototype_2 import calibrate
from prototype.api.engine2.engine import Engine
from prototype.api.engine2.item_params import calibration

from .test_replay import answer_events


def test_calibrated_at_30_answers(shadow_db):
    event = answer_events(shadow_db)[0]
    engine = Engine(shadow_db)
    assert len(engine.kg.tags(event.question_id)) > 1
    for i in range(30):
        engine.on_event(replace(event, event_id=f"calibration-{i}", at=event.at + timedelta(minutes=i)))
        if i in (28, 29):
            version = calibrate.run(shadow_db)["version"]
            assert shadow_db.execute(
                "SELECT n_answers, calibrated FROM p2_item_param WHERE version = %s AND question_id = %s",
                (version, event.question_id),
            ).fetchone() == (i + 1, i == 29)


def test_no_percentile_with_4_calibrated_items():
    rows = {str(i): (float(i), .3, 30) for i in range(4)}
    assert all(r["percentile"] is None for r in calibration(rows, rows).values())
    rows["4"] = (4.0, .3, 30)
    assert [r["percentile"] for r in calibration(rows, rows).values()] == [0, 25, 50, 75, 100]
