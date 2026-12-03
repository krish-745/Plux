"""Child process for a pinned ENGINE checkout. Invoke through evals.todos."""

from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

from checks import PER_STUDENT, check, digest, public_source_id, sample


def insert_rows(db, rows):
    from psycopg.types.json import Jsonb

    fields = (
        "id", "kind", "label", "action", "source", "source_url", "skill_tags", "minutes",
        "eligibility", "valid_from", "valid_to", "last_checked", "verified", "demo",
    )
    sql = f"INSERT INTO p1_todo_sources ({','.join(fields)}) VALUES ({','.join(['%s'] * len(fields))})"
    with db.cursor() as cur, cur.connection.transaction():
        for row in rows:
            values = tuple(
                Jsonb(row[key]) if key == "eligibility" else row.get(key) if key == "source_url" else row[key]
                for key in fields
            )
            cur.execute(sql, values)


def collect(todos, world, students, sources, day, mode):
    os.environ["P1_TODOS"] = "demo" if mode == "demo" else "1"
    cases, observed, samples = [], [], []
    for sid in students:
        student = world.profile(sid).model_dump()
        try:
            _, plan = world.latest(sid)
        except KeyError:
            samples.append({"student": sid, "goal": student["goal_id"], "selected": 0, "reason": "NO_PLAN"})
            continue
        plan_steps = {step["skill"]: step["name"] for step in plan["week"].get("self_study", [])}
        goal_name = world.kg.goals[student["goal_id"]].name
        seen, selected_sources = set(), set()
        picked = []
        response = todos.refresh(sid)
        while response.get("status") == "ready":
            proposed = [card for card in response["coming_up"] if card["status"] == "proposed"]
            previous_count = len(seen)
            for card in proposed:
                if card["id"] in seen:
                    continue
                seen.add(card["id"])
                source_id = (card.get("source") or {}).get("id")
                result = check(card, sources.get(source_id), student, day, mode)
                observed.append(result)
                if len(picked) >= PER_STUDENT or source_id in selected_sources:
                    continue
                selected_sources.add(source_id)
                why = card.get("why") or {}
                context = (
                    f"Year {student['year']}, {student['programme']}. Goal: {goal_name}. "
                    f"Current plan card: {plan_steps.get(why.get('skill'), 'unlisted')}. "
                    f"Study budget: {student['weekly_hours_available']:g} hours/week."
                )
                case_id = digest("T194-rating-v1", day, sid, source_id, context, card["action"], card["title"],
                                 card["minutes"], card["by"])[:24]
                rating_row = {
                    "case_id": case_id,
                    "student_context": context,
                    "title": card["title"], "action": card["action"], "minutes": card["minutes"],
                    "due": card["by"], "rating": "",
                }
                picked.append({"case_id": case_id, "student": sid, "source_id": source_id,
                               **result, "rating_row": rating_row})
            if len(picked) == PER_STUDENT or len(seen) == previous_count:
                break
            todos.skip(sid, proposed[0]["id"], todos.Skip(reason="other"))
            response = todos.refresh(sid)
        cases.extend(picked)
        samples.append({"student": sid, "goal": student["goal_id"], "selected": len(picked),
                        "observed": len(seen), "producer_status": response["status"]})
    return cases, observed, samples


