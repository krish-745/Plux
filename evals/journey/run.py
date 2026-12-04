"""Eval V-journey: the whole loop for a new student, through the real student routes only (PS §1, §6.1, §7
"Demonstrating adaptation"): Assess -> Personalise -> Learn -> Practise -> Adapt -> Demonstrate mastery, plus a plan
change by chat. One persona per goal, run as twins: both onboard with the same answers (one starting snapshot), then
one practises weakly and one strongly, so the report shows the same student's plan after a weak versus a strong
result.

Each stage is checked, not only printed. The report (evals/out/journey.md) is written for a person to read.

    PYTHONPATH=. python -m evals.journey                 # model off: rules and templates
    PYTHONPATH=. python -m evals.journey --live          # the real model for the chat turns (spends a little)
    PYTHONPATH=. python -m evals.journey --goals GOAL_SDE,GOAL_AI

Answers are chosen right or wrong on purpose from the answer key (kg_read.key_for), the way a simulated student
would; the server grades them by code as usual.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out"

CSE = "B.Tech in Computer Science and Engineering"
ME = "B.Tech in Mechanical Engineering"
# goal -> (programme, semester, cgpa, hours a week): dissimilar on purpose (branch, year, time)
PERSONAS = {
    "GOAL_SDE": (CSE, 3, 7.2, 8.0),
    "GOAL_CIVIL_SERVICES": (ME, 5, 6.4, 10.0),
    "GOAL_AI": (CSE, 5, 8.1, 6.0),
    "GOAL_FINANCE": (ME, 3, 7.0, 6.0),
    "GOAL_DESIGNER": (CSE, 3, 7.5, 6.0),
    "GOAL_FOUNDER": (ME, 5, 6.8, 8.0),
    "GOAL_HIGHER_STUDIES": (CSE, 5, 8.6, 10.0),
}
DEFAULT_GOALS = ["GOAL_SDE", "GOAL_FOUNDER", "GOAL_DESIGNER"]  # dissimilar and mapped in the 1 Dec graph
PRACTISE_BLOCKS = 3  # the mock unlocks after 3 of the week's topics are practised


# ---------------------------------------------------------------- answering on purpose

def _key(item_id: str):
    from prototype.api import kg_read

    got = kg_read.key_for(kg_read.question_id(item_id))
    return (got[0], got[1]) if got else (None, None)


def answer(item_id: str, right: bool, options: list | None = None):
    """A response the server will grade right or wrong, from the key. None when code can't grade the item."""
    key, row = _key(item_id)
    if key is None or not key.gradable:
        return None
    n = len(options or (row or {}).get("options") or [])
    if key.format == "mcq":
        good = min(key.correct)
        return good if right else next((i for i in range(max(n, 2)) if i != good), (good + 1) % max(n, 2))
    if key.format == "msq":
        good = sorted(key.correct)
        return good if right else [i for i in range(max(n, 2)) if i not in key.correct][:1] or [0]
    if key.format == "numeric":
        v = float(key.correct)
        return f"{v:g}" if right else f"{v * 3 + 7:g}"
    return None


# ---------------------------------------------------------------- one student

