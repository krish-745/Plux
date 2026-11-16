"""Make the shippable text (work/06_text: questions, notes, answers) anonymous before it goes into the seed file.

Usage: uv run pipeline/scrub_text.py         scrub work/06_text in place (a copy goes to work/backup_pre_scrub first)
       uv run pipeline/scrub_text.py --check  only report what would change, by item id, never the matched text
link.py calls scrub_text() on every string it writes there, so a pipeline re-run cannot bring anything back.

scrub_text(s):
- course codes become aliases (pipeline/codes.py to_alias), so CS2101 in a question reads CSX06;
- emails and roll numbers become [email] and [roll] (pipeline/clean.py rules);
- every private term in .anonymity-local (surnames, usernames, institute names; gitignored) becomes [name], whole words,
  any case;
Titles with names ("Ms ...", "Mr ...") are left alone: in this data they are made-up examples inside questions whose
answers depend on the exact text. Real names were removed earlier (clean.py); anything new is caught by
scripts/anonymity-check.sh on the seed and fixed by hand.
Only stage 06_text is touched: the earlier pipeline stages keep real codes, since the raw data uses them.
"""
import functools
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from clean import EMAIL, ROLL  # noqa: E402
from codes import to_alias  # noqa: E402
from paths import WORK  # noqa: E402  work/<graph>/, see paths.py

REPO = Path(__file__).resolve().parent.parent
TEXT = WORK / "06_text"
FILES = ("questions.json", "notes.json", "answers.json")


@functools.cache
def private_terms():
    p = REPO / ".anonymity-local"
    terms = [t.strip() for t in p.read_text(encoding="utf-8").splitlines() if t.strip() and not t.startswith("#")] if p.exists() else []
    if not terms:
        return None
    return re.compile(r"(?<![0-9A-Za-z])(?:" + "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)) + r")(?![0-9A-Za-z])", re.I)


LEFT_CODE = re.compile(r"(?<![0-9A-Za-z])(?:CE|CH|CS|EE|HS|IK|MA|ME|PH)\d{3,4}(?![0-9A-Za-z])")  # same shape as kg/build.py REAL_CODE


SPACED_CODE = re.compile(r"(?<![0-9A-Za-z])(CE|CH|CS|EE|HS|IK|MA|ME|PH)[ _-]{1,2}(\d{3,4})(?![0-9A-Za-z])")  # "ME 3101", "CS-201"


INST_TAIL = re.compile(r"\[institute\][A-Z]{3,}")  # OCR leftovers of the name glued to its redaction, too garbled to list


def scrub_text(s):
    s = SPACED_CODE.sub(lambda m: m[1] + m[2], s)  # joined first, so the alias and leftover rules below see it
    s = LEFT_CODE.sub("[course]", to_alias(s))  # codes with no alias (old or postgraduate courses) are dropped
    s = EMAIL.sub("[email]", ROLL.sub("[roll]", s))
    if (pt := private_terms()) is not None:
        s = pt.sub("[name]", s)
    return INST_TAIL.sub("[institute]", s)


MANUAL_SOLVED = {"q_csx02_ese2024_cf66a9_43"}  # questions manual_fixes rewrites and answers by hand; link.py keeps them even if generation called them unsolvable


def manual_fixes(qtext, ntext, answers):
    """Hand edits (tech-1, 2026-11-13) that the rules above cannot make. Idempotent; link.py runs them on every write.
    - q_csx02_ese2024_cf66a9_43: its scanf scanset spelled a private term and its input was the redacted institute
      name, so the question is rewritten with a neutral word (input teacher, scanset %[tea], answer tea).
    - n_eex02_831f46_cae29647, n_eex02_831f46_e632e527: stamp and header lines naming a university and an instructor
      are dropped."""
    pt = private_terms()
    (qid,) = MANUAL_SOLVED
    if qid in qtext and pt is not None:
        s = re.sub(r"%\[iitat[^\]]*\]", "%[tea]", qtext[qid])
        s = s.replace("for the input [institute]", "for the input teacher").replace("Ans: iit", "Ans: tea")
        qtext[qid] = s
        answers[qid] = {"answer": "tea", "written_by": "claude-session-manual",
                        "solution": "The scanset %[tea] makes scanf read leading characters only while they are t, e or a. "
                                    "From the input teacher it reads t, e and a, then stops at c, which is not in the set. "
                                    "So x holds \"tea\" and printf prints tea."}
    drop = {"n_eex02_831f46_cae29647": ("circular stamp of the",),
            "n_eex02_831f46_e632e527": ("rectangular stamp with the text", "IT [institute]", "Associate Professor", "Dept. of ")}
    for nid, keys in drop.items():
        if nid in ntext:
            ntext[nid] = "\n".join(l for l in ntext[nid].split("\n") if not any(k in l for k in keys))
    return qtext, ntext, answers


def walk(x):
    if isinstance(x, str):
        return scrub_text(x)
    if isinstance(x, list):
        return [walk(v) for v in x]
    if isinstance(x, dict):
        return {k: walk(v) for k, v in x.items()}
    return x


def main(argv):
    if private_terms() is None:
        sys.exit(".anonymity-local is missing or empty: private terms cannot be scrubbed")
    check = "--check" in argv
    if not check:
        backup = WORK / "backup_pre_scrub"
        if not backup.exists():
            shutil.copytree(TEXT, backup)
    data = {n: json.loads((TEXT / n).read_text(encoding="utf-8")) for n in FILES}
    fixed = manual_fixes(*(json.loads(json.dumps(data[n])) for n in FILES))
    for name, new_data in zip(FILES, fixed):
        if new_data != data[name] and not check:
            (TEXT / name).write_text(json.dumps(new_data, indent=1, ensure_ascii=False), encoding="utf-8")
    for name in FILES:
        p = TEXT / name
        data = json.loads(p.read_text(encoding="utf-8"))
        new = {k: walk(v) for k, v in data.items()}
        changed = [k for k in data if new[k] != data[k]]
        print(f"{name}: {len(changed)} of {len(data)} items changed" + (f", e.g. {changed[:3]}" if changed else ""))
        if not check and changed:
            p.write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
