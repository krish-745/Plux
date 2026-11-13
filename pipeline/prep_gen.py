"""Stage 7a: batch notes and questions for the generation subagents (pipeline/GENERATE.md).

Usage: uv run pipeline/prep_gen.py [COURSE ...]     (no course: every course with notes or questions)
Reads kg/<branch>/{questions,notes}/<COURSE>.json and work/06_text/. Writes work/08_gen/in/<COURSE>_{n,q}NN.md.
Items that already have an output line in work/08_gen/out/ are left out, so a rerun only batches what is missing.
"""
import json, sys
from codes import to_alias  # outputs made before the alias switch name items by real course code
from pathlib import Path
from paths import KG, WORK  # noqa: E402  kg/<graph>/ and work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
GEN = WORK / "08_gen"
NOTE_WORDS, QUESTIONS = 12000, 20  # per batch; Haiku drops items past roughly this size


def done_ids():
    ids = set()
    for p in (GEN / "out").glob("*.jsonl"):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                ids.add(to_alias(r.get("from") or r.get("qid")))
    return ids


def main(courses):
    text = json.loads((WORK / "06_text/questions.json").read_text(encoding="utf-8"))
    ntext = json.loads((WORK / "06_text/notes.json").read_text(encoding="utf-8"))
    done = done_ids()
    (GEN / "in").mkdir(parents=True, exist_ok=True)
    for old in (GEN / "in").glob("*.md"):
        if not courses or old.name.split("_")[0] in courses:
            old.unlink()
    written = 0
    for qf in sorted(KG.glob("*/questions/*.json")) + sorted(KG.glob("*/notes/*.json")):
        cid, is_q = qf.stem, qf.parent.name == "questions"
        if courses and cid not in courses:
            continue
        head = f"Course: {cid}\n\n"
        batches, cur, size = [], [], 0
        if is_q:
            f = json.loads(qf.read_text(encoding="utf-8"))
            for q in f["questions"]:
                if q["id"] in done or q.get("source_kind") == "derived" or q["id"] not in text:
                    continue
                stem = f"[shared setup]\n{text[q['stem']]}\n[question]\n" if q.get("stem") in text else ""
                cur.append(f"=== question id={q['id']} format={q['format']} marks={q.get('marks')}\n{stem}{text[q['id']]}\n")
                if len(cur) == QUESTIONS:
                    batches.append(cur); cur = []
        else:
            for n in json.loads(qf.read_text(encoding="utf-8")):
                if n["id"] in done or n["id"] not in ntext:
                    continue
                words = len(ntext[n["id"]].split())
                if cur and size + words > NOTE_WORDS:
                    batches.append(cur); cur, size = [], 0
                cur.append(f"=== note id={n['id']} title={n['title']!r}\n{ntext[n['id']]}\n")
                size += words
        if cur:
            batches.append(cur)
        tag = "q" if is_q else "n"
        start = len(list((GEN / "out").glob(f"{cid}_{tag}*.jsonl"))) + 1  # never reuse a name that has output
        for i, b in enumerate(batches, start):
            (GEN / "in" / f"{cid}_{tag}{i:02}.md").write_text(head + "\n".join(b), encoding="utf-8")
            written += 1
    print(f"wrote {written} batches to {GEN / 'in'}")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
