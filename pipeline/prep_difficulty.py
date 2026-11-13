"""Prepare batches for rating question difficulty on one rubric (pipeline/DIFFICULTY.md).

Usage: uv run pipeline/prep_difficulty.py
Writes work/10_difficulty/in/diff_<k>.md: batches of about 12,000 words of question text. Every question in kg/ is
listed once with its course, format and stem, except stems themselves and questions marked unsolvable in
work/06_text/answers.json (their text lacks a figure or data). Text over 400 words is cut, and the cut is marked.
The model writes work/10_difficulty/out/diff_<k>.jsonl; then pipeline/check_difficulty.py and pipeline/apply_difficulty.py.
"""
import json
from pathlib import Path
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
OUT = WORK / "10_difficulty"
TEXT = WORK / "06_text"
BATCH_WORDS = 12000
CUT = 400


def cut(text):
    words = (text or "").split()
    return " ".join(words[:CUT]) + (" [... cut]" if len(words) > CUT else "")


def items():
    """[(id, course name, format, stem text or None, question text)] in a stable order."""
    qtext = json.loads((TEXT / "questions.json").read_text(encoding="utf-8"))
    answers = json.loads((TEXT / "answers.json").read_text(encoding="utf-8"))
    names = {json.loads(p.read_text(encoding="utf-8"))["course_id"]: json.loads(p.read_text(encoding="utf-8"))["course_name"]
             for p in (REPO / "kg").glob("*/courses/*.json")}
    out = []
    for p in sorted((REPO / "kg").glob("*/questions/*.json")):
        f = json.loads(p.read_text(encoding="utf-8"))
        stems = {s["id"]: qtext.get(s["id"]) for s in f.get("stems", [])}
        for q in f["questions"]:
            if answers.get(q["id"], {}).get("unsolvable") or not qtext.get(q["id"]):
                continue
            out.append((q["id"], names.get(q["course_id"], q["course_id"]), q["format"], stems.get(q.get("stem")), qtext[q["id"]]))
    return out


def main():
    (OUT / "in").mkdir(parents=True, exist_ok=True)
    (OUT / "out").mkdir(exist_ok=True)
    for old in (OUT / "in").glob("diff_*.md"):
        old.unlink()
    batches, cur, n = [], [], 0
    for it in items():
        size = len((it[3] or "").split()[:CUT]) + len(it[4].split()[:CUT])
        if cur and n + size > BATCH_WORDS:
            batches.append(cur)
            cur, n = [], 0
        cur.append(it)
        n += size
    batches.append(cur)
    for k, b in enumerate(batches, 1):
        lines = [f"# Questions to rate, batch {k} of {len(batches)}", ""]
        for qid, course, fmt, stem, text in b:
            lines.append(f"=== {qid} | course: {course} | format: {fmt}")
            if stem:
                lines.append(f"Shared setup: {cut(stem)}")
            lines += [cut(text), ""]
        (OUT / "in" / f"diff_{k}.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"{sum(len(b) for b in batches)} questions in {len(batches)} batches -> {OUT / 'in'}")


if __name__ == "__main__":
    main()
