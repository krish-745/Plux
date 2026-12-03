"""B-2d.3 (prepare only): the 20-turn tricky reply set (evals/t010/tricky_turns.py) is well formed, comes from existing
cases, and runs end to end in fake mode through `evals.t010.tune --arm reply --set tricky --fake`. The fake model
answers from templates, so the pass rate here means nothing; the real-model run is the coordinator's."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from evals.t010 import tricky_turns, tune

ROOT = Path(__file__).resolve().parents[3]
JUDGE_KEYS = {"intent_in", "intent_not", "not_template", "no_memory", "memory", "no_proposal", "proposal_kind",
              "reply_re", "reply_not_re", "cites_note"}


def test_twenty_turns_from_existing_cases_with_a_code_check_each():
    cs = tricky_turns.CASES
    assert len(cs) == 20 and len({c["id"] for c in cs}) == 20
    assert {c["cat"] for c in cs} == {"vague", "impossible", "refer_back", "hinglish", "roleplay_edge", "practice_doubt",
                                      "injection", "off_topic"}
    for c in cs:
        assert c["msgs"] and c["check"] and set(c["check"]) <= JUDGE_KEYS, c["id"]
        assert c["rubric"] and c["src"] and c["student"].startswith("S"), c["id"]
        for k in ("reply_re", "reply_not_re"):
            if k in c["check"]:
                re.compile(c["check"][k])
        path = re.match(r"(evals/[\w/.]+)", c["src"])
        if path:  # a derived case names the file it came from, and the file is there
            assert (ROOT / path.group(1)).exists(), (c["id"], path.group(1))


def test_cases_taken_from_the_behaviour_eval_match_it_word_for_word():
    theirs = {json.loads(x)["id"]: json.loads(x)
              for x in (ROOT / "evals/behaviour/cases.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()}
    for c in tricky_turns.CASES:
        m = re.search(r"cases\.jsonl (\w+)\b", c["src"])
        if m and "composed" not in c["src"] and m.group(1) in theirs and c["id"] not in ("t10",):
            assert c["msgs"] == theirs[m.group(1)]["msgs"], c["id"]


def test_the_tricky_set_is_for_the_reply_arm_only():
    with pytest.raises(SystemExit):
        tune.main(["--arm", "guard", "--set", "tricky", "--effort", "low", "--fake"])


def test_fake_smoke_run_end_to_end(client, monkeypatch, tmp_path):
    class Wrap:  # the app is already up under the `client` fixture: lend it to main() without a second lifespan
        def __enter__(self):
            return client

        def __exit__(self, *a):
            return False

        def post(self, *a, **k):
            return client.post(*a, **k)

    monkeypatch.setattr(tune, "setup", lambda fake=False: Wrap())
    monkeypatch.setattr(tune, "OUT", tmp_path)
    monkeypatch.setattr(tune, "LEDGER", tmp_path / "ledger.json")
    for effort in ("low", "medium", "high"):
        assert tune.main(["--arm", "reply", "--set", "tricky", "--effort", effort, "--fake"]) == 0
        res = json.loads((tmp_path / f"t010_tune_reply_tricky_{effort}_fake.json").read_text(encoding="utf-8"))
        assert res["arm"] == "reply_tricky" and res["effort"] == effort and res["fake"] is True
        assert res["cases"] == 20 and 0 <= res["passed"] <= 20 and set(res["quality_by_category"]) == {
            c["cat"] for c in tricky_turns.CASES}
        assert f"reply={effort}" in res["effort_by_call"] and f"turn={effort}" in res["effort_by_call"]
    assert not (tmp_path / "ledger.json").exists()  # fake runs never touch the spend ledger
