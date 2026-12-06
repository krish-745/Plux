"""Last pass over data/knowledge_base: remove home-directory paths, email-shaped strings and U+FFFD.

Usage: python scripts/kb/finalize.py data/knowledge_base [--check]
JSONL files are parsed and each string value is fixed, so JSON escapes are never touched.
--check changes nothing and exits 1 if a pass would change a file.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scrub import EMAIL, ROLL, load_names, load_terms  # noqa: E402

HOME = re.compile(r"/(?:Users|home)/|[A-Za-z]:\\Users\\")
DECORATOR = re.compile(r"(?<![A-Za-z0-9._+-])@(?=[A-Za-z][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")
KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[\s\S]{0,4000}?-----END [A-Z ]*PRIVATE KEY-----|[A-Za-z0-9+/=\s]{0,2000})")
PROMPT = re.compile(r"[\w.-]+@[\w.-]+:~\$")
_terms = load_terms()
TERMS = re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(t) for t in _terms) + r")(?![A-Za-z0-9])", re.I) if _terms else None
_names = load_names()
GLUED = re.compile("|".join(re.escape(x) for x in _terms if len(x) >= 5), re.I) if _terms else None  # longer terms also inside other text (instituteX1)
NAMES = re.compile("|".join(re.escape(n) for n in _names), re.I) if _names else None  # substrings too: a name can sit inside a URL or blob
TITLED = re.compile(r"\b(?:Prof(?:essor)?|Dr)\.?\s+[A-Z][A-Za-z'-]+(?:\s+[A-Z][A-Za-z'-]+){0,2}")  # any titled person: instructors and authors alike
CREDIT = re.compile(r"\b((?:Submitted|submitted|Edited|edited) [Bb]y:?\s+)(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})")  # contributor credits, capitalised names only
PARTROLL = re.compile(r"\b(?:1[5-9]|2[0-9])\d{2}[A-Za-z]{2}\.{2,}")  # a roll number cut short by OCR
TITLED_UP = re.compile(r"\b(?:PROF|DR)\.?[ ]+[A-Z]+(?:[ ]+[A-Z]+){1,2}\b")  # slide headers in capitals
BLOB = re.compile(r"[A-Za-z0-9+/]{120,}={0,2}")
EXTS = {".jsonl", ".csv", ".md"}


def fix(t: str) -> str:
    t = TITLED.sub("[person]", t)  # titles first, so a redacted first name cannot hide the surname
    t = TITLED_UP.sub("[person]", t)
    t = re.sub(r"\b(?:PROF|DR)\.?[ ]+\[redacted\](?:[ ]+[A-Z]+)?", "[person]", t)
    while HOME.search(t):
        t = HOME.sub("/user-home/", t)
    t = KEY.sub("[PRIVATE KEY REMOVED]", t)
    t = PROMPT.sub("$", t)
    t = EMAIL.sub("[EMAIL]", t)
    t = BLOB.sub("[BASE64 REMOVED]", t)
    if TERMS:
        t = TERMS.sub("[redacted]", t)
    t = t.replace("II" + "IT P", "III" + "T-P").replace("II" + "IT p", "III" + "T-p")  # keeps a different institute (a pet dataset) from matching a private term
    if GLUED:
        t = GLUED.sub("[redacted]", t)
    if NAMES:
        t = NAMES.sub("[redacted]", t)
    t = CREDIT.sub(lambda m: m.group(1) + "[person]", t)
    t = PARTROLL.sub("[ROLL]", t)
    # Code decorators (@torch.compile) look like an address once a JSON escape such as \n sits in front.
    t = DECORATOR.sub("(at)", t)
    t = ROLL.sub("[ROLL]", t)
    t = re.sub(r"(?i)noreply\.github\.com", "users.example.invalid", t)
    return t.replace(chr(0xFFFD), "")


def walk(o):
    if isinstance(o, str):
        return fix(o)
    if isinstance(o, list):
        return [walk(x) for x in o]
    if isinstance(o, dict):
        return {k: walk(v) for k, v in o.items()}
    return o


def fix_file(f: Path) -> str:
    t = f.read_text(encoding="utf8")
    if f.suffix != ".jsonl":
        return fix(t)
    out = []
    for line in t.split("\n"):
        out.append(json.dumps(walk(json.loads(line)), ensure_ascii=False) if line.strip() else line)
    return "\n".join(out)


def main() -> None:
    root = Path(sys.argv[1])
    check = "--check" in sys.argv
    changed = 0
    for f in sorted(root.rglob("*")):
        if f.suffix not in EXTS or not f.is_file():
            continue
        t = f.read_text(encoding="utf8")
        n = fix_file(f)
        if n != t:
            changed += 1
            if not check:
                f.write_bytes(n.encode("utf8"))
    print(("would change" if check else "changed"), changed, "files")
    sys.exit(1 if check and changed else 0)


if __name__ == "__main__":
    main()
