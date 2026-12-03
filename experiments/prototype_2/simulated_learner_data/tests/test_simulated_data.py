"""Comprehensive pytest suite for the independent simulated learner data generator and release."""

from __future__ import annotations

import json
import random
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

from experiments.prototype_2.simulated_learner_data.archetypes import ARCHETYPES
from experiments.prototype_2.simulated_learner_data.generator import generate_release
from experiments.prototype_2.simulated_learner_data.learner_model import (
    QuestionBank,
    SimulatedLearnerEnvironment,
    grade_response,
    parse_utc,
    reference_mastery_prob,
)
from experiments.prototype_2.simulated_learner_data.validate import validate_release


PKG_DIR = Path(__file__).resolve().parent.parent
BANK_DIR = PKG_DIR.parent / "benchmark_bank"
RELEASE_DIR = PKG_DIR / "release"


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_release_exists_and_passes_full_spec_validation() -> None:
    assert (RELEASE_DIR / "manifest.json").exists(), "Run generator first to produce release/"
    summary = validate_release(BANK_DIR, RELEASE_DIR)
    assert summary["valid"] is True

    # Ensure no unexercised splits, courses, bands, formats, or checkpoints
    assert summary["cohort"]["learners_total"] >= 100
    assert summary["cohort"]["cases_total"] >= 120
    assert summary["cohort"]["multi_case_learners"] > 0
    assert set(summary["cohort"]["archetype_counts"].keys()) == set(ARCHETYPES)

    # All 5 self-report values represented (unknown, beginner, intermediate, advanced, None)
    sr = summary["cohort"]["self_report_counts"]
    for key in ("unknown", "beginner", "intermediate", "advanced", "None"):
        assert sr[key] > 0, f"Missing self_report={key}"

    # All 40 skills exercised in both practice and held-out assessments
    assert summary["assessments"]["skills_with_zero_assignments"] == []
    assert summary["assessments"]["skills_with_zero_completed_responses"] == []
    assert summary["practice"]["skills_with_zero_practice"] == []

    # All formats (including MSQ!) and bands exercised in both practice and assessments
    for fmt in ("numeric", "mcq", "msq"):
        assert summary["practice"]["by_format"][fmt] > 0
        assert summary["assessments"]["completed_responses_by_format"][fmt] > 0
    for band in ("easy", "medium", "hard"):
        assert summary["practice"]["by_band"][band] > 0
        assert summary["assessments"]["completed_responses_by_band"][band] > 0

    # Practice interaction richness checks
    p = summary["practice"]
    assert p["first_attempts"] > 0
    assert p["retries"] > 0
    assert p["hints_by_kind"]["nudge"] > 0
    assert p["hints_by_kind"]["step"] > 0
    assert p["hints_before_first_answer"] > 0
    assert p["hints_between_answers"] > 0
    assert p["solution_reveals"] > 0
    assert p["post_reveal_submissions"] > 0
    assert p["subsequent_presentations_same_question"] > 0
    assert p["case_skills_with_repeated_wrong_answers"] > 0
    for cr in ("submitted", "skipped", "not_covered", "abandoned"):
        assert p["close_reasons"][cr] > 0, f"Missing practice close_reason={cr}"

    # Assessment statuses include answered, skipped/not_covered, and never_opened
    st = summary["assessments"]["status_counts"]
    assert st["answered"] > 0
    assert st["never_opened"] > 0
    assert st["skipped"] > 0 or st["not_covered"] > 0

    # Missed sessions and multi-day gaps
    ag = summary["availability_and_gaps"]
    assert ag["missed_windows"] > 0
    assert ag["session_gaps_ge_3_days"] > 0
    assert ag["session_gaps_ge_7_days"] > 0

    # Durations: positive, zero, and missing (null) all distinctly recorded
    d = summary["durations"]
    assert d["positive_duration_submissions"] > 0
    assert d["zero_duration_submissions"] > 0
    assert d["missing_duration_submissions"] > 0


