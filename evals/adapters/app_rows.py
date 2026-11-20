"""Synthetic students (layers 1 and 4) in the shapes of the systems under test. Reads only what the app may read.

    python -m evals.adapters.app_rows --target app_seed     # writes evals/out/app_seed/{student,evidence}.csv
    python -m evals.adapters.app_rows --target app_harness  # same tables, harness ids (cards, real course codes)

Targets and id maps live in evals/students/catalogues.yaml. Two shapes:
- `app_seed`, `app_harness`: the app's `student` and `evidence` tables (wbs/5.1-research app/models.py,
  seed/*.csv), score 0..1. app_seed maps to the app's sample ids; app_harness keeps the harness ids, for an app
  seeded with the 37 cards and stream 4's course codes.
- `prototype`: `EvidenceEvent` dicts (wbs/5.1-research experiments/prototype_1/schemas.py). Profiles for the
  prototype already convert through its own realdata.profile_dict, so they are not repeated here.

Anything a target has no id for is dropped and counted, never guessed. The counts are the finding: they say how
much of a student the target can see today.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml

STUDENTS = Path(__file__).resolve().parents[1] / "students"
OUT = Path(__file__).resolve().parents[1] / "out"
CLAIM_LEVEL = {"beginner": 0.25, "intermediate": 0.55, "advanced": 0.85}  # same midpoints as prototype_1/realdata.py
FORMATS = {"code_first": ["project"], "video_only": ["online"], "maths_first": ["lecture"],
           "maths_plus_code": ["lab", "lecture"]}  # as the students say it in text/<id>.yaml
APP_EVIDENCE = ["student_id", "kind", "skill_id", "course_code", "term", "score", "source"]
APP_STUDENT = ["id", "handle", "programme", "current_term", "cgpa", "weekly_hours_cap", "preferred_formats"]
APP_DEFAULT_WEEKLY_HOURS_CAP = 40  # app/models.py default; a cap on class hours, not the study hours a student states


def target(name: str) -> dict:
    return yaml.safe_load((STUDENTS / "catalogues.yaml").read_text(encoding="utf-8"))["targets"][name]


def mapper(table) -> callable:
    if table == "identity":
        return lambda x: x
    return lambda x: (table or {}).get(x)


def visible_profiles() -> dict[str, dict]:
    out = {}
    for sub in ("profiles", "named"):
        for f in sorted((STUDENTS / sub).glob("*.yaml")):
            out[f.stem] = yaml.safe_load(f.read_text(encoding="utf-8"))
    return out


def events(sid: str) -> list[dict]:
    path = STUDENTS / "events" / f"{sid}.csv"
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8")))) if path.exists() else []


# ---- app_seed ----


def student_row(p: dict) -> tuple[dict, list[str]]:
    notes = []
    cg = p["cgpa"]["value"]
    if cg is None:
        notes.append("cgpa not disclosed; the app's column is NOT NULL, so 0.0 stands in")
    return {
        "id": p["id"],
        "handle": p["id"].lower(),
        "programme": p["programme"]["branch"].upper(),
        "current_term": p["semester"],
        "cgpa": float(cg) if cg is not None else 0.0,
        "weekly_hours_cap": APP_DEFAULT_WEEKLY_HOURS_CAP,
        "preferred_formats": FORMATS.get(p["preferences"]["resource_style"]["value"], []),
    }, notes


def evidence_rows(p: dict, evs: list[dict], tgt: dict) -> tuple[list[dict], Counter]:
    """(rows the app can load, Counter of what was dropped and why)."""
    card, course = mapper(tgt.get("cards")), mapper(tgt.get("courses"))
    rows, dropped = [], Counter()

    def add(kind, score, source, skill=None, code=None, term=None):
        rows.append({"student_id": p["id"], "kind": kind, "skill_id": skill or "", "course_code": code or "",
                     "term": term if term is not None else "", "score": round(score, 3), "source": source})

    for c in p["courses_completed"]:
        code = course(c["code"])
        if code is None:
            dropped["course: no code in target"] += 1
            continue
        gp = c.get("grade_point")
        if c.get("result") == "fail":  # a fail is a grade, not a completed course (realdata.py skips it too)
            add("grade", 0.0, "Transcript", code=code, term=c["semester"])
            continue
        add("course_completed", (gp if gp is not None else 5) / 10, "Transcript" if gp is not None else "Declared",
            code=code, term=c["semester"])
    for cl in p.get("skill_claims", []):
        sk = card(cl["card"])
        if sk is None:
            dropped["claim: no skill for card"] += 1
            continue
        add("claim", CLAIM_LEVEL[cl["level"]], "Onboarding claim", skill=sk)
    for d in p.get("diagnostic", []):
        sk = card(d["card"])
        if sk is None:
            dropped["diagnostic: no skill for card"] += 1
            continue
        add("quiz", d["score_pct"] / 100, "Diagnostic quiz", skill=sk)
    checks = defaultdict(list)
    for e in evs:
        if e["check_id"]:
            checks[e["check_id"]].append(e)
        elif e["kind"] == "attempt":
            dropped["practice item: the app has no per-item evidence kind"] += 1
        elif e["bus"] == "grade_entered":
            dropped["grade_entered: needs a term the log doesn't carry"] += 1
    for cid, items in checks.items():
        sk = card(items[0]["card"])
        if sk is None:
            dropped["check: no skill for card"] += 1
            continue
        add("quiz", sum(int(x["correct"]) for x in items) / len(items),
            f"{items[0]['context']} {cid} day {items[0]['day']}", skill=sk)
    return rows, dropped


def write_csv(path: Path, cols: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(r[k]) if isinstance(r[k], list) else r[k])
                        for k in cols})


def app_tables(name: str = "app_seed", out_dir: Path | None = None) -> dict:
    tgt = target(name)
    students, evidence, dropped, notes = [], [], Counter(), Counter()
    for sid, p in visible_profiles().items():
        row, n = student_row(p)
        students.append(row)
        notes.update(n)
        rows, d = evidence_rows(p, events(sid), tgt)
        evidence += rows
        dropped += d
    if out_dir:
        write_csv(out_dir / "student.csv", APP_STUDENT, students)
        write_csv(out_dir / "evidence.csv", APP_EVIDENCE, evidence)
    return {"students": len(students), "evidence_rows": len(evidence), "dropped": dict(dropped), "notes": dict(notes)}


# ---- prototype ----

SIGNAL = {"practice": "active_exercise", "onboarding_check": "diagnostic_quiz", "weekly_check": "diagnostic_quiz"}


def prototype_events(sid: str, card_leaves: dict[str, list[str]] | None = None) -> list[dict]:
    """EvidenceEvent dicts. node_id is the card; pass card_leaves (realdata.card_leaves) to fan out to leaves."""
    out = []
    for e in events(sid):
        if e["kind"] != "attempt":
            continue
        for node in (card_leaves or {}).get(e["card"]) or [e["card"]]:
            out.append({"event_id": len(out) + 1, "student_id": sid, "node_id": node, "item_id": e["item_id"],
                        "signal_type": SIGNAL[e["context"]], "raw_score": float(e["raw_score"]), "attempts": 1,
                        "time_spent_mins": float(e["time_spent_mins"]), "expected_time_mins": float(e["expected_time_mins"]),
                        "assessment_weight": 0.0, "timestamp_days": float(e["day"])})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="app_seed", choices=["app_seed", "app_harness"])
    args = ap.parse_args()
    out = OUT / args.target
    r = app_tables(args.target, out)
    print(f"{r['students']} students, {r['evidence_rows']} evidence rows -> {out}")
    for why, n in sorted(r["dropped"].items(), key=lambda x: -x[1]):
        print(f"  dropped {n:6}  {why}")
    for why, n in r["notes"].items():
        print(f"  note    {n:6}  {why}")


if __name__ == "__main__":
    main()
