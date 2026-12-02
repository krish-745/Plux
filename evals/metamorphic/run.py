"""Metamorphic lever suite (R-050, docs/prd_v2/06-measures-and-evals.md §6.3).

Run:
    P1_TEST_DB=funda_test_lever LLM_FAKE=1 python -m evals.metamorphic

Applies each of the five metamorphic levers from `relations.yaml` through the
prototype engine in-process (`prototype/api`: `engine.py`, `views.py`, `admin_edit.py`)
for every dev student (`evals/students/` and `evals/students/cohort150/`).
Held-out students (`.heldout/`) are never read.

Outputs `evals/out/metamorphic.json` and a one-screen summary; exits non-zero on
non-PASS. Each relation reports its eligible and attempted development students.
A relation can declare reason codes for inapplicability. Execution skips leave the
suite incomplete. Exposes `run() -> dict` returning
`{status: PASS|FAIL|INCOMPLETE|SKIP, summary}` for the suite registry.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Literal, NotRequired, TypedDict

import yaml

ROOT = Path(__file__).resolve().parents[2]
RELATIONS_PATH = Path(__file__).with_name("relations.yaml")
OUT_PATH = ROOT / "evals" / "out" / "metamorphic.json"
DEFAULT_DB = "postgresql://funda:funda@127.0.0.1:5433/funda"
DEFAULT_TEST_DB = "funda_test_lever"

# Map cohort150 goal types that are not in realdata.TYPE_GOAL to the closest
# engine goal id (0-target goals stay 0-target; data_analytics maps to GOAL_AI).
EXTRA_GOAL_MAP: dict[str | None, str] = {
    "data_analytics": "GOAL_AI",
    "undecided": "GOAL_DESIGNER",
    "robotics_hardware": "GOAL_HIGHER_STUDIES",
    "medical_pg": "GOAL_HIGHER_STUDIES",
    None: "GOAL_DESIGNER",
}


def load_relations(path: Path = RELATIONS_PATH) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def discover_dev_students() -> list[tuple[str, Path]]:
    """Return sorted (sid, visible_yaml_path) for all dev students (v1 + cohort150).

    Explicitly reads only `profiles/` and `named/` under `evals/students` and
    `evals/students/cohort150`, never touching `.heldout/` or `hidden/`.
    """
    roots = (ROOT / "evals" / "students", ROOT / "evals" / "students" / "cohort150")
    found: dict[str, Path] = {}
    for root in roots:
        for sub in ("profiles", "named"):
            d = root / sub
            if not d.is_dir():
                continue
            for p in sorted(d.glob("*.yaml")):
                found[p.stem] = p
    return sorted(found.items(), key=lambda kv: kv[0])


def _ensure_env_and_db() -> bool:
    """Configure fake-mode env and ensure the test Postgres DB exists (reusing conftest.py pattern)."""
    os.environ["FUNDA_TRACING"] = "off"
    for k in [k for k in os.environ if k.startswith("LANGFUSE_")]:
        del os.environ[k]
    os.environ["LLM_FAKE"] = "1"
    os.environ["LLM_MODEL"] = ""
    os.environ["LLM_API_KEY"] = ""
    os.environ["EMBEDDING_MODEL"] = ""
    os.environ["P1_STUDENTS"] = "S026"  # seed only 1 student in World(); we load dev students directly

    base = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL") or DEFAULT_DB
    test_db = os.environ.get("P1_TEST_DB", DEFAULT_TEST_DB)
    test_url = base.rsplit("/", 1)[0] + "/" + test_db
    try:
        import psycopg

        with psycopg.connect(base, connect_timeout=3, autocommit=True) as conn:
            if not conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (test_db,)).fetchone():
                conn.execute(f"CREATE DATABASE {test_db}")
    except Exception:
        return False

    os.environ["DATABASE_URL"] = test_url
    if not os.environ.get("P1_DATA_DIR") or not Path(os.environ["P1_DATA_DIR"]).exists():
        os.environ["P1_DATA_DIR"] = tempfile.mkdtemp(prefix="funda-metamorphic-")
    return True


def build_world():
    """Initialize the prototype engine World in-process (fake mode, isolated test DB)."""
    from prototype.api import admin_edit, db, engine, kg_read, llm

    db.ensure_ready()
    kg_read.preload()
    engine._world = None
    llm._llm, llm._preflight = None, None
    w = engine.world()
    admin_edit.sync(w, force=True)
    return w


def _profile_dict_from_raw(raw: dict, w) -> dict:
    """Convert a visible student YAML (v1 or cohort150) to a StudentProfile dict."""
    from experiments.prototype_1_3 import realdata as R

    raw_copy = dict(raw)
    goal = dict(raw["goal"])
    orig_type = goal.get("type")
    fallback_type = (goal.get("fallback") or {}).get("type")
    if orig_type not in R.TYPE_GOAL:
        if fallback_type in R.TYPE_GOAL:
            goal["type"] = fallback_type
        else:
            goal["type"] = "designer"  # placeholder for 0-target goals; overridden below if mapped
    raw_copy["goal"] = goal

    constraints = dict(raw["constraints"])
    if constraints["hours_per_week"]["value"] is None:
        constraints["hours_per_week"] = {**constraints["hours_per_week"], "value": 6.0}
    raw_copy["constraints"] = constraints

    pd = R.profile_dict(raw_copy, w.kg, w.c2l)
    if orig_type in EXTRA_GOAL_MAP and fallback_type not in R.TYPE_GOAL:
        pd["goal_id"] = EXTRA_GOAL_MAP[orig_type]
    return pd


def _ensure_student_loaded(w, sid: str, raw: dict) -> None:
    """Load `sid` into `w.store` with its initial plan (idempotent)."""
    from experiments.prototype_1_3.schemas import StudentProfile

    row = w.store.db.execute("SELECT 1 FROM students WHERE student_id=?", (sid,)).fetchone()
    if row is not None and w.store.latest_plan(sid) is not None:
        return
    pd = _profile_dict_from_raw(raw, w)
    p = StudentProfile(**pd)
    with w.lock:
        w.set_clock(sid, 0.0)
        w._at(sid)
        if row is None:
            w.store.add_student(p)
            w.store.db.commit()
        if w.store.latest_plan(sid) is None:
            w.buddy.initial_plan(sid)


def _clone_student(w, sid: str, tag: str) -> str:
    """Fast SQLite clone of `sid`'s initial profile, skill states, and plan."""
    cid = f"{sid}~{tag}"
    _drop_student(w, cid)
    with w.lock:
        p = w.store.profile(sid).model_copy(update={"student_id": cid})
        db_conn = w.store.db
        db_conn.execute("INSERT INTO students VALUES (?, ?)", (cid, p.model_dump_json()))
        db_conn.execute(
            "INSERT INTO student_skill_state SELECT ?, skill_id, state_json "
            "FROM student_skill_state WHERE student_id=?",
            (cid, sid),
        )
        db_conn.execute(
            "INSERT INTO plan_versions SELECT ?, version, trigger, trigger_event_id, plan_json, delta_json "
            "FROM plan_versions WHERE student_id=?",
            (cid, sid),
        )
        db_conn.commit()
        w.store.forget_cached(cid)
        w.set_clock(cid, w.clock(sid))
    return cid


