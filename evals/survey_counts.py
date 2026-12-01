"""Counts-only summary of the anonymous survey CSV (R-353, DQ-16).

Usage: python evals/survey_counts.py <path-to-csv> [out.md]

The consent line allows answers "in totals" only, so this prints no row, drops the
timestamp and the free-text answer, drops rows without consent, and shows any
count under MIN_CELL as "<5". Multi-select answers keep only options chosen at
least MIN_CELL times, which also hides typed "other" text. The CSV stays outside the repo.
"""
import csv
import sys
from collections import Counter

MIN_CELL = 5
MULTI = {11, 18, 22}          # tick-all questions Q10, Q17, Q21 (0-based column index; column 0 is the timestamp)
SKIP = {0, 23}                # timestamp, free text (Q22, optional)
CONSENT = 1


def show(n):
    return "<5" if n < MIN_CELL else str(n)


def main(path, out=None):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    head, body = rows[0], rows[1:]
    total = len(body)
    ok = [r for r in body if len(r) > CONSENT and r[CONSENT].strip().lower() == "yes"]
    lines = [f"Responses in file: {total}; with the consent box ticked and used here: {len(ok)}", ""]
    for i, q in enumerate(head):
        if i in SKIP or i == CONSENT:
            continue
        c = Counter()
        for r in ok:
            v = r[i].strip() if i < len(r) else ""
            if not v:
                continue
            if i in MULTI:
                for t in v.split(","):
                    t = t.strip()
                    if t:
                        c[t] += 1
            else:
                c[v] += 1
        kept = {k: n for k, n in c.items() if n >= MIN_CELL}
        hidden = sum(1 for n in c.values() if n < MIN_CELL)
        lines.append(f"### {q}")
        for k, n in sorted(kept.items(), key=lambda x: -x[1]):
            lines.append(f"- {k}: {n} ({100 * n / len(ok):.0f}%)")
        if hidden:
            lines.append(f"- {hidden} other answer(s), each under {MIN_CELL}: hidden")
        lines.append("")
    # two cross-tabs on the interest-versus-evidence and goal-change questions
    for a, b in ((12, 13), (8, 9)):   # Q11 x Q12, Q7 x Q8
        ct = Counter((r[a].strip(), r[b].strip()) for r in ok if len(r) > b and r[a].strip() and r[b].strip())
        lines.append(f"### Cross: {head[a][:60]} x {head[b][:60]}")
        for (x, y), n in sorted(ct.items(), key=lambda x: -x[1]):
            if n >= MIN_CELL:          # small cells are dropped, not listed
                lines.append(f"- {x} | {y}: {n}")
        lines.append("")
    text = "\n".join(lines)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print("wrote", out, "-", len(ok), "responses used")
    else:
        print(text)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
