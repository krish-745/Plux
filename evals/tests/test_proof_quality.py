import hashlib
import json
import subprocess
from types import SimpleNamespace

import pytest

from evals import proof_quality_t144 as t144
from evals.proof_quality import HALF_REPEAT_ARM, ROOT, FirstProofs, _verdict, _write_report, summarize
from evals.proof_quality_trace import read_trace_sidecar, write_trace_sidecar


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


def test_registered_shadows_share_sqlite_practice_trace_and_ignore_grade_priors(monkeypatch, tmp_path):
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
        records = []
        observer = FirstProofs(store, compare_t144=True, trace_records=records)
        for day in range(12):
            question = f"q{day % 3}"
            item = f"quiz_{question}__{topic}"
            event = EvidenceEvent(
                event_id=0, student_id=student, node_id=topic, item_id=item, timestamp_days=3 * day,
                signal_type="diagnostic_quiz", raw_score=100, attempts=1, time_spent_mins=1,
                assessment_weight=12,
                proof=AssessmentProof(question_id=question, trust="machine-checked", eligible=True,
                                      strong=day < 3, unseen=day < 3),
            )
            observer.record_pool([{"item": {"id": item}}])
            observer.answers.append((item, 0.90))
            observer.record(event)
        result = observer.t144_result()
        assert len(store.events(student)) == 12
        assert result["expected_pool_items"] == result["submitted_pool_items"] == 12
        assert result["arms"][t144.REFERENCE]["genuine_proofs"] == 1
        for arm in (t144.THREE_DISTINCT, t144.SPACED_DISTINCT):
            assert result["arms"][arm]["retained_genuine_proofs"] == 1
            assert result["arms"][arm]["attempted_topics"] == 1
        assert len(result["trace_sha256"]) == 64
        row = {"student": student, "seed": 0, "simulator": "sim1", "weeks": 1, **result}
        receipt = write_trace_sidecar(tmp_path, row, records)
        assert receipt == write_trace_sidecar(tmp_path, row, records)
        trace = read_trace_sidecar(tmp_path, {**row, **receipt})
        assert [record["type"] for record in trace] == ["replay", "calibration"] + ["pool", "answer"] * 12
        assert trace[1]["calibration"] == store.calib.model_dump(mode="json")
        answers = trace[3::2]
        assert [answer["event"]["timestamp_days"] for answer in answers] == list(range(0, 36, 3))
        first_proof, = [answer for answer in answers if answer["d019_first_proof"]]
        assert first_proof["d019_proven"] and first_proof["simulated_mastery"] == 0.90
        assert first_proof["diagnostic_checks"] == observer.first[topic][1]
        event = answers[0]["event"]
        assert event == store.events(student)[0].model_dump(mode="json", exclude={"student_id", "event_id"})
        (tmp_path / receipt["trace_sidecar_file"]).write_bytes(b"wrong evidence")
        with pytest.raises(ValueError, match="SHA-256"):
            read_trace_sidecar(tmp_path, {**row, **receipt})
        with pytest.raises(ValueError, match="different evidence"):
            write_trace_sidecar(tmp_path, row, records)
    finally:
        store.db.close()


def test_blocked_replay_trace_contains_no_answers(tmp_path):
    row = {"student": "fixture", "seed": 2, "simulator": "sim1b", "weeks": 8, "blocked": "no plan"}
    row.update(write_trace_sidecar(tmp_path, row, []))
    header, = read_trace_sidecar(tmp_path, row)
    assert header["blocked"] is True


