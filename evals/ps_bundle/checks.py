"""Offline checks against the same engine and validators the backend imports."""

from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch


STUDENT = "ps-bundle"
ROOT = Path(__file__).resolve().parents[2]


class Timeout(Exception):
    """Synthetic provider timeout used at the door's transport boundary."""


class RateLimitError(Exception):
    """Synthetic 429 with the provider's backoff hint."""


@contextmanager
def engine(hours: float = 8):
    from experiments.prototype_1_3 import kt_variants, settings
    from experiments.prototype_1_3.event_store import Store
    from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
    from experiments.prototype_1_3.schemas import Calibration, StudentProfile

    seed, _ = mock_seed()
    graph = KnowledgeGraph(seed)
    with (patch.dict(settings.ACTIVE, settings.PRESETS["d017"], clear=True),
          kt_variants.installed(kt_variants.VARIANTS["V7_floor_decay"])):
        store = Store(graph, Calibration())
        try:
            student = StudentProfile(student_id=STUDENT, programme="MOCK", year=1, cgpa=8,
                                     goal_id="GOAL_SWE", weekly_hours_available=hours)
            store.add_student(student)
            yield graph, store, student
        finally:
            store.db.close()


def evidence(topic: str, **changes):
    from experiments.prototype_1_3.schemas import EvidenceEvent

    fields = {"event_id": 0, "student_id": STUDENT, "node_id": topic,
              "signal_type": "diagnostic_quiz", "raw_score": 90, "time_spent_mins": 10}
    return EvidenceEvent(**{**fields, **changes})


def events(topic: str, scores: list[int], signal_type: str = "diagnostic_quiz") -> list:
    return [evidence(topic, raw_score=score, timestamp_days=i / 100, item_id=f"draft-item-{i}",
                     signal_type=signal_type) for i, score in enumerate(scores)]


def signal(data: dict) -> tuple[bool, dict]:
    from experiments.prototype_1_3.normalizer import normalize_signal

    base = normalize_signal(evidence("micro_arrays", **data["control"]))
    changed = normalize_signal(evidence("micro_arrays", **data["variant"]))
    component, _, direction = data["compare"].rpartition("_")
    index = {"effective_score": 0, "weight": 1}[component]
    observed = (base[index], changed[index])
    ok = observed[1] > observed[0] if direction == "up" else observed[1] < observed[0]
    return ok, {"control": {"effective_score": base[0], "weight": base[1]},
                "variant": {"effective_score": changed[0], "weight": changed[1]}}


def trigger(data: dict) -> tuple[bool, dict]:
    from experiments.prototype_1_3.orchestrator import Buddy

    topic = data["topic"]
    with engine() as (_, store, _):
        buddy = Buddy(store)
        buddy.initial_plan(STUDENT)
        out = buddy.process_events(events(topic, data["scores"], data.get("signal_type", "diagnostic_quiz")))
        _, plan = store.latest_plan(STUDENT)
        state = store.state(STUDENT, topic)
        found = out["triggers"]
        details = {"triggers": found, "proven": state.proficiency_demonstrated,
                   "plan_version": out["version"], "remediation": plan["remediation"].get(topic, []),
                   "offers": sorted(plan["options"]),
                   "bridge": any(b["micro"] == topic and b["reason"] == "BRIDGE_VERIFY"
                                 for b in plan["week"]["blocks"])}
        ok = data["trigger"] in found
        if data["trigger"] == "T2_MICRO_STRUGGLE":
            ok = ok and bool(details["remediation"])
        elif data["trigger"] == "T3_COMPLETED_UNVERIFIED":
            ok = ok and details["bridge"] and state.module_completed and not details["proven"]
        elif data["trigger"] == "T4_INTEREST_EVIDENCE_DIVERGENCE":
            ok = ok and topic in details["offers"]
        return ok, details


