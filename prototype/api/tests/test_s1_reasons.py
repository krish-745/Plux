"""S1: one plain sentence per trigger, and no engine code on any screen (Part 8 H, B3 / S1)."""

from __future__ import annotations

import re
from pathlib import Path

from experiments.prototype_1_3 import orchestrator, triggers

from prototype.api import reasons

RAW = re.compile(r"NO_TRIGGER|\bT\d+_[A-Z]")
ENGINE = Path(orchestrator.__file__).parent
SEAM = Path(__file__).resolve().parents[1] / "engine.py"


def engine_triggers() -> set[str]:
    """Every trigger the engine can save a plan version under: the constants, PRIORITY, the string literals the
    orchestrator saves with, and the seam's own labels (engine.py)."""
    codes = {v for k, v in vars(triggers).items() if re.fullmatch(r"T\d", k)} | set(triggers.PRIORITY)
    codes |= set(re.findall(r'"(INIT|NO_TRIGGER)"', (ENGINE / "orchestrator.py").read_text(encoding="utf-8")))
    codes |= set(re.findall(r'"(NO_EVIDENCE|PLAN_INVALID)"', SEAM.read_text(encoding="utf-8")))
    return codes


def test_every_engine_trigger_has_a_sentence():
    codes = engine_triggers()
    assert len(codes) >= 10, codes  # T1-T7, INIT, NO_TRIGGER, and the seam's two
    missing = sorted(c for c in codes if c not in reasons.TRIGGERS)
    assert not missing, f"triggers with no sentence in reasons.py: {missing}"


def test_sentences_are_plain_and_never_carry_a_code():
    for code, (slug, clause, sentence) in reasons.TRIGGERS.items():
        for text in (slug, clause, sentence):
            assert text and not RAW.search(text), (code, text)
        assert sentence.endswith("."), code
        assert len(sentence.split()) <= 30, code
    assert len({v[0] for v in reasons.TRIGGERS.values()}) == len(reasons.TRIGGERS)


def test_scrub_turns_codes_into_words():
    out = reasons.scrub({"a": "NO_TRIGGER", "b": ["x T2_MICRO_STRUGGLE y"], "c": {"d": "T7_ADMIN_EDIT"}})
    assert not RAW.search(str(out)), out


def test_no_response_carries_a_raw_trigger_code(client):
    client.post("/api/admin/reset")
    bodies = []
    for sid, q in (("S028", "strong"), ("S026", "weak"), ("S013", "mixed")):
        bodies.append(client.post(f"/api/sim/{sid}/week", json={"quality": q}).text)
        bodies.append(client.post(f"/api/sim/{sid}/week", json={"quality": "weak"}).text)
    t = client.get("/api/students/S028/today").json()
    b = client.get(f"/api/students/S028/blocks/{t['step']['topic']}").json()
    qs = [q for q in b["questions"] if q["gradable"] and not q["done"]]
    bodies.append(client.post(f"/api/students/S028/blocks/{b['topic']}/answers",
                              json={"answers": [{"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0]}
                                                for q in qs]}).text)
    bodies.append(client.post("/api/students/S026/goal", json={"goal_id": "GOAL_SDE"}).text)
    bodies.append(client.post("/api/professor/turn", json={"student_id": "S028", "text": "why did my plan change?"}).text)
    bodies.append(client.get("/api/students/S028/changes/2/explanation").text)
    for sid in ("S028", "S026", "S013"):
        for path in ("today", "plan/week", "plan/semester", "history", "model", "options"):
            bodies.append(client.get(f"/api/students/{sid}/{path}").text)
    assert len(bodies) > 20
    assert not [x[:200] for x in bodies if RAW.search(x)]


def test_every_saved_version_has_a_trigger_with_a_sentence(client):
    """E12: 0 versions without a trigger. The engine labels some versions NO_TRIGGER; the API says so honestly."""
    from prototype.api.engine import world

    w = world()
    seen = {h["trigger"] for sid in ("S028", "S026", "S013") for h in w.store.plan_history(sid)}
    assert seen <= set(reasons.TRIGGERS), seen - set(reasons.TRIGGERS)
    slugs = {v[0] for v in reasons.TRIGGERS.values()}
    for sid in ("S028", "S026", "S013"):
        for card in client.get(f"/api/students/{sid}/history").json():
            assert card["why"] and not RAW.search(card["why"])
            assert card["trigger"] in slugs


def test_a_plan_item_says_why_it_is_there(client):
    wk = client.get("/api/students/S028/plan/week").json()
    assert wk["blocks"]
    for b in wk["blocks"]:
        assert b["why"] and not re.search(r"[A-Z]{4,}_", b["why"] + b["reason_words"])
        assert b["reason_words"] != b["reason"]
