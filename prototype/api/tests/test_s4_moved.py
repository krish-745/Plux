"""S4: after a practice answer the page states the change in checks toward Proven, with the API's numbers."""

from __future__ import annotations


def test_a_submit_states_the_checks_toward_proven(client):
    client.post("/api/admin/reset")
    sid = "S026"
    t = client.get(f"/api/students/{sid}/today").json()
    b = client.get(f"/api/students/{sid}/blocks/{t['step']['topic']}").json()
    qs = [q for q in b["questions"] if q["gradable"] and not q["done"]]
    r = client.post(f"/api/students/{sid}/blocks/{b['topic']}/answers",
                    json={"answers": [{"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0]}
                                      for q in qs]}).json()
    m = r["moved"]
    assert m and m["topic"] == b["topic"]
    assert m["gained"] == r["recorded"] == m["after"]["checks"] - m["before"]["checks"]
    need = m["after"]["checks_needed"]
    assert f"{min(m['after']['checks'], need)} of {need} checks" in m["words"] or m["words"].startswith("Proven")
    topic = next(x for x in client.get(f"/api/students/{sid}/model").json()["topics"] if x["topic"] == b["topic"])
    assert topic["progress"]["checks"] == m["after"]["checks"]  # the page's numbers are the model's numbers
    assert topic["progress"]["distinct_passes"] == m["after"]["distinct_passes"]
