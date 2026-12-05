"""Real-data check of the rapid-guess rule on ASSISTments 2012-13 first tries. Writes aggregates only.

Pass 1: per problem, expected_ms = median first-response time of correct first tries (problems with >= 5 such tries).
Pass 2: flag each first try with behavior.rapid_guess. c = 0.25 for choose_1 (multiple choice), else 0.02.
Raw rows stay in this process. Usage: .venv/bin/python experiments/core_loop_final/rapid_check.py <archive.zip>
"""

import csv
import io
import statistics
import sys
import zipfile
from array import array
from collections import defaultdict
from pathlib import Path

from experiments.core_loop_final.behavior import rapid_guess
from experiments.core_loop_final.config import LoopConfig

OUT = Path(__file__).with_name("results") / "RAPID_GUESS.md"
MIN_PER_PROBLEM = 5
C_MCQ, C_OPEN = 0.25, 0.02


def rows(path):
    with zipfile.ZipFile(path) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(name) as raw:
            yield from csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", newline=""))


def first_try(r):
    """(problem, correct, ms, c) for a row with a binary first try and a positive first-response time, else None."""
    if r["correct"] not in ("0", "1") or not r["ms_first_response"]:
        return None
    ms = float(r["ms_first_response"])
    if ms <= 0:
        return None
    c = C_MCQ if r["problem_type"] == "choose_1" else C_OPEN
    return r["problem_id"], int(r["correct"]), ms, c


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "n/a"


def main(path):
    cfg = LoopConfig()
    times = defaultdict(lambda: array("d"))
    total_rows = 0
    for r in rows(path):
        total_rows += 1
        ft = first_try(r)
        if ft and ft[1] == 1:
            times[ft[0]].append(ft[2])
    expected = {p: statistics.median(sorted(a)) for p, a in times.items() if len(a) >= MIN_PER_PROBLEM}
    del times

    n = right = flagged = flagged_right = 0
    mcq_n = mcq_flag = open_n = open_flag = 0
    fast_open = fast_open_flag = fast_open_right_unflag = fast_open_unflag = 0
    unflag_right = unflag_n = 0
    for r in rows(path):
        ft = first_try(r)
        if not ft or ft[0] not in expected:
            continue
        p, ok, ms, c = ft
        exp = expected[p]
        flag = rapid_guess(ms, exp, bool(ok), c, cfg)
        n += 1
        right += ok
        if c == C_MCQ:
            mcq_n += 1
            mcq_flag += flag
        else:
            open_n += 1
            open_flag += flag
        if flag:
            flagged += 1
            flagged_right += ok
        else:
            unflag_n += 1
            unflag_right += ok
        if c == C_OPEN and ms < max(cfg.rapid_min_ms, cfg.rapid_ratio * exp):
            fast_open += 1
            if flag:
                fast_open_flag += 1
            else:
                fast_open_unflag += 1
                fast_open_right_unflag += ok

    lines = [
        "# Rapid-guess rule on ASSISTments 2012-13 (aggregates only)",
        "",
        "Rule: rapid_guess(active_ms=ms_first_response, expected_ms=problem median of correct first tries, "
        f"first_correct, c) with rapid_ratio={cfg.rapid_ratio}, rapid_min_ms={cfg.rapid_min_ms}, "
        f"rapid_guess_floor={cfg.rapid_guess_floor}. c = 0.25 for choose_1, else 0.02.",
        "",
        f"- Rows read: {total_rows:,}. Problems with an expected time: {len(expected):,}.",
        f"- Binary first tries scored: {n:,}. First-try accuracy: {pct(right, n)}.",
        f"- Flagged as rapid guesses: {flagged:,} ({pct(flagged, n)}).",
        f"- Accuracy of flagged: {pct(flagged_right, flagged)}. Accuracy of unflagged: {pct(unflag_right, unflag_n)}.",
        f"- Multiple choice (choose_1): {mcq_n:,} scored, {pct(mcq_flag, mcq_n)} flagged.",
        f"- Open (other types): {open_n:,} scored, {pct(open_flag, open_n)} flagged.",
        f"- Fast open first tries (under the threshold, any outcome): {fast_open:,}. "
        f"Flagged {fast_open_flag:,}, not flagged {fast_open_unflag:,}.",
        f"- Fast open answers not flagged, accuracy: {pct(fast_open_right_unflag, fast_open_unflag)}. "
        "Fast right answers are not flagged by design, so this is the right-answer share of that group.",
        "",
        "Caveats: expected_ms is built from the same data it is tested on, and first tries are read from the "
        "`correct` column only. Fast wrong answers are flagged regardless of item type, so flagged accuracy "
        "is below first-try accuracy by construction.",
        "",
    ]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
