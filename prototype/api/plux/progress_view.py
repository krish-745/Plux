"""Read the engine's progress for the show_cards tool."""
from __future__ import annotations

from prototype import api


def read_cards(student_id: str, ids: list[str], overview: bool) -> dict:
    # A running engine is already imported. Loading it here can consume the
    # remaining time for the model to answer after the tool call.
    engine = getattr(api, "engine", None)
    world = engine.current_world() if engine is not None else None
    result = {"shown": ids}
    if world is None:
        return result

    from prototype.api import core_loop_runtime, flags, kg_read, strength, views

    with world.lock:
        try:
            profile = world.profile(student_id)
        except KeyError:
            return result

        if overview:
            goal = world.kg.goals.get(profile.goal_id)
            if goal is None:
                return result
            ids = list(goal.targets)
            result["shown"] = ids
            readiness = views.readiness(world, student_id)
            result["tally"] = {
                "goal": readiness["goal"],
                # the course topics shown here; readiness["topics"] also counts the goal's outside skills
                "total": readiness["course_topics"],
                "proven": readiness["course_proven"],
                # Readiness includes proven topics in its count of assessed topics.
                "practising": readiness["practising"] - readiness["course_proven"],
                "not_started": readiness["course_topics"] - readiness["practising"],
            }

        states, now = strength.core_states(world, student_id), world.clock(student_id)
        assessed = {card_id for card_id in ids if card_id in states and states[card_id].assessments_taken}
        last_checks: dict[str, float] = {}
        if assessed:
            held = flags.held_questions(student_id)
            for event in world.store.events(student_id):
                if event.node_id in assessed and event.signal_type != "module_completion" and (
                    not event.item_id or kg_read.question_id(event.item_id) not in held
                ):
                    last_checks[event.node_id] = max(last_checks.get(event.node_id, 0), event.timestamp_days)

        try:
            loop = core_loop_runtime.views_for(world, student_id) if core_loop_runtime.enabled() else {}
        except Exception:  # noqa: BLE001
            loop = {}
        cards = []
        for card_id in ids:
            state = states.get(card_id)
            proof = views.proof_state(state, card_id in assessed, False, now) if state is not None else None
            cards.append({
                "id": card_id,
                "state": "proven" if proof == "review_due" else proof,
                "last_check_day": last_checks.get(card_id),
                "next_check_day": state.next_review_day if proof in ("proven", "review_due") else None,
                "check_due": proof == "review_due",
                **({"core_loop_level": loop[card_id].get("level") or loop[card_id].get("status"),
                    "core_loop_review_due": bool(loop[card_id].get("review_due_now"))} if card_id in loop else {}),
            })
        result["cards"] = cards
    return result
