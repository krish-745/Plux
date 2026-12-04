"""Check one external tagging batch's output (pipeline/EXT_TAG.md). Prints ok or every problem; exit 1 on problems.

Usage: uv run pipeline/ext_check.py work/<graph>/ext/in/<name>.md work/<graph>/ext/out/<name>.jsonl
"""
import json, re, sys
from pathlib import Path

ROW = re.compile(r"^=== (\d+) \| (\w+) \|")
SKILL = re.compile(r"^([a-z0-9_]+) \| ")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CODE = re.compile(r"(?<![0-9A-Za-z])(?:CE|CH|CS|EE|HS|IK|MA|ME|PH)\d{3,4}(?![0-9A-Za-z])")


def parse_batch(text):
    """(skill ids, [(k, role)]) from a batch file."""
    skills, rows, in_rows = set(), [], False
    for line in text.splitlines():
        m = ROW.match(line)
        if m:
            in_rows = True
            rows.append((int(m.group(1)), m.group(2)))
        elif not in_rows and (s := SKILL.match(line)):
            skills.add(s.group(1))
    return skills, rows


def check(batch_text, out_text):
    skills, rows = parse_batch(batch_text)
    errors, got = [], []
    for n, line in enumerate(out_text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"line {n}: not JSON")
            continue
        k = o.get("k")
        got.append(k)
        shapes = [x for x in ("covers", "missing", "junk") if x in o]
        if len(shapes) != 1:
            errors.append(f"k={k}: needs exactly one of covers, missing, junk")
            continue
        if "covers" in o:
            cv = o["covers"]
            if not isinstance(cv, list) or not 1 <= len(cv) <= 4:
                errors.append(f"k={k}: covers must list 1 to 4 skills")
                continue
            ids = [c.get("skill") for c in cv]
            if len(set(ids)) != len(ids):
                errors.append(f"k={k}: a skill is listed twice")
            for c in cv:
                if c.get("skill") not in skills:
                    errors.append(f"k={k}: '{c.get('skill')}' is not in this batch's skill list")
                if not isinstance(c.get("w"), (int, float)) or not 0 < c["w"] <= 1:
                    errors.append(f"k={k}: weight for '{c.get('skill')}' must be in (0, 1]")
            if sum(c.get("w", 0) for c in cv if isinstance(c.get("w"), (int, float))) > 1.01:
                errors.append(f"k={k}: weights sum to more than 1")
        for f in ("missing", "junk"):
            if f in o and (not isinstance(o[f], str) or not o[f].strip() or len(o[f].split()) > 12):
                errors.append(f"k={k}: {f} must be a short phrase")
        s = o.get("summary")
        if s is not None:
            if not isinstance(s, str) or len(s.split()) > 80:
                errors.append(f"k={k}: summary must be text of at most 80 words")
            elif EMAIL.search(s) or CODE.search(s):
                errors.append(f"k={k}: summary holds an email or a course code")
    want = [k for k, _ in rows]
    if got != want:
        missing, extra = sorted(set(want) - set(got)), sorted(set(got) - set(want))
        errors.append(f"rows out of order or incomplete: missing {missing[:10]}, extra {extra[:10]}, "
                      f"{len(got)} lines for {len(want)} rows")
    return errors


def main(argv):
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    errors = check(Path(argv[0]).read_text(encoding="utf-8"), Path(argv[1]).read_text(encoding="utf-8"))
    print("\n".join(errors) if errors else "ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
