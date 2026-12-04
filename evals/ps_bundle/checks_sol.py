"""Replay T188's student journeys through the prototype API."""

from __future__ import annotations

import os
import re
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evals.journey.run import PERSONAS, Journey, answer


def _receipt(j: Journey) -> tuple[dict, dict]:
    from prototype.api import db, kg_read

    base = f"/api/students/{j.sid}"
    semester = j._req("get", f"{base}/plan/semester")
    week = j._req("get", f"{base}/plan/week")
    model = j._req("get", f"{base}/model")
    courses = [[term["semester"], [c["code"] for c in term["courses"]]] for term in semester["semesters"]]
    # The prototype uses the loaded catalogue, including programme-specific courses.
    known = kg_read.course_names()
    recommendations = {
        (r["title"], r["url"])
        for groups, key in ((week["blocks"], "recommended"), (week["outside"], "resources"))
        for group in groups for r in group[key]
    }
    with db.connect() as conn:
        rows = conn.execute("SELECT name, url FROM kg_resources WHERE url = ANY(%s)",
                            (sorted({url for _, url in recommendations if url}),))
        seeded_resources = {(r["name"], r["url"]) for r in rows}
    plan = {
        "goal": semester["goal"],
        "version": semester["version"],
        "courses": courses,
        "unknown_courses": sorted({code for _, codes in courses for code in codes if code not in known}),
        "unseeded_resources": sorted({title for title, url in recommendations if (title, url) not in seeded_resources}),
        "outside_topics": [step["name"] for step in week["outside"]],
        "minutes": week["minutes"],
        "budget": week["budget_minutes"],
        "blocks": [
            {"topic": b["topic_name"], "reason": b["reason"], "minutes": b["minutes"],
             "remaining_checks": sum(bool(i.get("gradable") and not i["done"]) for i in b["items"])}
            for b in week["blocks"]
        ],
    }
    proof = {
        "readiness": {k: v for k, v in model["readiness"].items() if k != "goal_id"},
        "proven": sorted(t["name"] for t in model["topics"] if t["state"] == "proven"),
        "evidence": [
            {"topic": row["topic_name"], "score": row["score"], "attempts": row["attempts"]}
            for row in model["evidence"]
        ],
    }
    return plan, proof


def _board(j: Journey, topic: str, side_question: str, restarted) -> tuple[dict, dict]:
    base = f"/api/students/{j.sid}"
    thread_path = f"{base}/threads"
    block_path = f"{base}/blocks/{topic}"
    thread = j._req("post", thread_path, {"kind": "board", "surface_key": topic})["id"]
    history = f"/api/threads/{thread}"
    block = j._req("get", block_path)
    questions = block["questions"]
    index, item = next((n, q) for n, q in enumerate(questions, 1) if not q["done"])
    board_page = {"screen": "practise", "topic": topic, "item_id": item["item_id"],
                  "step": {"n": index, "of": len(questions)}}
    # Give the Board a main-line turn that must survive the aside and reopening.
    j._req("post", "/api/professor/turn", {
        "student_id": j.sid, "thread_id": thread, "text": f"explain {block['topic_name']}",
        "page": {"screen": "board", "topic": topic},
    })
    before = j._req("get", history)
    main_before = j._req("get", f"{history}?asides=false")
    receipts = _receipt(j)
    reply = j._req("post", "/api/professor/turn", {
        "student_id": j.sid, "thread_id": thread, "text": f"/btw {side_question}", "page": board_page,
    })
    after = j._req("get", f"{history}?asides=false")
    target = {key: board_page[key] for key in ("screen", "topic", "item_id")}
    aside = {
        "answered": reply.get("intent") == "side_question" and bool(reply.get("text"))
        and not bool((reply.get("detail") or {}).get("declined")),
        "returned_to_item": (reply.get("resume") or {}).get("target") == target,
        "main_line_unchanged": bool(before["turns"]) and main_before["turns"] == after["turns"]
        and before["state"] == after["state"],
        "plan_and_proof_unchanged": receipts == _receipt(j),
        "question_unchanged": j._req("get", block_path)["questions"] == questions,
    }
    j.c = restarted
    reopened = j._req("post", thread_path, {"kind": "board", "surface_key": topic})
    persisted = j._req("get", history)
    restart = {
        "same_board": reopened["id"] == thread and persisted["state"] == after["state"],
        "learning_turns_persisted": persisted["turns"][:len(before["turns"])] == before["turns"],
        "aside_persisted": any(turn.get("kind") == "aside" and turn.get("role") == "professor"
                               and turn.get("text") == reply.get("text") for turn in persisted["turns"]),
        "same_plan_and_proof": _receipt(j) == receipts,
        "same_learning_step": j._req("get", block_path)["questions"] == questions,
    }
    return aside, restart


