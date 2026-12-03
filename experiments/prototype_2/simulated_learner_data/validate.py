"""Full specification validator and coverage summary reporter for SIMULATED_LEARNER_DATA_SPEC.md."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from experiments.prototype_2.simulated_learner_data.learner_model import (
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


def validate_release(bank_dir: Path, release_dir: Path) -> dict:
    """Validate every constraint in SIMULATED_LEARNER_DATA_SPEC.md and build coverage summary."""
    bank = QuestionBank(bank_dir)
    manifest = json.loads((release_dir / "manifest.json").read_text(encoding="utf-8"))

    # 1. Manifest metadata & reference file hashes
    assert manifest["data_origin"] == "synthetic", "data_origin must be 'synthetic'"
    assert manifest["reference_files"]["skills.json"]["sha256"] == _sha256(bank.skills_path)
    assert manifest["reference_files"]["questions.jsonl"]["sha256"] == _sha256(bank.questions_path)

    # Check every question's course matches its skill's course
    for q in bank.questions:
        sk = bank.skill_by_id[q["skill_id"]]
        assert q["course_id"] == sk["course_id"], f"Question {q['id']} course mismatch"

    practice_qids = {q["id"] for q in bank.questions if q["split"] == "practice"}
    holdout_qids = {q["id"] for q in bank.questions if q["split"] == "holdout"}
    practice_fams = {q["family"] for q in bank.questions if q["split"] == "practice"}
    holdout_fams = {q["family"] for q in bank.questions if q["split"] == "holdout"}
    assert not (practice_qids & holdout_qids), "Practice and holdout share question IDs"
    assert not (practice_fams & holdout_fams), "Practice and holdout share question families"

    # Load and hash-check all release files listed in manifest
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
    priv_profiles = data.get("private_learner_profiles.jsonl", [])

    # 2. Unique primary IDs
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

    # Manifest split counts
    assert manifest["counts"]["learners_total"] == len(learners)
    assert manifest["counts"]["cases_total"] == len(cases)
    assert manifest["counts"]["learners_by_split"]["development"] == sum(1 for l in learners if l["split"] == "development")
    assert manifest["counts"]["learners_by_split"]["evaluation"] == sum(1 for l in learners if l["split"] == "evaluation")

    # 3. Cases & Learner splits
    case_bounds: dict[str, tuple] = {}
    for c in cases:
        assert c["learner_id"] in learner_map
        st, en = parse_utc(c["starts_at"]), parse_utc(c["ends_at"])
        assert st < en, f"Case {c['case_id']} starts_at >= ends_at"
        case_bounds[c["case_id"]] = (st, en)

    # 4. Course entries
    case_course_entry: dict[tuple[str, str], object] = {}
    for ce in course_entries:
        cid_case = ce["case_id"]
        assert cid_case in case_map
        assert ce["course_id"] in bank.skills_by_course
        key = (cid_case, ce["course_id"])
        assert key not in case_course_entry, f"Duplicate course entry {key}"
        ent = parse_utc(ce["entered_at"])
        st, en = case_bounds[cid_case]
        assert st <= ent <= en, f"Course entry out of case bounds {key}"
        assert ce["self_report"] in ("unknown", "beginner", "intermediate", "advanced", None)
        case_course_entry[key] = ent

    # 5. Availability windows
    wins_by_case: dict[str, list[dict]] = defaultdict(list)
    for w in availability:
        assert w["case_id"] in case_map
        op, cl = parse_utc(w["opens_at"]), parse_utc(w["closes_at"])
        st, en = case_bounds[w["case_id"]]
        assert st <= op < cl <= en, f"Window {w['window_id']} out of case bounds"
        assert isinstance(w["available_ms"], int) and not isinstance(w["available_ms"], bool)
        assert 0 <= w["available_ms"] <= int((cl - op).total_seconds() * 1000) + 1
        wins_by_case[w["case_id"]].append(w)

    # 6. Held-out assignments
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

    # 7. Sessions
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

    # Check non-overlapping study sessions per case
    for cid_case, slist in sessions_by_case.items():
        study_list = sorted((parse_utc(s["started_at"]), parse_utc(s["ended_at"]), s["session_id"]) for s in slist if s["kind"] == "study")
        for i in range(1, len(study_list)):
            assert study_list[i - 1][1] <= study_list[i][0], f"Overlapping study sessions in {cid_case}"

    # 8. Opportunities & Events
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
            assert a_op <= pres <= cl <= a_cl, f"Assessment opportunity outside assignment window"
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
            assert len(subs) == 0, f"{opp['close_reason']} must have 0 submissions"
        elif opp["close_reason"] == "submitted":
            assert len(subs) >= 1, f"submitted must have >= 1 submission"

    # 9. Private reference checks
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

    # ------------------------------------------------------------------
    # Coverage Summary Report
    # ------------------------------------------------------------------
    split_by_case = {c["case_id"]: learner_map[c["learner_id"]]["split"] for c in cases}

    # Pre-populate explicit zero keys so unexercised slices are visible
    all_splits = ("development", "evaluation")
    all_courses = sorted(bank.skills_by_course.keys())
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
        asgn_by_split[sp] += 1
        asgn_by_course[q["course_id"]] += 1
        asgn_by_skill[q["skill_id"]] += 1
        asgn_by_band[q["band"]] += 1
        asgn_by_fmt[q["format"]] += 1
        asgn_by_ckpt[a["checkpoint_kind"]] += 1

        linked = opps_by_asgn.get(a["assignment_id"], [])
        if not linked:
            asgn_status_counts["never_opened"] += 1
        else:
            assert len(linked) == 1
            cr = linked[0]["close_reason"]
            if cr == "submitted":
                asgn_status_counts["answered"] += 1
                asgn_resp_by_split[sp] += 1
                asgn_resp_by_course[q["course_id"]] += 1
                asgn_resp_by_skill[q["skill_id"]] += 1
                asgn_resp_by_band[q["band"]] += 1
                asgn_resp_by_fmt[q["format"]] += 1
                asgn_resp_by_ckpt[a["checkpoint_kind"]] += 1
            else:
                asgn_status_counts[cr] += 1

    # Practice coverage & interaction breakdown
    practice_opps_total = 0
    practice_close_reasons = {"submitted": 0, "skipped": 0, "not_covered": 0, "abandoned": 0}
    practice_first_attempts = 0
    practice_retries = 0
    hints_before_first = 0
    hints_between_answers = 0
    hints_after_last = 0
    hints_nudge = 0
    hints_step = 0
    solution_reveals = 0
    post_reveal_submissions = 0
    subsequent_presentations = 0

    practice_by_split = {sp: 0 for sp in all_splits}
    practice_by_course = {c: 0 for c in all_courses}
    practice_by_skill = {s: 0 for s in all_skills}
    practice_by_band = {b: 0 for b in all_bands}
    practice_by_fmt = {f: 0 for f in all_formats}

    duration_missing = 0
    duration_zero = 0
    duration_positive = 0
    total_active_ms = 0

    # Track per-(case, skill) wrong answers for repeated wrong answers on a skill
    wrong_subs_per_case_skill: Counter[tuple[str, str]] = Counter()
    seen_case_q_ordered: set[tuple[str, str]] = set()

    ordered_opps = sorted(opportunities, key=lambda o: (parse_utc(o["presented_at"]), o["opportunity_id"]))
    for opp in ordered_opps:
        s = ses_map[opp["session_id"]]
        q = bank.question_by_id[opp["question_id"]]
        evts = sorted(evts_by_opp.get(opp["opportunity_id"], []), key=lambda e: e["event_index"])

        for ev in evts:
            if ev["kind"] == "submission":
                ams = ev["active_ms"]
                if ams is None:
                    duration_missing += 1
                elif ams == 0:
                    duration_zero += 1
                else:
                    duration_positive += 1
                    total_active_ms += ams
                if not ev["is_correct"]:
                    wrong_subs_per_case_skill[(s["case_id"], q["skill_id"])] += 1

        if s["kind"] != "study":
            continue

        practice_opps_total += 1
        practice_close_reasons[opp["close_reason"]] += 1
        sp = split_by_case[s["case_id"]]
        practice_by_split[sp] += 1
        practice_by_course[q["course_id"]] += 1
        practice_by_skill[q["skill_id"]] += 1
        practice_by_band[q["band"]] += 1
        practice_by_fmt[q["format"]] += 1

        cq_key = (s["case_id"], opp["question_id"])
        if cq_key in seen_case_q_ordered:
            subsequent_presentations += 1
        seen_case_q_ordered.add(cq_key)

        seen_sub = False
        seen_reveal = False
        sub_count = sum(1 for e in evts if e["kind"] == "submission")
        subs_seen_so_far = 0
        for ev in evts:
            if ev["kind"] == "hint":
                if ev["hint_kind"] == "nudge":
                    hints_nudge += 1
                else:
                    hints_step += 1
                if not seen_sub:
                    hints_before_first += 1
                elif subs_seen_so_far < sub_count:
                    hints_between_answers += 1
                else:
                    hints_after_last += 1
            elif ev["kind"] == "solution_reveal":
                solution_reveals += 1
                seen_reveal = True
            elif ev["kind"] == "submission":
                seen_sub = True
                subs_seen_so_far += 1
                if ev["attempt_number"] == 1:
                    practice_first_attempts += 1
                else:
                    practice_retries += 1
                if seen_reveal:
                    post_reveal_submissions += 1

    # Missed sessions and gaps between sessions
    missed_windows = len(availability) - len(used_windows)
    gap_days_list: list[float] = []
    gaps_ge_3d = 0
    gaps_ge_7d = 0
    for cid_case, slist in sessions_by_case.items():
        study_times = sorted(parse_utc(s["started_at"]) for s in slist if s["kind"] == "study")
        for i in range(1, len(study_times)):
            gd = (study_times[i] - study_times[i - 1]).total_seconds() / 86400.0
            gap_days_list.append(gd)
            if gd >= 3.0:
                gaps_ge_3d += 1
            if gd >= 7.0:
                gaps_ge_7d += 1

    case_skills_with_repeated_wrong = sum(1 for cnt in wrong_subs_per_case_skill.values() if cnt >= 2)
    self_report_counts = {str(k): 0 for k in all_self_reports}
    for ce in course_entries:
        self_report_counts[str(ce["self_report"])] += 1

    archetype_counts = Counter(p["archetype"] for p in priv_profiles)

    summary = {
        "valid": True,
        "cohort": {
            "learners_total": len(learners),
            "learners_by_split": manifest["counts"]["learners_by_split"],
            "cases_total": len(cases),
            "cases_by_split": manifest["counts"]["cases_by_split"],
            "multi_case_learners": sum(
                1 for cnt in Counter(c["learner_id"] for c in cases).values() if cnt > 1
            ),
            "archetype_counts": dict(sorted(archetype_counts.items())),
            "self_report_counts": self_report_counts,
        },
        "availability_and_gaps": {
            "total_windows": len(availability),
            "attended_study_sessions": sum(1 for s in sessions if s["kind"] == "study"),
            "missed_windows": missed_windows,
            "session_gaps_ge_3_days": gaps_ge_3d,
            "session_gaps_ge_7_days": gaps_ge_7d,
            "max_gap_days": round(max(gap_days_list), 2) if gap_days_list else 0.0,
        },
        "assessments": {
            "assignments_total": len(assignments),
            "status_counts": asgn_status_counts,
            "assignments_by_split": asgn_by_split,
            "assignments_by_course": asgn_by_course,
            "assignments_by_band": asgn_by_band,
            "assignments_by_format": asgn_by_fmt,
            "assignments_by_checkpoint": asgn_by_ckpt,
            "completed_responses_by_split": asgn_resp_by_split,
            "completed_responses_by_course": asgn_resp_by_course,
            "completed_responses_by_band": asgn_resp_by_band,
            "completed_responses_by_format": asgn_resp_by_fmt,
            "completed_responses_by_checkpoint": asgn_resp_by_ckpt,
            "skills_with_zero_assignments": [s for s, c in asgn_by_skill.items() if c == 0],
            "skills_with_zero_completed_responses": [s for s, c in asgn_resp_by_skill.items() if c == 0],
            "assignments_by_skill": asgn_by_skill,
            "completed_responses_by_skill": asgn_resp_by_skill,
        },
        "practice": {
            "opportunities_total": practice_opps_total,
            "close_reasons": practice_close_reasons,
            "first_attempts": practice_first_attempts,
            "retries": practice_retries,
            "hints_total": hints_nudge + hints_step,
            "hints_by_kind": {"nudge": hints_nudge, "step": hints_step},
            "hints_before_first_answer": hints_before_first,
            "hints_between_answers": hints_between_answers,
            "hints_after_last_answer": hints_after_last,
            "solution_reveals": solution_reveals,
            "post_reveal_submissions": post_reveal_submissions,
            "subsequent_presentations_same_question": subsequent_presentations,
            "case_skills_with_repeated_wrong_answers": case_skills_with_repeated_wrong,
            "by_split": practice_by_split,
            "by_course": practice_by_course,
            "by_band": practice_by_band,
            "by_format": practice_by_fmt,
            "skills_with_zero_practice": [s for s, c in practice_by_skill.items() if c == 0],
            "by_skill": practice_by_skill,
        },
        "durations": {
            "positive_duration_submissions": duration_positive,
            "zero_duration_submissions": duration_zero,
            "missing_duration_submissions": duration_missing,
            "total_observed_active_hours": round(total_active_ms / 3600000.0, 2),
        },
        "private_reference": {
            "rows": len(priv_ref),
            "reference_scale_id": list(scale_docs.keys()),
        },
    }
    return summary


def format_coverage_markdown(summary: dict) -> str:
    """Format validation and coverage summary into a clear Markdown report."""
    c = summary["cohort"]
    ag = summary["availability_and_gaps"]
    a = summary["assessments"]
    p = summary["practice"]
    d = summary["durations"]
    lines = [
        "# Simulated Learner Dataset Coverage & Validation Report",
        "",
        "Validation status: **PASSED** (all schema, hash, foreign-key, temporal, grading, and split checks passed).",
        "",
        "## 1. Cohort & Splits",
        f"- Learners: **{c['learners_total']}** (`development`: {c['learners_by_split']['development']}, `evaluation`: {c['learners_by_split']['evaluation']})",
        f"- Cases: **{c['cases_total']}** (`development`: {c['cases_by_split']['development']}, `evaluation`: {c['cases_by_split']['evaluation']}), multi-case learners: **{c['multi_case_learners']}**",
        f"- Self-reports: `{c['self_report_counts']}`",
        "",
        "### Archetypes",
        "| Archetype | Learners |",
        "| --- | ---: |",
    ]
    for arch, cnt in c["archetype_counts"].items():
        lines.append(f"| `{arch}` | {cnt} |")

    lines += [
        "",
        "## 2. Availability, Missed Sessions & Session Gaps",
        f"- Scheduled availability windows: **{ag['total_windows']}**",
        f"- Attended study sessions: **{ag['attended_study_sessions']}**",
        f"- Missed availability windows: **{ag['missed_windows']}**",
        f"- Inter-session gaps >= 3 days: **{ag['session_gaps_ge_3_days']}**",
        f"- Inter-session gaps >= 7 days: **{ag['session_gaps_ge_7_days']}** (max: **{ag['max_gap_days']}** days)",
        "",
        "## 3. Held-Out Assessments",
        f"- Total assignments: **{a['assignments_total']}**",
        f"- Outcome status counts: `{a['status_counts']}`",
        f"- Assignments by split: `{a['assignments_by_split']}` | Completed: `{a['completed_responses_by_split']}`",
        f"- Assignments by course: `{a['assignments_by_course']}` | Completed: `{a['completed_responses_by_course']}`",
        f"- Assignments by band: `{a['assignments_by_band']}` | Completed: `{a['completed_responses_by_band']}`",
        f"- Assignments by format: `{a['assignments_by_format']}` | Completed: `{a['completed_responses_by_format']}`",
        f"- Assignments by checkpoint: `{a['assignments_by_ckpt'] if 'assignments_by_ckpt' in a else a['assignments_by_checkpoint']}` | Completed: `{a['completed_responses_by_checkpoint']}`",
        f"- L3 skills with 0 assignments: `{a['skills_with_zero_assignments']}`",
        f"- L3 skills with 0 completed assessment responses: `{a['skills_with_zero_completed_responses']}`",
        "",
        "## 4. Practice Coverage & Interactions",
        f"- Practice opportunities: **{p['opportunities_total']}** (`close_reasons`: `{p['close_reasons']}`)",
        f"- First attempts: **{p['first_attempts']}**, Retries (`attempt_number >= 2`): **{p['retries']}**",
        f"- Hints total: **{p['hints_total']}** (`nudge`: {p['hints_by_kind']['nudge']}, `step`: {p['hints_by_kind']['step']})",
        f"- Hints before first submission: **{p['hints_before_first_answer']}**, between submissions: **{p['hints_between_answers']}**, after last: **{p['hints_after_last_answer']}**",
        f"- Solution reveals: **{p['solution_reveals']}**, post-reveal submissions: **{p['post_reveal_submissions']}**",
        f"- Subsequent presentations of same question: **{p['subsequent_presentations_same_question']}**",
        f"- (case, skill) pairs with >= 2 wrong answers: **{p['case_skills_with_repeated_wrong_answers']}**",
        f"- Practice by split: `{p['by_split']}`",
        f"- Practice by course: `{p['by_course']}`",
        f"- Practice by band: `{p['by_band']}`",
        f"- Practice by format: `{p['by_format']}`",
        f"- L3 skills with 0 practice opportunities: `{p['skills_with_zero_practice']}`",
        "",
        "## 5. Durations & Private Reference",
        f"- Submissions with positive `active_ms`: **{d['positive_duration_submissions']}**",
        f"- Submissions with zero `active_ms` (`0`): **{d['zero_duration_submissions']}**",
        f"- Submissions with missing `active_ms` (`null`): **{d['missing_duration_submissions']}**",
        f"- Total observed active attempt hours: **{d['total_observed_active_hours']} h**",
        f"- `private_reference.jsonl` rows: **{summary['private_reference']['rows']}** (`scales`: `{summary['private_reference']['reference_scale_id']}`)",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="Validate generated simulated learner dataset")
    ap.add_argument("--bank-dir", type=Path, default=here.parent / "benchmark_bank")
    ap.add_argument("--release-dir", type=Path, default=here / "release")
    ap.add_argument("--report-dir", type=Path, default=here)
    args = ap.parse_args()

    summary = validate_release(args.bank_dir, args.release_dir)
    report_md = format_coverage_markdown(summary)
    (args.report_dir / "coverage_report.md").write_text(report_md, encoding="utf-8")
    (args.report_dir / "coverage_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(report_md)


if __name__ == "__main__":
    main()