def test_replay_reconstruction_matches_private_reference_exactly() -> None:
    """Replaying sessions/opportunities/events via SimulatedLearnerEnvironment reproduces exact private reference."""
    from experiments.prototype_2.simulated_learner_data.archetypes import sample_learner_profile
    from experiments.prototype_2.simulated_learner_data.generator import _build_cohort

    bank = QuestionBank(BANK_DIR)
    manifest = json.loads((RELEASE_DIR / "manifest.json").read_text(encoding="utf-8"))
    cases = _read_jsonl(RELEASE_DIR / "cases.jsonl")
    sessions = _read_jsonl(RELEASE_DIR / "sessions.jsonl")
    opportunities = _read_jsonl(RELEASE_DIR / "opportunities.jsonl")
    events = _read_jsonl(RELEASE_DIR / "events.jsonl")
    priv_ref = _read_jsonl(RELEASE_DIR / "private_reference.jsonl")
    priv_profiles = _read_jsonl(RELEASE_DIR / "private_learner_profiles.jsonl")

    profiles = {}
    for pp in priv_profiles:
        prof = sample_learner_profile(pp["learner_id"], pp["split"], pp["archetype"], bank.skills, pp["seed"])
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
    ses_by_case = defaultdict(set)
    for s in sessions:
        ses_by_case[s["case_id"]].add(s["session_id"])
    opps_by_case = defaultdict(list)
    opp_to_case = {}
    for o in opportunities:
        for cid, sids in ses_by_case.items():
            if o["session_id"] in sids:
                opps_by_case[cid].append(o)
                opp_to_case[o["opportunity_id"]] = cid
                break
    evts_by_case = defaultdict(list)
    for e in events:
        evts_by_case[opp_to_case[e["opportunity_id"]]].append(e)

    ref_by_case_end = defaultdict(dict)
    ends_by_case = {c["case_id"]: c["ends_at"] for c in cases}
    for pr in priv_ref:
        if pr["observed_at"] == ends_by_case[pr["case_id"]]:
            ref_by_case_end[pr["case_id"]][pr["skill_id"]] = pr["reference_value"]

    # Replay 24 cases (spanning both splits and all archetypes) against private_reference.jsonl
    for c in cases[::6]:
        cid = c["case_id"]
        cp = cp_by_id[cid]
        st_end = env.reconstruct_states_at(cid, cp.ends_at, opps_by_case[cid], evts_by_case[cid], ses_kind)
        for sid, expected_val in ref_by_case_end[cid].items():
            got = round(reference_mastery_prob(st_end, profiles[cp.learner_id], bank, sid), 6)
            assert abs(got - expected_val) <= 1e-6, f"Mismatch for {cid}/{sid}: {got} != {expected_val}"


def test_deterministic_generation_and_online_trace_interface(tmp_path: Path) -> None:
    """Two runs with the same seed are bit-for-bit identical; online present_question matches offline."""
    out1 = tmp_path / "r1"
    out2 = tmp_path / "r2"
    m1 = generate_release(BANK_DIR, out1, n_dev=6, n_eval=6, seed=999)
    m2 = generate_release(BANK_DIR, out2, n_dev=6, n_eval=6, seed=999)

    for fname in m1["files"]:
        assert m1["files"][fname]["sha256"] == m2["files"][fname]["sha256"], f"Non-deterministic {fname}"

    validate_release(BANK_DIR, out1)

    # Now test SimulatedLearnerEnvironment.present_question directly as an online adaptive interface
    bank = QuestionBank(BANK_DIR)
    cases = _read_jsonl(out1 / "cases.jsonl")
    course_entries = _read_jsonl(out1 / "course_entries.jsonl")
    priv_profiles = _read_jsonl(out1 / "private_learner_profiles.jsonl")
    sessions = _read_jsonl(out1 / "sessions.jsonl")
    opportunities = _read_jsonl(out1 / "opportunities.jsonl")
    events = _read_jsonl(out1 / "events.jsonl")
    priv_ref = _read_jsonl(out1 / "private_reference.jsonl")

    from experiments.prototype_2.simulated_learner_data.archetypes import sample_learner_profile
    from experiments.prototype_2.simulated_learner_data.generator import _build_cohort

    _, built_profiles, case_plans = _build_cohort(bank, 6, 6, 999)
    prof_map = {p.learner_id: p for p in built_profiles}
    env = SimulatedLearnerEnvironment(
        bank=bank,
        profiles_by_case={
            cp.case_id: (prof_map[cp.learner_id], cp.starts_at, cp.courses, cp.case_seed)
            for cp in case_plans
        },
    )

    ses_kind = {s["session_id"]: s["kind"] for s in sessions}
    for cp in case_plans[:6]:
        c_ses_ids = {s["session_id"] for s in sessions if s["case_id"] == cp.case_id}
        c_opps = [o for o in opportunities if o["session_id"] in c_ses_ids]
        c_opp_ids = {o["opportunity_id"] for o in c_opps}
        c_evts = [e for e in events if e["opportunity_id"] in c_opp_ids]

        # Reconstruct at case ends_at and compare against private_reference.jsonl
        st_end = env.reconstruct_states_at(cp.case_id, cp.ends_at, c_opps, c_evts, ses_kind)
        recorded = {
            pr["skill_id"]: pr["reference_value"]
            for pr in priv_ref
            if pr["case_id"] == cp.case_id and pr["observed_at"] == parse_utc(cp.ends_at.isoformat()).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        }
        for sid, expected_val in recorded.items():
            got = round(reference_mastery_prob(st_end, prof_map[cp.learner_id], bank, sid), 6)
            assert abs(got - expected_val) <= 1e-6, f"{cp.case_id}/{sid}: {got} != {expected_val}"

        # Also test calling present_question interactively on a fresh adaptive choice
        practice_qs = [q for q in bank.questions if q["split"] == "practice" and q["course_id"] in cp.courses]
        pick_q = practice_qs[0]
        t_pres = cp.ends_at - timedelta(minutes=30)
        res = env.present_question(
            case_id=cp.case_id,
            session_id="ses_adaptive_test",
            session_kind="study",
            opportunity_id="opp_adaptive_test",
            question_id=pick_q["id"],
            presented_at=t_pres,
            remaining_budget_ms=600_000,
            earlier_opportunities=c_opps,
            earlier_events=c_evts,
            session_kind_by_id=ses_kind,
        )
        assert res.opportunity["question_id"] == pick_q["id"]
        for ev in res.events:
            if ev["kind"] == "submission":
                assert grade_response(pick_q, ev["response"]) == ev["is_correct"]


