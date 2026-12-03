"""Stage 4: cut cleaned notes into topic chunks.

Usage: uv run pipeline/chunk.py
Reads work/03_clean/, writes work/04_chunks/<sha>.json for every notes file that has none yet and prints the count.
Consecutive pages under the same heading are grouped and cut at ~600 words.
Papers are not chunked here: the tagger marks where each question starts and link.py cuts them.
"""
import json, re
from pathlib import Path
from paths import SFX, WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
CLEAN = WORK / "03_clean"
CHUNKS = WORK / f"04_chunks{SFX}"
PAGE = re.compile(r"^<!-- page (\d+) -->$")
HEADING = re.compile(r"^#{1,4}\s+\**(.+?)\**\s*$")
MAX_WORDS = 600


def pages_of(md):
    pages, cur, n = [], [], 1
    for line in md.splitlines():
        if m := PAGE.match(line.strip()):
            if cur:
                pages.append((n, "\n".join(cur).strip()))
            cur, n = [], int(m.group(1))
        else:
            cur.append(line)
    if cur:
        pages.append((n, "\n".join(cur).strip()))
    return [p for p in pages if p[1]]


def split_page(text):
    """A single page over MAX_WORDS (a long text page, or a page of captions) is cut at its headings, packed up to MAX_WORDS."""
    if len(text.split()) <= MAX_WORDS:
        return [text]
    blocks, cur = [], []
    for line in text.splitlines():
        if HEADING.match(line.strip()) and cur:
            blocks.append("\n".join(cur))
            cur = []
        cur.append(line)
    blocks.append("\n".join(cur))
    out, acc = [], ""
    for b in blocks:
        if acc and len((acc + "\n" + b).split()) > MAX_WORDS:
            out.append(acc)
            acc = ""
        acc = (acc + "\n" + b).strip("\n") if acc else b
    out.append(acc)
    return out


def split_notes(pages):
    chunks, cur = [], None
    pages = [(n, part) for n, text in pages for part in split_page(text)]
    for page_no, text in pages:
        h = next((m.group(1).strip() for l in text.splitlines() if (m := HEADING.match(l.strip()))), None)
        words = len(text.split())
        new_topic = h and (cur is None or h.lower().rstrip(" -—:0123456789()") != cur["title"].lower().rstrip(" -—:0123456789()"))
        if cur is None or (new_topic and cur["words"] > 40) or cur["words"] + words > MAX_WORDS:
            cur = {"title": h or (cur["title"] if cur else "untitled"), "pages": [], "parts": [], "words": 0}
            chunks.append(cur)
        cur["pages"].append(page_no)
        cur["parts"].append(text)
        cur["words"] += words
    return [{"pid": f"n{i}", "kind": "notes", "title": c["title"][:120], "pages": c["pages"],
             "text": "\n\n".join(c["parts"])} for i, c in enumerate(chunks, 1)]


def main():
    CHUNKS.mkdir(parents=True, exist_ok=True)
    count = 0
    for m in json.loads((CLEAN / "manifest.json").read_text(encoding="utf-8")):
        # existing files hold the model's topic groups (apply_groups.py); delete one to re-chunk it
        if m["kind"] == "assessment" or (CHUNKS / f"{m['sha']}.json").exists():
            continue
        pieces = split_notes(pages_of((CLEAN / f"{m['sha']}.md").read_text(encoding="utf-8")))
        count += len(pieces)
        (CHUNKS / f"{m['sha']}.json").write_text(json.dumps({**m, "pieces": pieces}, indent=1), encoding="utf-8")
    print({"note_chunks": count})


if __name__ == "__main__":
    main()
