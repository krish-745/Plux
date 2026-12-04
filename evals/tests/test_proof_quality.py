from types import SimpleNamespace

import pytest

from evals.proof_quality import HALF_REPEAT_ARM, FirstProofs, _verdict, summarize


def test_repeat_weight_applies_only_to_eligible_previously_answered_canonical_items():
    from evals.proof_quality import HalfRepeatProofs
    from experiments.prototype_1_3 import settings

    observed = []

    def apply(previous, event, calib):
        observed.append((previous, settings.ELO_K))
        return SimpleNamespace(proficiency_demonstrated=False)

    initial = SimpleNamespace(proficiency_demonstrated=False)
    store = SimpleNamespace(_apply=apply, calib=None)
    candidate = HalfRepeatProofs(store)
    normal = settings.ELO_K

    for item, topic, eligible in (
        ("quiz_q__topic1", "topic1", True),
        ("ex_q__topic2", "topic2", True),
        ("quiz_q__topic1", "topic1", False),
        ("quiz_other__topic1", "topic1", True),
    ):
        # An unseen=False flag can also mean the learner has seen a hint.
        proof = SimpleNamespace(eligible=eligible, unseen=False)
        event = SimpleNamespace(item_id=item, node_id=topic, proof=proof)
        candidate.record(event, initial, truth=0.8, checks=1)

    assert [weight for _, weight in observed] == [normal, normal / 2, normal, normal]
    assert observed[2][0] is not initial
    assert settings.ELO_K == normal
    assert candidate.result()["weighted_repeats"] == 1


def test_first_proof_counts_once_at_the_transition():
    states = iter([(False, False), (False, True), (True, False), (False, True)])
    event = SimpleNamespace(item_id="item", node_id="topic", signal_type="diagnostic_quiz", proof=None)

    def append(event):
        previous, current = next(states)
        return (
            event,
            SimpleNamespace(proficiency_demonstrated=previous),
            SimpleNamespace(proficiency_demonstrated=current),
        )

    observer = FirstProofs(SimpleNamespace(append_event=append))
    for truth in (0.6, 0.79, 0.75, 0.85):
        observer.answers.append(("item", truth))
        observer.record(event)
    assert observer.result() == {
        "events": 4,
        "eligible_evidence": 0,
        "proofs": 1,
        "false_proofs": 1,
        "checks_on_proven_topics": 2,
    }


def test_summary_preserves_zero_denominators_and_rejects_duplicate_rows():
    row = {
        "student": "S026", "simulator": "sim1", "seed": 0, "weeks": 8, "arms": {
            "c": {"proofs": 0, "false_proofs": 0},
            "d": {"proofs": 2, "false_proofs": 1, "unscored_proofs": 1},
        },
    }
    report = summarize([row])
    first, second = report["groups"]
    assert first["false_proven_rate"] is None and first["checks_per_proof"] is None
    assert first["false_proven_wilson95"] is None
    assert second["false_proven_rate"] == 0.5 and second["unscored_proofs"] == 1
    assert second["false_proven_wilson95"] == pytest.approx([0.09453, 0.90547], abs=1e-5)
    assert not report["complete_development_protocol"]
    with pytest.raises(ValueError, match="Duplicate replay"):
        summarize([row, row])
    with pytest.raises(ValueError, match="missing arm scores: d"):
        summarize([{**row, "arms": {"c": row["arms"]["c"]}}])
    with pytest.raises(ValueError, match="arm c, has invalid proof counts"):
        summarize([{**row, "arms": {**row["arms"], "c": {"proofs": 1}}}])


@pytest.fixture
def seed_zero_paired_rows(monkeypatch):
    profiles = [(f"profile-{index}", None) for index in range(132)]
    monkeypatch.setattr("evals.proof_quality.discover_dev_students", lambda: profiles)
    return [
        {
            "student": student, "simulator": simulator, "seed": 0, "weeks": 8,
            "compare_repeat_weight": True,
            "arms": {
                "c": {"proofs": 2, "false_proofs": 1, "checks_on_proven_topics": 6},
                HALF_REPEAT_ARM: {"proofs": 1, "false_proofs": 0, "checks_on_proven_topics": 4},
            },
        }
        for student, _ in profiles
        for simulator in ("sim1", "sim1b")
    ]


def test_paired_seed_zero_coverage_is_separate_from_three_seed_protocol(seed_zero_paired_rows):
    report = summarize(seed_zero_paired_rows)
    assert report["observed_seed_zero_pairs"] == 264
    assert report["complete_seed_zero_paired_coverage"]
    assert not report["complete_development_protocol"]
    assert "development_accuracy_verdict" not in report


def test_paired_seed_zero_coverage_requires_both_simulators_for_every_profile(seed_zero_paired_rows):
    report = summarize(seed_zero_paired_rows[:-1])
    assert report["observed_profiles"] == 132
    assert report["observed_seed_zero_pairs"] == 263
    assert not report["complete_seed_zero_paired_coverage"]

    replacement = {**seed_zero_paired_rows[-1], "student": "outside-development"}
    report = summarize([*seed_zero_paired_rows[:-1], replacement])
    assert report["observed_seed_zero_pairs"] == 264
    assert not report["complete_seed_zero_paired_coverage"]


