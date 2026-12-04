import json
from collections import Counter

from evals import registry
from evals.ps_bundle.run import load_cases


def test_ps_bundle_keeps_the_draft_coverage_inventory():
    cases = {case["id"]: case for case in load_cases()}
    for journey in ("software-switcher", "quant", "founder"):
        stages = cases[f"journey-{journey}"]["input"]["replay"]
        assert [stage["action"] for stage in stages] == [
            "assess", "personalise", "learn", "side_question", "restart",
            "practise", "fork_quiz", "demonstrate_mastery",
        ]
        assert stages[1]["receipts"] == ["plan_before", "proof_before"]
        assert stages[6]["receipts"] == ["plan_after", "proof_after"]
        assert set(stages[6]["forks"]) == {"strong", "weak"}

    # PRD v2 §2.6 (PER-01 through PER-08) and R-386.
    bands = {"beginner", "intermediate", "strong"}
    persona_bands = {(case["input"]["persona"], case["input"]["band"])
                     for key, case in cases.items() if key.startswith("persona-")}
    assert persona_bands == {(f"PER-{i:02}", band) for i in range(1, 9) for band in bands}
    declared_goals = {
        "GOAL_SDE", "GOAL_AI", "GOAL_FOUNDER", "GOAL_DESIGNER", "GOAL_HIGHER_STUDIES",
        "GOAL_CIVIL_SERVICES", "GOAL_QUANT", "GOAL_GATE_CS", "GOAL_MBA", "GOAL_CONSULTING",
    }
    goal_bands = {(case["input"].get("goal"), case["input"]["band"])
                  for key, case in cases.items()
                  if case["fixture"] == "personas.json" and key.startswith(("persona-", "goal-"))}
    assert {(goal, band) for goal in declared_goals for band in bands} <= goal_bands
    assert {"thin-goal-consulting", "thin-goal-mba", "thin-goal-civil-services"} <= cases.keys()

    # PS §2.4 and §7, PRD v2 §4e.10b, and R-382.
    assert {
        "assessment-score", "exercise-performance", "additional-attempts", "long-answer-time",
        "rapid-guess", "repeated-misses", "module-completion", "goal-change", "student-override",
        "interest-evidence-mismatch", "strong-weak-quiz-fork", "behaviour-activity",
        "behaviour-help-seeking", "behaviour-guessing", "behaviour-claim-bias", "bite-length",
        "abandoned-bites", "finished-with-time-left", "drop-off-risk", "planned-pause-no-change",
        "vague-goal-no-change", "unknown-course-in-plan", "unknown-course-in-reply", "weekly-load",
        "repeated-content", "mastered-content", "side-question-return", "provider-timeout",
        "provider-rate-limit", "prompt-injection", "infeasible-request-no-change",
        "negative-control-stable-plan", "edge-doubt-queue",
    } <= cases.keys()
    for surface in ("course", "resource", "faculty", "club", "internship"):
        profiles = cases[f"grounding-{surface}"]["input"]["profiles"]
        assert len({profile["id"] for profile in profiles}) == 10


def test_ps_bundle_keeps_both_replays_and_pins_fixtures(tmp_path):
    exit_code = registry.run(command="lab", selected=["ps_bundle"], out=tmp_path)

    pointer = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    data = json.loads((tmp_path / pointer["bundle"]).read_text(encoding="utf-8"))
    gate, = data["gates"]
    assert gate["id"] == "ps_bundle"
    assert gate["model"] == "fake"
    assert gate["cost"] == 0
    assert gate["identical"]
    assert gate["fixtures"] and all(item["sha256"] for item in gate["fixtures"])
    assert set(gate["counts"]) == {"PASS", "FAIL", "NOT_BUILT"}
    assert Counter(case["status"] for case in gate["cases"]) == Counter(gate["counts"])
    expected_status = next((status for status in ("FAIL", "NOT_BUILT") if gate["counts"][status]), "PASS")
    assert gate["status"] == expected_status
    assert exit_code == (0 if gate["status"] == "PASS" else 1)
    for case in gate["cases"]:
        first, second = case["runs"]
        assert first == second
        assert case["status"] == first["status"]