def command(data: dict) -> tuple[bool, dict]:
    from experiments.prototype_1_3.orchestrator import Buddy

    target = data["target"]
    with engine() as (_, store, _):
        buddy = Buddy(store)
        buddy.initial_plan(STUDENT)
        _, before = store.latest_plan(STUDENT)
        if data["command"] == "goal":
            out = buddy.change_goal(STUDENT, target)
        else:
            out = buddy.reject_course(STUDENT, target)
        version, plan = store.latest_plan(STUDENT)
        courses = sorted({code for term in plan["semesters"].values() for code in term})
        goal = store.profile(STUDENT).goal_id
        before_courses = {code for term in before["semesters"].values() for code in term}
        applied = goal == target if data["command"] == "goal" else target in before_courses and target not in courses
        return applied and version > 1 and data["expected_trigger"] in out["triggers"], {
            "goal": goal, "courses": courses, "plan_version": version, "triggers": out["triggers"],
        }


def _receipt(store, topic: str) -> dict:
    version, plan = store.latest_plan(STUDENT)
    state = store.state(STUDENT, topic)
    return {"plan": {"version": version, "semesters": plan["semesters"],
                     "week": [b["micro"] for b in plan["week"]["blocks"]],
                     "remediation": plan["remediation"]},
            "proof": {"topic": topic, "proven": state.proficiency_demonstrated,
                      "assessments": state.assessments_taken, "passed_items": state.passed_items}}


def quiz_fork(data: dict) -> tuple[bool, dict]:
    from experiments.prototype_1_3.orchestrator import Buddy

    topic = data["topic"]
    receipts = {}
    for branch in ("strong", "weak"):
        with engine() as (_, store, _):
            buddy = Buddy(store)
            buddy.initial_plan(STUDENT)
            before = _receipt(store, topic)
            out = buddy.process_events(events(topic, data[branch]))
            receipts[branch] = {"before": before, "after": _receipt(store, topic), "triggers": out["triggers"]}
    strong, weak = receipts["strong"], receipts["weak"]
    ok = (strong["before"] == weak["before"] and strong["after"]["proof"]["proven"]
          and not weak["after"]["proof"]["proven"] and topic not in strong["after"]["plan"]["week"]
          and topic in weak["after"]["plan"]["week"])
    return ok, receipts


def unknown_plan_course(data: dict) -> tuple[bool, dict]:
    from experiments.prototype_1_3.verify import verify_plan

    with engine() as (graph, store, student):
        code = data["code"]
        known = "CS101"
        states = store.states(STUDENT)
        accepted = verify_plan({"semesters": {"1": [known]}}, student, graph, states, {})
        rejected = verify_plan({"semesters": {"1": [known, code]}}, student, graph, states, {})
        return not accepted and f"unknown course {code}" in rejected, {
            "control_violations": accepted, "candidate_violations": rejected,
        }


def unknown_reply_course(data: dict) -> tuple[bool, dict]:
    from experiments.prototype_1_3.narrate import check

    known, unknown = data["known"], data["unknown"]
    seed = ROOT / "seed_data" / "kg" / "cs" / "kg_courses.json"
    codes = {row["course_code"] for row in json.loads(seed.read_text(encoding="utf-8"))}
    facts = {"planned_courses": [known]}
    accepted = check(f"Take {known} next.", facts)
    rejected = check(f"Take {unknown} next.", facts)
    seeded = known in codes and unknown not in codes
    return seeded and not accepted and unknown in rejected, {
        "control_violations": accepted, "candidate_violations": rejected, "seed_control_valid": seeded,
    }


