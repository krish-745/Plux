"""Goal graphs reach the planner, outside steps reach the week, points and streak follow PTS (product.md 8.2)."""

import json
from types import SimpleNamespace as NS

from evals.adobe import receipt
from experiments.prototype_1_3 import verify
from experiments.prototype_1_3.schemas import StudentProfile
from prototype.api import goal_graphs, progress
from prototype.api.engine import world


def test_founder_and_design_graphs_give_their_goals_targets_and_links():
    for graph, gid, at_least in (("founder", "GOAL_FOUNDER", 40), ("design", "GOAL_DESIGNER", 40)):
        part = goal_graphs.load(graph)
        targets = part["ext_goal_targets"][gid]
        assert len(targets) >= at_least
        linked = {r["skill"] for r in part["learning"]}
        assert len(set(targets) & linked) >= at_least // 2  # most targets have a link to learn from
        assert all(r["url"].startswith("http") for r in part["learning"])


def test_pick_n_keeps_only_the_heaviest_members_of_a_group():
    rows = [{"skill": "a", "w": 1.0, "group": "g"}, {"skill": "b", "w": 0.7, "group": "g"},
            {"skill": "c", "w": 0.4, "group": "g"}, {"skill": "d", "w": 0.2}]
    assert goal_graphs.pick_n(rows, {"g": 1}) == {"a": 1.0, "d": 0.2}


def test_goal_round_trip_preserves_the_learner_record(client, monkeypatch, record_property):
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    sid, original, alternate = "S026", "GOAL_AI", "GOAL_SDE"

    def persisted(w):
        conn = w.store.db  # the engine store is Postgres behind pgshim (6.4), which takes these queries as written
        (profile,) = conn.execute("SELECT profile_json FROM students WHERE student_id = ?", (sid,)).fetchone()
        evidence = conn.execute("SELECT payload_json FROM evidence_log WHERE student_id = ? ORDER BY event_id",
                                (sid,)).fetchall()
        states = conn.execute("SELECT state_json FROM student_skill_state WHERE student_id = ? ORDER BY skill_id",
                              (sid,)).fetchall()
        version, plan = conn.execute("SELECT version, plan_json FROM plan_versions WHERE student_id = ? "
                                     "ORDER BY version DESC LIMIT 1", (sid,)).fetchone()
        # the store merges the academic record into the profile (bf570be6); the raw column holds the rest
        return w.store.profile(sid), evidence, states, version, json.loads(plan)

    def replay():
        assert client.post("/api/admin/reset").status_code == 200
        assert client.post(f"/api/sim/{sid}/week", json={"quality": "mixed", "seed": 5}).status_code == 200
        w = world()
        baseline = persisted(w)
        profile, ledger, states, version, starting_plan = baseline
        assert profile.goal_id == original and profile.completed_courses and ledger
        clock = w.clock(sid)
        plans = []
        for prior_goal, next_goal in ((original, alternate), (alternate, original)):
            edit = client.post(f"/api/students/{sid}/goal", json={"goal_id": next_goal})
            assert edit.status_code == 200, edit.text
            assert edit.json()["changed"]
            version += 1
            new_profile, new_ledger, new_states, saved_version, plan = persisted(w)
            assert new_profile == profile.model_copy(update={"goal_id": next_goal})
            assert new_ledger == ledger and new_states == states and w.clock(sid) == clock
            assert saved_version == version and plan["goal_id"] == next_goal
            violations = verify.verify_plan(plan, new_profile, w.kg, w.states(sid), w.buddy.rules)
            assert violations == [] and w.buddy.llm is None
            card = client.get(f"/api/students/{sid}/changes/{version}").raise_for_status().json()
            assert card["reason"] == f"goal changed from {w.kg.goals[prior_goal].name} to {w.kg.goals[next_goal].name}"
            plans.append((plan, card["reason"]))
        assert plans[-1][0] == starting_plan
        return baseline, plans

    baseline, plans = replay()
    assert (baseline, plans) == replay()
    record_property("adobe_7", receipt(
        baseline, plans, plans[0][1], return_reason=plans[1][1], verifier_violations=[],
        scope="AI engineer and software engineer. Higher-studies runway and dates need sourced inputs.",
    ))


def _world(events, clock=10.0, weights=None):
    return NS(store=NS(events=lambda sid: events), clock=lambda sid: clock,
              profile=lambda sid: NS(goal_id="G"), kg=NS(goals={"G": NS(weights=weights or {})}))


def _ev(day, item, score=100.0, attempts=1, node="t"):
    return NS(timestamp_days=day, item_id=item, raw_score=score, attempts=attempts, node_id=node)


def test_points_pay_once_halve_with_a_hint_and_never_for_a_fail():
    w = _world([_ev(10.1, "q1"), _ev(10.2, "q1"), _ev(10.3, "q2", attempts=2), _ev(10.4, "q3", score=0)],
               weights={"t": 1.0})
    p = progress.compute(w, "S")
    assert p["points"] == 30 + 15  # core x10, once; the hinted one at half; the failed one nothing


def test_streak_counts_days_forgives_one_rest_day_a_week_and_breaks_calmly():
    days = [1, 2, 3, 5, 6]  # day 4 is the rest day
    p = progress.compute(_world([_ev(d + 0.5, f"q{d}") for d in days], clock=6.5), "S")
    assert p["streak"] == 5 and p["multiplier"] == 1.2
    gone = progress.compute(_world([_ev(1.5, "q1"), _ev(2.5, "q2")], clock=9.0), "S")
    assert gone["streak"] == 0 and gone["broken"] and gone["longest"] == 2


