"""Run the prototype_1_3 and the core loop semester planner for every seeded student and list the differences.

    P1_TEST_DB_ADMIN=... DATABASE_URL=... python -m prototype.api.scripts.compare_semester_planners [--out FILE]

Prints and writes counts and kinds of difference only (no student ids). The new plan is checked with
`degree_rules.verify.verify_plan`.
"""

from __future__ import annotations

import argparse
import os
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("FUNDA_TRACING", "off")
os.environ.setdefault("P1_JOBS_WORKER", "0")

DEFAULT_OUT = Path(__file__).resolve().parents[3] / "experiments" / "prototype_1_3" / "SEMESTER_PLANNER_DIFF.md"


def _plan(buddy, sid, flag):
    if flag:
        os.environ["P1_SEMESTER_PLANNER"] = flag
    else:
        os.environ.pop("P1_SEMESTER_PLANNER", None)
    try:
        return buddy._macro(sid), None
    except Exception as error:  # noqa: BLE001
        return None, f"{type(error).__name__}"


def compare(limit: int | None = None) -> dict:
    from fastapi.testclient import TestClient

    from experiments.core_loop_final.degree_rules.verify import verify_plan
    from experiments.prototype_1_3 import macro
    from prototype.api import core_loop_semester as cls
    from prototype.api import engine
    from prototype.api.main import app

    os.environ.setdefault("LLM_MODEL", "")
    os.environ.setdefault("EMBEDDING_MODEL", "")
    engine._world = None
    with TestClient(app) as client:  # starts the app the way the tests do, so the schema and graph are loaded
        client.post("/api/admin/reset")
        return _compare(engine.world(), limit, verify_plan, macro, cls)


def _compare(w, limit, verify_plan, macro, cls) -> dict:
    ids = w.seed_ids[:limit]
    kinds, rows, violations, detail = Counter(), [], Counter(), Counter()
    host_fail = 0
    passes = 0
    for sid in ids:
        old, old_err = _plan(w.buddy, sid, "p1_3")
        t0 = time.time()
        new, new_err = _plan(w.buddy, sid, None)
        secs = time.time() - t0
        row = {"old_error": old_err, "new_error": new_err, "seconds": round(secs, 1)}
        if new is not None and getattr(new, "planner", "") != "core_loop":
            kinds["new planner failed, fell back to the old one"] += 1
            row["fell_back"] = True
        if old is not None and new is not None and not row.get("fell_back"):
            osem = {s: sorted(c) for s, c in old.semesters.items() if c}
            nsem = {s: sorted(c) for s, c in new.semesters.items() if c}
            if osem != nsem:
                oall = {c for cs in osem.values() for c in cs}
                nall = {c for cs in nsem.values() for c in cs}
                if oall == nall:
                    kinds["same courses, different semesters"] += 1
                else:
                    if nall - oall:
                        kinds["new plan adds courses"] += 1
                    if oall - nall:
                        kinds["new plan drops courses"] += 1
            else:
                kinds["same semesters"] += 1
            if set(old.excluded) != set(new.excluded):
                kinds["different excluded set"] += 1
                for c in set(old.excluded) - set(new.excluded):
                    detail["excluded only by old: " + _reason(old.excluded[c])] += 1
                for c in set(new.excluded) - set(old.excluded):
                    detail["excluded only by new: " + _reason(new.excluded[c])] += 1
            for c in set(old.excluded) & set(new.excluded):
                if _reason(old.excluded[c]) != _reason(new.excluded[c]):
                    detail[f"excluded by both, reason {_reason(old.excluded[c])} -> {_reason(new.excluded[c])}"] += 1
            if old.status != new.status:
                for g in old.mus:
                    detail["old conflict group when status changed: " + _reason(g, 3)] += 1
            if old.status != new.status:
                kinds[f"status {old.status} -> {new.status}"] += 1
            if old.self_paced != new.self_paced:
                kinds["different self_paced"] += 1
            profile = w.store.profile(sid)
            states = w.store.planning_states(sid)
            plan = {"semesters": {str(s): c for s, c in new.semesters.items()}, "programme": new.programme,
                    "excluded": new.excluded}
            dr_kg = cls.to_graph(macro_view(w.kg, profile))
            found = verify_plan(plan, cls.to_profile(profile), dr_kg, cls.to_states(states),
                                {**macro.DEFAULT_RULES, **{k: v for k, v in w.buddy.rules.items()
                                                           if k != "academic_rules"}})
            from experiments.prototype_1_3.verify import verify_plan as host_verify

            if host_verify(plan, profile, macro_view(w.kg, profile), states, w.buddy.rules):
                host_fail += 1
            row["violations"] = len(found)
            if not found:
                passes += 1
            for v in found:
                violations[v.split(" ")[0] if len(v) < 20 else " ".join(v.split(" ")[1:5])] += 1
        else:
            if old_err or new_err:
                kinds[f"error old={old_err} new={new_err}"] += 1
        rows.append(row)
    os.environ.pop("P1_SEMESTER_PLANNER", None)
    return {"students": len(ids), "kinds": kinds, "rows": rows, "verify_pass": passes, "detail": detail, "host_verify_fail": host_fail, "violations": violations}


def _reason(text: str, words: int = 1) -> str:
    import re

    return re.sub(r"[A-Z]{2,4}\d{2,4}", "<course>", " ".join(text.split(" ")[:words]).split("(")[0].strip())


def macro_view(kg, profile):
    from prototype.api import programmes

    return programmes.registered_view(kg, profile)


def report(r: dict) -> str:
    n = r["students"]
    secs = sorted(x["seconds"] for x in r["rows"])
    lines = [
        "# Semester planner comparison: prototype_1_3 vs core loop degree rules",
        "",
        "Generated by `prototype/api/scripts/compare_semester_planners.py`. Counts only; no student ids.",
        "",
        f"- Seeded students compared: {n}",
        f"- New plan passes `degree_rules.verify.verify_plan`: {r['verify_pass']} of {n}",
        f"- New planner time per student: median {secs[len(secs) // 2] if secs else 0}s, max {secs[-1] if secs else 0}s",
        "",
        "## Kinds of difference (a student can be in several)",
        "",
    ]
    lines += [f"- {k}: {v}" for k, v in sorted(r["kinds"].items())] or ["- none"]
    lines += ["", "## Detail (course and student ids removed)", ""]
    lines += [f"- {k}: {v}" for k, v in r["detail"].most_common(40)] or ["- none"]
    lines += ["", f"The old `verify_plan` rejects the new plan for {r['host_verify_fail']} students.", ""]
    lines += ["", "## verify_plan violations on the new plans (first words of each)", ""]
    lines += [f"- {k}: {v}" for k, v in r["violations"].most_common(15)] or ["- none"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    text = report(compare(a.limit))
    print(text)
    if not a.limit:
        Path(a.out).write_text(text, encoding="utf-8")