def _quiz(j: Journey, questions: list[dict], pattern: list[bool]) -> dict:
    answers = [
        {"item_id": q["item_id"], "response": answer(q["item_id"], pattern[n % len(pattern)], q["options"]),
         "seconds": 90}
        for n, q in enumerate(questions)
    ]
    return j._req("post", f"/api/students/{j.sid}/mock/answers", {"answers": answers, "seconds": 900})


def _quant_round(j: Journey) -> dict:
    from prototype.api import quant_mock

    path = f"/api/students/{j.sid}/mock/quant/1"
    form = quant_mock._form("1")
    state = j._req("post", path)
    for spec in form.objective:
        key = quant_mock._items()[spec["id"]]
        response = ord(key["answer"]) - ord("A") if key["format"] == "mcq" else key["answer"]
        state = j._req("post", f"{path}/action", {"type": "answer", "step": state["step"], "response": response})
    turns = state["market"]["turns"]
    for _ in range(turns):
        action = {"type": "quote", "step": state["step"], **state["market"]["example_quote"]}
        state = j._req("post", f"{path}/action", action)
    persisted = j._req("get", path)
    return {
        "completed": state["status"] == "complete" and state == persisted,
        "objective_right": sum(section["right"] for section in state["objective_scores"]),
        "objective_total": len(form.objective),
        "market_turns": turns,
        "market_score": state["market_score"],
    }


def _replay(data: dict, client, restarted) -> tuple[bool, dict]:
    replay = {stage["action"]: stage for stage in data["replay"]}
    goal = data["goal"]
    goals = client.get("/api/goals").raise_for_status().json()
    goal_row = next((row for row in goals if row["id"] == goal and row["mapped"]), None)
    if goal_row is None:
        return False, {"assess": {"mapped_goal": False}}

    stages, twins, start = {}, {}, {}
    for twin in ("strong", "weak"):
        j = twins[twin] = Journey(client, goal, twin, live=False)
        j.assess([True, False])
        week = j.personalise()
        start[twin] = _receipt(j)
        preferred = data.get("practice_topics", [])
        # Put material relevant to the student's goal first, when it is on their plan.
        week["blocks"].sort(key=lambda b: not any(term in b["topic_name"].lower() for term in preferred))
        topics = j.learn(week)
        aside, restart = _board(j, topics[0], replay["side_question"]["message"], restarted)
        j.practise(topics, right=True)
        stages[twin] = {
            "assess": j.stages[0]["ok"],
            "personalise": j.stages[1]["ok"],
            "learn": j.stages[2]["ok"],
            "learning_topic": j.stages[2]["facts"]["topic"],
            "side_question": aside,
            "restart": restart,
            "practise": j.stages[3]["ok"],
        }

    before = {name: _receipt(j) for name, j in twins.items()}
    mocks = {name: j._req("get", f"/api/students/{j.sid}/mock") for name, j in twins.items()}
    same_snapshot = start["strong"] == start["weak"] and before["strong"] == before["weak"]
    same_quiz = mocks["strong"]["questions"] == mocks["weak"]["questions"] and bool(mocks["strong"]["questions"])
    observed = {
        "stages": stages,
        "plan_before": start["strong"][0],
        "proof_before": start["strong"][1],
        "fork_quiz": {"same_snapshot": same_snapshot, "same_quiz": same_quiz,
                      "practised_topics": {name: mock["practised"] for name, mock in mocks.items()}},
    }
    if not (same_snapshot and same_quiz):
        return False, observed

    outcomes = {name: _quiz(j, mocks[name]["questions"], replay["fork_quiz"]["forks"][name]["correct"])
                for name, j in twins.items()}
    after = {name: _receipt(j) for name, j in twins.items()}
    for name, result in outcomes.items():
        plan, proof = after[name]
        scored = [(row["topic_name"], 100.0 if row["correct"] else 0.0) for row in reversed(result["results"])]
        recorded = [(row["topic"], row["score"]) for row in proof["evidence"][:len(scored)]]
        stages[name]["demonstrate_mastery"] = {
            "graded": result["of"], "correct": result["right"], "within_time": result["within_time"],
            "newly_proven": sorted(t["name"] for t in result["proven_now"]),
            "graded_evidence_persisted": bool(scored) and scored == recorded,
        }
        stages[name]["plan_after"] = plan
        stages[name]["proof_after"] = proof
    strong, weak = outcomes["strong"], outcomes["weak"]
    strong_plan, strong_proof = after["strong"]
    _, weak_proof = after["weak"]
    repeated = sorted({b["topic"] for b in strong_plan["blocks"] if b["remaining_checks"]}
                      & set(strong_proof["proven"]))
    schedules = {name: [(b["topic"], b["reason"], b["minutes"]) for b in receipt[0]["blocks"]]
                 for name, receipt in after.items()}
    plans_differ = schedules["strong"] != schedules["weak"]
    observed["fork_quiz"].update({
        "plans_differ": plans_differ,
        "proof_differs": strong_proof != weak_proof,
        "mastered_topics_repeated": repeated,
    })
    completed = all(
        stage["assess"] and stage["personalise"] and stage["learn"] and stage["practise"]
        and all(stage["side_question"].values()) and all(stage["restart"].values())
        for stage in stages.values()
    )
    plans_valid = all(not plan["unknown_courses"] and not plan["unseeded_resources"]
                      and 0 < plan["minutes"] <= plan["budget"]
                      for plan, _ in (*start.values(), *after.values()))
    saved_scores = all(stage["demonstrate_mastery"]["graded_evidence_persisted"] for stage in stages.values())
    ok = (completed and plans_valid and plans_differ and not repeated and saved_scores
          and strong["within_time"] and weak["within_time"] and strong["of"] == weak["of"] > 0
          and strong["right"] == strong["of"] > weak["right"] and strong_proof != weak_proof)
    if goal == "GOAL_QUANT":
        round_result = observed["quant_mock"] = _quant_round(twins["strong"])
        ok = (ok and round_result["completed"] and round_result["objective_right"] == round_result["objective_total"]
              and round_result["market_turns"] > 0 and bool(round_result["market_score"]))
    if goal == "GOAL_FOUNDER":
        # The course mock above can grade the student's course work. The drafted Founder Day
        # still needs a student route for the numbers case, customer interview and pitch.
        mock = goal_row.get("mock") or {}
        observed["founder_day_available"] = mock.get("id") == "founder" and mock.get("available") is True
        observed["founder_day_replayed"] = False
        ok = ok and bool(data.get("founder_day_pending"))  # the full replay stays NOT_BUILT until the route exists
    return ok, observed


