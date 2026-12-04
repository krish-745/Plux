"""Comprehensive pytest suite for the 4x multi-level expanded synthetic learner suite."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from experiments.prototype_2.simulated_learner_suite_4x.archetypes import ARCHETYPES, sample_learner_profile
from experiments.prototype_2.simulated_learner_suite_4x.generator import _build_cohort, generate_release
from experiments.prototype_2.simulated_learner_suite_4x.learner_model import (
    QuestionBank,
    SimulatedLearnerEnvironment,
    _apply_learning_step,
    grade_response,
    init_skill_states,
    parse_utc,
    reference_l1_mastery,
    reference_l2_mastery,
    reference_mastery_prob,
)
from experiments.prototype_2.simulated_learner_suite_4x.validate import validate_release


PKG_DIR = Path(__file__).resolve().parent.parent
BANK_DIR = PKG_DIR / "expanded_bank"
RELEASE_DIR = PKG_DIR / "release"
BASELINE_DATA_DIR = PKG_DIR / "baseline_1x" / "simulated_learner_data" / "release"
SCOPE_RELEASE_DIR = PKG_DIR / "release_scope_lessons"
DURABLE_RELEASE_DIR = PKG_DIR / "release_durable_recall"


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_expanded_bank_4x_structure_and_hierarchy() -> None:
    """Verify the 4x bank expands L0/L1/L2/L3 cleanly with zero practice/holdout leakage."""
    bank = QuestionBank(BANK_DIR)
    assert len(bank.goals) == 4
    assert len(bank.courses) == 8
    assert len(bank.topics_l2) == 58
    assert len(bank.skills) == 160
    assert len(bank.questions) == 5760

    # Prerequisite closure across all 160 L3 skills
    all_sids = set(bank.skill_by_id)
    for sk in bank.skills:
        for pre in sk["prerequisites"]:
            assert pre in all_sids, f"Missing prerequisite {pre} for {sk['skill_id']}"

    # Strict 6 questions per (skill, split, band)
    counts = defaultdict(int)
    for q in bank.questions:
        counts[(q["skill_id"], q["split"], q["band"])] += 1
    assert len(counts) == 160 * 2 * 3
    assert all(c == 6 for c in counts.values())

    # Strict family and prompt disjointness between practice and holdout
    prac_fams = {q["family"] for q in bank.questions if q["split"] == "practice"}
    hold_fams = {q["family"] for q in bank.questions if q["split"] == "holdout"}
    assert prac_fams.isdisjoint(hold_fams)


def test_release_4x_scale_and_full_spec_validation() -> None:
    """Validate 4x scale, multi-level L0-L3 coverage, topic_self_reports, and telemetry."""
    assert (RELEASE_DIR / "manifest.json").exists(), "Run generator first"
    summary = validate_release(BANK_DIR, RELEASE_DIR)
    assert summary["validation_status"] == "PASSED"

    # Exact 4x scale vs 1x baseline (480 learners / 576 cases, 8 courses, 58 L2, 160 L3)
    counts = summary["counts"]
    assert counts["learners_total"] == 480
    assert counts["learners_by_split"] == {"development": 160, "evaluation": 320}
    assert counts["cases_total"] == 576
    assert counts["cases_by_split"] == {"development": 192, "evaluation": 384}
    assert counts["l0_goals"] == 4
    assert counts["l1_courses"] == 8
    assert counts["l2_topics"] == 58
    assert counts["l3_skills"] == 160
    assert counts["questions_total"] == 5760

    # Check 4x opportunity & event volume vs 1x baseline
    base_manifest = json.loads((BASELINE_DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    base_opps = base_manifest["files"]["opportunities.jsonl"]["row_count"]
    base_evts = base_manifest["files"]["events.jsonl"]["row_count"]
    assert summary["row_counts"]["opportunities.jsonl"] >= 3.8 * base_opps
    assert summary["row_counts"]["events.jsonl"] >= 3.8 * base_evts

    # All 15 archetypes and all 4 L0 goals represented
    assert set(summary["archetype_distribution"].keys()) == set(ARCHETYPES)
    assert len(summary["goal_distribution"]) == 4

    # All 5 onboarding values at both L1 course level and L2 topic level
    for sr_map in (summary["course_self_reports"], summary["l2_topic_self_reports"]):
        for key in ("unknown", "beginner", "intermediate", "advanced", "None"):
            assert sr_map[key] > 0, f"Missing self_report={key}"

    # 100% coverage of all 8 courses, all 58 L2 topics, all 160 L3 skills, and all 5,760 bank items
    for cid, cnt in summary["course_entries_by_course"].items():
        assert cnt >= 80, f"Low course enrollment count for {cid}: {cnt}"
    assert summary["practice_coverage"]["skills_with_zero_opps"] == []
    assert summary["practice_coverage"]["l2_topics_with_zero_opps"] == []
    assert summary["assessment_assignments"]["skills_with_zero_assignments"] == []
    assert summary["assessment_completed_responses"]["skills_with_zero_responses"] == []
    assert summary["bank_item_exercise"]["practice_questions_used"] == 2880
    assert summary["bank_item_exercise"]["holdout_questions_used"] == 2880

    # All formats (numeric, mcq, msq), bands (easy, medium, hard), and checkpoints
    for fmt in ("numeric", "mcq", "msq"):
        assert summary["practice_coverage"]["by_format"][fmt] > 0
        assert summary["assessment_completed_responses"]["by_format"][fmt] > 0
    for band in ("easy", "medium", "hard"):
        assert summary["practice_coverage"]["by_band"][band] > 0
        assert summary["assessment_completed_responses"]["by_band"][band] > 0
    for ck in ("baseline", "interim", "final", "delayed"):
        assert summary["assessment_assignments"]["by_checkpoint"][ck] > 0
        assert summary["assessment_completed_responses"]["by_checkpoint"][ck] > 0

    # Practice behavior richness & duration missing/zero separation
    beh = summary["practice_coverage"]["behaviors"]
    assert beh["first_attempt_submissions"] > 0
    assert beh["retry_submissions"] > 0
    assert beh["hints_before_first_attempt"] > 0
    assert beh["hints_between_retries"] > 0
    assert beh["solution_reveals"] > 0
    assert beh["subsequent_presentations"] > 0
    assert beh["repeated_wrong_answers_on_skill_opps"] > 0

    dur = summary["all_submissions_duration_accounting"]
    assert dur["total_per_attempt_ms"] > 0
    assert dur["measured_zero_ms"] > 0
    assert dur["missing_active_ms"] > 0

    gaps = summary["availability_and_gaps"]
    assert gaps["missed_availability_windows"] > 0
    assert gaps["session_gaps_ge_5_days"] > 0
    assert gaps["session_gaps_ge_7_days"] > 0


@pytest.mark.parametrize(
    "release_dir", [RELEASE_DIR, SCOPE_RELEASE_DIR, DURABLE_RELEASE_DIR],
    ids=["original", "scope-and-lessons", "durable-recall"],
)
def test_multilevel_replay_equivalence_and_online_interface(release_dir: Path) -> None:
    """Replaying events matches L3, L2, and L1 private_reference files to 1e-6."""
    manifest = json.loads((release_dir / "manifest.json").read_text(encoding="utf-8"))
    scoped = "study_model" in manifest
    bank = QuestionBank(
        BANK_DIR, release_dir / "skill_scopes.jsonl" if scoped else None,
        durable_recall=manifest.get("study_model", {}).get("recall_model") == "durable_recall_v1",
    )
    cases = _read_jsonl(release_dir / "cases.jsonl")
    sessions = _read_jsonl(release_dir / "sessions.jsonl")
    opportunities = _read_jsonl(release_dir / "opportunities.jsonl")
    events = _read_jsonl(release_dir / "events.jsonl")
    priv_ref = _read_jsonl(release_dir / "private_reference.jsonl")
    priv_ref_l2 = _read_jsonl(release_dir / "private_reference_l2.jsonl")
    priv_ref_l1 = _read_jsonl(release_dir / "private_reference_l1.jsonl")
    priv_profiles = _read_jsonl(release_dir / "private_learner_profiles.jsonl")
    lessons = _read_jsonl(release_dir / "lessons.jsonl") if scoped else []

    course_ids = sorted(bank.skills_by_course.keys())
    profiles = {}
    for pp in priv_profiles:
        prof = sample_learner_profile(
            pp["learner_id"],
            pp["split"],
            pp["goal_id"],
            pp["archetype"],
            bank.skills,
            bank.topics_l2,
            course_ids,
            pp["seed"],
        )
        assert prof.to_json() == pp
        profiles[pp["learner_id"]] = prof

    n_dev = manifest["counts"]["learners_by_split"]["development"]
    n_eval = manifest["counts"]["learners_by_split"]["evaluation"]
    _, _, case_plans = _build_cohort(bank, n_dev, n_eval, manifest["generator_seed"])
    cp_by_id = {cp.case_id: cp for cp in case_plans}

    env = SimulatedLearnerEnvironment(
        bank=bank,
        profiles_by_case={
            cp.case_id: (profiles[cp.learner_id], cp.starts_at, cp.courses, cp.case_seed)
            for cp in case_plans
        },
    )

    ses_kind = {s["session_id"]: s["kind"] for s in sessions}
    ses_to_case = {s["session_id"]: s["case_id"] for s in sessions}
    lessons_by_case = defaultdict(list)
    for lesson in lessons:
        lessons_by_case[ses_to_case[lesson["session_id"]]].append(lesson)
    opps_by_case = defaultdict(list)
    opp_to_case = {}
    for o in opportunities:
        cid = ses_to_case[o["session_id"]]
        opps_by_case[cid].append(o)
        opp_to_case[o["opportunity_id"]] = cid
    evts_by_case = defaultdict(list)
    for e in events:
        evts_by_case[opp_to_case[e["opportunity_id"]]].append(e)

    ends_by_case = {c["case_id"]: c["ends_at"] for c in cases}
    ref_l3_end = defaultdict(dict)
    for pr in priv_ref:
        if pr["observed_at"] == ends_by_case[pr["case_id"]]:
            ref_l3_end[pr["case_id"]][pr["skill_id"]] = pr["reference_value"]

    ref_l2_end = defaultdict(dict)
    for pr2 in priv_ref_l2:
        if pr2["observed_at"] == ends_by_case[pr2["case_id"]]:
            ref_l2_end[pr2["case_id"]][pr2["l2_id"]] = pr2["reference_value"]

    ref_l1_end = defaultdict(dict)
    for pr1 in priv_ref_l1:
        if pr1["observed_at"] == ends_by_case[pr1["case_id"]]:
            ref_l1_end[pr1["case_id"]][pr1["course_id"]] = pr1["reference_value"]

    # Replay 32 stratified cases across both splits and all archetypes
    for c in cases[::18]:
        cid = c["case_id"]
        cp = cp_by_id[cid]
        prof = profiles[cp.learner_id]
        st_end = env.reconstruct_states_at(
            cid, cp.ends_at, opps_by_case[cid], evts_by_case[cid], ses_kind, earlier_lessons=lessons_by_case[cid]
        )
        for sid, expected_l3 in ref_l3_end[cid].items():
            got = round(reference_mastery_prob(st_end, prof, bank, sid), 6)
            assert abs(got - expected_l3) <= 1e-6, f"L3 mismatch for {cid}/{sid}: {got} != {expected_l3}"
        for l2_id, expected_l2 in ref_l2_end[cid].items():
            got2 = reference_l2_mastery(st_end, prof, bank, l2_id)
            assert got2 is not None and abs(got2 - expected_l2) <= 1e-6, f"L2 mismatch for {cid}/{l2_id}"
        for course_id, expected_l1 in ref_l1_end[cid].items():
            got1 = reference_l1_mastery(st_end, prof, bank, course_id)
            assert got1 is not None and abs(got1 - expected_l1) <= 1e-6, f"L1 mismatch for {cid}/{course_id}"


def test_scope_and_worked_example_change_learning_without_changing_question_difficulty() -> None:
    scoped = QuestionBank(BANK_DIR, PKG_DIR / "skill_scopes.jsonl")
    original = QuestionBank(BANK_DIR)
    skill = "c_break_continue"
    assert len(scoped.learning_outcomes[skill]) == 1
    assert len(scoped.learning_outcomes["fsm_design"]) == 3
    assert scoped.questions == original.questions
    _, profiles, cases = _build_cohort(scoped, 8, 8, 777)
    case = next(c for c in cases if "CSX02" in c.courses)
    profile = next(p for p in profiles if p.learner_id == case.learner_id)
    env = SimulatedLearnerEnvironment(scoped, {case.case_id: (profile, case.starts_at, case.courses, case.case_seed)})
    args = (profile, scoped, case.courses, case.starts_at, case.case_seed)
    without_example = init_skill_states(*args)
    with_example = init_skill_states(*args)
    at = case.starts_at
    assert env.present_lesson(case.case_id, "s", "l", skill, at, 1, with_example, source_opportunity_ids=()) is None
    assert with_example == without_example
    example = env.present_lesson(case.case_id, "s", "l", skill, at, 120_000, with_example, source_opportunity_ids=())
    closed_at = parse_utc(example["closed_at"])
    replayed = env.reconstruct_states_at(case.case_id, closed_at, [], [], {}, earlier_lessons=[example])
    assert with_example[skill] == replayed[skill]
    assert with_example[skill].conceptual > without_example[skill].conceptual

    question = next(q for q in scoped.questions if q["skill_id"] == skill and q["split"] == "practice")
    result = env.present_question(
        case.case_id, "s", "study", "probe", question["id"], closed_at, 180_000, [], [], {},
        lesson_id=example["lesson_id"], earlier_lessons=[example],
    )
    assert result.opportunity["lesson_id"] == example["lesson_id"]
    assert len(result.events) <= 1
    assert all(e["kind"] == "submission" and e["attempt_number"] == 1 for e in result.events)

    baseline_practice = init_skill_states(*args)
    scoped_practice = init_skill_states(*args)
    for states, bank in ((baseline_practice, original), (scoped_practice, scoped)):
        _apply_learning_step(
            states, profile, bank, skill, question, at, is_assessment=False, outcome_correct=True,
            hints_used=0, max_hint_kind=None, revealed_solution=False, attempts_count=1, had_submission=True,
        )
    assert scoped_practice[skill].conceptual > baseline_practice[skill].conceptual


def test_reference_uses_durable_learning_when_activation_has_faded() -> None:
    path = PKG_DIR / "skill_scopes.jsonl"
    previous, corrected = QuestionBank(BANK_DIR, path), QuestionBank(BANK_DIR, path, durable_recall=True)
    _, profiles, cases = _build_cohort(corrected, 8, 8, 777)
    case = next(c for c in cases if "CSX02" in c.courses)
    profile = replace(next(p for p in profiles if p.learner_id == case.learner_id),
                      slip_prob=0.05, scaffolding_dependency=0.07)
    states = init_skill_states(profile, corrected, case.courses, case.starts_at, case.case_seed)
    skill = "c_break_continue"
    for state in states.values():
        state.conceptual = state.base_conceptual = 0.98
        state.activation = state.base_activation = 0.0
        state.misconception = 0.0

    assert reference_mastery_prob(states, profile, previous, skill) < 0.80
    assert reference_mastery_prob(states, profile, corrected, skill) > 0.85
    question = next(q for q in corrected.questions if q["skill_id"] == skill and q["split"] == "holdout")
    before = replace(states[skill])
    _apply_learning_step(
        states, profile, corrected, skill, question, case.starts_at, is_assessment=True, outcome_correct=True,
        hints_used=0, max_hint_kind=None, revealed_solution=False, attempts_count=1, had_submission=True,
    )
    assert states[skill] == before


@pytest.mark.parametrize("scoped", [False, True], ids=["original", "scope-and-lessons"])
def test_deterministic_generation_and_online_present_question(tmp_path: Path, scoped: bool) -> None:
    """Two mini-runs with identical seeds match bit-for-bit and support online present_question."""
    out1 = tmp_path / "r1"
    out2 = tmp_path / "r2"
    scope_path = PKG_DIR / "skill_scopes.jsonl" if scoped else None
    m1 = generate_release(BANK_DIR, out1, n_dev=8, n_eval=8, seed=777, skill_scopes=scope_path)
    m2 = generate_release(BANK_DIR, out2, n_dev=8, n_eval=8, seed=777, skill_scopes=scope_path)
    for fname in m1["files"]:
        assert m1["files"][fname]["sha256"] == m2["files"][fname]["sha256"], f"Non-deterministic {fname}"

    validate_release(BANK_DIR, out1)

    bank = QuestionBank(BANK_DIR, scope_path)
    sessions = _read_jsonl(out1 / "sessions.jsonl")
    opportunities = _read_jsonl(out1 / "opportunities.jsonl")
    events = _read_jsonl(out1 / "events.jsonl")
    _, built_profiles, case_plans = _build_cohort(bank, 8, 8, 777)
    prof_map = {p.learner_id: p for p in built_profiles}

    env = SimulatedLearnerEnvironment(
        bank=bank,
        profiles_by_case={
            cp.case_id: (prof_map[cp.learner_id], cp.starts_at, cp.courses, cp.case_seed)
            for cp in case_plans
        },
    )
    ses_kind = {s["session_id"]: s["kind"] for s in sessions}
    cp = case_plans[0]
    c_ses_ids = {s["session_id"] for s in sessions if s["case_id"] == cp.case_id}
    c_opps = [o for o in opportunities if o["session_id"] in c_ses_ids]
    c_opp_ids = {o["opportunity_id"] for o in c_opps}
    c_evts = [e for e in events if e["opportunity_id"] in c_opp_ids]
    c_lessons = [l for l in _read_jsonl(out1 / "lessons.jsonl") if l["session_id"] in c_ses_ids] if scoped else []

    pick_q = next(q for q in bank.questions if q["split"] == "practice" and q["course_id"] in cp.courses)
    res = env.present_question(
        case_id=cp.case_id,
        session_id="ses_online_probe",
        session_kind="study",
        opportunity_id="opp_online_probe",
        question_id=pick_q["id"],
        presented_at=cp.ends_at - timedelta(minutes=25),
        remaining_budget_ms=600_000,
        earlier_opportunities=c_opps,
        earlier_events=c_evts,
        session_kind_by_id=ses_kind,
        earlier_lessons=c_lessons,
    )
    assert res.opportunity["question_id"] == pick_q["id"]
    for ev in res.events:
        if ev["kind"] == "submission":
            assert grade_response(pick_q, ev["response"]) == ev["is_correct"]


def test_archetype_behavioral_separation() -> None:
    """Verify archetypes show distinct learning speeds, forgetting, hints, and response times."""
    priv_profiles = _read_jsonl(RELEASE_DIR / "private_learner_profiles.jsonl")
    by_arch = defaultdict(list)
    for p in priv_profiles:
        by_arch[p["archetype"]].append(p)

    fast_lr = sum(p["learning_rate"] for p in by_arch["fast_exponential"]) / len(by_arch["fast_exponential"])
    slow_lr = sum(p["learning_rate"] for p in by_arch["slow_durable"]) / len(by_arch["slow_durable"])
    assert fast_lr > 2.0 * slow_lr

    slow_tau = sum(p["decay_tau_days"] for p in by_arch["slow_durable"]) / len(by_arch["slow_durable"])
    cram_tau = sum(p["decay_tau_days"] for p in by_arch["fragile_crammer"]) / len(by_arch["fragile_crammer"])
    assert slow_tau > 5.0 * cram_tau

    cases = _read_jsonl(RELEASE_DIR / "cases.jsonl")
    sessions = _read_jsonl(RELEASE_DIR / "sessions.jsonl")
    opps = _read_jsonl(RELEASE_DIR / "opportunities.jsonl")
    events = _read_jsonl(RELEASE_DIR / "events.jsonl")

    arch_by_lrn = {p["learner_id"]: p["archetype"] for p in priv_profiles}
    arch_by_case = {c["case_id"]: arch_by_lrn[c["learner_id"]] for c in cases}
    arch_by_ses = {s["session_id"]: arch_by_case[s["case_id"]] for s in sessions if s["kind"] == "study"}
    opp_arch = {o["opportunity_id"]: arch_by_ses[o["session_id"]] for o in opps if o["session_id"] in arch_by_ses}

    opp_hint_cnt = defaultdict(int)
    ms_per_sub = defaultdict(list)
    for e in events:
        oid = e["opportunity_id"]
        if oid not in opp_arch:
            continue
        arch = opp_arch[oid]
        if e["kind"] == "hint":
            opp_hint_cnt[oid] += 1
        elif e["kind"] == "submission" and e["active_ms"] is not None and e["active_ms"] > 0:
            ms_per_sub[arch].append(e["active_ms"])

    opp_cnt = defaultdict(int)
    hint_sum = defaultdict(int)
    for oid, arch in opp_arch.items():
        opp_cnt[arch] += 1
        hint_sum[arch] += opp_hint_cnt[oid]

    scaff_hints = hint_sum["hint_dependent_scaffolder"] / opp_cnt["hint_dependent_scaffolder"]
    rush_hints = hint_sum["guesser_rusher"] / opp_cnt["guesser_rusher"]
    assert scaff_hints > 3.0 * rush_hints

    slow_ms = sum(ms_per_sub["slow_durable"]) / len(ms_per_sub["slow_durable"])
    rush_ms = sum(ms_per_sub["guesser_rusher"]) / len(ms_per_sub["guesser_rusher"])
    assert slow_ms > 2.0 * rush_ms
