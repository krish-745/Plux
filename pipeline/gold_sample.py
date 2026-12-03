"""Write work/gold/gold_sample.csv: 30 items for a person to mark (20 notes, 10 questions).

Usage: uv run pipeline/gold_sample.py [seed]
Columns to fill: primary_ok (y/n: is the first skill right?), boundary_ok (y/n, notes only: is this one coherent topic?), comment.
8 of the 20 notes are merged or split chunks, so the merge rule gets checked too. Text comes from work/06_text (gitignored).
"""
import csv, json, random, sys
from pathlib import Path
from paths import GRAPH, KG, WORK  # noqa: E402  kg/<graph>/ and work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
PROG = {"cs": "cse", "me": "me", "econ": "econ"}[GRAPH]  # the programme folder whose own items are sampled


def main(seed):
    rnd = random.Random(seed)
    names = {n["id"]: n["name"] for n in json.loads((KG / PROG / "out/graph.json").read_text(encoding="utf-8"))["nodes"] if "name" in n}
    ntext = json.loads((WORK / "06_text/notes.json").read_text(encoding="utf-8"))
    qtext = json.loads((WORK / "06_text/questions.json").read_text(encoding="utf-8"))
    notes = [n for f in sorted(KG.glob(f"{PROG}/notes/*.json")) for n in json.loads(f.read_text(encoding="utf-8"))]
    qs = [q for f in sorted(KG.glob(f"{PROG}/questions/*.json")) for q in json.loads(f.read_text(encoding="utf-8"))["questions"]]
    chunked = {}  # note id -> merged/split flag, from the chunk files
    for f in (WORK / "04_chunks").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        for p in d["pieces"]:
            if p.get("merged_pids") or p.get("split_from"):
                chunked[(d["sha"][:6], p["text"])] = True
    import hashlib
    flag = lambda n: chunked.get((n["from_source"][4:10], ntext[n["id"]]), False)
    changed = [n for n in notes if n["id"] in ntext and flag(n)]
    plain = [n for n in notes if n["id"] in ntext and not flag(n)]
    pick = rnd.sample(changed, 8) + rnd.sample(plain, 12)
    rows = []
    for n in pick:
        rows.append({"kind": "note" + (" (merged/split)" if flag(n) else ""), "id": n["id"], "course": n["course_id"],
                     "text": ntext[n["id"]][:700].replace("\n", " "),
                     "tagged_skills": " | ".join(f"{names[c['skill']]} ({c['w']})" for c in n["covers"])})
    for q in rnd.sample([q for q in qs if q["id"] in qtext], 10):
        rows.append({"kind": "question", "id": q["id"], "course": q["course_id"], "text": qtext[q["id"]][:700].replace("\n", " "),
                     "tagged_skills": " | ".join(f"{names[t['skill']]} ({t['w']})" for t in q["tests"])})
    out = WORK / "gold"
    out.mkdir(exist_ok=True)
    with (out / "gold_sample.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, ["kind", "id", "course", "text", "tagged_skills", "primary_ok", "boundary_ok", "comment"])
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows ->", out / "gold_sample.csv")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 15)
