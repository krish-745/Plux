"""Stage 5a: prepare tagging inputs: one skill list per course and note-chunk batches.

Usage: uv run pipeline/prep_tag.py
Writes work/05_tag/skills/<COURSE>.txt (leaf skills grouped by module, refs included),
work/05_tag/courses.txt (every course id and name) and work/05_tag/in/notes_<COURSE>_r<k>.md
(batches of note chunks with their full text, plus which other courses' skill lists apply).
Only chunks with no full-text tag in work/05_tag/out/ yet get a batch, so re-running it lists what is left.
Papers are tagged straight from work/03_clean/<sha>.md, so they need no input file.
"""
import json, sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "kg"))
from build import build  # noqa: E402
from paths import KG  # noqa: E402  kg/<graph>/, see paths.py
from codes import to_alias  # noqa: E402
from link import CHUNK_DIR as CHUNKS, TAG_OUT, TAG_ROOT as TAG, note_tags  # noqa: E402

BATCH_WORDS = 30000  # about 40k tokens: one tagging agent reads a batch in full
BATCH_CHUNKS = int(__import__("os").environ.get("FUNDA_BATCH", 70))  # agents given more than this tagged from titles instead of reading the text


def main():
    courses = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(KG.glob("*/courses/*.json"))]
    graph, _, modules, errors = build(courses)
    if errors:
        sys.exit("\n".join(errors))
    names = {n["id"]: n["name"] for n in graph["nodes"]}
    (TAG / "skills").mkdir(parents=True, exist_ok=True)
    (TAG / "in").mkdir(parents=True, exist_ok=True)
    by_course = defaultdict(list)
    for m in modules:
        by_course[m["course_id"]].append(m)
    for cid, mods in by_course.items():
        lines = []
        for m in mods:
            lines.append(f"## {m['module_name']}")
            lines += [f"{s} | {names[s]}" for s in m["teaches_micro"]]
        (TAG / "skills" / f"{cid}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (TAG / "courses.txt").write_text("\n".join(f"{c['course_id']} | {c['course_name']} | sem {c['semester']}"
                                               for c in courses) + "\n", encoding="utf-8")
    # Other courses whose skills a course's notes may teach: those it refs or requires.
    owner = {n["id"]: n["course_id"] for n in graph["nodes"]}
    related = {cid: sorted({owner[s] for m in mods for s in m["teaches_micro"] + m["requires_micro"]} - {cid})
               for cid, mods in by_course.items()}
    done = set(note_tags([(TAG_OUT, "full_text")]))
    chunks = defaultdict(list)
    for f in sorted(CHUNKS.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["kind"] == "notes":
            chunks[to_alias(d["course_hint"])] += [(d["sha"], p) for p in d["pieces"] if (d["sha"], p["pid"]) not in done]
    for old in (TAG / "in").glob("notes_*"):
        old.unlink()
    sizes = {}
    for cid, rows in chunks.items():
        if not rows:
            continue
        groups, words = [[]], 0  # batches of about BATCH_WORDS words, full chunk text
        for sha, p in rows:
            n = len(p["text"].split())
            if groups[-1] and (words + n > BATCH_WORDS or len(groups[-1]) >= BATCH_CHUNKS):
                groups.append([])
                words = 0
            groups[-1].append((sha, p))
            words += n
        for k, g in enumerate(groups, 1):
            head = [f"# Notes for {cid}, batch {k} of {len(groups)}",
                    f"Skill lists: skills/{cid}.txt" + "".join(f", skills/{r}.txt" for r in related.get(cid, [])), ""]
            body = [f"=== chunk sha={sha} pid={p['pid']} words={len(p['text'].split())} pages={p['pages']} | {p['title']}\n{p['text'].strip()}\n"
                    for sha, p in g]
            (TAG / "in" / f"notes_{cid}_r{k}.md").write_text("\n".join(head + body), encoding="utf-8")
            sizes[f"{cid}_r{k}"] = len(g)
    print("skill lists:", len(by_course), "| note batches left (chunks):", sizes)
    print("unknown note courses:", [k for k in chunks if k not in by_course])


if __name__ == "__main__":
    main()
