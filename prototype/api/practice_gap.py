"""X5: the practice-vs-exam gap check. Computed from the events each time, never stored on the student.

A skill has a gap when the student does well in practice (accuracy >= 0.80 over at least 5 practice answers) but
badly in recent exams (accuracy <= 0.40 over their latest 5 `final_exam` answers, the Arena and mock tests).
Practice is every graded signal except `final_exam`; the Board's `board_practice` taps and `module_completion`
are left out (taps record only right answers, so they would inflate the accuracy)."""

from __future__ import annotations

from collections import defaultdict

PRACTICE_MIN_N = 5
PRACTICE_ACC_AT = 0.80
EXAM_LATEST_N = 5
EXAM_ACC_AT = 0.40
GAP_MIN_EXAM_N = 3  # fewer exam answers than this on a skill never make a gap
RIGHT_AT = 70.0  # a score at or above this is a right answer (the engine's PASS_AT, 0.70)
_NOT_PRACTICE = {"final_exam", "board_practice", "module_completion"}


def _acc(scores: list[float]) -> float:
    return round(sum(1 for s in scores if s >= RIGHT_AT) / len(scores), 3)


def practice_exam_gap(events) -> list[dict]:
    """[{skill, practice_acc, practice_n, exam_acc, exam_n}] for each skill with a gap, sorted by skill.
    `events` are EvidenceEvents in the order they happened."""
    practice: dict[str, list[float]] = defaultdict(list)
    exam: dict[str, list[float]] = defaultdict(list)
    for e in events:
        if e.signal_type == "final_exam":
            exam[e.node_id].append(e.raw_score)
        elif e.signal_type not in _NOT_PRACTICE:
            practice[e.node_id].append(e.raw_score)
    out = []
    for skill in sorted(exam):
        p, x = practice.get(skill, []), exam[skill][-EXAM_LATEST_N:]
        if len(p) < PRACTICE_MIN_N or len(x) < GAP_MIN_EXAM_N:
            continue
        pa, xa = _acc(p), _acc(x)
        if pa >= PRACTICE_ACC_AT and xa <= EXAM_ACC_AT:
            out.append({"skill": skill, "practice_acc": pa, "practice_n": len(p), "exam_acc": xa, "exam_n": len(x)})
    return out


def gaps_for(w, sid: str) -> list[dict]:
    return practice_exam_gap(w.store.events(sid))