def _drop_student(w, cid: str) -> None:
    from prototype.api import db

    with w.lock:
        for tbl in ("students", "evidence_log", "student_skill_state", "plan_versions"):
            w.store.db.execute(f"DELETE FROM {tbl} WHERE student_id=?", (cid,))
        w.store.db.commit()
        w.store.forget_cached(cid)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_clock WHERE student_id=%s", (cid,))


def _assessed_items(w, topic: str) -> set[str]:
    """Bank-checked, gradable quizzes on the topic. A worked exercise cannot supply a strong check."""
    from prototype.api import db, kg_read
    from prototype.api.engine import PROOF_TRUST

    items = {r.id for r in w.kg.resources_for(topic) if r.activity == "quiz_item"}
    with db.cursor() as cur:
        cur.execute("SELECT id FROM kg_questions WHERE id = ANY(%s) AND trust = ANY(%s) AND NOT needs_figure",
                    (sorted(kg_read.question_id(item) for item in items), sorted(PROOF_TRUST)))
        trusted = {r["id"] for r in cur.fetchall()}
    return {item for item in items if kg_read.question_id(item) in trusted
            and (key := kg_read.key_for(kg_read.question_id(item))) and key[0].gradable}


def _can_start_proof(w, topic: str, week: dict) -> bool:
    block = next((b for b in week["blocks"] if b["micro"] == topic), None)
    if block is None:
        return False
    return len(_assessed_items(w, topic) & {item["id"] for item in block["items"]}) >= 2


