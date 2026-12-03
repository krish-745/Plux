"""Check a papers tagging output (work/<graph>/05_tag/TAGGING.md, "Papers") before link.py reads it.

Usage: FUNDA_GRAPH=me uv run pipeline/check_papers.py work/me/05_tag/in/papers_5.json work/me/05_tag/out/papers_5.json
Prints "ok" or one line per problem: a paper of the task missing or extra, an unknown course, a marker that is not a
verbatim substring of the paper (whitespace may differ, as link.find allows) or not unique, an item with no tests and
no missing, an unknown or non-leaf skill, weights that do not sum to 1, a bad format, or a parent with its own tests.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from codes import to_alias  # noqa: E402
from link import find  # noqa: E402
from paths import WORK  # noqa: E402

FORMATS = {"mcq", "msq", "short", "long", "numeric", "code", "proof"}


def skills(tag):
    out = set()
    for f in (tag / "skills").glob("*.txt"):
        out |= {line.split("|")[0].strip() for line in f.read_text(encoding="utf-8").splitlines() if "|" in line}
    return out


def check(task, out, tag):
    known, courses = skills(tag), {line.split("|")[0].strip() for line in (tag / "courses.txt").read_text(encoding="utf-8").splitlines()}
    want = {p["sha"]: p for p in task}
    try:
        got = json.loads(out.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        return [f"cannot read output: {e}"]
    errs = [f"paper {s[:12]} missing" for s in set(want) - {p.get("sha") for p in got}]
    for p in got:
        sha = p.get("sha")
        if sha not in want:
            errs.append(f"paper {str(sha)[:12]} is not in the task")
            continue
        cid = to_alias(str(p.get("course_id")))  # link.py takes a real code or an alias
        if cid != "none" and cid not in courses:
            errs.append(f"{sha[:12]}: unknown course {cid}")
        text = (WORK / "03_clean" / f"{sha}.md").read_text(encoding="utf-8")  # where link.py reads it
        for it in p.get("items", []):
            for x in [it] + (it.get("children") or []):
                where = f"{sha[:12]} {x.get('number')}"
                m = x.get("marker") or ""
                i = find(text, m)
                if not m or i < 0:
                    errs.append(f"{where}: marker not found: {m[:40]!r}")
                elif find(text, m, i + 1) >= 0 and len(re.sub(r"\s+", "", m)) < 25:
                    errs.append(f"{where}: marker not unique and under 25 characters: {m!r}")
                if x.get("children"):
                    if x.get("tests"):
                        errs.append(f"{where}: a parent with children has its own tests")
                    continue
                tests = x.get("tests") or []
                if not tests and not x.get("missing"):
                    errs.append(f"{where}: no tests and no missing")
                bad = [t.get("skill") for t in tests if t.get("skill") not in known]
                if bad:
                    errs.append(f"{where}: unknown skills {bad}")
                if tests and abs(sum(t.get("w", 0) for t in tests) - 1) > 0.01:
                    errs.append(f"{where}: weights sum to {sum(t.get('w', 0) for t in tests):.2f}")
                if x.get("format") not in FORMATS:
                    errs.append(f"{where}: format {x.get('format')!r}")
    return errs


def main(task, out):
    task, out = Path(task), Path(out)
    errs = check(json.loads(task.read_text(encoding="utf-8")), out, task.parent.parent)
    print("ok" if not errs else "\n".join(errs[:60]) + (f"\n... {len(errs)} problems" if len(errs) > 60 else ""))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
