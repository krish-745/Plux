"""Check one alias batch: every skill once, in order, 0 to 5 aliases of 1 to 6 words, none equal to the skill's name,
no duplicates, no course codes.

Usage: uv run pipeline/check_aliases.py <work/11_aliases/in/aliases_k.md> <work/11_aliases/out/aliases_k.jsonl>
Prints `ok` or the problems, and exits 1 on problems.
"""
import json
import re
import sys
from pathlib import Path

CODE = re.compile(r"(?<![0-9A-Za-z])(?:[A-Z]{2}\d{3,4}|[A-Z]{2}X\d{2})(?![0-9A-Za-z])")  # CS2101, old CS201, alias CSX07; not BM25


def check(batch_text, out_text):
    want = [l.split(" | ", 1) for l in batch_text.splitlines() if " | " in l and not l.startswith("#")]
    names = {i.strip(): n.strip().lower() for i, n in want}
    errors, got = [], []
    for n, line in enumerate(filter(str.strip, out_text.splitlines()), 1):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"line {n}: not JSON")
            continue
        got.append(r.get("id"))
        al = r.get("aliases")
        if set(r) != {"id", "aliases"} or not isinstance(al, list):
            errors.append(f"line {n}: keys must be id and aliases (a list)")
            continue
        if len(al) > 5:
            errors.append(f"line {n}: more than 5 aliases")
        low = [a.strip().lower() for a in al if isinstance(a, str)]
        if len(low) != len(al) or len(set(low)) != len(low):
            errors.append(f"line {n}: aliases must be distinct strings")
        for a in al:
            if not isinstance(a, str):
                continue
            if not 1 <= len(a.split()) <= 6 or '"' in a or "\n" in a:
                errors.append(f"line {n}: alias '{a}' must be 1 to 6 words, plain text")
            if a.strip().lower() == names.get(r.get("id")):
                errors.append(f"line {n}: alias '{a}' repeats the skill name")
            if CODE.search(a):
                errors.append(f"line {n}: alias '{a}' contains a course code")
    if got != [i.strip() for i, _ in want]:
        missing, extra = set(names) - set(got), set(got) - set(names)
        errors.append(f"ids differ from the batch (missing {len(missing)}, extra {len(extra)}, or out of order)"
                      + (f": e.g. {sorted(missing or extra)[:3]}" if missing or extra else ""))
    return errors


def main(argv):
    errors = check(Path(argv[0]).read_text(encoding="utf-8"), Path(argv[1]).read_text(encoding="utf-8"))
    print("\n".join(errors) if errors else "ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