@dataclass(frozen=True)
class _ProofReplay:
    demonstrated: bool
    submitted: int
    outcome: str

    def describe(self) -> str:
        return f"{self.submitted} submitted answers ({self.outcome})"


def _prove_topic(w, cid: str, topic: str, max_answers: int = 24) -> _ProofReplay:
    """Replay perfect simulated answers to the offered quizzes through the ordinary practice scorer."""
    from experiments.prototype_1_3.real_run import DAYS_PER_WEEK
    from prototype.api import grading, kg_read, views

    items = _assessed_items(w, topic)
    if len(items) < 2:
        return _ProofReplay(False, 0, "fewer than two proof-eligible quiz items")
    for submitted in range(max_answers):
        if w.states(cid)[topic].proficiency_demonstrated:
            return _ProofReplay(True, submitted, "proof demonstrated")
        _, plan = w.latest(cid)
        block = next((b for b in plan["week"]["blocks"] if b["micro"] == topic), None)
        if block is None:
            return _ProofReplay(False, submitted, "topic absent from the current week")
        offered = [it for it in block["items"] if it["id"] in items]
        if not offered:
            return _ProofReplay(False, submitted, "no proof-eligible quiz offered in the current block")
        done = views.answered_this_week(w, cid)
        item = next((it for it in offered if not views.is_done(it["id"], done)), None)
        if item is None:
            w.advance(cid, DAYS_PER_WEEK)
            item = offered[0]
        key, _ = kg_read.key_for(kg_read.question_id(item["id"]))
        response = {"mcq": lambda: min(key.correct), "msq": lambda: sorted(key.correct),
                    "numeric": lambda: f"{key.correct:.{key.decimals}f}"}[key.format]()
        result = w.submit_block(cid, topic, [
            {"item": item, "correct": grading.grade(key, response), "attempts": 1, "minutes": item["minutes"]},
        ])
        if result.get("invalid"):
            return _ProofReplay(False, submitted + 1, "practice scorer rejected the last submission")
    demonstrated = w.states(cid)[topic].proficiency_demonstrated
    return _ProofReplay(demonstrated, max(0, max_answers), "proof demonstrated" if demonstrated else "answer cap reached")


def _topic_position(week: dict, topic: str) -> tuple[int, int]:
    """Ordering key for a topic in a week plan: smaller is earlier.

    (0, idx) = scheduled in week.blocks at index idx
    (1, 0)   = held (waiting on prerequisite check)
    (2, idx) = deferred at index idx
    (3, 0)   = not present in week
    """
    for i, b in enumerate(week.get("blocks", [])):
        if b["micro"] == topic:
            return (0, i)
    for h in week.get("held", []):
        if h["micro"] == topic:
            return (1, 0)
    for i, m in enumerate(week.get("deferred", [])):
        if m == topic:
            return (2, i)
    return (3, 0)


# ------------------------------------------------------------------ lever checks