def test_no_points_or_streak_without_a_passed_check():
    p = progress.compute(_world([_ev(1.5, "q1", score=0)], clock=2.0), "S")
    assert p["points"] == 0 and p["streak"] == 0 and not p["broken"]


GUILT = ("lazy", "slack", "weak", "you failed", "don't lose", "lose your streak", "falling behind", "hurry")


def test_a_founder_students_week_has_outside_steps_with_links_and_a_tick(client):
    client.post("/api/admin/reset")
    sid = next(s["id"] for s in client.get("/api/students").json() if s["goal_id"] == "GOAL_FOUNDER")
    goals = {g["id"]: g for g in client.get("/api/goals").json()}
    assert goals["GOAL_FOUNDER"]["mapped"] and goals["GOAL_DESIGNER"]["mapped"]
    week = client.get(f"/api/students/{sid}/plan/week").json()
    out = week["outside"]
    assert out and all(s["skill"].startswith("fnd_") and s["resources"] for s in out)
    skill = out[0]["skill"]
    assert client.post(f"/api/students/{sid}/outside/{skill}", json={"done": True}).status_code == 200
    today = client.get(f"/api/students/{sid}/today").json()
    assert next(s for s in today["outside"] if s["skill"] == skill)["done"]
    assert today["readiness"]["outside_done"] == 1 and today["progress"]["points"] == 0  # PTS-06: a tick earns nothing
    assert client.post(f"/api/students/{sid}/outside/not_a_skill", json={"done": True}).status_code == 404


def test_points_grow_after_simulated_weeks_and_copy_has_no_guilt(client):
    client.post("/api/admin/reset")
    client.post("/api/sim/S028/week", json={"quality": "strong"})
    p = client.get("/api/students/S028/progress").json()
    assert p["points"] > 0 and p["longest"] >= 1 and len(p["heatmap"]) <= 28
    import json
    import re

    texts = json.dumps(client.get("/api/students/S028/history").json()).lower()
    bad = [m.group(0) for w in GUILT for m in re.finditer(rf".{{0,80}}{re.escape(w)}.{{0,40}}", texts)]
    assert not bad, bad[:4]


def test_a_submit_reports_what_it_earned_and_the_same_question_never_pays_twice(client):
    from prototype.api import kg_read

    client.post("/api/admin/reset")
    week = client.get("/api/students/S028/plan/week").json()
    for b in [b for b in week["blocks"] if b["assessed"]][:6]:
        d = client.get(f"/api/students/S028/blocks/{b['topic']}").json()
        q = next((q for q in d["questions"] if q["gradable"] and not q["done"]), None)
        if q is None:
            continue
        key = kg_read.key_for(q["question_id"])[0]
        if key.format == "mcq":
            response = min(key.correct)
        elif key.format == "msq":
            response = sorted(key.correct)
        else:
            response = str(key.correct)
        ans = {"answers": [{"item_id": q["item_id"], "response": response, "seconds": 30}]}
        path = f"/api/students/S028/blocks/{b['topic']}/answers"
        first = client.post(path, json=ans).raise_for_status().json()
        assert first["results"][0]["correct"] is True
        assert first["progress"]["earned"] > 0
        again = client.post(path, json=ans)
        assert again.status_code in (200, 400, 409), again.text
        if again.status_code == 200:
            assert again.json()["progress"]["earned"] == 0
        return
    raise AssertionError("no question answered right in the first blocks")


def test_every_seed_student_gets_a_step_outside_steps_or_an_honest_not_covered_state(client):
    client.post("/api/admin/reset")
    bad = []
    for s in client.get("/api/students").json():
        t = client.get(f"/api/students/{s['id']}/today").json()
        if t.get("error") == "blocked":
            assert t["detail"]["blocked_by"] == "PLANNING_HORIZON", (s["id"], t)
            continue
        cov = t["coverage"]
        if not (t["step"] or t["outside"] or t["blocks_total"] or (not cov["covered"] and cov.get("missing"))):
            bad.append(s["id"])
    assert not bad, bad[:5]
    civil = next(s["id"] for s in client.get("/api/students").json() if s["goal_id"] == "GOAL_CIVIL_SERVICES")
    cov = client.get(f"/api/students/{civil}/today").json()["coverage"]
    if not cov["covered"]:
        assert cov["electives"] and all(e["code"].startswith("HS") for e in cov["electives"])


def test_the_buddy_the_celebrations_and_the_mock_test_carry_no_guilt_words():
    """The student-facing template lines live in the web app; read them as text (PRN-08)."""
    import re
    from pathlib import Path

    web = Path(__file__).resolve().parents[2] / "web"
    files = ["components/funda/buddy.tsx", "components/funda/celebrate.tsx", "app/s/[sid]/mock/page.tsx",
             "components/funda/progress-bits.tsx"]
    text = "\n".join((web / f).read_text(encoding="utf-8").lower() for f in files)
    words = GUILT + ("you missed your", "streak lost", "don't break", "only ", "shame", "disappoint")
    bad = [m.group(0) for w in words for m in re.finditer(rf"\b{re.escape(w)}\b.{{0,40}}", text)]
    assert not bad, bad
