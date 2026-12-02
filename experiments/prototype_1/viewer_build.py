"""Build the Plan Run Viewer page from full_run output folders.

Usage (repo root):
  .venv/bin/python -m experiments.prototype_1.viewer_build OUT.html RUN_DIR [RUN_DIR ...]

Each RUN_DIR is a `full_run --out` folder: `<id>_plans.sqlite`, `summary.md` and, with `--llm`,
`<id>_explanations.jsonl`. One folder per student is fine (the parallel run writes one each).
The page is `viewer_template.html` with the run's data in place of `__DATA__`.
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

from experiments.prototype_1.full_run import _change, _sem_diff
from experiments.prototype_1.real_run import DAYS_PER_WEEK, make_world

HERE = Path(__file__).parent


def _summary(run: Path) -> tuple[dict, dict]:
    """(run settings from the first line, {student: score row}) from summary.md."""
    text = (run / "summary.md").read_text()
    head = text.splitlines()[2]
    meta = {
        "weeks": int(re.search(r"(\d+) weeks", head).group(1)),
        "engine": re.search(r"belief engine (\S+?),", head).group(1),
        "seed": int(re.search(r"seed (\d+)", head).group(1)),
        "skip": float(re.search(r"skip ([\d.]+)", head).group(1)),
        "half_life": float(re.search(r"half-life ([\d.]+)", head).group(1)),
        "preset": (re.search(r"preset (\S+?),", head) or [None, "baseline"])[1],
        "replan": (re.search(r"re-plan (\S+?),", head) or [None, "answer"])[1],
        "llm": "on" if "LLM on" in head else "off",
        "graph": re.search(r"graph `(\w+)`", head).group(1),
    }
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 12 and re.fullmatch(r"[A-Z]\d+", cells[0]):
            rows[cells[0]] = {
                "versions": cells[1], "courses_final": cells[4], "mae_after": cells[5], "mae_prior": cells[6],
                "proven": cells[7], "false_proven": cells[8], "slot_violations": cells[10], "early_des": cells[11],
            }
    return meta, rows


def _sem_list(kg, plan: dict) -> list[dict]:
    return [
        {"sem": int(s), "courses": [
            {"code": c, "title": kg.courses[c].title, "credits": kg.courses[c].credits, "slot": kg.courses[c].elective_slot}
            for c in sorted(cs)]}
        for s, cs in sorted(plan["semesters"].items(), key=lambda x: int(x[0]))
    ]


def _items(b: dict) -> str:
    out = []
    for i in b["items"]:
        fmt = f" ({i['format']})" if i.get("format") else ""
        star = "" if i.get("time_basis") == "marks" else "*"
        out.append(f"{i['activity'].replace('_', ' ')}{fmt} {i['minutes']}m{star}")
    return ", ".join(out)


def _week(plan: dict, w: int, v: int) -> dict:
    wk = plan["week"]
    return {
        "week": w,
        "version": v,
        "minutes": sum(i["minutes"] for b in wk["blocks"] for i in b["items"]),
        "topics": [
            {"micro": b["micro"], "reason": b["reason"], "course": b.get("course") or "",
             "mins": sum(i["minutes"] for i in b["items"]), "items": _items(b),
             "rec": [[r["role"], r["title"], r["url"], r.get("licence", "")] for r in b.get("recommended", [])]}
            for b in wk["blocks"]
        ],
        "self_study": [[s["name"], s["area"], [[r["role"], r["title"], r["url"]] for r in s["resources"]]]
                       for s in wk.get("self_study", [])],
    }


def student(kg, run: Path, sid: str, weeks: int, score: dict) -> dict:
    db = sqlite3.connect(run / f"{sid}_plans.sqlite")
    prof = json.loads(db.execute("SELECT profile_json FROM students WHERE student_id=?", (sid,)).fetchone()[0])
    events = {}
    for eid, payload in db.execute("SELECT event_id, payload_json FROM evidence_log WHERE student_id=?", (sid,)):
        e = json.loads(payload)
        events[eid] = e
    vs = []
    for v, trig, eid, p, d in db.execute(
        "SELECT version, trigger, trigger_event_id, plan_json, delta_json FROM plan_versions WHERE student_id=? ORDER BY version", (sid,)
    ):
        vs.append({"v": v, "trigger": trig, "event": events.get(eid), "plan": json.loads(p), "delta": json.loads(d) if d else {}})
    expl = {}
    ef = run / f"{sid}_explanations.jsonl"
    if ef.exists():
        for line in ef.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                expl[r["version"]] = r
    first, last = vs[0]["plan"], vs[-1]["plan"]
    pg = last.get("programme") or {}
    programme = {
        "slots": [{"slot": s, "code": x["course"], "title": kg.courses[x["course"]].title, "pick": x["pick"]}
                  for s, x in sorted(pg.get("slots", {}).items())],
        "not_placed": pg.get("not_placed", {}),
        "backlog": pg.get("backlog_cores", []),
        "missed": pg.get("missed_slots", []),
        "required": len(pg.get("required", [])),
    }
    sem_changes = []
    for a, b in zip(vs, vs[1:]):
        diff = _sem_diff(a["plan"], b["plan"])
        if diff:
            sem_changes.append({"from": a["v"], "to": b["v"], "trigger": b["trigger"],
                                "reason": b["delta"].get("trigger_reason", ""), "diff": diff})
    week_list = []
    for w in range(weeks):
        before = [vs[0]] + [v for v in vs[1:] if v["event"] is not None and v["event"]["timestamp_days"] < w * DAYS_PER_WEEK]
        v = before[-1] if w else vs[0]
        week_list.append(_week(v["plan"], w + 1, v["v"]))
    versions = []
    for v in vs:
        e, p, x = v["event"], v["plan"], expl.get(v["v"], {})
        versions.append({
            "v": v["v"],
            "day": round(e["timestamp_days"], 2) if e else None,
            "trigger": v["trigger"],
            "event": f"{e['signal_type'].replace('_', ' ')} · {e['node_id']} · {e['raw_score']:.0f}" if e else "",
            "courses": sum(len(c) for c in p["semesters"].values()),
            "topics": len(p["week"]["blocks"]),
            "minutes": sum(i["minutes"] for b in p["week"]["blocks"] for i in b["items"]),
            "change": _change(v["delta"]),
            "reason": v["delta"].get("trigger_reason", ""),
            "expl": x.get("text", ""),
            "src": x.get("source", ""),
            "rejected": bool(x.get("rejected")),
        })
    assessed = len({e["node_id"] for e in events.values()})
    score = dict(score, assessed=assessed,
                 llm=sum(1 for x in versions if x["src"] == "llm"),
                 rejected=sum(1 for x in versions if x["rejected"]))
    return {
        "id": sid, "programme": programme, "goal": first["goal_id"], "final_goal": last["goal_id"],
        "current_semester": prof["current_semester"], "last_semester": prof["last_semester"],
        "start": _sem_list(kg, first), "end": _sem_list(kg, last), "sem_changes": sem_changes,
        "weeks": week_list, "versions": versions, "score": score,
    }


def main(argv: list[str]) -> None:
    out, runs = Path(argv[0]), [Path(r) for r in argv[1:]]
    kg, _ = make_world()
    data = {"meta": None, "students": {}}
    for run in runs:
        meta, rows = _summary(run)
        data["meta"] = data["meta"] or meta
        for sid, score in rows.items():
            data["students"][sid] = student(kg, run, sid, meta["weeks"], score)
    m = data["meta"]
    n = len(data["students"])
    m["desc"] = (
        f"{n} synthetic students through a {m['weeks']}-week simulated run, then a rejected elective and a goal change. "
        f"Rules preset {m['preset']}: the D017 proof rule, wheel-spin struggle detection and the review ladder"
        if m["preset"] == "d017" else f"{n} synthetic students through a {m['weeks']}-week simulated run, then a rejected elective and a goal change. Rules preset {m['preset']}"
    )
    m["desc"] += (
        f". The plan is re-planned once per {m['replan']}. Every compulsory course sits in its own semester and every elective "
        "slot holds one course; each week gives about 60% to the current semester's courses and the rest to the goal. "
        + ("Each plan change carries the explanation the student would see, written by the model where it passed the check. " if m["llm"] == "on" else "")
        + "Every plan version the pipeline saved is here."
    )
    page = (HERE / "viewer_template.html").read_text().replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print(f"wrote {out}: {n} students, {sum(len(s['versions']) for s in data['students'].values())} versions, {len(page) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