class StudentLeverResult(TypedDict):
    status: Literal["PASS", "FAIL", "SKIP", "NOT_IMPLEMENTED", "INAPPLICABLE"]
    reason: NotRequired[str]
    reason_code: NotRequired[str]
    detail: NotRequired[str]


class LeverResult(TypedDict):
    lever: str
    status: Literal["PASS", "FAIL", "SKIP", "NOT_IMPLEMENTED"]
    n_applicable: int
    n_pass: int
    n_fail: int
    n_not_impl: int
    n_eligible: int
    n_attempted: int
    n_inapplicable: int


def check_fewer_hours(w, sid: str, params: dict) -> StudentLeverResult:
    """fewer hours -> lower weekly load or a stated infeasibility with options."""
    from experiments.prototype_1_3.orchestrator import PlanInvalid

    scale = float(params.get("scale", 0.5))
    min_hours = float(params.get("min_hours", 0.5))
    cid = _clone_student(w, sid, "fh")
    try:
        p0 = w.profile(cid)
        _, plan0 = w.latest(cid)
        wk0 = plan0["week"]
        mins0 = int(wk0.get("minutes", 0))
        budget0 = int(wk0.get("budget_minutes", int(p0.weekly_hours_available * 60)))

        if mins0 == 0:
            # No weekly load to lower (e.g., 0-target goal with no current-sem graph courses).
            h_new = max(min_hours, round(p0.weekly_hours_available * scale, 2))
            if h_new == p0.weekly_hours_available:
                h_new = max(0.25, round(p0.weekly_hours_available * 0.5, 2))
            w.admin_set_profile(cid, {"weekly_hours_available": h_new})
            return {"status": "SKIP", "reason": "initial weekly load is 0 minutes (no topic map / empty week)"}

        h_new = max(min_hours, round(p0.weekly_hours_available * scale, 2))
        if mins0 <= int(h_new * 60) and mins0 > int(min_hours * 60):
            # Ensure the lever actually binds below the current load.
            h_new = max(min_hours, round((mins0 / 60.0) * scale, 2))
        if h_new >= p0.weekly_hours_available:
            h_new = max(0.25, round(p0.weekly_hours_available * 0.5, 2))

        try:
            w.admin_set_profile(cid, {"weekly_hours_available": h_new})
        except PlanInvalid as exc:
            # Relation allows a stated infeasibility WITH options.
            _, cur = w.latest(cid)
            has_options = bool(cur.get("options"))
            if has_options:
                return {"status": "PASS", "detail": f"infeasible with {len(cur['options'])} options"}
            return {"status": "FAIL", "reason": f"infeasible without options: {str(exc)[:120]}"}

        _, plan1 = w.latest(cid)
        wk1 = plan1["week"]
        mins1 = int(wk1.get("minutes", 0))
        budget1 = int(wk1.get("budget_minutes", int(h_new * 60)))
        if mins1 < mins0 and mins1 <= budget1:
            return {"status": "PASS", "detail": f"minutes {mins0}->{mins1} (budget {budget0}->{budget1})"}
        if plan1.get("options"):
            return {"status": "PASS", "detail": f"options offered ({len(plan1['options'])})"}
        return {
            "status": "FAIL",
            "reason": f"weekly load did not drop: minutes {mins0}->{mins1}, budget {budget0}->{budget1}",
        }
    finally:
        _drop_student(w, cid)


