"""KDD Cup 2010 Bridge to Algebra 2008-09 (Cognitive Tutor) in the bench format. No independent check: held-up only.

Signals: right/wrong at first try, hints, attempts, step time. Raw data stays in ~/Downloads; results hold aggregates.
The 5.7 GB file is streamed; a deterministic hash subsample of students is kept (K of 100).

Run: .venv/bin/python -m experiments.mastery_bench.kddcup
"""

from __future__ import annotations

import hashlib
import json
import statistics
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from . import bench

OUT = Path(__file__).parent / "results"
SRC = Path.home() / "Downloads/MasteryData/kddcup2010/bridge_to_algebra_2008_2009_train.txt"
NAME = "KDD Cup 2010 Bridge to Algebra 2008-09 (Cognitive Tutor)"
KEEP_PCT = 6  # of 100 hash buckets; about 360 of the 6,044 students (bench.run costs ~3.6 ms per answer per fold)
MIN_STREAM, MIN_KC_STUDENTS = 2, 20
F_STUDENT, F_PROBLEM, F_STEP, F_START, F_FIRST, F_DUR = 1, 3, 5, 6, 7, 10
F_CFA, F_INC, F_HINT, F_COR, F_KC = 13, 14, 15, 16, 17


def keep_student(sid: str, pct: int = KEEP_PCT) -> bool:
    return int(hashlib.sha256(sid.encode()).hexdigest(), 16) % 100 < pct


def _time(s: str) -> datetime | None:
    s = s.strip()
    if not s:
        return None
    try:
        return datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def _int(s: str) -> int:
    s = s.strip()
    return int(float(s)) if s else 0


def row_to_evs(line: str) -> list[bench.Ev]:
    """One TSV line -> one Ev per KC in KC(SubSkills); [] when no skill tag or no time."""
    f = line.rstrip("\n").split("\t")
    if len(f) <= F_KC or not f[F_KC].strip():
        return []
    at = _time(f[F_FIRST]) or _time(f[F_START])
    if at is None:
        return []
    inc, hints, cor = _int(f[F_INC]), _int(f[F_HINT]), _int(f[F_COR])
    dur = f[F_DUR].strip()
    seconds = min(float(dur), 3600.0) if dur else None
    attempts = max(1, inc + 1 if cor > 0 else inc)
    item = f"{f[F_PROBLEM]}|{f[F_STEP]}"
    return [bench.Ev(student=f[F_STUDENT], topic=kc, item=item, at=at, first_correct=f[F_CFA].strip() == "1",
                     final_correct=cor > 0, attempts=attempts, n_hints=hints, seconds=seconds, n_options=None)
            for kc in dict.fromkeys(k.strip() for k in f[F_KC].split("~~") if k.strip())]


def load(path: Path = SRC, pct: int = KEEP_PCT) -> bench.Dataset:
    streams: dict[tuple[str, str], list[bench.Ev]] = defaultdict(list)
    decided: dict[str, bool] = {}
    steps = hint_steps = 0
    hints_all: Counter = Counter()
    hints_after: Counter = Counter()  # steps that ended right after hints and were wrong at first try
    with open(path, encoding="utf-8", errors="replace") as fh:
        next(fh)
        for line in fh:
            sid = line[: line.index("\t", line.index("\t") + 1)].split("\t", 1)[1]
            k = decided.get(sid)
            if k is None:
                k = decided[sid] = keep_student(sid, pct)
            if not k:
                continue
            evs = row_to_evs(line)
            if not evs:
                continue
            steps += 1
            e = evs[0]
            b = min(e.n_hints, 5)
            hints_all[b] += 1
            if e.n_hints:
                hint_steps += 1
            if e.final and not e.first_correct and e.n_hints:
                hints_after[b] += 1
            for e in evs:
                streams[(e.student, e.topic)].append(e)
    streams = {k: sorted(v, key=lambda x: x.at) for k, v in streams.items() if len(v) >= MIN_STREAM}
    per_kc = defaultdict(set)
    for s, t in streams:
        per_kc[t].add(s)
    streams = {k: v for k, v in streams.items() if len(per_kc[k[1]]) >= MIN_KC_STUDENTS}
    students = {s for s, _ in streams}
    kcs = {t for _, t in streams}

    def dist(c: Counter) -> str:
        n = sum(c.values()) or 1
        return ", ".join(f"{'5+' if h == 5 else h}: {c[h]} ({100 * c[h] / n:.1f}%)" for h in sorted(c))

    notes = [
        f"Students kept: {len(students)} (hash bucket < {pct} of 100); steps: {steps}; KCs: {len(kcs)}; "
        f"streams (student, KC): {len(streams)}. Streams under {MIN_STREAM} answers and KCs under "
        f"{MIN_KC_STUDENTS} students are dropped.",
        f"Median stream length: {statistics.median(len(v) for v in streams.values()):.0f} answers.",
        f"Hint use rate: {100 * hint_steps / max(steps, 1):.1f}% of steps had at least one hint.",
        f"Hints per step, all steps: {dist(hints_all)}.",
        f"Hints per step, steps wrong at first try, eventually right, with hints: {dist(hints_after)}.",
        "The file has no bottom-out flag, so revealed stays False for every answer.",
        "Caveat: the Cognitive Tutor stopped practice on a skill once its own BKT said mastered "
        "(KC(KTracedSkills)), so streams end early for strong students, which biases held-up numbers.",
        "One Ev per step per KC in KC(SubSkills); first_correct = Correct First Attempt (a hint first counts as not "
        "correct); seconds = Step Duration capped at 3600.",
    ]
    return bench.Dataset(NAME, streams, signals=("hints", "attempts", "time"), notes=notes)


def main():
    t0 = time.time()
    ds = load()
    print(f"loaded in {time.time() - t0:.0f}s", flush=True)
    res = bench.run(ds)
    md, js = bench.report(ds, res)
    OUT.mkdir(exist_ok=True)
    (OUT / "KDDCUP.md").write_text(md)
    (OUT / "kddcup.json").write_text(json.dumps(js, indent=1, default=str))
    print(md)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