def test_missing_t144_plan_emits_blocked_rows_and_keeps_the_shard(monkeypatch, tmp_path):
    from evals import proof_quality
    from experiments.prototype_1_3.schemas import Calibration

    (tmp_path / "visible").mkdir()
    (tmp_path / "hidden").mkdir()
    profile = tmp_path / "visible" / "fixture.yaml"
    profile.write_text("{}\n")
    (tmp_path / "hidden" / profile.name).write_text("{}\n")
    dropped = []

    def latest(learner):
        raise KeyError(learner)

    w = SimpleNamespace(store=SimpleNamespace(append_event=lambda event: None, calib=Calibration()),
                        states=lambda learner: {}, latest=latest)
    monkeypatch.setattr(proof_quality, "_ensure_student_loaded", lambda *args: None)
    monkeypatch.setattr(proof_quality, "_clone_student", lambda *args: "cloned")
    monkeypatch.setattr(proof_quality, "_drop_student", lambda world, learner: dropped.append(learner))
    monkeypatch.setattr(proof_quality, "make_student", lambda *args: None)

    rows = list(proof_quality.dev_rows(w, None, [("fixture", profile)], [0, 1], 8,
                                      registration={"protocol": "T144"}, trace_dir=tmp_path,
                                      fixture_hashes={"fixture": hashlib.sha256(profile.read_bytes()).hexdigest()}))
    assert len(rows) == len(dropped) == 4
    for row in rows:
        assert row["blocked"] == "T144 replay has no saved plan" and "arms" not in row
        trace = read_trace_sidecar(tmp_path, row)
        assert trace[0]["blocked"] and [part["type"] for part in trace] == ["replay", "calibration"]

    with pytest.raises(KeyError, match="other"):
        proof_quality._latest_replay_plan(SimpleNamespace(latest=lambda _: {}["other"]), "cloned")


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


@pytest.mark.parametrize(("results", "single_item", "days"), [
    ([1.0] * 3, False, None),
    ([1.0] * 10, False, None),
    ([1.0] * 30, False, None),
    ([1.0, 0.0, 1.0] * 10, False, None),
    ([1.0, 1.0], False, None),
    ([1.0] * 20, True, None),
    ([1.0] * 25 + [0.0], False, None),
    ([0.6] * 5, False, None),
    ([1.0, 1.0], False, [1.0, 200.0]),
])
def test_confident_shadow_matches_lab_vectors(monkeypatch, results, single_item, days):
    from experiments.prototype_1_3 import kt_engine as kt, settings
    from experiments.prototype_1_3.event_store import Store
    from experiments.prototype_1_3.normalizer import normalize_signal
    from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent

    store = SimpleNamespace(calib=Calibration(), _apply=Store._apply)
    shadow = t144.ConfidentProofs(store)
    if not shadow.available:
        pytest.skip("The confident_elo lab transition is unavailable.")
    assert t144.CONFIDENT_SETTINGS == {
        "CONF_Z": 1.28, "CONF_BAR": 0.75, "CONF_PRIOR_VAR": 2.0, "CONF_DRIFT_PER_DAY": 0.01,
    }
    d019 = settings.PRESETS["d019"].copy()
    monkeypatch.setattr(settings, "ACTIVE", d019)
    original_constants = {name: getattr(settings, name) for name in t144.CONFIDENT_SETTINGS}
    expected_first = {}
    state = None
    for index, result in enumerate(results):
        item = "q0" if single_item else f"q{index % 5}"
        day = days[index] if days else float(index + 1)
        event = EvidenceEvent(
            event_id=index + 1, student_id="fixture", node_id="t", item_id=item, timestamp_days=day,
            signal_type="diagnostic_quiz", raw_score=result * 100, attempts=1,
            time_spent_mins=1, expected_time_mins=1,
        )
        effective_score, weight, _ = normalize_signal(event)
        with monkeypatch.context() as lab:
            lab.setattr(settings, "ACTIVE", settings.PRESETS["confident"].copy())
            for name, value in t144.CONFIDENT_SETTINGS.items():
                lab.setattr(settings, name, value)
            if state is None:
                state = kt.init_skill("t", store.calib)
            state = kt.update_skill(state, effective_score, weight, item, day, store.calib)
        truth = 0.5 + index / 100
        shadow.record(event, truth, index + 1)
        if not expected_first:
            assert shadow.states["t"].model_dump() == state.model_dump()
        if state.proficiency_demonstrated:
            expected_first.setdefault("t", t144.FirstProof(truth, index + 1))
        assert shadow.first == expected_first
        assert settings.ACTIVE is d019
        assert all(getattr(settings, name) == value for name, value in original_constants.items())


