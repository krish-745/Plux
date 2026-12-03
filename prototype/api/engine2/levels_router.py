"""GET /api/engine2/{sid}/levels (R-024) and GET /api/engine2/{sid}/evidence (R-031: the student's evidence view).

Read-only. Levels come from `levels.compute` (pure); this file only gathers its inputs: the student's answers from
`p2_attempt_events`, the proof rule's result from v1 (`views.proven_set`), the bank's band counts from the graph, and
the goal's `needs` weight.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from prototype.api import db, explain, outside_work, views
from prototype.api.engine import world
from prototype.api.engine2 import events_v2, levels

router = APIRouter(prefix="/api/engine2", tags=["engine2-levels"])


def _bank_counts(topics: list[str]) -> dict[str, levels.Bank]:
    """Askable questions per band for each topic (graph `tests` edges; difficulty 1 to 10 mapped onto the bands)."""
    counts: dict[str, dict[str, int]] = {t: {"easy": 0, "medium": 0, "hard": 0} for t in topics}
    if not topics:
        return {}
    with db.cursor() as cur:
        cur.execute("SELECT e.dst AS topic, q.difficulty FROM kg_edges e JOIN kg_questions q ON q.id = e.src "
                    "WHERE e.type = 'tests' AND e.dst = ANY(%s) AND q.difficulty IS NOT NULL", (topics,))
        for r in cur.fetchall():
            counts[r["topic"]][levels.band_from_difficulty(r["difficulty"])] += 1
    return {t: levels.Bank(**c) for t, c in counts.items()}


def _passes(rows: list[dict]) -> dict[str, list[levels.Pass]]:
    by_topic: dict[str, list[levels.Pass]] = {}
    for r in rows:
        if r["correct"] is None or r["band"] not in levels.BANDS:
            continue  # shown, ungraded or unbanded answers are no pass
        hints = r["hint_rungs"] if isinstance(r["hint_rungs"], int) else 0
        by_topic.setdefault(r["topic"], []).append(levels.Pass(
            question_id=r["question_id"], band=r["band"], modality=str(r["modality"]), hints=hints,
            correct=bool(r["correct"]), weight=r["weight_factor"] or 0.0))
    return by_topic


@router.get("/{sid}/levels")
def student_levels(sid: str) -> dict:
    w = world()
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    goal = w.kg.goals[w.profile(sid).goal_id]
    passes = _passes(events_v2.rows(sid))
    confirmed = outside_work.confirmed_skills(sid) if outside_work.enabled() else set()
    topics = sorted(set(goal.targets) | set(passes) | confirmed)
    bank = _bank_counts(topics)
    proven = views.proven_set(w, sid)
    units = []
    for t in topics:
        r = levels.compute(passes.get(t, []), t in proven, bank[t], goal.weights.get(t),
                           outside_confirmed=t in confirmed)
        units.append({"topic": t, "name": explain.topic_name(t), **r})
    return {"student": sid, "goal": goal.name, "units": units, "untested": list(levels.UNTESTED)}


@router.get("/{sid}/evidence")
def student_evidence(sid: str) -> dict:
    if sid not in world().student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    result = {"student": sid, "rows": events_v2.evidence_rows(sid)}
    if outside_work.enabled():
        result["outside_work"] = outside_work.evidence(sid)
    return result