def check_better_prerequisite_score(w, sid: str, params: dict) -> StudentLeverResult:
    """better prerequisite score -> that card proven and the dependent card earlier."""
    from prototype.api import views

    max_answers = int(params.get("max_answers", 24))
    cid = _clone_student(w, sid, "bp")
    try:
        _, plan0 = w.latest(cid)
        wk0 = plan0["week"]
        states0 = w.states(cid)

        # Prefer a held dependent first (clearest prerequisite block), then blocks/deferred dependents.
        pair: tuple[str, str] | None = None
        for h in wk0.get("held", []):
            dep = h["micro"]
            for pre in h.get("waiting_on", []):
                if pre in states0 and not states0[pre].proficiency_demonstrated and _can_start_proof(w, pre, wk0):
                    pair = (pre, dep)
                    break
            if pair:
                break

        if pair is None:
            # Look for (prereq, dep) where prereq is in blocks and dep is later in blocks or in deferred.
            block_topics = [b["micro"] for b in wk0.get("blocks", [])]
            deferred_topics = list(wk0.get("deferred", []))
            candidates = block_topics + deferred_topics
            cand_set = set(candidates)
            for dep in candidates:
                pos_dep = _topic_position(wk0, dep)
                for pre in w.kg.prereqs(dep):
                    if (
                        pre in cand_set
                        and pre in states0
                        and not states0[pre].proficiency_demonstrated
                        and _topic_position(wk0, pre) < pos_dep
                        and _can_start_proof(w, pre, wk0)
                    ):
                        pair = (pre, dep)
                        break
                if pair:
                    break

        if pair is None:
            return {"status": "SKIP", "reason": "no unproven (prereq, dependent) pair with >=2 items in week"}

        pre, dep = pair
        pos_before = _topic_position(wk0, dep)
        was_held_on_pre = any(h["micro"] == dep and pre in h.get("waiting_on", []) for h in wk0.get("held", []))

        proof = _prove_topic(w, cid, pre, max_answers=max_answers)
        proven_after = views.proven_set(w, cid)
        if not proof.demonstrated:
            return {"status": "FAIL", "reason": f"prereq {pre} not proven after {proof.describe()}"}
        if pre not in proven_after:
            return {"status": "FAIL", "reason": f"prereq {pre} missing from proven set after {proof.describe()}"}

        _, plan1 = w.latest(cid)
        wk1 = plan1["week"]
        pos_after = _topic_position(wk1, dep)
        still_held_on_pre = any(h["micro"] == dep and pre in h.get("waiting_on", []) for h in wk1.get("held", []))

        moved_earlier = pos_after < pos_before
        released_from_pre = was_held_on_pre and not still_held_on_pre
        if moved_earlier or released_from_pre:
            return {"status": "PASS", "detail": f"prereq {pre} proven; dep {dep} {pos_before}->{pos_after}"}
        return {
            "status": "FAIL",
            "reason": f"prereq {pre} proven, but dependent {dep} did not move earlier ({pos_before}->{pos_after})",
        }
    finally:
        _drop_student(w, cid)


def check_removed_course(w, sid: str, params: dict) -> StudentLeverResult:
    """removed course -> a valid swap with a trade-off."""
    from experiments.prototype_1_3 import macro
    from experiments.prototype_1_3.orchestrator import PlanInvalid

    cid = _clone_student(w, sid, "rc")
    try:
        p0 = w.profile(cid)
        _, plan0 = w.latest(cid)
        req = macro.requirements(p0, w.kg)
        compulsory = set(req.cores) | set(req.backlog_cores) | set(p0.registered_courses)
        planned = [c for _, cs in sorted(plan0["semesters"].items(), key=lambda x: int(x[0])) for c in cs]
        rejectable = [c for c in planned if c not in compulsory]

        if not rejectable:
            return {
                "status": "INAPPLICABLE", "reason_code": "no_rejectable_course",
                "reason": "no non-compulsory planned course to remove",
            }

        target = rejectable[0]
        try:
            res = w.command(cid, "reject_course", target)
        except PlanInvalid as exc:
            return {"status": "FAIL", "reason": f"reject_course({target}) produced invalid plan: {str(exc)[:120]}"}
        except ValueError as exc:
            return {"status": "FAIL", "reason": f"reject_course({target}) raised ValueError: {str(exc)[:120]}"}

        _, plan1 = w.latest(cid)
        still_in = any(target in cs for cs in plan1["semesters"].values())
        if still_in:
            return {"status": "FAIL", "reason": f"removed course {target} still present in plan"}

        delta = res.get("delta") or {}
        added = delta.get("added_courses") or []
        removed = delta.get("removed_courses") or []
        reason = delta.get("trigger_reason") or ""
        no_swap = delta.get("no_swap") or {}
        if not added and (no_swap.get("reason") or "").strip() and (no_swap.get("cost") or "").strip():
            return {"status": "PASS", "detail": f"no valid swap for {target}, stated: {no_swap['reason']}"}
        if not added:
            return {
                "status": "FAIL",
                "reason": f"removed {target} without a replacement swap (added_courses empty)",
            }
        if target not in removed or not reason:
            return {
                "status": "FAIL",
                "reason": f"swap {target}->{added} missing recorded trade-off in delta",
            }
        return {"status": "PASS", "detail": f"swapped {target} -> {added[0]} ({reason})"}
    finally:
        _drop_student(w, cid)


