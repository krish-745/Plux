"""Check one generation output against its input batch, so the model doesn't certify its own work.

Usage: uv run pipeline/check_gen.py work/08_gen/in/X.md work/08_gen/out/X.jsonl
Fails unless every item in the batch has exactly one valid line (pipeline/GENERATE.md) and no line names an
item that isn't in the batch.
"""
import json, re, sys

LETTERS = "ABCD"


def check_objective(where, o):
    errs = []
    fmt, ans = o.get("format"), o.get("answer")
    if not str(o.get("text") or "").strip() or not str(o.get("solution") or "").strip():
        errs.append(f"{where}: text and solution must not be empty")
    if fmt in ("mcq", "msq"):
        opts = o.get("options")
        if not isinstance(opts, list) or len(opts) != 4 or not all(str(x).strip() for x in opts):
            errs.append(f"{where}: {fmt} needs exactly 4 non-empty options")
        elif len({str(x).strip().lower() for x in opts}) < 4:
            errs.append(f"{where}: options repeat")
        if fmt == "mcq" and not (isinstance(ans, str) and len(ans) == 1 and ans in LETTERS):
            errs.append(f"{where}: mcq answer must be one letter A-D")
        if fmt == "msq" and not (isinstance(ans, list) and ans and len(set(ans)) == len(ans) and all(a in LETTERS for a in ans)):
            errs.append(f"{where}: msq answer must be a non-empty list of distinct letters A-D")
    elif fmt == "numeric":
        if o.get("options"):
            errs.append(f"{where}: numeric takes no options")
        try:
            float(str(ans).replace(",", ""))
        except ValueError:
            errs.append(f"{where}: numeric answer must be a number, got {ans!r}")
    else:
        errs.append(f"{where}: format must be mcq, msq or numeric")
    return errs


def check(batch_text, out_text):
    items = re.findall(r"^=== (note|question) id=(\S+)(?: format=(\S+))?", batch_text, re.M)
    want = {i: (kind, fmt) for kind, i, fmt in items}
    errors, seen = [], set()
    for n, line in enumerate(filter(str.strip, out_text.splitlines()), 1):
        try:
            r = json.loads(line)
        except ValueError:
            errors.append(f"line {n}: not JSON")
            continue
        i = r.get("from") or r.get("qid")
        where = f"line {n} ({i})"
        if i not in want:
            errors.append(f"{where}: not in the batch")
            continue
        if i in seen:
            errors.append(f"{where}: second line for this item")
        seen.add(i)
        kind, fmt = want[i]
        if kind == "note":
            if "skip" not in r:
                errors += check_objective(where, r)
        elif "unsolvable" not in r:
            if not str(r.get("answer") or "").strip() or not str(r.get("solution") or "").strip():
                errors.append(f"{where}: answer and solution must not be empty")
        if kind == "question" and "objective" in r:
            errors.append(f"{where}: questions are solved as asked, never converted (leave 'objective' out)")
    errors += [f"missing line for {i}" for i in want if i not in seen]
    return errors


if __name__ == "__main__":
    errs = check(open(sys.argv[1], encoding="utf-8").read(), open(sys.argv[2], encoding="utf-8").read())
    print("\n".join(errs) or "ok")
    sys.exit(1 if errs else 0)