class Journey:
    def __init__(self, client, goal: str, twin: str, live: bool):
        self.c, self.goal, self.twin, self.live = client, goal, twin, live
        self.sid: str | None = None
        self.stages: list[dict] = []

    def _req(self, method: str, path: str, body=None, ok=(200,)):
        r = getattr(self.c, method)(path, **({"json": body} if body is not None else {}))
        if r.status_code not in ok:
            raise AssertionError(f"{method.upper()} {path} -> {r.status_code}: {r.text[:300]}")
        return r.json() if r.content else {}

    def stage(self, name: str, checks: list[tuple[str, bool]], facts: dict) -> None:
        self.stages.append({"stage": name, "ok": all(ok for _, ok in checks),
                            "checks": [{"check": c, "ok": bool(ok)} for c, ok in checks], "facts": facts})

    # Assess: onboarding and the adaptive check
    def assess(self, check_right: list[bool]) -> None:
        prog, sem, cgpa, hours = PERSONAS[self.goal]
        d = self._req("post", "/api/onboarding")["id"]
        steps = [("consent", {"adult": True, "store_answers": True}), ("who", {"name": "Journey"}),
                 ("background", {"programme": prog, "semester": sem, "not_passed": [], "cgpa": cgpa}),
                 ("goals", {"lead": self.goal, "others": []}), ("claims", {"levels": {}})]
        for step, value in steps:
            r = self._req("patch", f"/api/onboarding/{d}", {"step": step, "value": value})
            if r.get("next_step") == "sharpen":  # a goal with outside steps but no course topics: keep it as asked
                self._req("patch", f"/api/onboarding/{d}", {"step": "sharpen", "value": {"choice": "keep"}})
        asked, right = [], 0
        for k in range(12):
            q = self._req("post", f"/api/onboarding/{d}/check/next")
            if q.get("done"):
                break
            item = q["question"]
            want = check_right[k % len(check_right)]
            resp = answer(item["item_id"], want, item.get("options"))
            a = self._req("post", f"/api/onboarding/{d}/check/answer",
                          {"item_id": item["item_id"], "response": resp, "dont_know": resp is None, "seconds": 30})
            asked.append({"subject": (q.get("subject") or {}).get("name"), "right": a.get("correct")})
            right += bool(a.get("correct"))
        for step, value in [("time", {"hours_per_week": hours, "session_minutes": 30, "learn_by": ["practice"]}),
                            ("voice", {"voice": "brief"})]:
            self._req("patch", f"/api/onboarding/{d}", {"step": step, "value": value})
        fin = self._req("post", f"/api/onboarding/{d}/finish")
        self.sid = fin["student_id"]
        rv = fin.get("reveal") or {}
        self.stage("1. Assess (onboarding and the adaptive check)", [
            ("a student id was created", bool(self.sid)),
            ("the check asked 2 to 8 questions", 2 <= len(asked) <= 8),
            ("the reveal names the goal", rv.get("goal_id") == self.goal or bool(rv.get("goal"))),
        ], {"student": self.sid, "programme": prog, "semester": sem, "goal": rv.get("goal"),
            "check": f"{right} of {len(asked)} right", "checked_subjects": [
                {"subject": x.get("name"), "level": x.get("level"), "asked": x.get("asked"), "right": x.get("right")}
                for x in rv.get("checked") or []]})

    # Personalise: the multi-semester plan and this week
    def personalise(self) -> dict:
        sem = self._req("get", f"/api/students/{self.sid}/plan/semester")
        wk = self._req("get", f"/api/students/{self.sid}/plan/week")
        today = self._req("get", f"/api/students/{self.sid}/today?minutes=30")
        self.stage("2. Personalise (plan across semesters, this week)", [
            ("a plan exists (version 1)", sem.get("version") == 1),
            ("the plan spans more than one semester", len(sem.get("semesters") or []) >= 2),
            ("this week has topics", len(wk.get("blocks") or []) > 0),
            ("there is a next step", bool(today.get("step"))),
        ], {"version": sem.get("version"), "goal": sem.get("goal"),
            "semesters": [{"semester": s["semester"], "courses": [c["code"] for c in s["courses"]]}
                          for s in sem.get("semesters") or []],
            "week_minutes": wk.get("minutes"), "budget": wk.get("budget_minutes"),
            "week_topics": [b["topic_name"] for b in wk.get("blocks") or []][:10],
            "next_step": (today.get("step") or {}).get("topic_name"),
            "standing": sem.get("standing"), "coverage": (sem.get("coverage") or {}).get("level")})
        return wk

    # Learn: what the week offers to read, and (live) an explanation from the notes
    def learn(self, wk: dict) -> list[str]:
        blocks = [b for b in wk.get("blocks") or [] if b.get("assessed")]
        first = blocks[0] if blocks else (wk.get("blocks") or [{}])[0]
        b = self._req("get", f"/api/students/{self.sid}/blocks/{first['topic']}") if first.get("topic") else {}
        facts = {"topic": first.get("topic_name"), "recommended": len(b.get("recommended") or []),
                 "sources": len(first.get("sources") or []), "questions": len(b.get("questions") or []),
                 "topics_with_no_material_this_week": len(wk.get("no_material") or [])}
        checks = [("the first topic has practice questions", facts["questions"] > 0)]
        r = self._req("post", "/api/professor/turn", {"student_id": self.sid, "text": f"explain {first.get('topic_name')}"})
        facts["explain"] = {"intent": r.get("intent"), "from": r.get("source"),
                            "notes_cited": [c for c in r.get("cites") or [] if str(c).startswith(("n_", "r_"))],
                            "reply": (r.get("text") or "")[:300]}
        checks.append(("asking to explain it gets a reply", bool(r.get("text"))))
        self.stage("3. Learn (material for this week's topic)", checks, facts)
        return [x["topic"] for x in blocks]  # practise() stops once 3 topics got graded answers

    # Practise and adapt: answer this week's checks, weakly or strongly
    def practise(self, topics: list[str], right: bool) -> None:
        subs = []
        for t in topics:
            qs = self._req("get", f"/api/students/{self.sid}/blocks/{t}").get("questions") or []
            ans = [{"item_id": q["item_id"], "response": answer(q["item_id"], right, q.get("options")), "seconds": 60,
                    "hints": 0, "session": "journey"} for q in qs if q.get("gradable")]
            ans = [a for a in ans if a["response"] is not None]
            if not ans:
                continue
            if len(subs) >= PRACTISE_BLOCKS:
                break
            out = self._req("post", f"/api/students/{self.sid}/blocks/{t}/answers", {"answers": ans})
            subs.append({"topic": t, "answered": len(ans), "right": sum(bool(x.get("correct")) for x in out["results"]),
                         "plan_changed": out.get("changed"), "version": out.get("version"),
                         "triggers": out.get("triggers"), "proven_now": [p["name"] for p in out.get("proven_now") or []],
                         "change": ((out.get("change") or {}).get("text") or "")[:200]})
        model = self._req("get", f"/api/students/{self.sid}/model")
        states = {}
        for row in model.get("topics") or []:
            if row["topic"] in {x["topic"] for x in subs}:
                states[row["topic"]] = {"state": row["state"], "belief": row["progress"]["belief"]}
        self.stage(f"4-5. Practise and adapt ({'strong' if right else 'weak'} answers)", [
            ("answers were graded", sum(s["answered"] for s in subs) > 0),
            ("graded the way they were given", all(s["right"] == (s["answered"] if right else 0) for s in subs)),
        ], {"submits": subs, "skill_states": states})

    # Demonstrate mastery: the timed mock and readiness
    def mastery(self, right: bool) -> None:
        m = self._req("get", f"/api/students/{self.sid}/mock")
        facts: dict = {"mock_ready": m.get("ready"), "why": m.get("why")}
        checks = [("the mock unlocks after practice", bool(m.get("ready")))]
        if m.get("ready"):
            ans = [{"item_id": q["item_id"], "response": answer(q["item_id"], right, q.get("options")), "seconds": 90}
                   for q in m.get("questions") or []]
            out = self._req("post", f"/api/students/{self.sid}/mock/answers", {"answers": ans, "seconds": 900})
            facts.update({"mock": f"{out.get('right')} of {out.get('of')}", "within_time": out.get("within_time"),
                          "readiness_before": (out.get("before") or {}).get("proven_share"),
                          "readiness_after": (out.get("after") or {}).get("proven_share"),
                          "proven_now": [p["name"] for p in out.get("proven_now") or []]})
            checks.append(("the mock was graded", (out.get("of") or 0) > 0))
        rd = self._req("get", f"/api/students/{self.sid}/model").get("readiness") or {}
        facts["readiness"] = {k: rd.get(k) for k in ("goal", "proven", "practising", "topics", "proven_share")}
        self.stage(f"6. Demonstrate mastery ({'strong' if right else 'weak'})", checks, facts)

    # A plan change by chat, asked and approved in words
    def change_by_chat(self) -> None:
        v0 = self._req("get", f"/api/students/{self.sid}/plan/semester")["version"]
        a = self._req("post", "/api/professor/turn", {"student_id": self.sid, "text": "i can only give 5 hours a week now"})
        b = self._req("post", "/api/professor/turn", {"student_id": self.sid, "text": "go ahead",
                                                      **({"thread_id": a["thread_id"]} if a.get("thread_id") else {})})
        v1 = self._req("get", f"/api/students/{self.sid}/plan/semester")["version"]
        wk = self._req("get", f"/api/students/{self.sid}/plan/week")
        self.stage("7. Change the plan by chat (ask, then approve)", [
            ("the request became a change card", (a.get("proposal") or {}).get("kind") == "set_hours"),
            ("'go ahead' applied it", b.get("intent") == "approve_change"),
            ("a new plan version exists", v1 > v0),
            ("the week fits 5 hours", (wk.get("budget_minutes") or 0) <= 300),
        ], {"asked": a.get("text"), "approved": b.get("text"), "version": f"{v0} -> {v1}",
            "week_budget_minutes": wk.get("budget_minutes")})