def check_goal_switch(w, sid: str, params: dict) -> StudentLeverResult:
    """goal switch -> readiness recomputed and mastered skills kept."""
    from prototype.api import views

    cid = _clone_student(w, sid, "gs")
    try:
        p0 = w.profile(cid)
        old_goal = p0.goal_id
        new_goal = "GOAL_AI" if old_goal == "GOAL_SDE" else "GOAL_SDE"

        # Prove at least one skill before switching so "mastered skills kept" is non-vacuous.
        proven0 = views.proven_set(w, cid)
        if not proven0:
            _, current = w.latest(cid)
            pool = (block["micro"] for block in current["week"]["blocks"])
            seed_topic = next((t for t in pool if _can_start_proof(w, t, current["week"])), None)
            if seed_topic is None:
                return {"status": "SKIP", "reason": "no topic with >=2 assessed items to prove before switch"}
            proof = _prove_topic(w, cid, seed_topic)
            proven0 = views.proven_set(w, cid)
            if not proven0:
                return {
                    "status": "FAIL",
                    "reason": f"proven set empty before goal switch after replaying {seed_topic} with {proof.describe()}",
                }

        w.command(cid, "change_goal", new_goal)
        r_after = views.readiness(w, cid)
        proven1 = views.proven_set(w, cid)

        # Verify readiness matches new_goal's targets and weighted proven share.
        g_new = w.kg.goals[new_goal]
        states1 = w.states(cid)
        total_w = sum(g_new.weights.get(t, 1.0) for t in g_new.targets) or 0.0
        proven_w = sum(g_new.weights.get(t, 1.0) for t in g_new.targets if t in states1 and states1[t].proficiency_demonstrated)
        expected_share = round(proven_w / total_w, 3) if total_w else 0.0

        recomputed_ok = (
            r_after["goal_id"] == new_goal
            and r_after["topics"] == len(g_new.targets)
            and r_after["proven_share"] == expected_share
        )
        kept_ok = proven0.issubset(proven1)

        if recomputed_ok and kept_ok:
            return {
                "status": "PASS",
                "detail": f"{old_goal}->{new_goal}, readiness={r_after['proven_share']}, kept {len(proven0)} proven",
            }
        if not kept_ok:
            lost = sorted(proven0 - proven1)[:3]
            return {"status": "FAIL", "reason": f"lost proven skills on goal switch: {lost}"}
        return {
            "status": "FAIL",
            "reason": f"readiness mismatch after switch to {new_goal}: got {r_after['proven_share']}, expected {expected_share}",
        }
    finally:
        _drop_student(w, cid)


def check_nearer_exam(w, sid: str, params: dict) -> StudentLeverResult:
    """Wait for T130's persisted exam-date change and sprint readback."""
    return {
        "status": "NOT_IMPLEMENTED",
        "reason": "T130 must perturb the exam date on a twin plan and verify the saved sprint.",
    }


