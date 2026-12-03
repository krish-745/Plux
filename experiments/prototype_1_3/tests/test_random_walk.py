"""A seeded random walk over everything a student or an admin can do.

The other tests use scenarios chosen by hand. This one does not: it mixes evidence events and
commands in random order and checks the invariants that must hold whatever happens:
- no plan ever fails verification (the orchestrator would raise PlanInvalid),
- every saved version shows what changed,
- versions count up by one,
- the same seed gives the same history.
"""

import random

import pytest

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.demo import fresh
from experiments.prototype_1_3.rules import T3_UNLOCK_MODES
from experiments.prototype_1_3.schemas import EvidenceEvent

STUDENTS = ("riya", "kabir", "meher")
SIGNALS = ["diagnostic_quiz"] * 4 + ["active_exercise"] * 3 + ["final_exam", "module_completion"]
STEPS = 45


def walk(sid: str, mode: str, seed: int):
    rng = random.Random(f"{sid}-{mode}-{seed}")
    b = fresh(rng.choice(["ra4kt", "baseline"]))
    b.rules["t3_unlock"] = mode
    b.initial_plan(sid)
    topics, courses, goals = sorted(b.kg.micro), sorted(b.kg.courses), sorted(b.kg.goals)
    t = 0.0
    added = False
    focus, streak = rng.choice(topics[:6]), "good"
    log = []
    for step in range(STEPS):
        t += rng.choice([0.5, 1, 2, 7, 30])
        roll = rng.random()
        outs = []
        if roll < 0.62:
            # a student has good and bad streaks on one topic at a time, so gates and proofs actually happen
            if rng.random() < 0.12:
                focus, streak = rng.choice(topics), rng.choice(["good", "bad", "mixed"])
            on_focus = rng.random() < 0.6
            node = focus if on_focus else rng.choice(topics)
            pool = {"good": [88, 92, 95, 100], "bad": [10, 25, 30, 45]}.get(streak if on_focus else "mixed")
            pool = pool or [10, 25, 30, 45, 60, 72, 80, 90, 95, 100]
            clean = on_focus and streak == "good"
            e = EvidenceEvent(
                event_id=0,
                student_id=sid,
                node_id=node,
                signal_type="diagnostic_quiz" if clean else rng.choice(SIGNALS),
                raw_score=rng.choice(pool),
                attempts=1 if clean else rng.randint(1, 4),
                time_spent_mins=10 if clean else rng.choice([1, 8, 12, 40]),
                expected_time_mins=10,
                assessment_weight=rng.choice([0, 0, 20, 50]),
                timestamp_days=t,
            )
            action = f"event {node} {e.signal_type} {e.raw_score}"
            outs.append(b.process_event(e))
        elif roll < 0.68:
            reg = set(b.store.profile(sid).registered_courses)  # a registered course is locked (checked elsewhere)
            code = rng.choice([c for c in courses if c not in reg] + ["XX999"])
            action = f"reject {code}"
            outs.append(b.reject_course(sid, code))
        elif roll < 0.75:
            p = b.store.profile(sid)
            reqs = [
                macro.Request(rng.choice(courses), rng.randint(p.current_semester, p.last_semester))
                for _ in range(rng.randint(1, 2))
            ]
            action = f"place {[(r.course, r.semester) for r in reqs]}"
            before = b.store.latest_plan(sid)
            placement = b.request_placement(sid, reqs)
            if placement.get("error") == "blocked":
                assert placement["detail"]["blocked_by"]
                assert b.store.latest_plan(sid) == before
                log.append((action, before[0], placement["detail"]))
                continue
            outs.append(placement)
        elif roll < 0.80:
            g = rng.choice(goals)
            action = f"goal {g}"
            outs.append(b.change_goal(sid, g))
        elif roll < 0.87:
            events = b.store.events(sid)
            if not events:
                continue
            e = rng.choice(events)
            score = rng.choice([5, 35, 65, 95])
            action = f"edit {e.event_id} -> {score}"
            outs.append(b.admin_edit_score(sid, e.event_id, score))
        elif roll < 0.93:
            if rng.random() < 0.5:
                key, value = "max_credits_per_sem", rng.choice([0, 3, 6, 8, 12])
            else:
                key, value = "t3_unlock", rng.choice(T3_UNLOCK_MODES)
            action = f"rule {key}={value}"
            outs.append(b.admin_change_rule(key, value, [sid])[sid])
        elif roll < 0.96 and not added:
            added = True
            action = "add course CS210"
            course = dict(
                code="CS210",
                title="Practical Databases",
                credits=3,
                semester_offered="Both",
                course_type="Core",
                teaches={"micro_sql_basics": 1.0, "micro_sql_joins": 0.8},
            )
            outs.append(b.admin_add_course(course, [sid])[sid])
        else:
            offers = b.store.latest_plan(sid)[1]["options"]
            if not offers:
                continue
            topic = rng.choice(sorted(offers))
            choice = rng.choice(["A", "B"])
            if choice == "B" and not (offers[topic]["B_pivot"] or {}).get("goal"):
                choice = "A"
            action = f"choose {choice} for {topic}"
            outs.append(b.choose_option(sid, choice, topic))
        for out in outs:
            if out["changed"]:
                assert out["delta"].shows_a_plan_change(), f"step {step} ({action}): empty delta"
                assert out["explanation"]["text"]
            log.append((action, out["version"], out["changed"]))
    return b, log


