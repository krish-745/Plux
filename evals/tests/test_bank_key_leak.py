"""Key-leak suite and held-prerequisite export on tiny fixtures."""

import json
import random

from evals.bank_quality import key_leak
from evals.learning_loop import held_prereqs
from evals.learning_loop.__main__ import main as loop_main


def _bank(tmp_path, rows):
    seed = tmp_path / "seed"
    (seed / "cs").mkdir(parents=True, exist_ok=True)
    (seed / "cs" / "kg_answers.json").write_text(json.dumps(rows))
    release = tmp_path / "release.json"
    release.write_text(json.dumps({"version": "bank v1", "counts": {"cs": []}}))
    return release, seed


def _leaky(n=40):
    # key is always the longest option, and the distractors follow the +-1/x2 recipe
    return [{"question_id": f"leak_{i:04d}", "answer": "C",
             "options": [str(i + 1), str(i - 1), str(i), str(i * 2)]} for i in range(n)]


def _clean(n=40):
    rng = random.Random(1)
    rows = []
    for i in range(n):
        key = rng.randrange(4)
        options = [f"opt{rng.randrange(10)}-{j}" for j in range(4)]
        rows.append({"question_id": f"clean_{i:04d}", "answer": "ABCD"[key], "options": options})
    return rows


def test_leaky_bank_fails(tmp_path):
    result = key_leak.run(*_bank(tmp_path, _leaky()))
    assert result["status"] == "FAIL"
    assert result["detail"]["fraction"] > key_leak.THRESHOLD
    assert "leak" in result["detail"]["by_template"]


def test_clean_bank_passes(tmp_path):
    result = key_leak.run(*_bank(tmp_path, _clean()))
    assert result["status"] == "PASS", result["summary"]


def test_missing_input_fails(tmp_path):
    assert key_leak.run(tmp_path / "nope.json", tmp_path)["status"] == "FAIL"
    release, seed = _bank(tmp_path, [])
    assert key_leak.run(release, seed)["status"] == "FAIL"
    release, _ = _bank(tmp_path, _clean())
    assert key_leak.run(release, tmp_path / "no-seed")["status"] == "FAIL"


def _row(student, skills, programme="P", goal="G"):
    return {"student": student, "effective_programme": programme, "effective_goal": goal,
            "first_week": {"held_on_and_offered_skills": skills}}


def test_held_prereq_ranking():
    def skill(name, pool, held):
        return {"skill": name, "eligible_pool": pool, "held_skills": held}

    rows = [
        _row("a", [skill("t_b", 0, ["x"]), skill("t_a", 0, ["x", "y"]), skill("ok", 3, ["x"])]),
        _row("b", [skill("t_b", 0, ["x"])]),
        _row("c", [skill("t_a", 0, [])]),
        _row("d", [skill("t_a", 0, ["z"])], programme="Q"),
        {"student": "e", "status": "error"},
    ]
    pairs = held_prereqs.aggregate(rows, name=lambda s: s.upper())
    assert [(p["topic_id"], p["programme"], p["learners_blocked"]) for p in pairs] == [
        ("t_b", "P", 2), ("t_a", "P", 1), ("t_a", "Q", 1)]
    assert pairs[0]["topic_name"] == "T_B" and pairs[0]["eligible_questions"] == 0
    header = held_prereqs.build_header(rows, pairs)
    assert header["first_weeks"] == 4 and header["first_weeks_with_empty_held_prereq"] == 3
    assert header["held_topic_empty_pool_pairs"] == 5


def test_held_prereq_cli_fails_closed(tmp_path):
    out = tmp_path / "out.json"
    argv = ["held-prereqs", "--release", str(tmp_path / "missing.json"), "--release-sha", "0" * 64,
            "--seed-dir", str(tmp_path), "--out", str(out)]
    assert loop_main(argv) == 1
    assert not out.exists()