def isolation_probe(todos, db, world, students, day):
    """Require a demo positive control before testing the same database in release mode."""
    from fastapi import HTTPException

    for sid in students:
        try:
            profile, steps = todos._plan(world, sid)
        except KeyError:
            continue
        if steps and profile.weekly_hours_available * 60 >= 1:
            break
    else:
        return {"status": "BLOCKED", "reason": "no profile with an actionable outside-study step"}
    skill = next(iter(steps))
    source_id = "t194-demo-isolation-canary"
    insert_rows(db, [{
        "id": source_id, "kind": "platform", "label": "Example practice", "action": "Try an example.",
        "source": "Synthetic control", "skill_tags": [skill], "minutes": 1, "eligibility": {},
        "valid_from": day, "valid_to": day, "last_checked": day, "verified": True, "demo": True,
    }])
    # Remove competing contract rows, keep the canary alongside the persisted demo offer on mode switch.
    with db.cursor() as cur, cur.connection.transaction():
        cur.execute("DELETE FROM p1_todos")
        cur.execute("DELETE FROM p1_todo_sources WHERE id <> %s", (source_id,))
    os.environ["P1_TODOS"] = "demo"
    visible = [card for card in todos.refresh(sid)["coming_up"] if card["source"]["id"] == source_id]
    if len(visible) != 1:
        return {"status": "BLOCKED", "reason": "demo positive control did not emit"}
    todo_id = visible[0]["id"]
    todos.accept(sid, todo_id)
    os.environ["P1_TODOS"] = "1"
    try:
        todos.done(sid, todo_id)
    except HTTPException as exc:
        done_denied = exc.status_code == 404
    else:
        done_denied = False
    result = todos.refresh(sid)
    os.environ["P1_TODOS"] = "demo"
    completed = todos.done(sid, todo_id)
    if (completed.get("return_check") or {}).get("reason") != "outside_done":
        return {"status": "BLOCKED", "reason": "demo positive control did not produce a completion check"}
    os.environ["P1_TODOS"] = "1"
    after_done = todos.refresh(sid)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_todos")
    fresh = todos.refresh(sid)
    blocked = all(
        state.get("status") == "ready" and not any(
            card["source"].get("demo") or card["source"]["id"] == source_id
            for field in ("coming_up", "outside_steps") for card in state[field]
        ) and state["return_check"] is None
        for state in (result, after_done, fresh)
    )
    return {"status": "PASS" if done_denied and blocked else "FAIL", "demo_visible": len(visible),
            "release_done_denied": done_denied, "release_refresh_blocked_demo": blocked}


def run(settings):
    import psycopg
    from psycopg import sql
    from experiments.prototype_1_3.realdata import TYPE_GOAL
    from prototype.api import db, engine, todos

    tmp = Path(settings["tmp"])
    population, chosen = sample(Path(settings["profiles"]), TYPE_GOAL)
    root = tmp / "profiles"
    (root / "profiles").mkdir(parents=True)
    (root / "named").mkdir()
    for profile in chosen:
        shutil.copyfile(profile, root / profile.parent.name / profile.name)
    students = [profile.stem for profile in chosen]
    os.environ["P1_STUDENTS_DIR"] = str(root)
    os.environ["P1_STUDENTS"] = ",".join(students)
    today = date.fromisoformat(settings["as_of"])

    class SimulatedDate(date):
        @classmethod
        def today(cls):
            return today

    todos.date = SimulatedDate
    with psycopg.connect(settings["admin"], autocommit=True, connect_timeout=5) as conn:
        database = sql.Identifier(settings["database"])
        conn.execute(sql.SQL("CREATE DATABASE {}").format(database))
        try:
            os.environ["P1_TODOS"] = "1"
            db.ensure_ready()
            os.environ["P1_TODOS"] = "demo"
            with db.cursor() as cur, cur.connection.transaction():
                todos.seed(cur.connection)
            if settings["catalog"]:
                rows = json.loads(Path(settings["catalog"]).read_text())
                if not isinstance(rows, list) or not rows:
                    raise ValueError("Catalogue must be a nonempty JSON list of rows")
                insert_rows(db, rows)
            world = engine.world()
            with db.cursor() as cur:
                cur.execute("SELECT * FROM p1_todo_sources")
                catalogue = cur.fetchall()
                sources = {row["id"]: row for row in catalogue}
                for row in catalogue:
                    public_id = public_source_id(row)
                    if public_id in sources and sources[public_id] is not row:
                        raise ValueError("Ambiguous public to-do source identifier")
                    sources[public_id] = row
            demo, demo_observed, demo_samples = collect(todos, world, students, sources, today, "demo")
            with db.cursor() as cur:
                cur.execute("TRUNCATE p1_todos, p1_todo_visits")
            release, release_observed, release_samples = collect(todos, world, students, sources, today, "release")
            return {
                "population": population, "catalogue_rows": len(catalogue),
                "catalogue_demo_rows": sum(row["demo"] for row in catalogue),
                "demo": [demo, demo_observed, demo_samples],
                "release": [release, release_observed, release_samples],
                "isolation": isolation_probe(todos, db, world, students, today),
            }
        finally:
            conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(database))


if __name__ == "__main__":
    settings = json.loads(Path(sys.argv[1]).read_text())
    Path(settings["result"]).write_text(json.dumps(run(settings), default=str))
