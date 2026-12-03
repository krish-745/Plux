"""Change-log eval (Part 4 §4.7.4, 10 scenarios; bar 10 of 10). Code checks only, no model.

    PYTHONPATH=. python -m evals.changelog              # compares with evals/changelog/golden_log.json
    PYTHONPATH=. python -m evals.changelog --write      # writes the golden file (review it, then keep it)

Results: evals/out/changelog.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out" / "changelog.json"
GOLDEN = Path(__file__).with_name("golden_log.json")


def _droppable(w, sid):
    p = w.profile(sid)
    plan = w.latest(sid)[1]
    req = set(plan.get("programme", {}).get("required", []))
    return next((c for s, cs in sorted(plan["semesters"].items(), reverse=True) for c in cs
                 if c not in req and c not in p.registered_courses), None)


def scenarios(client, w, write_golden: bool) -> list[tuple[str, str, str]]:
    from prototype.api import memory_store, planlog, proposals

    ids = list(w.student_ids)
    out: list[tuple[str, str, str]] = []

    def rec(name, ok, why=""):
        out.append((name, "PASS" if ok else "FAIL", str(why)[:200]))

    def log(sid):
        return {e["version"]: e for e in client.get(f"/api/students/{sid}/plan-log?limit=100").json()["entries"]}

    # 1 every write route leaves a meta row
    sid = ids[20]
    outs = [client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 7}).json()]
    other = next(g for g in w.kg.goals if g != w.profile(sid).goal_id)
    outs.append(client.post(f"/api/students/{sid}/goal", json={"goal_id": other}).json())
    code = _droppable(w, sid)
    if code:
        outs.append(client.post(f"/api/students/{sid}/reject-course", json={"code": code}).json())
    sim = client.post(f"/api/sim/{sid}/week", json={"quality": "weak"}).json()
    metas = planlog.meta(sid)
    missing = [o["version"] for o in outs if o.get("changed") and o["version"] not in metas]
    missing += [v for v in range(sim["version_from"] + 1, sim["version_to"] + 1) if v not in metas]
    rec("every_route_meta_row", not missing, missing)

    # 2 an evidence change is listed and has no Put back
    ev = [e for e in log(sid).values() if e["kind"] == "evidence"]
    rec("evidence_listed_no_put_back", bool(ev) and not any(e["can_put_back"] for e in ev), len(ev))

    # 3 hours 10 -> 5 then Put back gives 10 and a revert row
    sid = ids[21]
    w.apply(sid, "set_hours", {"hours_per_week": 10})
    a = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 5}).json()
    pb = client.post(f"/api/students/{sid}/plan-log/{a['version']}/put-back").json() if a.get("changed") else {}
    if pb.get("status") == "proposed":
        pb = client.post(f"/api/students/{sid}/proposals/{pb['id']}/approve").json()
    ok = pb.get("status") == "applied" and w.profile(sid).weekly_hours_available == 10 and \
        planlog.meta(sid)[pb["version"]]["reverts"] == a["version"]
    rec("hours_put_back", ok, pb.get("status"))

    # 4 a second hours change hides Put back on the first
    sid = ids[22]
    a = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 6}).json()
    b = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 9}).json()
    if a.get("changed") and b.get("changed"):
        lg = log(sid)
        rec("second_change_hides_first", not lg[a["version"]]["can_put_back"] and lg[b["version"]]["can_put_back"])
    else:
        out.append(("second_change_hides_first", "SKIP", "an hours change made no new version"))

    # 5 restoring a course that is now registered is refused with the rule
    sid = next((s for s in ids[23:60] if _droppable(w, s)), ids[23])
    code = _droppable(w, sid)
    r = client.post(f"/api/students/{sid}/reject-course", json={"code": code}).json() if code else {}
    if r.get("changed"):
        p = w.profile(sid)
        p.locked_out_nodes = set(p.locked_out_nodes) - {code}  # someone else put it back first
        w.store.update_profile(p)
        res = client.post(f"/api/students/{sid}/plan-log/{r['version']}/put-back")
        rec("restore_refused_with_rule", res.status_code == 422 and "nothing to put back" in res.text, res.text[:120])
    else:
        out.append(("restore_refused_with_rule", "SKIP", "no droppable course"))

    # 6 a Professor-started change put back writes one memory
    sid = ids[24]
    h = w.profile(sid).weekly_hours_available
    pr = proposals.create(w, sid, "set_hours", {"hours_per_week": h + 2}, origin="professor", reason="more time")
    ap = proposals.approve(w, sid, pr["id"]) if pr["status"] == "proposed" else pr
    if ap.get("status") == "applied" and ap.get("version"):
        before = len(memory_store.rows(sid))
        pb = client.post(f"/api/students/{sid}/plan-log/{ap['version']}/put-back").json()
        if pb.get("status") == "proposed":
            pb = client.post(f"/api/students/{sid}/proposals/{pb['id']}/approve").json()
        rec("professor_put_back_memory", len(memory_store.rows(sid)) == before + 1, pb.get("status"))
    else:
        out.append(("professor_put_back_memory", "SKIP", "the Professor's change made no new version"))

    # 7 "set my hours to 8" in chat shows a Change card and waits for Accept (case 6 off by default, 2026-11-29)
    sid = ids[25]
    w.apply(sid, "set_hours", {"hours_per_week": 12})
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": "set my hours to 8"}).json()
    p = r.get("proposal") or {}
    rec("chat_hours_waits_for_accept", bool(p) and not p.get("applied")
        and any(a["type"] == "approve_proposal" for a in r["actions"])
        and w.profile(sid).weekly_hours_available == 12, r.get("text", "")[:120])

    # 8 "drop X" waits for Accept; when the preview also moves another course, the card names it
    sid = ids[26]
    code = _droppable(w, sid)
    if code:
        r = client.post("/api/professor/turn", json={"student_id": sid, "text": f"drop {code}"}).json()
        p = r.get("proposal") or {}
        rec("drop_waits_and_names_surprises", bool(p) and not p.get("applied")
            and (not p.get("surprise") or bool(p.get("surprise_words"))), r.get("text", "")[:120])
    else:
        out.append(("drop_waits_and_names_surprises", "SKIP", "no droppable course"))

    # 9 a revert never changes the evidence log
    sid = ids[27]
    ev0 = len(w.store.events(sid))
    a = client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 4}).json()
    if a.get("changed"):
        client.post(f"/api/students/{sid}/plan-log/{a['version']}/put-back")
    rec("revert_keeps_evidence", len(w.store.events(sid)) == ev0)

    # 10 the log of a seed student after the scripted week matches the golden file
    sid = ids[0]
    client.post(f"/api/sim/{sid}/week", json={"quality": "mixed"})
    client.post(f"/api/students/{sid}/profile", json={"hours_per_week": 6})
    entries = [{k: e[k] for k in ("version", "who", "kind", "what", "control", "status", "can_put_back")}
               for e in client.get(f"/api/students/{sid}/plan-log?limit=100").json()["entries"]]
    if write_golden or not GOLDEN.exists():
        GOLDEN.write_text(json.dumps(entries, indent=2), encoding="utf-8")
        out.append(("golden_log", "PASS" if write_golden else "SKIP", "golden file written; review and rerun"))
    else:
        rec("golden_log", json.loads(GOLDEN.read_text(encoding="utf-8")) == entries)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    from evals.conversation_db import setup

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with setup(False) as client:
        from prototype.api.engine import world

        client.post("/api/admin/reset")
        rows = scenarios(client, world(), a.write)
    passed = sum(1 for _, s, _ in rows if s == "PASS")
    out = {"started": started, "scenarios": [{"name": n, "status": s, "note": why} for n, s, why in rows],
           "passed": passed, "of": 10, "bar": "10 of 10"}
    Path(OUT).parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    for n, s, why in rows:
        print(f"{s:4}  {n}  {why}")
    print(f"changelog: {passed} of 10 passed")
    return 0 if passed == 10 else 1


if __name__ == "__main__":
    sys.exit(main())