@pytest.fixture
def registered_rows(monkeypatch, tmp_path):
    from evals.sim.model import Item
    from experiments.t020.loop import make_sim

    monkeypatch.setenv("HARNESS_PATH", str(ROOT))
    profiles = {}
    for n in range(t144.DEVELOPMENT_SIZE):
        sid = f"fixture-{n:03}"
        profiles[sid] = tmp_path / f"{sid}.yaml"
        profiles[sid].write_text(f"id: {sid}\n")
    fixture_hashes = {sid: hashlib.sha256(path.read_bytes()).hexdigest() for sid, path in profiles.items()}
    combined = (json.dumps(fixture_hashes, sort_keys=True, separators=(",", ":")) + "\n").encode()
    manifest = ROOT / "kg" / "releases" / "bank_v37.json"
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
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
         "bank_revision": "v37", "runtime_revision": revision,
         "runtime_dirty": False, "python_version": "3.14.5",
         "bank_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
         "visible_fixture_sha256": fixture_hashes[sid], "visible_roster_sha256": hashlib.sha256(combined).hexdigest(),
         "arms": arm_scores[sim, seed],
         "expected_pool_items": 4, "submitted_pool_items": 4,
         "invalid_plans": 0, "final_verifier_violations": [],
         "trace_sha256": hashlib.sha256(f"{sim}:{seed}:{sid}".encode()).hexdigest()}
        for sid in sorted(profiles) for seed in t144.SEEDS for sim in t144.SIMULATORS
    ]
    return rows, profiles


def test_confident_arm_unavailable_and_legacy_rows_fail_closed(monkeypatch, registered_rows, capsys):
    from experiments.prototype_1_3 import kt_engine

    monkeypatch.delattr(kt_engine, "confident_update", raising=False)
    shadow = t144.ConfidentProofs(None)
    assert shadow.first is None
    shadow.record(SimpleNamespace(node_id="t"), 0.9, 1)
    rows, profiles = registered_rows
    first = dict.fromkeys(t144.ARMS, {})
    first[t144.CONFIDENT_ELO] = shadow.first
    marker = t144.score_first_proofs(set(), set(), first)[t144.CONFIDENT_ELO]
    assert marker == {"status": t144.NOT_BUILT}
    for row in rows:
        row["arms"] = {arm: row["arms"][arm] for arm in t144.ORIGINAL_ARMS}
    rows[0]["arms"][t144.CONFIDENT_ELO] = marker

    report = t144.comparison_bundle(rows, profiles)
    assert report["candidate_status"][t144.CONFIDENT_ELO] == t144.NOT_BUILT
    assert report["candidate_status"][HALF_REPEAT_ARM] == "PASS"
    assert not report["complete_development_protocol"]
    assert report["pooled"]["arms"][t144.CONFIDENT_ELO]["false_proven_rate"]["value"] is None
    assert _write_report(report, None) == 2
    assert json.loads(capsys.readouterr().out)["candidate_status"][t144.CONFIDENT_ELO] == t144.NOT_BUILT


def test_confident_fp8_limit_is_stricter_without_changing_original_arms(registered_rows):
    rows, profiles = registered_rows
    changed = []
    for index, row in enumerate(rows):
        scores = {arm: counts.copy() for arm, counts in row["arms"].items()}
        if index < 12:
            for arm in (t144.CONFIDENT_ELO, HALF_REPEAT_ARM):
                scores[arm].update(genuine_proofs=0, false_proofs=1, retained_genuine_proofs=0)
        changed.append({**row, "arms": scores})

    report = t144.comparison_bundle(changed, profiles)
    assert report["complete_development_protocol"]
    rate = report["pooled"]["arms"][t144.CONFIDENT_ELO]["false_proven_rate"]["value"]
    assert t144.FP8_FALSE_PROVEN_LIMIT < rate < t144.FALSE_PROVEN_LIMIT
    assert report["candidate_status"][t144.CONFIDENT_ELO] == "FAIL"
    assert report["candidate_status"][HALF_REPEAT_ARM] == "PASS"

    del changed[0]["arms"][t144.CONFIDENT_ELO]
    mixed = t144.comparison_bundle(changed, profiles)
    assert not mixed["complete_development_protocol"]
    assert mixed["candidate_status"][t144.CONFIDENT_ELO] == "INCOMPLETE"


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
    assert report["eligible_candidates_ranked"] == [HALF_REPEAT_ARM, t144.CONFIDENT_ELO]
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


