"""Measure the notes' timing claims (change 4: reported, never asserted). Prints p50 and p99 in microseconds.

python -m experiments.prototype_1_3.bench
"""

from __future__ import annotations

import random
import statistics
import time

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent
from experiments.prototype_1_3.stats import beta_ppf


def timeit(fn, n):
    out = []
    for _ in range(n):
        t = time.perf_counter_ns()
        fn()
        out.append((time.perf_counter_ns() - t) / 1000)
    out.sort()
    return statistics.median(out), out[int(0.99 * (len(out) - 1))]


def main() -> None:
    rng = random.Random(0)
    cal = Calibration()
    s = kt.init_skill("k", cal)
    seed, students = mock_seed()
    kg = KnowledgeGraph(seed)
    st = Store(kg, cal)
    st.reset_all(students)
    micro_ids = sorted(kg.micro)
    # about 20 semesters of evidence: 400 events
    for i in range(400):
        st.append_event(
            EvidenceEvent(
                event_id=0,
                student_id="riya",
                node_id=rng.choice(micro_ids),
                signal_type="diagnostic_quiz",
                raw_score=rng.uniform(0, 100),
                timestamp_days=i * 3,
                time_spent_mins=10,
                expected_time_mins=10,
            )
        )
    b = Buddy(st)
    b.initial_plan("kabir")
    rows = [
        ("beta_ppf (notes: ~8 us)", timeit(lambda: beta_ppf(0.25, rng.uniform(1, 30), rng.uniform(1, 30)), 2000)),
        ("update_skill, one event", timeit(lambda: kt.update_skill(s, 0.6, 1.5, None, 3.0, cal), 2000)),
        ("replay 400 events from SQLite (notes: <50 us)", timeit(lambda: st.replay("riya"), 20)),
        (
            "admin_edit_and_replay, 400 events (notes: <1 ms)",
            timeit(lambda: st.admin_edit_and_replay("riya", 1, 50), 20),
        ),
        (
            "process_event end to end (notes: <15 ms)",
            timeit(
                lambda: b.process_event(
                    EvidenceEvent(
                        event_id=0,
                        student_id="kabir",
                        node_id="micro_probability",
                        signal_type="diagnostic_quiz",
                        raw_score=rng.uniform(0, 100),
                        timestamp_days=1,
                        time_spent_mins=10,
                        expected_time_mins=10,
                    )
                ),
                50,
            ),
        ),
        ("macro re-solve with CP-SAT (T5-T7)", timeit(lambda: b.reject_course("kabir", "XX000"), 20)),
    ]
    for name, (p50, p99) in rows:
        print(f"{name:52} p50 {p50:10.1f} us   p99 {p99:10.1f} us")


if __name__ == "__main__":
    main()
