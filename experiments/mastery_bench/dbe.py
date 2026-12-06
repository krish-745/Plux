"""DBE-KT22 (university databases course) in the bench format. No independent check: held-up scoring only.

Signals: right/wrong, hint used (yes/no only, so hint count is 0 or 1), time, answer changed, MCQ options.
Raw data stays in ~/Downloads (licence forbids redistribution); results hold aggregates only.

Run: .venv/bin/python -m experiments.mastery_bench.dbe
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from experiments.kt_real_data import data as D

from . import bench

OUT = Path(__file__).parent / "results"


def load() -> bench.Dataset:
    d = D.load()
    streams = defaultdict(list)
    for e in d.events:
        streams[(e.student, e.skill)].append(bench.Ev(
            student=e.student, topic=e.skill, item=e.question, at=e.at, first_correct=bool(e.y),
            n_hints=1 if e.hint else 0, seconds=e.seconds, answer_changed=e.changed, n_options=e.n_options,
            difficulty=D.AUTHORED_TO_10[e.authored]))
    for v in streams.values():
        v.sort(key=lambda x: x.at)
    return bench.Dataset("DBE-KT22", dict(streams), signals=("hints", "time", "answer_changed"),
                         notes=["Hints are yes/no only; no attempts, reveals, resources or independent check."])


def main():
    ds = load()
    res = bench.run(ds)
    md, js = bench.report(ds, res)
    OUT.mkdir(exist_ok=True)
    (OUT / "DBE.md").write_text(md)
    (OUT / "dbe.json").write_text(json.dumps(js, indent=1, default=str))
    print(md)


if __name__ == "__main__":
    main()