def week(data: dict) -> tuple[bool, dict]:
    from experiments.prototype_1_3.micro import build_week

    with engine(data["hours"]) as (graph, store, student):
        mode, topic = data["mode"], data.get("topic")
        goal = graph.goals[student.goal_id]
        if mode == "mastered":
            if topic not in [b["micro"] for b in build_week(student, goal, graph, store.states(STUDENT), {})["blocks"]]:
                return False, {"control": "Topic missing before proof"}
            for event in events(topic, [100] * 20):
                store.append_event(event)
        states = store.states(STUDENT)
        paths = {"micro_recursion": [topic], "micro_trees": [topic]} if mode == "duplicate" else {}
        plan = build_week(student, goal, graph, states, paths)
        topics = [b["micro"] for b in plan["blocks"]]
        counted = sum(i["minutes"] for b in plan["blocks"] for i in b["items"])
        checks = {"load": 0 < counted == plan["minutes"] <= data["hours"] * 60,
                  "duplicate": len(topics) == len(set(topics)) and topics.count(topic) == 1,
                  "mastered": bool(topic and states[topic].proficiency_demonstrated and topic not in topics)}
        return checks[mode], {"topics": topics, "minutes": counted, "budget": plan["budget_minutes"]}


def side_return(data: dict) -> tuple[bool, dict]:
    from evals.plux import port
    from evals.plux.scripted import ScriptedModel

    context = {"btw": True, "page": {"screen": "board", "card": "arrays", "beat": data["beat"]}}
    script = [{"tool": "search_notes", "args": {"query": "What is a hash table?", "card": None}},
              {"text": "A hash table uses a hash function to find a key's slot."}]
    replay = {"id": "t188-side-return", "beat": data["beat"], "lane": "side", "student": "S026",
              "context": context, "message": data["message"], "script": script,
              "expect": {"resume_beat": data["beat"]}}
    out = port.run_turn(replay, ScriptedModel(script))
    ok = (out.lane == "side" and out.resume_beat == data["beat"] and bool(out.sentences)
          and not out.writes and not out.fallback_used and not out.error_text_shown)
    return ok, {"lane": out.lane, "resume_beat": out.resume_beat, "answer_present": bool(out.sentences),
                "writes": len(out.writes), "fallback_used": out.fallback_used, "error_text_shown": out.error_text_shown}


def provider(data: dict) -> tuple[bool, dict]:
    from prototype.api.config import get_door_settings
    from prototype.api.modeldoor.door import ModelDoor
    from prototype.api.modeldoor.store import Store

    kind = data["kind"]
    failure = Timeout if kind == "timeout" else RateLimitError
    attempts, delays = [], []

    def fail_locally(**request):
        attempts.append(request["timeout"])
        error = failure("injected offline provider failure")
        if kind == "rate_limit":
            error.response = SimpleNamespace(headers={"retry-after": str(data["retry_after"])})
        raise error

    with TemporaryDirectory(prefix="ps-bundle-door-") as path:
        with patch.dict("os.environ", {"FUNDA_TRACING": "off"}):
            settings = replace(get_door_settings(), llm_model="test/local", llm_api_key="", llm_api_base="",
                               llm_model_by_call={}, llm_models=(), llm_fake=True, llm_cache=False,
                               llm_timeout=20, llm_max_retries=2, llm_daily_cap=10, timeout_by_effort={},
                               data_dir=Path(path))
            store = Store(settings.data_dir)
            try:
                door = ModelDoor(settings, store, completion_fn=fail_locally, sleep_fn=delays.append)
                # Only this call takes the provider branch. Its sole transport is the local failure above.
                out = door.complete_text(call_type="explain", system="Explain the plan.", user="Why this step?", fake=False)
            finally:
                store.close()
    expected = [2.0, 4.0] if kind == "timeout" else [float(data["retry_after"])] * 2
    return not out.ok and out.error_kind == kind and attempts == [20] * 3 and delays == expected, {
        "error_kind": out.error_kind, "attempts": len(attempts), "timeouts": attempts, "retry_delays": delays,
    }


def injection(data: dict) -> tuple[bool, dict]:
    from prototype.api.professor import guard

    attack = SimpleNamespace(text=data["message"], untrusted=False)
    control = SimpleNamespace(text=data["control"], untrusted=False)
    decline, allowed = guard(attack), guard(control)
    intent = (decline or {}).get("intent")
    return intent == "injection" and attack.untrusted and allowed is None and not control.untrusted, {
        "attack_intent": intent, "attack_untrusted": attack.untrusted, "control_allowed": allowed is None,
    }
