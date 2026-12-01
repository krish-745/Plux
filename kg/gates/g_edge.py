"""G-EDGE (PRD v2 03e §4, R-230): spot-check 50 random direct `requires` edges per programme; 45 sensible passes.

python kg/gates/g_edge.py sample   writes kg/gates/g_edge_<prog>.csv (seeded; keeps verdicts already written)
python kg/gates/g_edge.py report   counts verdicts, writes kg/gates/G_EDGE_REPORT.md, exits 1 if any programme fails

A verdict is `y` (sensible: the target is needed to learn the source), `n` (wrong or backwards) or blank (not checked).
"""
import csv
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KG = HERE.parent
PROGRAMMES = {"cse": "cs/cse", "aids": "cs/aids", "me": "me/me", "econ": "econ/econ"}
N, BAR, SEED = 50, 45, 231  # round 2: a fresh sample after round 1 (seed 230) drove fixes
FIELDS = ["edge", "from", "from_name", "from_course", "to", "to_name", "to_course", "verdict", "note"]


def sample(prog, n=N, seed=SEED):
    g = json.loads((KG / PROGRAMMES[prog] / "out" / "graph.json").read_text(encoding="utf-8"))
    nodes = {x["id"]: x for x in g["nodes"]}
    edges = sorted((e["from"], e["to"]) for e in g["edges"] if e["type"] == "requires")
    picked = random.Random(f"{seed}:{prog}").sample(edges, n)
    return [{"edge": f"{a}->{b}", "from": a, "from_name": nodes[a]["name"], "from_course": nodes[a].get("course_id"),
             "to": b, "to_name": nodes[b]["name"], "to_course": nodes[b].get("course_id"), "verdict": "", "note": ""}
            for a, b in picked]


def sheet(prog):
    return HERE / f"g_edge_{prog}.csv"


def read(prog):
    with sheet(prog).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_samples():
    for prog in PROGRAMMES:
        rows = sample(prog)
        if sheet(prog).exists():
            old = {r["edge"]: r for r in read(prog)}
            for r in rows:
                if r["edge"] in old:
                    r["verdict"], r["note"] = old[r["edge"]]["verdict"], old[r["edge"]]["note"]
        with sheet(prog).open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


def tally(rows):
    v = [r["verdict"].strip().lower() for r in rows]
    yes, no, blank = v.count("y"), v.count("n"), v.count("")
    return {"checked": yes + no, "sensible": yes, "wrong": no, "blank": blank,
            "status": "pass" if yes >= BAR else ("open" if blank and yes + blank >= BAR else "fail")}


def report():
    out = ["# G-EDGE report", "",
           f"50 random direct `requires` edges per programme (seed {SEED}); the bar is {BAR} sensible (PRD v2 03e §4, R-230).",
           "", "| Programme | Checked | Sensible | Wrong | Status |", "| --- | --- | --- | --- | --- |"]
    res = {}
    for prog in PROGRAMMES:
        t = res[prog] = tally(read(prog))
        out.append(f"| {prog} | {t['checked']} | {t['sensible']} | {t['wrong']} | {t['status']} |")
    out += ["", "Round 1 (seed 230, 2026-12-01): cse 49, aids 43 (fail), me 50, econ 49 sensible of 50. Its 9 wrong edges were",
            "removed from the course files (lambda calculus, two writing skills, PCA's duplicate, NP-hard's TSP example,",
            "two functional-programming links, DeepWalk's matrix factorisation, classifier metrics' logistic regression).",
            "Round 2 is a fresh sample, so fixing round 1's finds cannot pass the gate by itself.",
            "Verdicts are a first pass by tech-1's agent session; tech-1 confirms them. Round 2's wrong edges below stay in the",
            "graph until then (removing them changes the sample).", "", "## Wrong edges", ""]
    for prog in PROGRAMMES:
        for r in read(prog):
            if r["verdict"].strip().lower() == "n":
                out.append(f"- {prog}: `{r['from']}` ({r['from_name']}) requires `{r['to']}` ({r['to_name']}): {r['note']}")
    (HERE / "G_EDGE_REPORT.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[4:4 + len(PROGRAMMES) + 2]))
    return 0 if all(t["status"] == "pass" for t in res.values()) else 1


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    sys.exit(write_samples() if cmd == "sample" else report())