@pytest.mark.parametrize(("field", "value"), [
    ("bank_revision", "unregistered"),
    ("bank_manifest_sha256", "0" * 64),
    ("bank_manifest_sha256", "1" * 64),
    ("runtime_revision", "garbage"),
    ("runtime_revision", "1" * 40),
    ("visible_fixture_sha256", "1" * 64),
    ("visible_roster_sha256", "1" * 64),
    ("trace_sha256", "0" * 64),
])
def test_registered_comparison_rejects_placeholder_or_wrong_provenance(registered_rows, field, value):
    rows, profiles = registered_rows
    with pytest.raises(ValueError, match="T144"):
        t144.comparison_bundle([{**row, field: value} for row in rows], profiles)


def test_registered_comparison_rejects_mismatched_runtime_shards(registered_rows):
    rows, profiles = registered_rows
    parent = subprocess.check_output(["git", "rev-parse", "HEAD^"], cwd=ROOT, text=True).strip()
    changed = {**rows[0], "runtime_revision": parent}
    with pytest.raises(ValueError, match="T144.*runtime"):
        t144.comparison_bundle([changed, *rows[1:]], profiles)


def test_registered_comparison_checks_visible_bytes_again(registered_rows):
    rows, profiles = registered_rows
    profiles[rows[0]["student"]].write_text("id: changed\n")
    with pytest.raises(ValueError, match="T144.*visible"):
        t144.comparison_bundle(rows, profiles)


def test_registered_comparison_rejects_a_dirty_runtime(registered_rows):
    rows, profiles = registered_rows
    report = t144.comparison_bundle([{**row, "runtime_dirty": True} for row in rows], profiles)
    assert report["runtime_dirty"] is True
    assert not report["complete_development_protocol"]
    assert set(report["candidate_status"].values()) == {"INCOMPLETE"}


def test_t144_measures_manifest_recorded_in_postgres(monkeypatch):
    from contextlib import nullcontext
    from prototype.api import db

    path = ROOT / "kg" / "releases" / "bank_v37.json"
    payload = path.read_bytes()
    manifest = json.loads(payload)
    current = {"version": 37, "sha": manifest["bank_sha"], "manifest": manifest}
    cursor = SimpleNamespace(execute=lambda sql: cursor, fetchone=lambda: current)
    monkeypatch.setattr(db, "cursor", lambda: nullcontext(cursor))

    assert t144.loaded_bank("v37") == {
        "bank_revision": "v37", "bank_manifest_sha256": hashlib.sha256(payload).hexdigest()
    }
    with pytest.raises(ValueError, match="loaded bank revision"):
        t144.loaded_bank("v36")
    current["manifest"] = {**manifest, "version": "bank v36"}
    with pytest.raises(ValueError, match="loaded bank manifest"):
        t144.loaded_bank("v37")


