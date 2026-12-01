"""S3: a strength bar that fades with the clock, and copy with no guilt in it (PRN-08)."""

from __future__ import annotations

import json
import re

from prototype.api import strength

FLOOR = 0.30  # kt_variants Config.floor (V7) = mastery_p2.FLOOR


def _answer_a_block(client, sid):
    t = client.get(f"/api/students/{sid}/today").json()
    b = client.get(f"/api/students/{sid}/blocks/{t['step']['topic']}").json()
    qs = [q for q in b["questions"] if q["gradable"] and not q["done"]]
    r = client.post(f"/api/students/{sid}/blocks/{b['topic']}/answers",
                    json={"answers": [{"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0]}
                                      for q in qs]})
    assert r.status_code == 200
    return b["topic"]


def _bars(client, sid):
    return {t["topic"]: t["bar"] for t in client.get(f"/api/students/{sid}/model").json()["topics"] if t["bar"]}


def test_a_bar_is_lower_after_12_days_with_no_answers(client):
    client.post("/api/admin/reset")
    _answer_a_block(client, "S028")
    before = _bars(client, "S028")
    assert before
    client.post("/api/students/S028/clock/advance", json={"days": 12})
    after = _bars(client, "S028")
    assert set(before) == set(after)
    lower = [t for t in before if after[t]["value"] < before[t]["value"]]
    higher = [t for t in before if after[t]["value"] > before[t]["value"]]
    print(f"S3: {len(lower)} of {len(before)} bars lower after 12 days, {len(higher)} higher")
    # a topic can only fade down to the retained floor (V7's, and prototype 2's under P1_BELIEF=p2): a bar already at
    # or under it ("Needs a refresh") stays; every bar above it must fade
    above = [t for t in before if before[t]["value"] > FLOOR + 0.004]
    assert not higher
    assert set(above) <= set(lower), (above, lower)
    assert above or all(before[t]["band"] == "refresh" for t in before)
    assert all(after[t]["faded"] for t in lower)
    assert all(after[t]["at_last_check"] == before[t]["at_last_check"] for t in before)  # the stored belief is unchanged


def guilty(text: str) -> list[str]:
    return [w for w in strength.GUILT_WORDS if re.search(rf"\b{re.escape(w)}\b", text.lower())]


def test_no_copy_matches_the_guilt_word_list():
    assert strength.GUILT_WORDS
    assert not [(k, guilty(v)) for k, v in strength.COPY.items() if guilty(v)]
    assert guilty("you are behind and overdue")  # the list does catch guilt


def test_the_words_the_api_serves_are_free_of_guilt(client):
    body = client.get("/api/students/S028/model").json()
    shown = [t["bar"]["words"] for t in body["topics"] if t["bar"]] + [body["strength_note"]]
    assert shown and not [(s, guilty(s)) for s in shown if guilty(s)]
    assert not re.search(r"\bdays?\b", json.dumps([t["bar"]["words"] for t in body["topics"] if t["bar"]]))
