"""Stage 4: cut cleaned notes into topic chunks.

Usage: uv run pipeline/chunk.py
Reads work/03_clean/, writes work/04_chunks/<sha>.json for every notes file that has none yet and prints the count.
Consecutive pages under the same heading are grouped and cut at ~600 words.
Papers are not chunked here: the tagger marks where each question starts and link.py cuts them.
"""
import json, re, sys
from pathlib import Path
from paths import SFX, WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
CLEAN = WORK / "03_clean"
CHUNKS = WORK / f"04_chunks{SFX}"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kb" / "src"))
# pages_of and split_notes live in kb/src/kb/ingest/text.py, shared with live uploads
from kb.ingest.text import HEADING, MAX_WORDS, pages_of, split_notes, split_page  # noqa: E402,F401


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
