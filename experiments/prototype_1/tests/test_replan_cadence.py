"""Re-plan cadence flag (E6): default is per event; 'session' gives the same plan at the session boundary."""

from __future__ import annotations

import pytest

from experiments.prototype_1 import kt_variants as V
from experiments.prototype_1 import realdata as R
from experiments.prototype_1.event_store import Store
from experiments.prototype_1.orchestrator import Buddy
from experiments.prototype_1.real_run import make_world, run_student
from experiments.prototype_1.rules import REAL_RULES
from experiments.prototype_1.schemas import Calibration


def test_default_is_per_event_and_bad_value_rejected():
    kg, _ = make_world()
    b = Buddy(Store(kg, Calibration()), rules=dict(REAL_RULES))
    assert b.replan == "event"
    with pytest.raises(ValueError):
        Buddy(Store(kg, Calibration()), replan="never")


def _run(replan):
    kg, c2l = make_world()
    p, h = R.read_student("N01")
    prof = R.profile_dict(p, kg, c2l)
    truth = R.leaf_truth(h, c2l, sorted(kg.micro), 0)
    with V.installed(V.VARIANTS["V7_floor_decay"]):
        st = Store(kg, Calibration())
        buddy = Buddy(st, rules=dict(REAL_RULES), replan=replan)
        st.reset_all([prof])
        log = run_student(buddy, "N01", truth, 1, 0, 0.0, 60.0)
        return st.latest_plan("N01")[1], log["events"], st.db.execute("SELECT COUNT(*) FROM plan_versions").fetchone()[0]


def test_session_boundary_plan_equals_per_event():
    a, ev_a, va = _run("event")
    c, ev_c, vc = _run("session")
    assert ev_a == ev_c and ev_a > 0
    assert a == c
    assert vc < va
