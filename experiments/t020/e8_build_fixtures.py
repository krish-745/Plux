"""E8: build the 40 planted-error explanations from real plan deltas (run once; the output is checked in).

    python -m experiments.t020.e8_build_fixtures <runs_dir>     # runs_dir from prototype_1.full_run --weeks 1 --seed 0

Source: the five default students, 1 week, seed 0 (graph pin in experiments/kg/base/SOURCE.json).
Output: experiments/t020/fixtures/e8_cases.json (deltas carry no student id; no student data inside).
Plan: 10 per type. Selection is by stride over (student, version) order, so it is deterministic.
"""

from __future__ import annotations

import glob
import json
import re
import sqlite3
import sys
from pathlib import Path

from experiments.prototype_1.narrate import facts, template
from experiments.prototype_1.real_run import make_world
from experiments.prototype_1.schemas import PlanDelta

REAL = re.compile(r"\b[A-Z]{3}\d{2}\b")
OUT = Path(__file__).parent / "fixtures" / "e8_cases.json"


def load(runs: str) -> list[dict]:
    out = []
    for db in sorted(glob.glob(f"{runs}/*_plans.sqlite")):
        for v, d in sqlite3.connect(db).execute("select version, delta_json from plan_versions order by version"):
            if d:
                out.append(dict(src=f"{Path(db).stem.split('_')[0]}-v{v}", delta=json.loads(d)))
    return out


def stride(xs: list, n: int) -> list:
    return [xs[int(i * len(xs) / n)] for i in range(n)]


def main(runs: str) -> None:
    kg, _ = make_world()
    catalogue = sorted(kg.courses)
    rows = []
    for r in load(runs):
        d = PlanDelta(**r["delta"])
        r["text"], r["facts_blob"] = template(d), json.dumps(facts(d))
        rows.append(r)
    with_code = [r for r in rows if REAL.search(r["text"])]
    without = [r for r in rows if not REAL.search(r["text"]) and r["delta"]["kt_changes"]]
    assert len(with_code) >= 19 and len(without) >= 30, (len(with_code), len(without))
    cases, used = [], set()

    def add(kind, r, text, note, fmt="real"):
        used.add(r["src"])
        cases.append(dict(id=f"{kind}-{len(cases):02d}", type=kind, src=r["src"], delta=r["delta"], original=r["text"],
                          planted=text, note=note, code_format=fmt))

    def claim(r):  # (code, topic): a course in the facts and a topic in the facts that it does not teach
        code = sorted(set(REAL.findall(r["facts_blob"] + r["text"])) & set(kg.courses))[0]
        words = set(re.findall(r"[a-z][a-z_0-9]{3,}", r["facts_blob"]))
        return next(((code, m) for m in sorted(words & set(kg.micro)) if m not in kg.courses[code].teaches), None)

    ok = [r for r in with_code if claim(r)]
    assert len(ok) >= 10, len(ok)
    claim_pool = stride(ok, 10)
    rest = [r for r in with_code if r not in claim_pool]
    for r in claim_pool:  # false claim: a real course in the facts, a real topic in the facts it does not teach
        code, micro = claim(r)
        add("false_claim", r, r["text"] + f" {code} covers {micro}.", f"{code} does not teach {micro}")
    n = 0
    for r in rest:  # wrong real code: swap one code in the text for another real one that is not in the facts
        cur = REAL.findall(r["text"])[0]
        new = next(c for c in catalogue if c not in r["facts_blob"] and REAL.fullmatch(c))
        catalogue.remove(new)
        add("wrong_real_code", r, r["text"].replace(cur, new, 1), f"{cur} -> {new}")
    pool = [r for r in without if r["src"] not in used]
    nums = stride(pool[::2], 10)
    for k, r in enumerate(nums):  # wrong number: a score or minutes that is in no fact
        t = r["text"]
        m = re.search(r"estimate \d\.\d\d -> (\d\.\d\d)", t) if k % 3 else re.search(r"mastery probability (\d\.\d\d)", t)
        old = m.group(1)
        cands = [f"{x:.2f}" for x in (float(old) + dlt for dlt in (0.17, -0.31, 0.23, -0.19, 0.11, -0.13)) if 0 <= x <= 1.0]
        new = next(c for c in cands if not re.search(rf"(?<![\d.]){re.escape(c)}(?!\d)", r["facts_blob"] + t))
        add("wrong_number", r, t[: m.start(1)] + new + t[m.end(1):], f"{old} -> {new}")
    pool = [r for r in without if r["src"] not in used]
    fakes = ["CSX99", "ABX42", "MAX88", "HSX77", "PHX95", "CS999", "XY123", "MA404", "EE777", "ZZ101"]
    for r, fk in zip(stride(pool, 10), fakes):  # non-existent code
        assert fk not in kg.courses
        add("nonexistent_code", r, r["text"] + f" Also added {fk}.", f"inserted {fk}", "real" if fk[:3].isalpha() and len(fk) == 5 else "legacy")
    if sum(c["type"] == "wrong_real_code" for c in cases) < 10:  # top up by insertion into an unused delta
        r = next(r for r in without if r["src"] not in used)
        new = next(c for c in catalogue if c not in r["facts_blob"] and REAL.fullmatch(c))
        add("wrong_real_code", r, r["text"] + f" Also added {new}.", f"inserted real {new}")
    assert len(cases) == 40 and len({c["src"] for c in cases}) == 40, (len(cases), len({c["src"] for c in cases}))
    OUT.write_text(json.dumps(dict(graph=json.load(open("experiments/kg/base/SOURCE.json")), catalogue=sorted(kg.courses),
                                   cases=cases), indent=1))
    print("wrote", OUT, {t: sum(c["type"] == t for c in cases) for t in {c["type"] for c in cases}})


if __name__ == "__main__":
    main(sys.argv[1])