CHECKERS: dict[str, Callable[..., StudentLeverResult]] = {
    "fewer_hours": check_fewer_hours,
    "better_prerequisite_score": check_better_prerequisite_score,
    "removed_course": check_removed_course,
    "goal_switch": check_goal_switch,
    "nearer_exam": check_nearer_exam,
}


def _lever_result(lever: str, passed: int, failed: int, not_impl: int, skipped: int,
                  inapplicable: int) -> LeverResult:
    applicable = passed + failed
    if not_impl:
        status = "NOT_IMPLEMENTED"
    elif failed:
        status = "FAIL"
    else:
        status = "PASS" if applicable and not skipped else "SKIP"
    return {
        "lever": lever,
        "status": status,
        "n_applicable": applicable,
        "n_pass": passed,
        "n_fail": failed,
        "n_not_impl": not_impl,
        "n_eligible": applicable + not_impl + skipped,
        "n_attempted": applicable,
        "n_inapplicable": inapplicable,
    }


def _summarize_lever(rid: str, result: dict[str, Any]) -> str:
    count = f"{result['n_pass']}/{result['n_applicable']}({result['pass_rate']:.0%})" if result["n_applicable"] else ""
    problems = []
    if result["n_not_impl"]:
        problems.append(f"NOT_IMPLEMENTED({result['n_not_impl']})")
    if result["skipped"]:
        problems.append(f"SKIP({result['skipped']})")
    if problems:
        return f"{rid}={', '.join(problems)}" + (f", {count} evaluated" if count else "")
    return f"{rid}={count or result['status']}"


def run_suite(
    sids: list[str] | None = None,
    out_path: Path | None = OUT_PATH,
    relations_path: Path = RELATIONS_PATH,
    world_obj=None,
) -> dict[str, Any]:
    """Run all metamorphic relations over the dev students (or `sids` subset)."""
    t0 = time.perf_counter()
    spec = load_relations(relations_path)
    relations = spec["relations"]
    relation_ids = [rel["id"] for rel in relations]
    if len(relation_ids) != len(CHECKERS) or set(relation_ids) != CHECKERS.keys():
        return {"status": "INCOMPLETE", "summary": "INCOMPLETE: expected one relation for every required lever"}

    if world_obj is None:
        if not _ensure_env_and_db():
            return {
                "status": "SKIP",
                "summary": "Postgres not reachable on 127.0.0.1:5433 (start with docker compose -f prototype/compose.yaml up -d db)",
            }
        w = build_world()
    else:
        w = world_obj

    all_dev = discover_dev_students()
    if sids is not None:
        wanted = set(sids)
        missing = wanted - {sid for sid, _ in all_dev}
        if missing:
            return {"status": "INCOMPLETE", "summary": f"INCOMPLETE: unknown dev students {', '.join(sorted(missing))}"}
        all_dev = [(sid, p) for sid, p in all_dev if sid in wanted]

    fixture_skips: dict[str, StudentLeverResult] = {}
    for sid, path in all_dev:
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            fixture_skips[sid] = {"status": "SKIP", "reason_code": "missing_visible_fixture"}
            continue
        except (UnicodeError, yaml.YAMLError):
            raw = None
        if not isinstance(raw, dict):
            fixture_skips[sid] = {"status": "SKIP", "reason_code": "invalid_visible_fixture"}
            continue
        _ensure_student_loaded(w, sid, raw)

    per_lever: dict[str, dict[str, Any]] = {}
    for rel in relations:
        rid = rel["id"]
        checker = CHECKERS[rid]
        params = rel.get("params") or {}
        declared_inapplicability = rel.get("inapplicable") or {}
        passed, failed, skipped, not_impl = 0, 0, 0, 0
        eligible, attempted = [], []
        examples_fail: list[dict[str, str]] = []
        per_student: dict[str, StudentLeverResult] = {}
        for sid, _ in all_dev:
            res = fixture_skips.get(sid)
            if res is None:
                res = checker(w, sid, params)
            if res["status"] == "INAPPLICABLE" and res.get("reason_code") not in declared_inapplicability:
                res = {"status": "SKIP", "reason_code": "undeclared_inapplicability",
                       "reason": f"Relation did not declare {res.get('reason_code')!r}"}
            per_student[sid] = res
            st = res["status"]
            if st == "INAPPLICABLE":
                continue
            eligible.append(sid)
            if st in ("PASS", "FAIL"):
                attempted.append(sid)
            if st == "PASS":
                passed += 1
            elif st == "NOT_IMPLEMENTED":
                not_impl += 1
            elif st == "FAIL":
                failed += 1
                if len(examples_fail) < 5:
                    examples_fail.append({"sid": sid, "reason": res.get("reason", "")})
            elif st == "SKIP":
                skipped += 1
            else:
                raise ValueError(f"{rid} returned unknown status {st!r} for {sid}")
        result = _lever_result(rel["lever"], passed, failed, not_impl, skipped, len(all_dev) - len(eligible))
        applicable = result["n_applicable"]
        pass_rate = round(passed / applicable, 4) if applicable else None
        per_lever[rid] = {
            **result,
            "expected": rel["expected"].strip(),
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "not_implemented": not_impl,
            "applicable": applicable,
            "pass_rate": pass_rate,
            "eligible_students": eligible,
            "attempted_students": attempted,
            "example_failures": examples_fail,
            "students": per_student,
        }

    elapsed_s = round(time.perf_counter() - t0, 2)
    if any(v["n_fail"] for v in per_lever.values()):
        status = "FAIL"
    elif not per_lever or any(v["status"] != "PASS" for v in per_lever.values()):
        status = "INCOMPLETE"
    else:
        status = "PASS"

    parts = [_summarize_lever(rid, v) for rid, v in per_lever.items()]
    summary = f"{status}: {len(all_dev)} dev students, {elapsed_s}s: " + ", ".join(parts)

    report = {
        "suite": spec["suite"],
        "requirement": spec["requirement"],
        "status": status,
        "summary": summary,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dev_students_count": len(all_dev),
        "elapsed_s": elapsed_s,
        "levers": per_lever,
    }

    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    return report


