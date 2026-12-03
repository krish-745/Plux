"""Side-by-side demo: the same student after a strong vs a weak mid-semester quiz, plus T5, T6 and T7.

    python -m experiments.prototype_1_3.demo [--method ra4kt|baseline] [--student riya]

Uses the template narrator unless RUN_LIVE_LLM=1 and LLM_MODEL are set.
"""

from __future__ import annotations

import argparse
import json
import os

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent


def fresh(method: str) -> Buddy:
    seed, students = mock_seed()
    st = Store(KnowledgeGraph(seed), Calibration())
    st.reset_all(students)
    llm = None
    if os.environ.get("RUN_LIVE_LLM") == "1":
        from app.llm.client import get_llm

        llm = get_llm()
    return Buddy(st, method=method, llm=llm)


def ev(sid, node, score, t, signal="diagnostic_quiz", weight=0):
    return EvidenceEvent(
        event_id=0,
        student_id=sid,
        node_id=node,
        signal_type=signal,
        raw_score=score,
        timestamp_days=t,
        time_spent_mins=12,
        expected_time_mins=10,
        assessment_weight=weight,
    )


def week(b: Buddy, sid: str) -> list[str]:
    return [f"{x['micro']} [{x['reason']}]" for x in b.store.latest_plan(sid)[1]["week"]["blocks"]]


def scenario(method: str, sid: str, score: float, practice: list[float]) -> tuple[Buddy, dict]:
    b = fresh(method)
    b.initial_plan(sid)
    for i, s in enumerate(practice):
        b.process_event(ev(sid, "micro_recursion", s, 1 + i, "active_exercise"))
    out = b.process_event(ev(sid, "micro_recursion", score, 10, "diagnostic_quiz", weight=30))
    return b, out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="ra4kt", choices=["ra4kt", "baseline"])
    ap.add_argument("--student", default="riya")
    a = ap.parse_args(argv)
    for label, practice in (("cold start", []), ("after two good practice exercises", [88, 88])):
        print(f"\n=== {a.student}, mid-semester Recursion quiz, {label} ===")
        for score in (92, 35):
            b, out = scenario(a.method, a.student, score, practice)
            print(f"\n-- quiz {score}%: triggers {out['triggers']}, plan v{out['version']}")
            print("   " + (out["explanation"]["text"] if out["explanation"] else "plan unchanged"))
            print("   week: " + "; ".join(week(b, a.student)))
    b, _ = scenario(a.method, a.student, 35, [])
    print("\n=== then, on the weak branch ===")
    for title, fn in (
        ("rejects MA204 (T5)", lambda: b.reject_course(a.student, "MA204")),
        (
            "asks for CS201 and MA204 in semester 5 (T5)",
            lambda: b.request_placement(a.student, [macro.Request("CS201", 5), macro.Request("MA204", 5)]),
        ),
        ("switches goal to data analytics (T6)", lambda: b.change_goal(a.student, "GOAL_DATA_ANALYTICS")),
        ("admin raises the first quiz to 90 (T7)", lambda: b.admin_edit_score(a.student, 1, 90)),
    ):
        out = fn()
        print(f"\n-- {title}: v{out['version']}")
        print("   " + (out["explanation"]["text"] if out["explanation"] else "plan unchanged"))
    print("\nplan history:", json.dumps([(h["version"], h["trigger"]) for h in b.store.plan_history(a.student)]))

    def said(out):
        return out["explanation"]["text"] if out["explanation"] else "plan unchanged"

    print("\n=== T3: completed but not proven (Riya passed CS101 and was never checked) ===")
    b = fresh(a.method)
    b.initial_plan("riya")
    w = b.store.latest_plan("riya")[1]["week"]
    print(f"   week: {'; '.join(week(b, 'riya'))}  ({w['minutes']} of {w['budget_minutes']} minutes)")
    print("   waiting: " + "; ".join(f"{h['micro']} on {', '.join(h['waiting_on'])}" for h in w["held"]))
    for t in (1, 2, 3):
        out = b.process_event(ev("riya", "micro_call_stack", 75, t))
        print(f"\n-- call-stack check {t} of 3 at 75%: v{out['version']}")
        print("   " + said(out))

    print("\n=== T4: interest and evidence disagree (Meher, four weak Recursion results) ===")
    b = fresh(a.method)
    b.initial_plan("meher")
    for t in (1, 2, 3, 4):
        out = b.process_event(ev("meher", "micro_recursion", 30, t))
    print(f"\n-- fourth weak result: triggers {out['triggers']}, v{out['version']}")
    print("   " + said(out))
    out = b.choose_option("meher", "A")
    print(f"\n-- Meher picks option A: v{out['version']}")
    print("   " + said(out))

    print("\n=== Coverage boundary (Kabir switches to the civil-services goal) ===")
    b = fresh(a.method)
    b.initial_plan("kabir")
    out = b.change_goal("kabir", "GOAL_UPSC")
    print(f"\n-- v{out['version']}")
    print("   " + said(out))


if __name__ == "__main__":
    main()
