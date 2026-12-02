"""Proof-3 FP-6: the screens carry the evidence line, for a proven topic and for one not proven yet (no database)."""

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import Calibration
from prototype.api import strength, views


@pytest.fixture(autouse=True)
def _restore(monkeypatch):
    monkeypatch.setattr(strength, "topic_name", lambda t: t)  # the name lookup reads the database
    settings.use("confident")
    yield
    settings.use("baseline")


def _feed(n):
    s = kt.init_skill("t", Calibration())
    for k in range(n):
        s = kt.update_skill(s, 1.0, 1.2, f"q{k}", float(k + 1), Calibration())
    return s


def test_progress_carries_the_line_and_the_rule_it_measures():
    proven, early = views.progress(_feed(12)), views.progress(_feed(2))
    assert proven["evidence"].startswith("Proven: right on 12 different questions")
    assert early["evidence"].startswith("Not proven yet:") and "more steady answer" in early["evidence"]
    assert early["ability_needed"] == settings.CONF_BAR and proven["ability"] >= settings.CONF_BAR


def test_a_submit_states_the_line_for_both_cases():
    for n, start in ((12, "Proven: right on"), (2, "Not proven yet:")):
        after = strength.snapshot_of(_feed(n))
        m = strength.moved("memory_hierarchy", strength.snapshot_of(_feed(1)), after)
        assert m["words"].startswith(start) and m["words"] == after["evidence"]


def test_d017_keeps_its_own_wording():
    settings.use("d017")
    after = strength.snapshot_of(_feed(2))
    assert "evidence" not in after and "evidence" not in views.progress(_feed(2))
    assert strength.moved("t", after, after)["words"].endswith("checks toward Proven")