@pytest.mark.parametrize("sid", STUDENTS)
@pytest.mark.parametrize("mode", T3_UNLOCK_MODES)
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_random_walk_keeps_every_invariant(sid, mode, seed):
    b, log = walk(sid, mode, seed)  # PlanInvalid, or any other error, fails here
    hist = b.store.plan_history(sid)
    assert [h["version"] for h in hist] == list(range(1, len(hist) + 1))
    assert len(hist) >= 5, "the walk should actually change the plan"
    # the last plan is still valid, and nothing in the week waits on a topic that does not exist
    plan = b.store.latest_plan(sid)[1]
    for h in plan["week"]["held"]:
        assert h["waiting_on"] and all(g in b.kg.micro for g in h["waiting_on"])
    assert plan["week"]["minutes"] <= plan["week"]["budget_minutes"]
    assert plan["coverage"]["goal"] == b.store.profile(sid).goal_id


def test_random_walk_is_deterministic():
    a, log_a = walk("riya", "routine", 7)
    b, log_b = walk("riya", "routine", 7)
    assert log_a == log_b and a.store.dump() == b.store.dump()


def test_random_walk_reaches_the_interesting_states():
    # guard against a walk that passes because nothing happens in it
    seen = set()
    for sid in STUDENTS:
        for seed in (1, 2, 3):
            b, log = walk(sid, "routine", seed)
            if any(isinstance(outcome, dict) and outcome.get("blocked_by") for _, _, outcome in log):
                seen.add("blocked_placement")
            for h in b.store.plan_history(sid):
                seen.add(h["trigger"].split("_")[0])
                d = h["delta"]
                seen.update(
                    k
                    for k in (
                        "held",
                        "released",
                        "options",
                        "decisions",
                        "moved_courses",
                        "unverified",
                        "updated_micro_bundles",
                    )
                    if d.get(k)
                )
                if d.get("coverage"):
                    seen.add("coverage:" + d["coverage"]["level"])
    for must in (
        "T1",
        "T2",
        "T3",
        "T5",
        "T6",
        "T7",
        "held",
        "released",
        "unverified",
        "updated_micro_bundles",
        "blocked_placement",
        "coverage:full",
        "coverage:partial",
        "coverage:unreviewed",
    ):
        assert must in seen, f"{must} never happened in any walk; saw {sorted(seen)}"
