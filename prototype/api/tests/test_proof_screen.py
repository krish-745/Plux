"""Proof-3 FP-6: the screens carry the evidence line, for a proven topic and for one not proven yet (no database)."""

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import AssessmentProof, Calibration
from prototype.api import strength, views


@pytest.fixture(autouse=True)
def _restore(monkeypatch):
    monkeypatch.setattr(strength, "topic_name", lambda t: t)  # the name lookup reads the database
    active = settings.ACTIVE.copy()
    settings.use("confident")
    yield
    settings.ACTIVE.clear()
    settings.ACTIVE.update(active)


def _feed(n):
    s = kt.init_skill("t", Calibration())
    for k in range(n):
        item = f"q{k}"
        proof = AssessmentProof(question_id=item, trust="person-checked", eligible=True, strong=True, unseen=True)
        s = kt.update_skill(s, 1.0, 1.2, item, float(k + 1), Calibration(), proof=proof)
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


@pytest.mark.parametrize("hint", ["reported", "recorded", None])
def test_submit_saves_proof_eligibility_for_a_trusted_question(client, hint):
    from prototype.api import engine, kg_read

    sid, topic = "S026", "memory_hierarchy"
    path = f"/api/students/{sid}/blocks/{topic}"
    client.post("/api/admin/reset").raise_for_status()
    block = client.get(path).raise_for_status().json()
    for item in block["questions"]:
        key = kg_read.key_for(item["question_id"])
        if key and key[0].format == "mcq" and key[0].gradable:
            response = min(key[0].correct)
            break
    else:
        pytest.fail("the seeded block has no gradable multiple-choice question")
    w = engine.world()
    before = w.store.state(sid, topic)
    if hint == "recorded":
        client.post(f"/api/items/{item['item_id']}/hint", json={"student_id": sid, "rung": 1}).raise_for_status()
    result = client.post(f"{path}/answers", json={"answers": [{
        "item_id": item["item_id"], "response": response, "seconds": 30, "hints": int(hint == "reported"),
    }]}).raise_for_status().json()
    assert result["recorded"] == 1 and result["results"][0]["correct"]
    proof = w.store.events(sid)[-1].proof
    assert proof.trust in engine.PROOF_TRUST
    assert proof.eligible is True  # low-rung hints still satisfy D019's bank gate
    assert proof.confident_eligible is (hint is None)
    after = w.store.state(sid, topic)
    assert after.assessments_taken == before.assessments_taken + 1
    assert after.predicted_mean != before.predicted_mean
    assert after.proof_checks == before.proof_checks + int(hint is None)
    assert (after.elo_theta == before.elo_theta) is (hint is not None)
    if hint:
        assert result["moved"]["before"]["evidence"] == result["moved"]["after"]["evidence"]
