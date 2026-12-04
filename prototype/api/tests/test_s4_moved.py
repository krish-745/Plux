"""S4: after a practice answer the page states the change in checks toward Proven, with the API's numbers."""

from __future__ import annotations

import pytest

from experiments.prototype_1_3 import settings as engine_settings


@pytest.fixture
def d017():
    """The checks wording is d017's. The live preset is `confident` (Proof-3), so this test is pinned to d017."""
    from prototype.api.engine import world

    engine_settings.use("d017")
    yield
    engine_settings.use(world().preset)


def _submit(client, sid="S026"):
    client.post("/api/admin/reset")
    t = client.get(f"/api/students/{sid}/today").json()
    b = client.get(f"/api/students/{sid}/blocks/{t['step']['topic']}").json()
    qs = [q for q in b["questions"] if q["gradable"] and not q["done"]]
    r = client.post(f"/api/students/{sid}/blocks/{b['topic']}/answers",
                    json={"answers": [{"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0]}
                                      for q in qs]}).json()
    return b, r


def test_a_submit_states_the_checks_toward_proven(client, d017):
    sid = "S026"
    b, r = _submit(client, sid)
    m = r["moved"]
    assert m and m["topic"] == b["topic"]
    assert m["gained"] == r["recorded"] == m["after"]["checks"] - m["before"]["checks"]
    need = m["after"]["checks_needed"]
    assert f"{min(m['after']['checks'], need)} of {need} checks" in m["words"] or m["words"].startswith("Proven")
    topic = next(x for x in client.get(f"/api/students/{sid}/model").json()["topics"] if x["topic"] == b["topic"])
    assert topic["progress"]["checks"] == m["after"]["checks"]  # the page's numbers are the model's numbers
    assert topic["progress"]["distinct_passes"] == m["after"]["distinct_passes"]


def test_a_submit_states_why_it_is_proven_or_not_yet_under_confident(client):
    """Proof-3: the live rule's line, the same words on the submit and on the topic's progress."""
    sid = "S026"
    b, r = _submit(client, sid)
    m = r["moved"]
    assert m["words"] == m["after"]["evidence"]
    assert m["words"].startswith(("Proven: right on", "Not proven yet:"))
    topic = next(x for x in client.get(f"/api/students/{sid}/model").json()["topics"] if x["topic"] == b["topic"])
    assert topic["progress"]["evidence"] == m["words"]