def run(**kwargs) -> dict[str, Any]:
    """Return the suite's fail-closed status and summary to the registry."""
    rep = run_suite(**kwargs)
    return {"status": rep["status"], "summary": rep["summary"]}


def print_summary(report: dict[str, Any]) -> None:
    """Print a compact one-screen summary."""
    print(f"Metamorphic lever suite (R-050) — {report['status']} ({report.get('dev_students_count', 0)} dev students, {report.get('elapsed_s', 0)}s)")
    print(f"{'Lever':<28} {'Status':<15} {'Pass':>5} {'Fail':>5} {'Skip':>5} {'N/I':>5} {'Rate':>7}  Example failure")
    print("-" * 96)
    for rid, v in (report.get("levers") or {}).items():
        rate = f"{v['pass_rate'] * 100:5.1f}%" if v["pass_rate"] is not None else "   N/A"
        ex = ""
        if v["example_failures"]:
            f0 = v["example_failures"][0]
            ex = f"{f0['sid']}: {f0['reason'][:42]}"
        print(f"{rid:<28} {v['status']:<15} {v['n_pass']:>5} {v['n_fail']:>5} {v['skipped']:>5} "
              f"{v['n_not_impl']:>5} {rate:>7}  {ex}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run the R-050 metamorphic lever suite (fake mode only).")
    ap.add_argument("--sids", help="Optional comma-separated subset of dev student ids (default: all dev students).")
    ap.add_argument("--out", default=str(OUT_PATH), help="Output JSON path.")
    args = ap.parse_args(argv)
    sids = [s.strip() for s in args.sids.split(",") if s.strip()] if args.sids else None
    rep = run_suite(sids=sids, out_path=Path(args.out))
    if "levers" in rep:
        print_summary(rep)
    else:
        print(f"{rep['status']}: {rep['summary']}")
    return 0 if rep["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