# ---------------------------------------------------------------- report

def report(rows: list[dict], started: str, live: bool) -> str:
    lines = [f"# Journey run, {started}{' (live model)' if live else ' (model off)'}", ""]
    for g in rows:
        lines += [f"## {g['goal']}", ""]
        if g.get("error"):
            lines += [f"**Stopped:** {g['error']}", ""]
        for twin in ("weak", "strong"):
            j = g.get(twin)
            if not j:
                continue
            lines += [f"### Twin: {twin} (student {j['student']})", ""]
            for s in j["stages"]:
                lines.append(f"- **{'PASS' if s['ok'] else 'FAIL'}** {s['stage']}")
                for c in s["checks"]:
                    if not c["ok"]:
                        lines.append(f"  - failed: {c['check']}")
                lines.append(f"  - `{json.dumps(s['facts'], ensure_ascii=False)[:900]}`")
            lines.append("")
        if g.get("compare"):
            lines += ["### Same start, weak vs strong", "", f"`{json.dumps(g['compare'], ensure_ascii=False)}`", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    live = "--live" in argv
    goals = argv[argv.index("--goals") + 1].split(",") if "--goals" in argv else DEFAULT_GOALS
    from evals.conversation_db import setup

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = []
    with setup(live, fake=os.environ.get("LLM_FAKE") == "1", test_db=os.environ.get("P1_TEST_DB")) as client:
        mapped = {g["id"] for g in client.get("/api/goals").json() if g.get("mapped")}
        for goal in goals:
            row: dict = {"goal": goal}
            rows.append(row)
            if goal not in mapped:
                row["error"] = f"{goal} has no topic map in this graph"
                continue
            try:
                twins = {}
                for twin, right in (("weak", False), ("strong", True)):
                    j = Journey(client, goal, twin, live)
                    j.assess([True, False])  # the same check answers for both: one starting snapshot
                    wk = j.personalise()
                    topics = j.learn(wk)
                    j.practise(topics, right)
                    j.mastery(right)
                    if right:
                        j.change_by_chat()
                    twins[twin] = j
                    row[twin] = {"student": j.sid, "stages": j.stages, "ok": all(s["ok"] for s in j.stages)}
                w, s = twins["weak"], twins["strong"]
                ww = client.get(f"/api/students/{w.sid}/plan/week").json()
                sw_ = client.get(f"/api/students/{s.sid}/plan/semester").json()
                wt = {b["topic_name"] for b in ww.get("blocks") or []}
                st = {b["topic_name"] for b in client.get(f"/api/students/{s.sid}/plan/week").json().get("blocks") or []}
                row["compare"] = {"weak_week_only": sorted(wt - st)[:8], "strong_week_only": sorted(st - wt)[:8],
                                  "weak_version": client.get(f"/api/students/{w.sid}/plan/semester").json()["version"],
                                  "strong_version_after_chat_change": sw_["version"]}
                row["adapts"] = bool(row["compare"]["weak_week_only"] or row["compare"]["strong_week_only"])
            except Exception as e:  # noqa: BLE001 - one goal's break is reported, the others still run
                row["error"] = f"{type(e).__name__}: {e}"
    ok = all(not r.get("error") and r.get("weak", {}).get("ok") and r.get("strong", {}).get("ok") and r.get("adapts")
             for r in rows)
    OUT.mkdir(parents=True, exist_ok=True)
    name = "journey_live" if live else "journey"
    (OUT / f"{name}.json").write_text(json.dumps({"started": started, "live": live, "goals": rows, "passed": ok},
                                                 indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / f"{name}.md").write_text(report(rows, started, live), encoding="utf-8")
    for r in rows:
        status = "ERROR " + r["error"] if r.get("error") else ", ".join(
            f"{t}: {'PASS' if r[t]['ok'] else 'FAIL'}" for t in ("weak", "strong") if t in r)
        print(f"{r['goal']}: {status}; plans differ weak vs strong: {r.get('adapts')}")
        for t in ("weak", "strong"):
            for s in (r.get(t) or {}).get("stages", []):
                if not s["ok"]:
                    print(f"   {t} FAIL {s['stage']}: " + "; ".join(c["check"] for c in s["checks"] if not c["ok"]))
    print(f"journey{' live' if live else ''}: {'PASS' if ok else 'FAIL'} -> evals/out/{name}.md")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