@pytest.mark.parametrize("missing", ["empty", "no-proofs", "unsubmitted"])
def test_registered_grid_requires_evidence_and_defined_metrics_per_cell(registered_rows, missing):
    rows, profiles = registered_rows
    changed = []
    for row in rows:
        if row["seed"] != 2 or row["simulator"] != "sim1b":
            changed.append(row)
            continue
        if missing == "unsubmitted":
            changed.append({**row, "expected_pool_items": 5})
        else:
            attempted = set() if missing == "empty" else {"a", "b", "c", "d"}
            scores = t144.score_first_proofs(attempted, attempted, {arm: {} for arm in t144.ARMS})
            changed.append({**row, "arms": scores, "expected_pool_items": len(attempted),
                            "submitted_pool_items": len(attempted)})
    report = t144.comparison_bundle(changed, profiles)
    assert report["full_development_grid"]
    assert not report["complete_development_protocol"]
    assert set(report["candidate_status"].values()) == {"INCOMPLETE"}
    cell = next(g for g in report["groups"] if (g["seed"], g["simulator"]) == (2, "sim1b"))
    assert cell["pool"]["expected_items"] == {"empty": 0, "no-proofs": 528, "unsubmitted": 660}[missing]
    assert cell["pool"]["submitted_items"] == (0 if missing == "empty" else 528)
    assert cell["pool"]["replays_with_missing_evidence"] == (132 if missing == "unsubmitted" else 0)
    assert cell["pool"]["replays_with_empty_pool"] == (132 if missing == "empty" else 0)
    assert cell["arms"][HALF_REPEAT_ARM]["verified_abstentions"] == (528 if missing == "no-proofs" else 0)


def test_t144_asymmetric_simulator_and_heterogeneous_student_control(monkeypatch, registered_rows):
    from evals import proof_quality

    rows, profiles = registered_rows
    for row in rows:
        student = int(row["student"].rsplit("-", 1)[-1])
        seed = row["seed"]
        # Cluster 6, 12 and 18 false proofs in the first sim1 students across the three seeds.
        # Each student proves zero, one or two genuine topics depending on the seed.
        false = row["simulator"] == "sim1" and student < (6, 12, 18)[seed]
        proof = {f"genuine-{i}": t144.FirstProof(.9, 3) for i in range((student + seed) % 3)}
        attempted = {"genuine-0", "genuine-1"}
        first = {arm: dict(proof) for arm in t144.ARMS}
        if false:
            attempted.add("false")
            first[HALF_REPEAT_ARM]["false"] = t144.FirstProof(.2, 3)
        row.update(arms=t144.score_first_proofs(attempted, attempted, first),
                   expected_pool_items=len(attempted), submitted_pool_items=len(attempted))
    monkeypatch.setattr(proof_quality, "discover_dev_students", lambda: list(profiles.items()))
    report = summarize(rows)
    assert report["complete_development_protocol"]
    pooled = report["pooled"]["arms"][HALF_REPEAT_ARM]["false_proven_rate"]
    assert (pooled["numerator"], pooled["denominator"]) == (36, 828)
    assert pooled["ci95"]["lower"] < pooled["value"] < pooled["ci95"]["upper"]
    by_sim = report["pooled_by_simulator"]
    for sim, expected in [("sim1", (36, 432)), ("sim1b", (0, 396))]:
        rate = by_sim[sim]["arms"][HALF_REPEAT_ARM]["false_proven_rate"]
        assert (rate["numerator"], rate["denominator"]) == expected
    for group in report["groups"]:
        false = (6, 12, 18)[group["seed"]] if group["simulator"] == "sim1" else 0
        rate = group["arms"][HALF_REPEAT_ARM]["false_proven_rate"]
        assert (rate["numerator"], rate["denominator"]) == (false, 132 + false)
    assert report["candidate_status"][HALF_REPEAT_ARM] == "FAIL"
    print("asymmetric fixture: 36/828 pooled, 36/432 sim1, 0/396 sim1b; FAIL")


def test_t144_report_writes_incomplete_receipt_and_exits_two(monkeypatch, tmp_path, registered_rows):
    from evals import proof_quality

    rows, profiles = registered_rows
    monkeypatch.setattr(proof_quality, "discover_dev_students", lambda: list(profiles.items()))
    shard, receipt = tmp_path / "shard.jsonl", tmp_path / "report.json"
    shard.write_text(json.dumps(rows[0]) + "\n")
    assert proof_quality.main(["--report", str(shard), "--comparison-out", str(receipt)]) == 2
    report = json.loads(receipt.read_text())
    assert set(report["candidate_status"].values()) == {"INCOMPLETE"}
