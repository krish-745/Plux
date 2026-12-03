"""Audit initial learner plans for the 31 visible synthetic transcript records."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from evals.learning_loop.cohort import MINIMUM_POOL, _first_week
from evals.metamorphic import run as meta
from evals.students.records import counted, open_backlogs
from experiments.prototype_1_3 import macro, ordinance, realdata, transcript_rules
from experiments.prototype_1_3.schemas import StudentProfile

RECORDS = meta.ROOT / "evals" / "students" / "records"
STUDENTS = tuple(f"R{n:03d}" for n in range(1, 32))


def _issue(row, code, **detail):
    row["issues"].append({"code": code, **detail})


def _grade_status(attempt):
    if attempt.get("grade") in ("I", "X"):
        return "transitional"
    points = attempt.get("grade_point")
    if attempt.get("grade") == "F" or (points is not None and points < ordinance.PASS_GRADE_POINT):
        return "failed"
    return "unknown" if points is None else "passed"


def _attempt_ref(attempt):
    return {key: attempt.get(key) for key in ("code", "semester", "attempt", "grade", "grade_point")}


def _transcript_courses(raw, catalogue, aliases, row):
    attempts = raw["courses_completed"]
    grouped = defaultdict(list)
    for attempt in attempts:
        grouped[aliases.get(attempt["code"], attempt["code"])].append(attempt)
    best_for_cpi = {a.get("de_group") or a["code"]: _attempt_ref(a) for a in counted(attempts, raw["semester"] - 1)}
    backlog_codes = set(open_backlogs(attempts))
    if sorted(backlog_codes) != sorted(raw["backlogs"]):
        _issue(row, "source_backlog_mismatch", recomputed=sorted(backlog_codes))

    completions, courses = [], {}
    for code, group in sorted(grouped.items()):
        history = sorted(group, key=lambda a: (a["semester"], a["attempt"]))
        latest = history[-1]
        status = _grade_status(latest)
        credit = next((a for a in reversed(history) if _grade_status(a) in ("passed", "unknown")), None)
        source_codes = sorted({a["code"] for a in history})
        backlog = bool(backlog_codes.intersection(source_codes))
        loaded = code in catalogue
        courses[code] = {
            "source_codes": source_codes,
            "in_catalogue": loaded,
            "attempt_count": len(history),
            "latest_attempt": _attempt_ref(latest),
            "latest_status": status,
            "credit_attempt": _attempt_ref(credit) if credit is not None else None,
            "counts_as_open_backlog": backlog,
            "cpi_counted_attempt": best_for_cpi.get(latest.get("de_group") or latest["code"]),
        }
        if loaded and credit is not None:
            completions.append(credit)
            if _grade_status(credit) == "passed" and credit["grade_point"] / 10 == realdata.UNKNOWN_GRADE:
                _issue(row, "known_grade_matches_unknown_sentinel", course=code, grade_point=credit["grade_point"])
        if not loaded:
            _issue(row, "transcript_course_outside_catalogue", course=code, source_codes=source_codes)
        if len(source_codes) > 1:
            _issue(row, "transcript_alias_collision", course=code, source_codes=source_codes)
        if len(history) > 1:
            _issue(row, "repeat_history_unrepresented", course=code, attempts=len(history))
        if status == "transitional":
            _issue(row, "transitional_grade_unrepresented", course=code, grade=latest["grade"])
        if status == "unknown":
            _issue(row, "unknown_completion_grade", course=code)
        if credit is not None and credit is not latest:
            _issue(row, "latest_attempt_cannot_share_earned_credit_slot", course=code, latest_status=status)
        if backlog:
            _issue(row, "backlog_has_no_explicit_profile_field", course=code)
    return completions, courses


def _prior_low_cpi(terms):
    # The most recent CPI is already in profile.cgpa. Standing asks for the streak before it.
    count = 0
    for term in reversed(sorted(terms, key=lambda term: term["semester"])[:-1]):
        if term["cpi"] is None or term["cpi"] >= ordinance.MIN_CPI:
            break
        count += 1
    return count


def _adapt_profile(world, raw, aliases, row):
    from prototype.api import goal_graphs, programmes

    completions, row["courses"] = _transcript_courses(raw, world.kg.courses, aliases, row)
    # The adapter expects open electives and extra-credit room. The fixtures carry named curricular
    # slots and unused total registration capacity. Keep those values in the receipt and use schema defaults.
    constraints = dict(raw["constraints"])
    for source, adapter_key, profile_key in (
        ("de_groups_left", "open_elective_slots_left", "remaining_open_electives"),
        ("credit_headroom_this_sem", "credit_headroom_next_sem", "next_sem_credit_headroom"),
    ):
        default = StudentProfile.model_fields[profile_key].default
        constraints[adapter_key] = {"value": default}
        _issue(row, "constraint_unrepresented", field=source, planner_field=profile_key, planner_default=default)

    adapted = meta._profile_dict_from_raw({**raw, "courses_completed": completions, "constraints": constraints}, world)
    current = raw["semester"]
    runway = raw["semesters_left"]["max"]
    if runway < 1:
        raise ValueError("maximum runway must include the current semester")
    registration = [
        {**entry, "resolved_code": aliases.get(entry["code"], entry["code"])}
        for entry in raw["registered_this_semester"]
    ]
    codes = sorted({entry["resolved_code"] for entry in registration})
    profile = StudentProfile(**{
        **adapted,
        "current_semester": current,
        "last_semester": current + runway - 1,
        "consecutive_low_cpi_semesters": _prior_low_cpi(raw["semester_record"]),
        "registered_courses": codes,
    })
    programme_courses = programmes.view(world.kg, profile.programme).courses
    missing = sorted(set(codes) - world.kg.courses.keys())
    registration_only = sorted(set(codes) - programme_courses.keys() - set(missing))
    row["registration"] = {
        "source_resolved": registration,
        "outside_catalogue": missing,
        "outside_programme": registration_only,
        "lock_representable": bool(codes),
    }
    if missing:
        _issue(row, "registration_course_outside_catalogue", courses=missing)
    if registration_only:
        _issue(row, "registration_course_outside_programme", courses=registration_only)
    if len(codes) != len(registration):
        _issue(row, "registration_alias_collision")
    if not codes:
        _issue(row, "empty_registration_lock_unrepresented")
    row["programme_scope"] = programmes.scope(world.kg, profile.programme)
    row["goal_scope"] = goal_graphs.plan_scope(world.kg, profile.goal_id)["plan_mode"]
    if raw["semester_record"]:
        _issue(row, "spi_unrepresented")
    if realdata.TYPE_GOAL.get(raw["goal"].get("type")) != profile.goal_id:
        _issue(row, "goal_mapping_gap", effective_goal=profile.goal_id)
    return profile


def _load_and_plan(world, profile, row):
    from experiments.prototype_1_3 import orchestrator

    # Observe the stock solver and verifier calls so a rejected candidate can be audited too.
    solve, verify = world.buddy._macro, orchestrator.verify_plan
    candidate = None

    def observe_solver(*args, **kwargs):
        result = solve(*args, **kwargs)
        row["solver"] = {"status": result.status, "conflict": result.mus}
        if result.status != "OK":
            _issue(row, "solver_" + result.status.lower())
        return result

    def observe_verifier(plan, p, graph, states, rules):
        nonlocal candidate
        candidate = plan
        row["verifier_errors"] = verify(plan, p, graph, states, rules)
        return row["verifier_errors"]

    sid = profile.student_id
    with world.lock:
        world.set_clock(sid, 0.0)
        world._at(sid)
        world.store.add_student(profile)
        world.store.db.commit()
        stored = world.profile(sid)
        row["effective_profile"] = stored.model_dump(mode="json")
        row["grade_policy_inputs"] = {
            "near_cgpa_floor": transcript_rules.near_floor(stored),
            "current_extra_credit_limit": transcript_rules.extra_credit_limit(stored, stored.next_sem_credit_headroom),
            "open_elective_limit": transcript_rules.open_elective_limit(stored),
        }
        row["registration"]["loaded_exactly"] = stored.registered_courses == profile.registered_courses
        if not row["registration"]["loaded_exactly"]:
            _issue(row, "registration_load_mismatch")
        with (
            patch.object(world.buddy, "_macro", observe_solver),
            patch.object(orchestrator, "verify_plan", observe_verifier),
        ):
            try:
                world.buddy.initial_plan(sid)
            except macro.RulesInfeasible as exc:
                row["status"] = "solver_stop"
                row["solver"] = {"status": "RULES_INFEASIBLE", "conflict": exc.rules}
                _issue(row, "solver_rules_infeasible")
            except macro.PlanningTimeout as exc:
                row["status"] = "solver_stop"
                row["solver"] = {"status": "TIMEOUT", "message": str(exc)}
                _issue(row, "solver_timeout")
            except orchestrator.PlanInvalid:
                row["status"] = "rejected"
                _issue(row, "verifier_stop")
            else:
                row["status"] = "saved"
        saved = world.store.latest_plan(sid)
    row["saved_version"] = saved[0] if saved else None
    row["registration"]["stored_after_plan"] = world.profile(sid).registered_courses
    return candidate


def _observe_state(world, raw, row):
    from evals.learning_loop.proof import _exposures

    sid = row["student"]
    exposures, events = _exposures(world, sid)
    states = world.store.states(sid)
    proven = sorted(skill for skill, state in states.items() if state.proficiency_demonstrated)
    if proven or events or exposures:
        _issue(row, "unexpected_intake_evidence_or_proof", skills=proven, events=events, exposures=len(exposures))
    summaries = Counter(entry["signal"] for entry in raw["evidence_log"])
    row["evidence"] = {
        "source_summaries": dict(summaries),
        "source_diagnostic_count": len(raw["diagnostic"]),
        "recorded_question_exposures": len(exposures),
        "stored_events": events,
        "proven_skills": proven,
        "module_completed_skills": sum(state.module_completed for state in states.values()),
    }
    for signal, count in sorted(summaries.items()):
        reason = "course grade already represented where possible" if signal == "exam" else "no item IDs or answers"
        _issue(row, "unsupported_summary_signal", signal=signal, count=count, reason=reason)
    if raw["diagnostic"]:
        _issue(row, "unsupported_diagnostic_summary", count=len(raw["diagnostic"]))
    if cards := sorted({claim["card"] for claim in raw["skill_claims"] if not world.c2l.get(claim["card"])}):
        _issue(row, "claim_card_unmapped", cards=cards)


def _observe_plan(row, plan, pool):
    profile = row["effective_profile"]
    current = str(profile["current_semester"])
    planned = set(plan["semesters"].get(current, []))
    registered = set(profile["registered_courses"])
    missing, additions = sorted(registered - planned), sorted(planned - registered)
    row["registration"].update({
        "candidate_current_courses": sorted(planned),
        "missing_from_candidate": missing,
        "added_by_candidate": additions,
        "candidate_matches_source": not (missing or additions),
    })
    if missing or additions:
        _issue(row, "registration_plan_mismatch", missing=missing, additions=additions)
    week = plan["week"]
    row["standing"] = plan["standing"]
    row["plan_semesters"] = plan["semesters"]
    row["programme_placement"] = plan["programme"]
    row["excluded_courses"] = plan["excluded"]
    audit = _first_week(week, pool)
    audit["deferred_skills"] = sorted(set(week["deferred"]))
    audit["material_gaps"] = [
        {"kind": kind, "skill": skill, "eligible_pool": len(pool(skill))}
        for kind in ("no_material", "no_check_material")
        for skill in sorted(set(week.get(kind, [])))
    ] + [
        {"kind": "shallow_held_prerequisite", **skill}
        for skill in audit["held_on_and_offered_skills"]
        if skill["held_skills"] and skill["eligible_pool"] < MINIMUM_POOL
    ]
    audit["grade_time_changes"] = [
        {"skill": block["micro"], "course": block["course"], **block["time_change"]}
        for block in week["blocks"] if "time_change" in block
    ]
    audit["bridge_checks"] = sorted(block["micro"] for block in week["blocks"] if block["reason"] == "BRIDGE_VERIFY")
    row["first_week"] = audit


def _summarize(rows):
    issues, gaps = Counter(), defaultdict(dict)
    for row in rows:
        issues.update({issue["code"] for issue in row["issues"]})
        for gap in row.get("first_week", {}).get("material_gaps", []):
            gaps[gap["kind"], gap["skill"]][row["student"]] = (row["status"], gap)
    return {
        "profiles": len(rows),
        "status": dict(Counter(row["status"] for row in rows)),
        "profiles_with_issue": dict(issues),
        "profiles_with_first_week": sum("first_week" in row for row in rows),
        "profiles_with_registration_loaded": sum(
            row.get("registration", {}).get("loaded_exactly") is True for row in rows
        ),
        "profiles_with_saved_registration_match": sum(
            row["status"] == "saved" and row.get("registration", {}).get("candidate_matches_source") is True
            for row in rows
        ),
        "profiles_with_grade_time_change": sum(
            bool(row.get("first_week", {}).get("grade_time_changes")) for row in rows
        ),
        "material_gaps": [
            {
                "kind": kind,
                "skill": skill,
                "eligible_pool": next(iter(learners.values()))[1]["eligible_pool"],
                "learners": sorted(learners),
                "learner_count": len(learners),
                "learner_status": dict(Counter(status for status, _ in learners.values())),
                "held_dependents": sorted({
                    held for _, gap in learners.values() for held in gap.get("held_skills", [])
                }),
            }
            for (kind, skill), learners in sorted(gaps.items(), key=lambda pair: (-len(pair[1]), pair[0]))
        ],
    }


def build_intake(world, *, progress=False):
    from prototype.api import kg_read

    aliases = realdata.load_aliases()

    @cache
    def pool(skill):
        return {kg_read.question_id(item) for item in meta._assessed_items(world, skill)}

    rows = []
    for sid in STUDENTS:
        path = RECORDS / f"{sid}.yaml"
        row = {"student": sid, "fixture": path.relative_to(meta.ROOT).as_posix(), "status": "error", "issues": []}
        rows.append(row)
        stage = "source"
        try:
            if path.resolve() != path:
                raise ValueError("fixture path resolves outside the visible record path")
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            if raw["id"] != sid or raw["synthetic"] is not True:
                raise ValueError("expected the matching synthetic transcript fixture")
            row["source"] = {key: raw[key] for key in (
                "programme", "goal", "semester", "semester_record", "semesters_left", "cgpa", "courses_completed",
                "backlogs", "registered_this_semester", "constraints", "skill_claims", "diagnostic", "evidence_log",
            )}
            stage = "adapt_profile"
            profile = _adapt_profile(world, raw, aliases, row)
            try:
                plan = _load_and_plan(world, profile, row)
            except Exception as exc:
                _issue(row, "initial_plan_error", type=type(exc).__name__, message=str(exc))
                plan = None
            if "effective_profile" in row:
                stage = "observe_state"
                _observe_state(world, raw, row)
            if plan is not None:
                stage = "observe_plan"
                _observe_plan(row, plan, pool)
        except Exception as exc:
            row["status"] = "error"
            _issue(row, f"{stage}_error", type=type(exc).__name__, message=str(exc))
        finally:
            world.store.forget_cached(sid)
        if progress:
            print(f"{sid}: {row['status']}", file=sys.stderr, flush=True)

    by_programme, by_goal, both = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in rows:
        programme = row.get("source", {}).get("programme", {}).get("name", "(unknown)")
        goal = row.get("source", {}).get("goal", {}).get("type", "(unknown)")
        by_programme[programme].append(row)
        by_goal[goal].append(row)
        both[programme, goal].append(row)
    return {
        "population": {"directory": "evals/students/records", "expected": len(STUDENTS), "gold_included": False},
        "runtime": {"preset": world.preset, "loaded_programmes": world.kg.seed.get("programmes_loaded", [])},
        "grade_policy": {
            "planner": "Latest passing or ungraded completed attempt per course; keep previously earned credit.",
            "cpi": "Best posted grade per course or replaced elective group (8.7, 13.5).",
            "spi": "Posted attempts in their actual semesters. Term history is source data.",
            "transitional": "I and X stay unresolved. An already-lapsed mark is F as posted (13.3(c), 13.8).",
        },
        "minimum_eligible_pool": MINIMUM_POOL,
        "pool_definition": "Distinct stock-replay proof-eligible question IDs per skill.",
        "replay": {"status": "not_run", "reason": "Intake only. Aggregate evidence has no item-level answers."},
        "counts": _summarize(rows),
        "by_programme": {key: _summarize(group) for key, group in sorted(by_programme.items())},
        "by_goal": {key: _summarize(group) for key, group in sorted(by_goal.items())},
        "by_programme_and_goal": [
            {"programme": programme, "goal": goal, **_summarize(group)}
            for (programme, goal), group in sorted(both.items())
        ],
        "profiles": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Write the JSON intake receipt")
    args = parser.parse_args()
    if not os.environ.get("P1_TEST_DB", "").startswith("funda_test_") or not os.environ.get("P1_TEST_DB_ADMIN"):
        parser.error("set P1_TEST_DB_ADMIN and a disposable P1_TEST_DB starting with funda_test_")
    with TemporaryDirectory(prefix="funda-transcript-state-") as data_dir:
        os.environ["P1_DATA_DIR"] = data_dir
        if not meta._ensure_env_and_db():
            parser.error("could not connect to the disposable PostgreSQL server")
        # Start the runtime with no seed learners. Only this lane loads the transcript records.
        os.environ["P1_STUDENTS_DIR"] = data_dir
        os.environ["P1_STUDENTS"] = ""
        report = build_intake(meta.build_world(), progress=True)
    args.out.write_text(json.dumps(report, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    return int(bool(report["counts"]["status"].get("error")))


if __name__ == "__main__":
    raise SystemExit(main())
