import hashlib
import json
from types import SimpleNamespace

import pytest

from evals import proof_quality_t144 as t144
from evals.proof_quality import HALF_REPEAT_ARM, ROOT, FirstProofs, _verdict, summarize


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
    assert second["false_proven_rate"] == 0.5 and second["unscored_proofs"] == 1
    assert not report["complete_development_protocol"]
    with pytest.raises(ValueError, match="Duplicate replay"):
        summarize([row, row])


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
            "arms": {arm: {"proofs": 1} for arm in ("c", "d")},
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


def test_registered_shadows_share_sqlite_practice_trace_and_ignore_grade_priors(monkeypatch):
    from experiments.prototype_1_3 import settings
    from experiments.prototype_1_3.event_store import Store
    from experiments.prototype_1_3.schemas import AssessmentProof, Calibration, EvidenceEvent, StudentProfile

    monkeypatch.setattr(settings, "ACTIVE", dict(settings.PRESETS["d019"]))
    student, topic = "fixture", "topic"
    course = SimpleNamespace(teaches={topic: 1.0})
    store = Store(SimpleNamespace(micro={topic}, courses={"synthetic": course}), Calibration())
    try:
        store.add_student(StudentProfile(student_id=student, programme="CS", year=1, cgpa=9, goal_id="fixture",
                                         completed_courses={"synthetic": 0.99}))
        assert store.state(student, topic).module_completed
        assert not store.state(student, topic).proficiency_demonstrated
        observer = FirstProofs(store, compare_t144=True)
        for day in range(12):
            question = f"q{day % 3}"
            item = f"quiz_{question}__{topic}"
            event = EvidenceEvent(
                event_id=0, student_id=student, node_id=topic, item_id=item, timestamp_days=3 * day,
                signal_type="diagnostic_quiz", raw_score=100, attempts=1, time_spent_mins=1,
                proof=AssessmentProof(question_id=question, trust="machine-checked", eligible=True,
                                      strong=day < 3, unseen=day < 3),
            )
            observer.answers.append((item, 0.90))
            observer.record(event)
        result = observer.t144_result()
        assert len(store.events(student)) == 12
        assert result["arms"][t144.REFERENCE]["genuine_proofs"] == 1
        for arm in (t144.THREE_DISTINCT, t144.SPACED_DISTINCT):
            assert result["arms"][arm]["retained_genuine_proofs"] == 1
            assert result["arms"][arm]["attempted_topics"] == 1
        assert len(result["trace_sha256"]) == 64
    finally:
        store.db.close()


def test_shadow_gates_require_eligible_unhinted_passes_and_distinct_canonical_questions():
    gates = t144.ShadowGates()
    current = SimpleNamespace(proficiency_demonstrated=True)
    for check, (question, day, eligible, attempts, score) in enumerate((
        ("a", 0, True, 1, 100),
        ("b", 1, False, 1, 100),
        ("b", 2, True, 2, 100),
        ("b", 3, True, 1, 0),
        ("a", 4, True, 1, 100),
        ("b", 5, True, 1, 100),
        ("c", 6, True, 1, 100),
    ), 1):
        event = SimpleNamespace(
            proof=SimpleNamespace(eligible=eligible, question_id=question), attempts=attempts,
            raw_score=score, node_id="topic", timestamp_days=day,
        )
        gates.record(event, current, 0.80, check)
    assert gates.first[t144.SPACED_DISTINCT]["topic"].checks == 6
    assert gates.first[t144.THREE_DISTINCT]["topic"].checks == 7


