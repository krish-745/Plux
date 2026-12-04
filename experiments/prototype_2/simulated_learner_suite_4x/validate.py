"""Full specification validator and multi-level coverage reporter for the 4x release."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from experiments.prototype_2.simulated_learner_suite_4x.learner_model import (
    QuestionBank,
    grade_response,
    parse_utc,
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _validate_lessons(bank, lessons, sessions, opportunities, events, by_case_question, split_by_case, entries) -> dict:
    by_id = {lesson["lesson_id"]: lesson for lesson in lessons}
    assert len(by_id) == len(lessons), "Duplicate lesson ID"
    checks = defaultdict(list)
    activity = defaultdict(list)
    for opp in opportunities.values():
        activity[opp["session_id"]].append((parse_utc(opp["presented_at"]), parse_utc(opp["closed_at"])))
        if "lesson_id" in opp:
            assert opp["lesson_id"] in by_id, "Check references unknown lesson"
            checks[opp["lesson_id"]].append(opp)

    scope_counts = Counter(len(outcomes) for outcomes in bank.learning_outcomes.values())
    totals = Counter({key: 0 for key in ("completed", "checks_submitted", "checks_correct", "active_ms")})
    by_scope, by_split = Counter(), Counter()
    for lesson in lessons:
        lesson_id = lesson["lesson_id"]
        session = sessions[lesson["session_id"]]
        case = session["case_id"]
        skill = lesson["skill_id"]
        course = bank.skill_by_id[skill]["course_id"]
        start, end = parse_utc(lesson["started_at"]), parse_utc(lesson["closed_at"])
        assert lesson["kind"] == "worked_example" and session["kind"] == "study"
        assert parse_utc(session["started_at"]) <= start < end <= parse_utc(session["ended_at"])
        assert entries[(case, course)] <= start
        assert lesson["active_ms"] == round((end - start).total_seconds() * 1000)
        activity[session["session_id"]].append((start, end))

        source_families, source_questions = set(), set()
        sources = lesson["source_opportunity_ids"]
        assert len(sources) == 2 and len(set(sources)) == 2, f"{lesson_id} needs two failed opportunities"
        for source_id in sources:
            source = opportunities[source_id]
            source_session = sessions[source["session_id"]]
            assert source_session["kind"] == "study" and source_session["case_id"] == case
            assert parse_utc(source["closed_at"]) <= start
            q = bank.question_by_id[source["question_id"]]
            assert q["skill_id"] == skill and q["id"] not in source_questions
            source_questions.add(q["id"])
            source_families.add(q["family"])
            first = next((e for e in events[source_id] if e["kind"] == "submission" and e["attempt_number"] == 1), None)
            assert first is not None and not first["is_correct"], "A worked example must follow first-attempt misses"

        assert len(checks[lesson_id]) == 1, "Each lesson needs one follow-up check"
        check, = checks[lesson_id]
        assert check["session_id"] == lesson["session_id"] and end <= parse_utc(check["presented_at"])
        q = bank.question_by_id[check["question_id"]]
        assert q["split"] == "practice" and q["skill_id"] == skill and q["family"] not in source_families
        check_at = parse_utc(check["presented_at"])
        assert not any(parse_utc(o["presented_at"]) < check_at for o in by_case_question[case, q["id"]])
        actions = events.get(check["opportunity_id"], ())
        assert len(actions) <= 1 and all(e["kind"] == "submission" and e["attempt_number"] == 1 for e in actions)
        totals["completed"] += 1
        totals["active_ms"] += lesson["active_ms"]
        totals["checks_submitted"] += bool(actions)
        totals["checks_correct"] += bool(actions and actions[0]["is_correct"])
        by_split[split_by_case[case]] += 1
        by_scope[len(bank.learning_outcomes[skill])] += 1

    for sid, blocks in activity.items():
        if sessions[sid]["kind"] == "study":
            ordered = sorted(blocks)
            assert all(
                left[1] <= right[0] for left, right in zip(ordered, ordered[1:], strict=False)
            ), f"Overlapping activity in {sid}"
    return {
        **totals,
        "skill_counts_by_outcomes": {str(n): scope_counts[n] for n in (1, 2, 3)},
        "lessons_by_outcomes": {str(n): by_scope[n] for n in (1, 2, 3)},
        "lessons_by_split": {key: by_split[key] for key in ("development", "evaluation")},
    }


def validate_release(bank_dir: Path, release_dir: Path) -> dict:
    """Validate all SIMULATED_LEARNER_DATA_SPEC.md constraints and multi-level coverage."""
    manifest = json.loads((release_dir / "manifest.json").read_text(encoding="utf-8"))
    has_lessons = "study_model" in manifest
    bank = QuestionBank(
        bank_dir, release_dir / "skill_scopes.jsonl" if has_lessons else None,
        durable_recall=manifest.get("study_model", {}).get("recall_model") == "durable_recall_v1",
    )
    assert has_lessons == ("lessons.jsonl" in manifest["files"]) == ("skill_scopes.jsonl" in manifest["files"])

    # 1. Manifest metadata & reference file hashes
    assert manifest["data_origin"] == "synthetic", "data_origin must be 'synthetic'"
    for ref_name, ref_meta in manifest["reference_files"].items():
        ref_path = bank.bank_dir / ref_name
        assert ref_path.exists(), f"Missing reference file {ref_name}"
        assert ref_meta["sha256"] == _sha256(ref_path), f"Reference SHA-256 mismatch for {ref_name}"

    for q in bank.questions:
        sk = bank.skill_by_id[q["skill_id"]]
        assert q["course_id"] == sk["course_id"], f"Question {q['id']} course mismatch"

    practice_qids = {q["id"] for q in bank.questions if q["split"] == "practice"}
    holdout_qids = {q["id"] for q in bank.questions if q["split"] == "holdout"}
    practice_fams = {q["family"] for q in bank.questions if q["split"] == "practice"}
    holdout_fams = {q["family"] for q in bank.questions if q["split"] == "holdout"}
    assert not (practice_qids & holdout_qids), "Practice and holdout share question IDs"
    assert not (practice_fams & holdout_fams), "Practice and holdout share question families"

    # Load and verify release files
    data: dict[str, list[dict]] = {}
    for fname, fmeta in manifest["files"].items():
        fpath = release_dir / fname
        assert fpath.exists(), f"Missing release file {fname}"
        rows = _read_jsonl(fpath)
        assert len(rows) == fmeta["row_count"], f"Row count mismatch for {fname}"
        assert _sha256(fpath) == fmeta["sha256"], f"SHA-256 mismatch for {fname}"
        data[fname] = rows

    learners = data["learners.jsonl"]
    cases = data["cases.jsonl"]
    course_entries = data["course_entries.jsonl"]
    availability = data["availability.jsonl"]
    assignments = data["assessment_assignments.jsonl"]
    sessions = data["sessions.jsonl"]
    opportunities = data["opportunities.jsonl"]
    events = data["events.jsonl"]
    priv_ref = data["private_reference.jsonl"]
    priv_ref_l2 = data.get("private_reference_l2.jsonl", [])
    priv_ref_l1 = data.get("private_reference_l1.jsonl", [])
    priv_profiles = data.get("private_learner_profiles.jsonl", [])

    def _unique(rows: list[dict], key: str, name: str) -> dict[str, dict]:
        out: dict[str, dict] = {}
        for r in rows:
            val = r[key]
            assert isinstance(val, str) and val, f"{name}.{key} must be nonempty string"
            assert val not in out, f"Duplicate {name}.{key}: {val}"
            out[val] = r
        return out

    learner_map = _unique(learners, "learner_id", "learners")
    case_map = _unique(cases, "case_id", "cases")
    win_map = _unique(availability, "window_id", "availability")
    asgn_map = _unique(assignments, "assignment_id", "assessment_assignments")
    ses_map = _unique(sessions, "session_id", "sessions")
    opp_map = _unique(opportunities, "opportunity_id", "opportunities")
    _unique(events, "event_id", "events")

    for l in learners:
        assert l["split"] in ("development", "evaluation")

    assert manifest["counts"]["learners_total"] == len(learners)
    assert manifest["counts"]["cases_total"] == len(cases)
    assert manifest["counts"]["learners_by_split"]["development"] == sum(1 for l in learners if l["split"] == "development")
    assert manifest["counts"]["learners_by_split"]["evaluation"] == sum(1 for l in learners if l["split"] == "evaluation")

    # 2. Cases & Learner splits
    case_bounds: dict[str, tuple] = {}
    for c in cases:
        assert c["learner_id"] in learner_map
        st, en = parse_utc(c["starts_at"]), parse_utc(c["ends_at"])
        assert st < en, f"Case {c['case_id']} starts_at >= ends_at"
        case_bounds[c["case_id"]] = (st, en)

    # 3. Course entries & optional L2 topic_self_reports
    valid_sr = {"unknown", "beginner", "intermediate", "advanced", None}
    case_course_entry: dict[tuple[str, str], object] = {}
    for ce in course_entries:
        cid_case = ce["case_id"]
        cid = ce["course_id"]
        assert cid_case in case_map
        assert cid in bank.skills_by_course
        key = (cid_case, cid)
        assert key not in case_course_entry, f"Duplicate course entry {key}"
        ent = parse_utc(ce["entered_at"])
        st, en = case_bounds[cid_case]
        assert st <= ent <= en, f"Course entry out of case bounds {key}"
        assert ce["self_report"] in valid_sr
        if "topic_self_reports" in ce and ce["topic_self_reports"] is not None:
            tsr = ce["topic_self_reports"]
            assert isinstance(tsr, dict), f"topic_self_reports must be dict in {key}"
            expected_l2s = set(bank.l2s_by_course.get(cid, []))
            assert set(tsr.keys()) == expected_l2s, f"L2 keys mismatch in {key}: {set(tsr.keys()) ^ expected_l2s}"
            for l2k, l2v in tsr.items():
                assert l2v in valid_sr, f"Invalid topic self_report {l2v!r} for {l2k}"
        case_course_entry[key] = ent

    # 4. Availability windows
    wins_by_case: dict[str, list[dict]] = defaultdict(list)
    for w in availability:
        assert w["case_id"] in case_map
        op, cl = parse_utc(w["opens_at"]), parse_utc(w["closes_at"])
        st, en = case_bounds[w["case_id"]]
        assert st <= op < cl <= en, f"Window {w['window_id']} out of case bounds"
        assert isinstance(w["available_ms"], int) and not isinstance(w["available_ms"], bool)
        assert 0 <= w["available_ms"] <= int((cl - op).total_seconds() * 1000) + 1
        wins_by_case[w["case_id"]].append(w)

    # 5. Held-out assignments
    ckpt_kinds: dict[str, str] = {}
    ckpt_bounds: dict[str, tuple] = {}
    ckpt_case: dict[str, str] = {}
    for a in assignments:
        cid_case = a["case_id"]
        assert cid_case in case_map
        assert a["checkpoint_kind"] in ("baseline", "interim", "final", "delayed")
        assert a["question_id"] in holdout_qids, f"Assignment {a['assignment_id']} uses non-holdout question"
        q = bank.question_by_id[a["question_id"]]
        op, cl = parse_utc(a["opens_at"]), parse_utc(a["closes_at"])
        st, en = case_bounds[cid_case]
        assert st <= op < cl <= en, f"Assignment {a['assignment_id']} out of case bounds"
        ent = case_course_entry.get((cid_case, q["course_id"]))
        assert ent is not None and ent <= op, f"Assignment {a['assignment_id']} before course entry"
        ckpt_id = a["checkpoint_id"]
        if ckpt_id in ckpt_case:
            assert ckpt_case[ckpt_id] == cid_case
            assert ckpt_kinds[ckpt_id] == a["checkpoint_kind"]
        else:
            ckpt_case[ckpt_id] = cid_case
            ckpt_kinds[ckpt_id] = a["checkpoint_kind"]
            ckpt_bounds[ckpt_id] = (op, cl)

    for a in assignments:
        if "reference_checkpoint_id" in a and a["reference_checkpoint_id"] is not None:
            ref_id = a["reference_checkpoint_id"]
            assert ref_id in ckpt_case and ckpt_case[ref_id] == a["case_id"]
            assert ckpt_bounds[ref_id][1] <= parse_utc(a["opens_at"])

    # 6. Sessions
    sessions_by_case: dict[str, list[dict]] = defaultdict(list)
    used_windows: set[str] = set()
    for s in sessions:
        assert s["case_id"] in case_map
        assert s["kind"] in ("study", "assessment")
        assert isinstance(s["trace_id"], str) and s["trace_id"]
        st_s, en_s = parse_utc(s["started_at"]), parse_utc(s["ended_at"])
        c_st, c_en = case_bounds[s["case_id"]]
        assert c_st <= st_s < en_s <= c_en, f"Session {s['session_id']} out of case bounds"
        if "window_id" in s and s["window_id"] is not None:
            assert s["kind"] == "study"
            w = win_map[s["window_id"]]
            assert w["case_id"] == s["case_id"]
            w_op, w_cl = parse_utc(w["opens_at"]), parse_utc(w["closes_at"])
            assert w_op <= st_s < en_s <= w_cl, f"Session {s['session_id']} outside window {w['window_id']}"
            assert int((en_s - st_s).total_seconds() * 1000) <= w["available_ms"] + 1
            used_windows.add(s["window_id"])
        sessions_by_case[s["case_id"]].append(s)

    for cid_case, slist in sessions_by_case.items():
        study_list = sorted((parse_utc(s["started_at"]), parse_utc(s["ended_at"]), s["session_id"]) for s in slist if s["kind"] == "study")
        for i in range(1, len(study_list)):
            assert study_list[i - 1][1] <= study_list[i][0], f"Overlapping study sessions in {cid_case}"

    # 7. Opportunities & Events
    evts_by_opp: dict[str, list[dict]] = defaultdict(list)
    for ev in events:
        assert ev["opportunity_id"] in opp_map
        evts_by_opp[ev["opportunity_id"]].append(ev)

    opps_by_asgn: dict[str, list[dict]] = defaultdict(list)
    opps_by_case_q: dict[tuple[str, str], list[dict]] = defaultdict(list)

    for opp in opportunities:
        s = ses_map[opp["session_id"]]
        cid_case = s["case_id"]
        q = bank.question_by_id[opp["question_id"]]
        pres, cl = parse_utc(opp["presented_at"]), parse_utc(opp["closed_at"])
        s_st, s_en = parse_utc(s["started_at"]), parse_utc(s["ended_at"])
        assert s_st <= pres <= cl <= s_en, f"Opportunity {opp['opportunity_id']} outside session bounds"
        assert opp["close_reason"] in ("submitted", "skipped", "not_covered", "abandoned")
        ent = case_course_entry.get((cid_case, q["course_id"]))
        assert ent is not None and ent <= pres, f"Opportunity {opp['opportunity_id']} before course entry"

        if s["kind"] == "assessment":
            assert "assignment_id" in opp and opp["assignment_id"] in asgn_map
            asgn = asgn_map[opp["assignment_id"]]
            assert asgn["case_id"] == cid_case
            assert asgn["question_id"] == opp["question_id"]
            assert q["id"] in holdout_qids
            a_op, a_cl = parse_utc(asgn["opens_at"]), parse_utc(asgn["closes_at"])
            assert a_op <= pres <= cl <= a_cl, "Assessment opportunity outside assignment window"
            opps_by_asgn[asgn["assignment_id"]].append(opp)
        else:
            assert "assignment_id" not in opp
            assert q["id"] in practice_qids

        opps_by_case_q[(cid_case, opp["question_id"])].append(opp)

        evts = sorted(evts_by_opp.get(opp["opportunity_id"], []), key=lambda e: e["event_index"])
        prev_t = pres
        subs: list[dict] = []
        hints: list[dict] = []
        for idx, ev in enumerate(evts, start=1):
            assert ev["event_index"] == idx, f"Non-contiguous event_index in {opp['opportunity_id']}"
            occ = parse_utc(ev["occurred_at"])
            assert prev_t <= occ <= cl, f"Event {ev['event_id']} out of order or outside opportunity bounds"
            prev_t = occ
            assert ev["kind"] in ("hint", "solution_reveal", "submission")
            if ev["kind"] == "hint":
                assert ev["hint_kind"] in ("nudge", "step")
                hints.append(ev)
            elif ev["kind"] == "submission":
                subs.append(ev)

        assert len(hints) <= 2, f"More than 2 hints in {opp['opportunity_id']}"
        for a_idx, sub in enumerate(subs, start=1):
            assert sub["attempt_number"] == a_idx, f"Non-contiguous attempt_number in {opp['opportunity_id']}"
            assert isinstance(sub["is_correct"], bool)
            assert grade_response(q, sub["response"]) == sub["is_correct"], f"Grade mismatch in {sub['event_id']}"
            ams = sub["active_ms"]
            assert ams is None or (isinstance(ams, int) and not isinstance(ams, bool) and ams >= 0)

        if opp["close_reason"] in ("skipped", "not_covered"):
            assert len(subs) == 0
        elif opp["close_reason"] == "submitted":
            assert len(subs) >= 1

    # 8. Multi-level private reference validation (L3, L2, L1)
    scale_docs = manifest.get("reference_scales", {})
    seen_ref_keys: set[tuple[str, str, str, str]] = set()
    for pr in priv_ref:
        assert pr["case_id"] in case_map
        assert pr["skill_id"] in bank.skill_by_id
        parse_utc(pr["observed_at"])
        sid_scale = pr["reference_scale_id"]
        assert sid_scale in scale_docs
        assert isinstance(pr["reference_value"], (int, float)) and not isinstance(pr["reference_value"], bool)
        assert 0.0 <= pr["reference_value"] <= 1.0
        rk = (pr["case_id"], pr["skill_id"], pr["observed_at"], sid_scale)
        assert rk not in seen_ref_keys
        seen_ref_keys.add(rk)

    seen_l2_keys: set[tuple[str, str, str, str]] = set()
    for pr2 in priv_ref_l2:
        assert pr2["case_id"] in case_map
        assert pr2["l2_id"] in bank.l2_by_id
        assert pr2["course_id"] == bank.l2_by_id[pr2["l2_id"]]["course_id"]
        parse_utc(pr2["observed_at"])
        assert pr2["reference_scale_id"] in scale_docs
        assert 0.0 <= pr2["reference_value"] <= 1.0
        rk2 = (pr2["case_id"], pr2["l2_id"], pr2["observed_at"], pr2["reference_scale_id"])
        assert rk2 not in seen_l2_keys
        seen_l2_keys.add(rk2)

    seen_l1_keys: set[tuple[str, str, str, str]] = set()
    for pr1 in priv_ref_l1:
        assert pr1["case_id"] in case_map
        assert pr1["course_id"] in bank.skills_by_course
        parse_utc(pr1["observed_at"])
        assert pr1["reference_scale_id"] in scale_docs
        assert 0.0 <= pr1["reference_value"] <= 1.0
        rk1 = (pr1["case_id"], pr1["course_id"], pr1["observed_at"], pr1["reference_scale_id"])
        assert rk1 not in seen_l1_keys
        seen_l1_keys.add(rk1)

    # 9. Coverage summary (explicit zero counts included)
    split_by_case = {c["case_id"]: learner_map[c["learner_id"]]["split"] for c in cases}
    lesson_summary = _validate_lessons(
        bank, data["lessons.jsonl"], ses_map, opp_map, evts_by_opp, opps_by_case_q, split_by_case, case_course_entry
    ) if has_lessons else None
    all_splits = ("development", "evaluation")
    all_courses = sorted(bank.skills_by_course.keys())
    all_l2s = sorted(bank.l2_by_id.keys())
    all_skills = sorted(bank.skill_by_id.keys())
    all_bands = ("easy", "medium", "hard")
    all_formats = ("numeric", "mcq", "msq")
    all_ckpts = ("baseline", "interim", "final", "delayed")
    all_self_reports = ("unknown", "beginner", "intermediate", "advanced", None)

    asgn_by_split = {sp: 0 for sp in all_splits}
    asgn_by_course = {c: 0 for c in all_courses}
    asgn_by_skill = {s: 0 for s in all_skills}
    asgn_by_band = {b: 0 for b in all_bands}
    asgn_by_fmt = {f: 0 for f in all_formats}
    asgn_by_ckpt = {k: 0 for k in all_ckpts}

    asgn_resp_by_split = {sp: 0 for sp in all_splits}
    asgn_resp_by_course = {c: 0 for c in all_courses}
    asgn_resp_by_skill = {s: 0 for s in all_skills}
    asgn_resp_by_band = {b: 0 for b in all_bands}
    asgn_resp_by_fmt = {f: 0 for f in all_formats}
    asgn_resp_by_ckpt = {k: 0 for k in all_ckpts}

    asgn_status_counts = {"answered": 0, "skipped": 0, "not_covered": 0, "abandoned": 0, "never_opened": 0}

    for a in assignments:
        sp = split_by_case[a["case_id"]]
        q = bank.question_by_id[a["question_id"]]
        ck = a["checkpoint_kind"]
        asgn_by_split[sp] += 1
        asgn_by_course[q["course_id"]] += 1
        asgn_by_skill[q["skill_id"]] += 1
        asgn_by_band[q["band"]] += 1
        asgn_by_fmt[q["format"]] += 1
        asgn_by_ckpt[ck] += 1

        linked = opps_by_asgn.get(a["assignment_id"], [])
        if not linked:
            asgn_status_counts["never_opened"] += 1
            continue
        assert len(linked) == 1
        opp = linked[0]
        if opp["close_reason"] == "submitted":
            asgn_status_counts["answered"] += 1
            asgn_resp_by_split[sp] += 1
            asgn_resp_by_course[q["course_id"]] += 1
            asgn_resp_by_skill[q["skill_id"]] += 1
            asgn_resp_by_band[q["band"]] += 1
            asgn_resp_by_fmt[q["format"]] += 1
            asgn_resp_by_ckpt[ck] += 1
        else:
            asgn_status_counts[opp["close_reason"]] += 1

    prac_opps_by_split = {sp: 0 for sp in all_splits}
    prac_opps_by_course = {c: 0 for c in all_courses}
    prac_opps_by_l2 = {l2: 0 for l2 in all_l2s}
    prac_opps_by_skill = {s: 0 for s in all_skills}
    prac_opps_by_band = {b: 0 for b in all_bands}
    prac_opps_by_fmt = {f: 0 for f in all_formats}

    prac_behavior = {
        "first_attempt_submissions": 0,
        "retry_submissions": 0,
        "hints_total": 0,
        "hints_before_first_attempt": 0,
        "hints_between_retries": 0,
        "solution_reveals": 0,
        "subsequent_presentations": 0,
        "missing_active_ms_submissions": 0,
        "measured_zero_ms_submissions": 0,
        "total_per_attempt_ms": 0,
        "wrong_answers_total": 0,
        "repeated_wrong_answers_on_skill_opps": 0,
    }

    seen_case_q_earliest: dict[tuple[str, str], datetime] = {}
    for (cid_case, qid), olist in opps_by_case_q.items():
        if len(olist) > 1:
            olist_sorted = sorted(olist, key=lambda o: parse_utc(o["presented_at"]))
            seen_case_q_earliest[(cid_case, qid)] = parse_utc(olist_sorted[0]["presented_at"])

    skill_wrong_counts_by_case: dict[tuple[str, str], int] = Counter()
    all_subs_summary = {
        "total_submissions": 0,
        "missing_active_ms": 0,
        "measured_zero_ms": 0,
        "total_per_attempt_ms": 0,
    }

    used_prac_qids: set[str] = set()
    used_hold_qids: set[str] = set()

    for opp in opportunities:
        s = ses_map[opp["session_id"]]
        q = bank.question_by_id[opp["question_id"]]
        sp = split_by_case[s["case_id"]]
        evts = sorted(evts_by_opp.get(opp["opportunity_id"], []), key=lambda e: e["event_index"])

        for ev in evts:
            if ev["kind"] == "submission":
                all_subs_summary["total_submissions"] += 1
                if ev["active_ms"] is None:
                    all_subs_summary["missing_active_ms"] += 1
                elif ev["active_ms"] == 0:
                    all_subs_summary["measured_zero_ms"] += 1
                else:
                    all_subs_summary["total_per_attempt_ms"] += ev["active_ms"]

        if s["kind"] != "study":
            used_hold_qids.add(q["id"])
            continue

        used_prac_qids.add(q["id"])
        prac_opps_by_split[sp] += 1
        prac_opps_by_course[q["course_id"]] += 1
        if "l2_id" in bank.skill_by_id[q["skill_id"]]:
            l2_k = bank.skill_by_id[q["skill_id"]]["l2_id"]
            if l2_k in prac_opps_by_l2:
                prac_opps_by_l2[l2_k] += 1
        prac_opps_by_skill[q["skill_id"]] += 1
        prac_opps_by_band[q["band"]] += 1
        prac_opps_by_fmt[q["format"]] += 1

        k_cq = (s["case_id"], q["id"])
        if k_cq in seen_case_q_earliest and parse_utc(opp["presented_at"]) > seen_case_q_earliest[k_cq]:
            prac_behavior["subsequent_presentations"] += 1

        saw_first_sub = False
        opp_had_wrong = False
        for ev in evts:
            kind = ev["kind"]
            if kind == "hint":
                prac_behavior["hints_total"] += 1
                if not saw_first_sub:
                    prac_behavior["hints_before_first_attempt"] += 1
                else:
                    prac_behavior["hints_between_retries"] += 1
            elif kind == "solution_reveal":
                prac_behavior["solution_reveals"] += 1
            elif kind == "submission":
                if not saw_first_sub:
                    prac_behavior["first_attempt_submissions"] += 1
                    saw_first_sub = True
                else:
                    prac_behavior["retry_submissions"] += 1

                if ev["active_ms"] is None:
                    prac_behavior["missing_active_ms_submissions"] += 1
                elif ev["active_ms"] == 0:
                    prac_behavior["measured_zero_ms_submissions"] += 1
                else:
                    prac_behavior["total_per_attempt_ms"] += ev["active_ms"]

                if not ev["is_correct"]:
                    prac_behavior["wrong_answers_total"] += 1
                    opp_had_wrong = True

        if opp_had_wrong:
            sk_key = (s["case_id"], q["skill_id"])
            skill_wrong_counts_by_case[sk_key] += 1
            if skill_wrong_counts_by_case[sk_key] >= 2:
                prac_behavior["repeated_wrong_answers_on_skill_opps"] += 1

    # Gaps between study sessions & missed availability windows
    missed_windows = len(availability) - len(used_windows)
    gaps_days: list[float] = []
    for cid_case, slist in sessions_by_case.items():
        st_sessions = sorted(parse_utc(s["started_at"]) for s in slist if s["kind"] == "study")
        for i in range(1, len(st_sessions)):
            gaps_days.append((st_sessions[i] - st_sessions[i - 1]).total_seconds() / 86400.0)

    sr_counts = {str(k): 0 for k in all_self_reports}
    l2_sr_counts = {str(k): 0 for k in all_self_reports}
    course_entries_by_course = {c: 0 for c in all_courses}
    for ce in course_entries:
        sr_counts[str(ce["self_report"])] += 1
        course_entries_by_course[ce["course_id"]] += 1
        for l2v in (ce.get("topic_self_reports") or {}).values():
            l2_sr_counts[str(l2v)] += 1

    arch_counts = Counter(p["archetype"] for p in priv_profiles)
    goal_counts = Counter(p.get("goal_id", "unknown") for p in priv_profiles)

    return {
        **({"lesson_coverage": lesson_summary} if has_lessons else {}),
        "validation_status": "PASSED",
        "counts": manifest["counts"],
        "row_counts": {k: v["row_count"] for k, v in manifest["files"].items()},
        "goal_distribution": dict(sorted(goal_counts.items())),
        "archetype_distribution": dict(sorted(arch_counts.items())),
        "course_entries_by_course": course_entries_by_course,
        "course_self_reports": sr_counts,
        "l2_topic_self_reports": l2_sr_counts,
        "bank_item_exercise": {
            "practice_questions_used": len(used_prac_qids),
            "practice_questions_total": len(practice_qids),
            "holdout_questions_used": len(used_hold_qids),
            "holdout_questions_total": len(holdout_qids),
        },
        "availability_and_gaps": {
            "total_availability_windows": len(availability),
            "attended_study_sessions": len(used_windows),
            "missed_availability_windows": missed_windows,
            "session_gaps_ge_5_days": sum(1 for g in gaps_days if g >= 5.0),
            "session_gaps_ge_7_days": sum(1 for g in gaps_days if g >= 7.0),
            "max_inter_session_gap_days": round(max(gaps_days) if gaps_days else 0.0, 2),
        },
        "assessment_assignments": {
            "total": len(assignments),
            "by_status": asgn_status_counts,
            "by_split": asgn_by_split,
            "by_course": asgn_by_course,
            "by_band": asgn_by_band,
            "by_format": asgn_by_fmt,
            "by_checkpoint": asgn_by_ckpt,
            "min_assignments_per_skill": min(asgn_by_skill.values()),
            "skills_with_zero_assignments": [s for s, c in asgn_by_skill.items() if c == 0],
        },
        "assessment_completed_responses": {
            "total": asgn_status_counts["answered"],
            "by_split": asgn_resp_by_split,
            "by_course": asgn_resp_by_course,
            "by_band": asgn_resp_by_band,
            "by_format": asgn_resp_by_fmt,
            "by_checkpoint": asgn_resp_by_ckpt,
            "min_responses_per_skill": min(asgn_resp_by_skill.values()),
            "skills_with_zero_responses": [s for s, c in asgn_resp_by_skill.items() if c == 0],
        },
        "practice_coverage": {
            "total_opportunities": sum(prac_opps_by_split.values()),
            "by_split": prac_opps_by_split,
            "by_course": prac_opps_by_course,
            "by_band": prac_opps_by_band,
            "by_format": prac_opps_by_fmt,
            "min_opps_per_l2_topic": min(prac_opps_by_l2.values()),
            "l2_topics_with_zero_opps": [k for k, c in prac_opps_by_l2.items() if c == 0],
            "min_opps_per_skill": min(prac_opps_by_skill.values()),
            "skills_with_zero_opps": [s for s, c in prac_opps_by_skill.items() if c == 0],
            "behaviors": prac_behavior,
        },
        "all_submissions_duration_accounting": all_subs_summary,
    }


def main() -> None:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="Validate 4x simulated learner release against SPEC")
    ap.add_argument("--bank-dir", type=Path, default=here / "expanded_bank")
    ap.add_argument("--release-dir", type=Path, default=here / "release")
    ap.add_argument("--write-report", type=Path)
    args = ap.parse_args()

    summary = validate_release(args.bank_dir, args.release_dir)
    report = args.write_report or args.release_dir / "coverage_summary.json"
    report.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
