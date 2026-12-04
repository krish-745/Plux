"""Proof-3 FP-6: the evidence line says why a topic is Proven, and why not yet."""

import re

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration


@pytest.fixture(autouse=True)
def _restore():
    settings.use("confident")
    yield
    settings.use("baseline")


def _feed(results):
    s = kt.init_skill("t", Calibration())
    for k, y in enumerate(results):
        item = f"q{k}"
        proof = AssessmentProof(question_id=item, trust="person-checked", eligible=True, strong=True, unseen=True)
        s = kt.update_skill(s, y, 1.2, item, float(k + 1), Calibration(), proof=proof)
    return s


def test_a_proven_topic_says_why():
    s = _feed([1.0] * 12)
    assert s.proficiency_demonstrated
    line = kt.proof_line(s)
    assert line["proven"] is True and line["more"] == 0
    assert line["words"].startswith("Proven: right on 12 different questions")
    assert "90% sure" in line["words"] and "at least 3 in 4" in line["words"]


def test_an_unproven_topic_says_how_many_more_steady_answers():
    s = _feed([1.0, 1.0])
    assert not s.proficiency_demonstrated
    line = kt.proof_line(s)
    assert line["proven"] is False and line["more"] >= 1
    assert line["words"].startswith("Not proven yet")
    assert f"{line['more']} more steady answer" in line["words"]
    # the number is honest: that many right answers on new questions prove it, one fewer does not
    assert _feed([1.0, 1.0] + [1.0] * line["more"]).proficiency_demonstrated
    assert not _feed([1.0, 1.0] + [1.0] * (line["more"] - 1)).proficiency_demonstrated


def test_a_latest_miss_is_named():
    line = kt.proof_line(_feed([1.0] * 12 + [0.0]))
    assert not line["proven"] and "latest answer" in line["words"]


def test_no_answers_yet_and_no_guilt_words():
    from prototype.api.strength import GUILT_WORDS

    for s in (_feed([]), _feed([1.0]), _feed([1.0, 0.0, 1.0]), _feed([1.0] * 12)):
        low = kt.proof_line(s)["words"].lower()
        assert not [g for g in GUILT_WORDS if re.search(rf"\b{re.escape(g)}\b", low)], low


def test_other_presets_have_no_confident_line():
    settings.use("d017")
    assert kt.proof_line(_feed([1.0] * 3)) is None