def test_paired_seed_zero_coverage_requires_eight_weeks(seed_zero_paired_rows):
    report = summarize([{**row, "weeks": 7} for row in seed_zero_paired_rows])
    assert report["observed_seed_zero_pairs"] == 264
    assert not report["complete_seed_zero_paired_coverage"]


@pytest.mark.parametrize("missing_arm", ["c", HALF_REPEAT_ARM])
def test_non_blocked_paired_row_requires_both_arms(seed_zero_paired_rows, missing_arm):
    row = seed_zero_paired_rows[0]
    row["arms"].pop(missing_arm)
    with pytest.raises(ValueError, match=rf"Paired replay .*profile-0.*missing arm scores: {missing_arm}$"):
        summarize(seed_zero_paired_rows)


@pytest.mark.parametrize("with_scores", [False, True])
def test_blocked_paired_row_counts_for_coverage_and_is_excluded_from_proofs(seed_zero_paired_rows, with_scores):
    row = seed_zero_paired_rows[0]
    row["blocked"] = "planning timed out"
    if not with_scores:
        row.pop("arms")

    report = summarize(seed_zero_paired_rows)
    assert report["complete_seed_zero_paired_coverage"]
    assert report["observed_seed_zero_pairs"] == 264
    for metrics in (report["groups"], report["pooled_by_simulator"]):
        current, candidate = [arm for arm in metrics if arm["simulator"] == "sim1"]
        for arm in (current, candidate):
            assert (arm["replays"], arm["blocked"], arm["scored_replays"]) == (132, 1, 131)
        assert (current["proofs"], current["false_proofs"], current["genuine_proofs"]) == (262, 131, 131)
        assert (candidate["proofs"], candidate["false_proofs"], candidate["genuine_proofs"]) == (131, 0, 131)
        assert (current["checks_per_proof"], candidate["checks_per_proof"]) == (3, 4)


def test_legacy_release_verdict_requires_all_792_rows(seed_zero_paired_rows):
    rows = [
        {
            "student": row["student"], "simulator": row["simulator"], "seed": seed, "weeks": row["weeks"],
            "arms": {arm: {"proofs": 1, "false_proofs": 0} for arm in ("c", "d")},
        }
        for seed in (0, 1, 2)
        for row in seed_zero_paired_rows
    ]
    assert len(rows) == 792
    report = summarize(rows)
    assert report["complete_development_protocol"]
    assert report["development_accuracy_verdict"] == "pass"
    assert "complete_seed_zero_paired_coverage" not in report

    report = summarize(rows[:-1])
    assert not report["complete_development_protocol"]
    assert report["development_accuracy_verdict"] == "incomplete"


def test_development_verdict_uses_strict_live_bar_and_excludes_undefined_rates():
    live = {"arm": "c", "false_proven_rate": 0.05, "blocked": 0, "unscored_proofs": 0}
    shadow = {**live, "arm": "d"}
    assert _verdict(False, [live, shadow]) == "incomplete"
    assert _verdict(True, [live, shadow]) == "fail"
    assert _verdict(True, [{**live, "false_proven_rate": None}, shadow]) == "inconclusive"
    assert _verdict(True, [{**live, "false_proven_rate": 0.04}, shadow]) == "pass"


def test_final_verifier_uses_the_saved_plan_snapshot(monkeypatch):
    from evals import proof_quality
    from experiments.prototype_1_3 import verify

    plan = {"week": {"blocks": [{"micro": "topic"}]}}
    learner = SimpleNamespace(mastery={}, last_day={})
    clock = 0
    states = []
    submissions = iter([{"changed": True}, {"changed": False}, {"invalid": "rejected"}])
    store = SimpleNamespace(append_event=lambda event: None, planning_states=lambda sid: {"day": clock})

    def advance(sid, days):
        nonlocal clock
        clock += days

    def submit(sid, topic, answers):
        nonlocal clock
        clock += 1
        return next(submissions)

    w = SimpleNamespace(
        store=store, kg=object(), buddy=SimpleNamespace(rules={}), advance=advance, submit_block=submit,
        latest=lambda sid: (1, plan), profile=lambda sid: object(), states=store.planning_states,
    )
    monkeypatch.setattr(proof_quality, "_clone_student", lambda *args: "cloned")
    monkeypatch.setattr(proof_quality, "_drop_student", lambda *args: None)
    monkeypatch.setattr(proof_quality, "make_student", lambda *args: learner)
    monkeypatch.setattr(proof_quality, "ShadowProofs", lambda *args: SimpleNamespace(result=dict))
    monkeypatch.setattr(proof_quality, "graded_block", lambda *args: ([{}], []))
    monkeypatch.setattr(verify, "verify_plan", lambda plan, profile, kg, snapshot, rules: states.append(snapshot) or [])

    result = proof_quality.replay(w, None, "test", {}, 0, "sim1", weeks=3)

    assert clock == 24 and states == [{"day": 1}]
    assert result["invalid_plans"] == 1
    assert result["final_verifier_violations"] == []
