"""Take printed keys and worked solutions out of question text (work/<graph>/06_text/questions.json).

Usage: FUNDA_GRAPH=<cs|me|econ> uv run pipeline/unleak.py [--check]

Scraped papers often print the key under the question ("Ans: (b)", "Answer: C", "Solution: ..."), or tick the right
option. G1's answer_in_text rule (kg/gates/g1_shape.py) flags them; this cuts the text at the first marker and drops
tick marks, so the question shows without its answer. It never empties a text: a question whose marker comes first is
left alone (and stays flagged). Keys live in answers.json and are not touched. A copy goes to work/<graph>/backup_pre_unleak.
"""
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from paths import WORK  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "kg" / "gates"))
from g1_shape import LEAK  # noqa: E402

TEXT = WORK / "06_text" / "questions.json"
TICK = re.compile(r"[✓✔]\s?")
MARKER = re.compile(r"\s*(?:\*{1,2}|_)?(?<![A-Za-z])(?:Ans|Answer|Correct Answer|Correct option|Solution|Sol)\s*[:=]", re.I)
MIN_LEFT = 15  # characters of question that must remain


def unleak(text):
    out = TICK.sub("", text)
    m = MARKER.search(out)
    if m and len(out[:m.start()].strip()) >= MIN_LEFT:
        out = out[:m.start()].rstrip(" \n-*_|")
    return out


def main(argv):
    data = json.loads(TEXT.read_text(encoding="utf-8"))
    new = {k: unleak(v) if isinstance(v, str) else v for k, v in data.items()}
    changed = [k for k in data if new[k] != data[k]]
    still = [k for k, v in new.items() if isinstance(v, str) and LEAK.search(v)]
    print(f"{TEXT}: {len(changed)} of {len(data)} texts changed; {len(still)} still flagged" + (f", e.g. {still[:3]}" if still else ""))
    if "--check" not in argv and changed:
        backup = WORK / "backup_pre_unleak"
        if not backup.exists():
            backup.mkdir(parents=True)
            shutil.copy2(TEXT, backup / TEXT.name)
        TEXT.write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