@pytest.fixture
def registered_rows(monkeypatch):
    from evals.sim.model import Item
    from experiments.t020.loop import make_sim

    monkeypatch.setenv("HARNESS_PATH", str(ROOT))
    profiles = {f"fixture-{n:03}" for n in range(t144.DEVELOPMENT_SIZE)}
    mastery = {"known": .90, **{f"unknown-{n}": .20 for n in range(3)}}
    hidden = {
        "id": "fixture", "mastery": mastery, "claim_bias": 0,
        "sim": {"half_life_days": 14, "retained_floor": .7, "learning_rate": .03,
                "hint_propensity": .2, "misconceptions": {}},
    }
    attempted = set(mastery)
    arm_scores = {}
    for seed in t144.SEEDS:
        for variant in t144.SIMULATORS:
            sim = make_sim(hidden, seed, "proof-test", variant)
            proof_everywhere = {}
            for topic in mastery:
                sim.answer(Item(f"fixture:{topic}", topic, .5), 1)
                proof_everywhere[topic] = t144.FirstProof(sim.effective(topic, 1), 1)
            first = {arm: {"known": t144.FirstProof(sim.effective("known", 1), 3)} for arm in t144.ARMS}
            first[t144.THREE_DISTINCT] = proof_everywhere
            first[t144.SPACED_DISTINCT] = {"unknown-0": t144.FirstProof(.85, 4)}
            arm_scores[variant, seed] = t144.score_first_proofs(attempted, attempted, first)
    rows = [
        {"protocol": "T144", "simulator": sim, "seed": seed, "student": sid, "weeks": 8,
         "bank_revision": "synthetic", "runtime_revision": "fixture", "python_version": "fixture",
         "arms": arm_scores[sim, seed],
         "invalid_plans": 0, "final_verifier_violations": [],
         "trace_sha256": hashlib.sha256(f"{sim}:{seed}:{sid}".encode()).hexdigest()}
        for sid in sorted(profiles) for seed in t144.SEEDS for sim in t144.SIMULATORS
    ]
    return rows, profiles


def test_registered_comparison_rejects_prove_everywhere_fault_and_is_deterministic(registered_rows):
    rows, profiles = registered_rows
    report = t144.comparison_bundle(rows, profiles)
    assert report["complete_development_protocol"]
    assert report["arm_modes"]["fresh_proof_pool"] == "needs own plan replay"
    assert "fresh_proof_pool" not in report["pooled"]["arms"]
    fault = report["pooled"]["arms"][t144.THREE_DISTINCT]
    assert fault["false_proven_rate"] == {
        "numerator": 2376, "denominator": 3168, "value": 0.75,
        "ci95": {"lower": 0.75, "upper": 0.75, "estimable_draws": 2000},
    }
    assert report["candidate_status"][t144.THREE_DISTINCT] == "FAIL"
    alternate = report["pooled"]["arms"][t144.SPACED_DISTINCT]
    assert alternate["counts"]["genuine_proofs"] == 792
    assert alternate["genuine_retention"]["value"] == 0
    assert report["candidate_status"][t144.SPACED_DISTINCT] == "FAIL"
    assert report["eligible_candidates_ranked"] == [HALF_REPEAT_ARM]
    payload = json.dumps(report, sort_keys=True).encode()
    assert payload == json.dumps(t144.comparison_bundle(rows[::-1], profiles), sort_keys=True).encode()
    print(f"proof-everywhere fixture: 2376/3168 false (75.0%), FAIL; sha256={hashlib.sha256(payload).hexdigest()}")


def test_registered_comparison_fails_closed_on_missing_replay_or_truth(registered_rows):
    rows, profiles = registered_rows
    report = t144.comparison_bundle(rows[:-1], profiles)
    assert not report["full_development_grid"]
    assert set(report["candidate_status"].values()) == {"INCOMPLETE"}
    changed = {
        **rows[0], "arms": {**rows[0]["arms"], HALF_REPEAT_ARM: {
            **rows[0]["arms"][HALF_REPEAT_ARM], "proofs": 0, "genuine_proofs": 0,
            "unscored_proofs": 1, "checks_on_proven_topics": 0, "retained_genuine_proofs": 0,
        }},
    }
    report = t144.comparison_bundle([changed, *rows[1:]], profiles)
    assert report["full_development_grid"]
    assert set(report["candidate_status"].values()) == {"INCOMPLETE"}
    missing_score = {**rows[0], "arms": {arm: {} for arm in t144.ARMS}}
    with pytest.raises(ValueError, match="Incomplete T144 arm scores"):
        t144.comparison_bundle([missing_score, *rows[1:]], profiles)