def journey(data: dict) -> tuple[bool, dict]:
    name = os.environ.get("P1_TEST_DB", "funda_test_t188_sol")
    if not re.fullmatch(r"funda_test_t188_[a-z0-9_]+", name):
        return False, {"setup": "P1_TEST_DB must identify an isolated T188 test database"}
    base = os.environ.get("P1_TEST_DB_ADMIN", "postgresql://funda:funda@127.0.0.1:5433/postgres")
    url = f"{base.rsplit('/', 1)[0]}/{name}"
    import psycopg
    with psycopg.connect(base, autocommit=True, connect_timeout=5) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone():
            conn.execute(f'CREATE DATABASE "{name}"')
    persona = data["programme"], data["semester"], data["cgpa"], data["hours_per_week"]
    with TemporaryDirectory(prefix="ps-journey-") as data_dir, patch.dict(os.environ, {
        "DATABASE_URL": url, "P1_DATA_DIR": data_dir, "P1_JOBS_WORKER": "0",
        "LLM_FAKE": "1", "LLM_MODEL": "", "LLM_API_KEY": "", "EMBEDDING_MODEL": "", "FUNDA_TRACING": "off",
        "ENGINE2_SHADOW": "0", "VOICE": "off",
    }), patch.dict(PERSONAS, {data["goal"]: persona}):
        from fastapi.testclient import TestClient
        from starlette.applications import Starlette
        from starlette.routing import Mount
        from prototype.api import engine, main, onboarding

        if engine._world is not None and engine._world.store.db.dsn != url:
            return False, {"setup": "The app is already using a different database. Run the bundle in a fresh process."}

        # Onboarding normally uses each draft's random UUID to break diagnostic ties.
        # Give the real picker the same seed for both students and both registry runs.
        pick = onboarding.D.next_item

        def pick_for_replay(subject, answers, _seed):
            return pick(subject, answers, "ps-journey")

        # Embeddings are off, so skip the background wait for vectors.
        with patch.object(onboarding.D, "next_item", pick_for_replay), patch.object(main, "_warm_search", lambda: None):
            # A fresh client uses the same running routes without starting the app a second time.
            with TestClient(main.app) as client, TestClient(Starlette(routes=[Mount("/", app=main.app)])) as restarted:
                return _replay(data, client, restarted)


CHECKS = {"journey": journey}
