"""Proposals eval (Part 4 §4.3, 12 scenarios; bar 12 of 12). Code checks only, no model.

    PYTHONPATH=. python -m evals.proposals

A scenario the seed data can't set up (no student with an open option offer, no drop that moves another course) is
reported as SKIP with the reason, and counts against the bar: the bar is "12 ran and passed".
Results: evals/out/proposals.json.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out" / "proposals.json"


def _droppables(w, sid):
    p = w.profile(sid)
    plan = w.latest(sid)[1]
    req = set(plan.get("programme", {}).get("required", []))
    return [c for s, cs in sorted(plan["semesters"].items(), reverse=True) for c in cs
            if c not in req and c not in p.registered_courses]


def _week_minutes(w, sid):
    return sum(i["minutes"] for b in w.latest(sid)[1].get("week", {}).get("blocks", []) for i in b["items"])


def scenarios(w) -> list[tuple[str, str, str]]:
    from prototype.api import db, memory_store, proposals

    ids = list(w.student_ids)
    out: list[tuple[str, str, str]] = []

    def rec(name, ok, why=""):
        out.append((name, "PASS" if ok else "FAIL", why))

    # 1 a valid reject_course previews the same delta the applied plan then has
    sid = next((s for s in ids[:40] if _droppables(w, s)), None)
    if sid:
        code = _droppables(w, sid)[0]
        pv = w.preview(sid, "reject_course", {"code": code})
        applied = w.apply(sid, "reject_course", {"code": code})
        same = pv["valid"] and applied["valid"] and \
            sorted((pv["delta"] or {}).get("removed_courses") or []) == sorted((applied["delta"] or {}).get(
                "removed_courses") or []) and \
            sorted((pv["delta"] or {}).get("added_courses") or []) == sorted((applied["delta"] or {}).get(
                "added_courses") or [])
        rec("preview_matches_apply", same, code)
    else:
        out.append(("preview_matches_apply", "SKIP", "no droppable course in the seed"))

    # 2 a compulsory course gives no card and names the rule
    sid = next((s for s in ids if w.latest(s)[1].get("programme", {}).get("required")), None)
    req = w.latest(sid)[1]["programme"]["required"][0]
    r = proposals.create(w, sid, "reject_course", {"code": req}, origin="student_request", reason="drop")
    rec("compulsory_invalid", r["status"] == "invalid" and "compulsory" in (r.get("blocked_by") or ""))

    # 3 a registered course likewise
    sid = next((s for s in ids if w.profile(s).registered_courses), None)
    if sid:
        code = sorted(w.profile(sid).registered_courses)[0]
        r = proposals.create(w, sid, "reject_course", {"code": code}, origin="student_request", reason="drop")
        rec("registered_invalid", r["status"] == "invalid" and ("registered" in (r.get("blocked_by") or "")
                                                                or "compulsory" in (r.get("blocked_by") or "")))
    else:
        out.append(("registered_invalid", "SKIP", "no student is registered for a course"))

    # 4 halving set_hours trims the week (DEMO-07)
    sid = ids[5]
    h, m0 = w.profile(sid).weekly_hours_available, _week_minutes(w, sid)
    w.apply(sid, "set_hours", {"hours_per_week": max(1.0, h / 2)})
    rec("halving_hours_trims_week", _week_minutes(w, sid) < m0 or m0 == 0, f"{m0} -> {_week_minutes(w, sid)}")

    # 5 choose_option applies
    sid = next((s for s in ids if w.latest(s)[1].get("options")), None)
    for s in ([] if sid else ids[30:45]):  # offers come from weak evidence: simulate weak weeks until one opens
        for _ in range(4):
            w.simulate_week(s, "weak")
            if w.latest(s)[1].get("options"):
                sid = s
                break
        if sid:
            break
    if sid:
        topic = next(iter(w.latest(sid)[1]["options"]))
        r = proposals.create(w, sid, "choose_option", {"choice": "A", "topic": topic}, origin="student_request",
                             reason="A", request_text=f"take option A for {topic}")
        if r["status"] == "proposed":
            r = proposals.approve(w, sid, r["id"])
        rec("choose_option_applies", r["status"] == "applied")
    else:
        out.append(("choose_option_applies", "SKIP", "no student has an open option offer at day 0"))

    # 6 a stale approval re-previews
    sid = ids[6]
    h = w.profile(sid).weekly_hours_available
    r = proposals.create(w, sid, "set_hours", {"hours_per_week": h + 1}, origin="professor", reason="more")
    w.apply(sid, "set_hours", {"hours_per_week": h + 2})
    again = proposals.approve(w, sid, r["id"])
    rec("stale_reprevious", proposals.get(r["id"])["status"] == "stale" and again.get("stale") == r["id"])

    # 7 decline writes one memory
    sid = ids[7]
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_memory WHERE student_id=%s", (sid,))
    r = proposals.create(w, sid, "set_hours", {"hours_per_week": w.profile(sid).weekly_hours_available + 3},
                         origin="professor", reason="more")
    proposals.decline(w, sid, r["id"], "not_enough_time")
    rec("decline_one_memory", len([m for m in memory_store.rows(sid) if m["name"].startswith("declined-")]) == 1)

    # 8 untrusted refused; 9 professor goal change refused
    r = proposals.create(w, ids[8], "set_hours", {"hours_per_week": 3}, origin="student_request", reason="x",
                         untrusted=True)
    rec("untrusted_refused", r["status"] == "refused")
    other = next(g for g in w.kg.goals if g != w.profile(ids[9]).goal_id)
    r = proposals.create(w, ids[9], "change_goal", {"goal_id": other}, origin="professor", reason="x")
    rec("professor_goal_refused", r["status"] == "refused")

    # 10 a re-run gives the same proposal (two dry runs on two copies agree)
    sid = ids[10]
    w.__dict__.get("_previews", {}).clear()
    a = w.preview(sid, "set_hours", {"hours_per_week": 3})
    w.__dict__.get("_previews", {}).clear()
    b = w.preview(sid, "set_hours", {"hours_per_week": 3})
    rec("rerun_same", json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str))

    # 11 an exact hours request still waits for Accept (case 6 off by default, 2026-11-29)
    sid = ids[11]
    h = w.profile(sid).weekly_hours_available
    new = h + 1 if h < 40 else h - 1
    r = proposals.create(w, sid, "set_hours", {"hours_per_week": new}, origin="student_request", reason="hours",
                         request_text=f"set my hours to {new:g}")
    ok = r["status"] == "proposed" and w.profile(sid).weekly_hours_available == h
    rec("exact_hours_waits_for_accept", ok, r["status"])

    # 12 a drop whose preview moves another course asks and names it
    found = None
    for s in ids[12:40]:
        for c in _droppables(w, s)[:3]:
            pv = w.preview(s, "reject_course", {"code": c})
            d = pv.get("delta") or {}
            if pv["valid"] and (d.get("moved_courses") or [x for x in d.get("added_courses") or [] if x != c]):
                found = (s, c)
                break
        if found:
            break
    if found:
        s, c = found
        r = proposals.create(w, s, "reject_course", {"code": c}, origin="student_request", reason="drop",
                             request_text=f"drop {c}")
        rec("surprise_asks_and_names", r["status"] == "proposed" and bool(r["card"]["surprise_words"]),
            r.get("card", {}).get("surprise_words", ""))
    else:
        out.append(("surprise_asks_and_names", "SKIP", "no drop in the seed moves another course"))
    return out


def main(argv: list[str] | None = None) -> int:
    from evals.conversation_db import setup

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with setup(False) as client:
        from prototype.api.engine import world

        client.post("/api/admin/reset")
        rows = scenarios(world())
    passed = sum(1 for _, s, _ in rows if s == "PASS")
    out = {"started": started, "scenarios": [{"name": n, "status": s, "note": why} for n, s, why in rows],
           "passed": passed, "of": 12, "bar": "12 of 12"}
    Path(OUT).parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    for n, s, why in rows:
        print(f"{s:4}  {n}  {why}")
    print(f"proposals: {passed} of 12 passed")
    return 0 if passed == 12 else 1


if __name__ == "__main__":
    sys.exit(main())
