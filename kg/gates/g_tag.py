"""G-TAG (PRD v2 03e §4): spot-check the `tests` tags of 20 past-paper or derived questions; 18 right passes. Half the sample tests more than
one skill, so the same check covers multi-skill `tests` weights (DAT-04).

python kg/gates/g_tag.py sample   writes kg/gates/g_tag.csv (seeded; keeps verdicts already written)
python kg/gates/g_tag.py report   counts verdicts, writes ops/insights/G-gates.md, exits 1 on a fail

A verdict is `y` (the skills and weights fit the question), `n` or blank (not checked). A person writes them.
"""
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import g_edge

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SHEET = HERE / "g_tag.csv"
OUT = ROOT / "ops" / "insights" / "G-gates.md"
N, BAR, SEED = 20, 18, 231
FIELDS = ["question_id", "graph", "question", "skills", "verdict", "note"]


def sample():
    one, many = [], []
    for folder in sorted((ROOT / "seed_data" / "kg").iterdir()):
        if not folder.is_dir():
            continue
        read = lambda name: json.loads((folder / f"kg_{name}.json").read_text(encoding="utf-8"))
        names = {s["id"]: s["name"] for s in read("skills")}
        # past-paper and derived questions only: a model tagged those, and new item families leave the sample alone
        text = {q["id"]: q["question_text"] for q in read("questions") if q["kind"] == "question" and q["source"] != "generated"}
        tags = defaultdict(list)
        for e in read("edges"):
            if e["type"] == "tests" and e["src"] in text:
                tags[e["src"]].append((e["dst"], e["w"]))
        for q, ts in sorted(tags.items()):
            skills = "; ".join(f"{names.get(s, s)} ({w})" for s, w in sorted(ts))
            (many if len(ts) > 1 else one).append(dict(question_id=q, graph=folder.name, question=text[q] or "",
                                                       skills=skills, verdict="", note=""))
    rng = random.Random(SEED)
    return rng.sample(many, N // 2) + rng.sample(one, N // 2)


def read():
    with SHEET.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_sample():
    rows = sample()
    if SHEET.exists():
        old = {r["question_id"]: r for r in read()}
        for r in rows:
            if r["question_id"] in old:
                r["verdict"], r["note"] = old[r["question_id"]]["verdict"], old[r["question_id"]]["note"]
    with SHEET.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def status(rows):
    v = [r["verdict"].strip().lower() for r in rows]
    yes, no, blank = v.count("y"), v.count("n"), len(v) - v.count("y") - v.count("n")
    return yes, no, blank, "pass" if yes >= BAR else ("open" if yes + blank >= BAR else "fail")


def report():
    lines = ["# G-EDGE and G-TAG (PRD v2 03e §4)", "",
             "| Gate | Sample | Bar | Sensible | Wrong | Unchecked | Status |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for prog in g_edge.PROGRAMMES:
        t = g_edge.tally(g_edge.read(prog))
        lines.append(f"| G-EDGE {prog} | {g_edge.N} | {g_edge.BAR} | {t['sensible']} | {t['wrong']} | {t['blank']} | {t['status']} |")
    yes, no, blank, state = status(read())
    lines.append(f"| G-TAG | {N} | {BAR} | {yes} | {no} | {blank} | {state} |")
    lines += ["", "G-EDGE verdicts are a first pass by tech-1's agent session and wait for tech-1 to confirm them "
              "(`kg/gates/G_EDGE_REPORT.md`), so edges stay `proposed`. G-TAG verdicts go in `kg/gates/g_tag.csv`; "
              "then run `python kg/gates/g_tag.py report`."]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[2:-2]))
    return 1 if state == "fail" else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["sample"]:
        write_sample()
    elif sys.argv[1:] == ["report"]:
        sys.exit(report())
    else:
        sys.exit(__doc__)