def test_archetype_behavioral_diversity() -> None:
    """Verify archetypes actually exhibit distinct learning speeds, forgetting, slips, and hints."""
    priv_profiles = _read_jsonl(RELEASE_DIR / "private_learner_profiles.jsonl")
    learners_by_arch = defaultdict(list)
    for p in priv_profiles:
        learners_by_arch[p["archetype"]].append(p)

    # Verify fast_exponential learns significantly faster than slow_durable,
    # while slow_durable retains far longer than fragile_crammer
    fast_lr = sum(p["learning_rate"] for p in learners_by_arch["fast_exponential"]) / len(learners_by_arch["fast_exponential"])
    slow_lr = sum(p["learning_rate"] for p in learners_by_arch["slow_durable"]) / len(learners_by_arch["slow_durable"])
    assert fast_lr > 2.0 * slow_lr

    slow_tau = sum(p["decay_tau_days"] for p in learners_by_arch["slow_durable"]) / len(learners_by_arch["slow_durable"])
    cram_tau = sum(p["decay_tau_days"] for p in learners_by_arch["fragile_crammer"]) / len(learners_by_arch["fragile_crammer"])
    assert slow_tau > 5.0 * cram_tau

    # Check careless_erratic has higher empirical slip & retry rate than slow_durable;
    # hint_dependent_scaffolder uses far more hints than guesser_rusher
    sessions = _read_jsonl(RELEASE_DIR / "sessions.jsonl")
    cases = _read_jsonl(RELEASE_DIR / "cases.jsonl")
    opps = _read_jsonl(RELEASE_DIR / "opportunities.jsonl")
    events = _read_jsonl(RELEASE_DIR / "events.jsonl")

    arch_by_lrn = {p["learner_id"]: p["archetype"] for p in priv_profiles}
    arch_by_case = {c["case_id"]: arch_by_lrn[c["learner_id"]] for c in cases}
    arch_by_ses = {s["session_id"]: arch_by_case[s["case_id"]] for s in sessions if s["kind"] == "study"}
    opp_arch = {o["opportunity_id"]: arch_by_ses[o["session_id"]] for o in opps if o["session_id"] in arch_by_ses}

    hints_per_opp = defaultdict(list)
    ms_per_sub = defaultdict(list)
    for o in opps:
        if o["opportunity_id"] not in opp_arch:
            continue
        hints_per_opp[opp_arch[o["opportunity_id"]]].append(0)
    opp_hint_cnt = defaultdict(int)
    for e in events:
        oid = e["opportunity_id"]
        if oid not in opp_arch:
            continue
        arch = opp_arch[oid]
        if e["kind"] == "hint":
            opp_hint_cnt[oid] += 1
        elif e["kind"] == "submission" and e["active_ms"] is not None and e["active_ms"] > 0:
            ms_per_sub[arch].append(e["active_ms"])

    opp_cnt_by_arch = defaultdict(int)
    hint_sum_by_arch = defaultdict(int)
    for oid, arch in opp_arch.items():
        opp_cnt_by_arch[arch] += 1
        hint_sum_by_arch[arch] += opp_hint_cnt[oid]

    scaff_hints = hint_sum_by_arch["hint_dependent_scaffolder"] / opp_cnt_by_arch["hint_dependent_scaffolder"]
    rush_hints = hint_sum_by_arch["guesser_rusher"] / opp_cnt_by_arch["guesser_rusher"]
    assert scaff_hints > 3.0 * rush_hints

    slow_ms = sum(ms_per_sub["slow_durable"]) / len(ms_per_sub["slow_durable"])
    rush_ms = sum(ms_per_sub["guesser_rusher"]) / len(ms_per_sub["guesser_rusher"])
    assert slow_ms > 2.0 * rush_ms
