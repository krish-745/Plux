"""Fuzz the semester planner: random and impossible students, an independent rule check on every plan.

    python -m experiments.prototype_1_3.fuzz_macro --n 500 --seed 0
    python -m experiments.prototype_1_3.fuzz_macro --n 200 --world real     # needs experiments/kg/pull.sh

What one case does (every case is rebuilt from `seed` and its index, so a failure prints a line you can replay):
1. Make a random student: semesters, credit headroom, CGPA, completed and rejected courses, mutex pairs, a goal.
   Half the cases also get random placement requests (a course in a semester), some contradictory.
2. A quarter of the cases plant a known conflict (same course twice, a mutex pair in one semester, a completed
   course, a semester past the end) and say which rule names must come back.
3. Run `solve_macro`, time it, and run `verify_plan` on the plan it returns.
4. If the plan is relaxed, check the conflict set: the planted names are in it, every dropped request is in it, the
   requests that were kept are really in the plan, and the deletion filter's core is minimal (take any one rule out
   and the rest is solvable). The minimality check calls the solver itself and does not trust `mus()`.

What a pass shows: the planner never returns a plan that the verifier rejects, on the students this file can make.
It does not show the planner is right for real students.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from collections import Counter
from pathlib import Path

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.rules import DEFAULT_RULES
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.verify import verify_plan

OUT = Path(__file__).resolve().parent / "out"
MINIMAL_MAX_GROUPS = 400
SKIPPED: Counter = Counter()
PLANTS = ("same_course_twice", "mutex_same_semester", "completed_course", "past_the_end")


def mock_world():
    seed, students = mock_seed()
    kg = KnowledgeGraph(seed)
    st = Store(kg, Calibration())
    st.reset_all(students)
    return kg, st, [s["student_id"] for s in students], dict(DEFAULT_RULES)


def real_world():
    from experiments.prototype_1_3 import realdata as R
    from experiments.prototype_1_3.real_run import make_world
    from experiments.prototype_1_3.rules import REAL_RULES

    if not R.STUDENTS_DIR.exists():
        raise SystemExit("no real students: run experiments/prototype_1_3/pull_students.sh")
    kg, c2l = make_world()
    ids = R.student_ids()[:12]
    profs = [R.profile_dict(R.read_student(i)[0], kg, c2l) for i in ids]
    st = Store(kg, Calibration())
    st.reset_all(profs)
    return kg, st, [p["student_id"] for p in profs], dict(REAL_RULES)


def random_profile(rng: random.Random, base: StudentProfile, kg: KnowledgeGraph) -> StudentProfile:
    codes = sorted(kg.courses)
    cur = rng.randint(1, 7)
    last = rng.randint(cur, 8)
    done = rng.sample(codes, rng.randint(0, min(3, len(codes))))
    return base.model_copy(
        update=dict(
            current_semester=cur,
            last_semester=last,
            cgpa=round(rng.uniform(4.0, 10.0), 2),
            next_sem_credit_headroom=rng.choice([0, 1, 2, 3, 6, 8, 20]),
            remaining_open_electives=rng.randint(0, 3),
            completed_courses={c: round(rng.uniform(0.4, 1.0), 2) for c in done},
            locked_out_nodes=set(rng.sample(codes, rng.randint(0, min(2, len(codes))))),
            mutex_course_pairs=[tuple(rng.sample(codes, 2)) for _ in range(rng.randint(0, 2))] if len(codes) > 1 else [],
            goal_id=rng.choice(sorted(kg.goals)),
        )
    )


def random_requests(rng: random.Random, p: StudentProfile, kg: KnowledgeGraph) -> list[macro.Request]:
    codes = sorted(kg.courses)
    out = []
    for _ in range(rng.randint(0, 4)):
        c = rng.choice(codes + ["ZZ999"]) if rng.random() < 0.1 else rng.choice(codes)  # sometimes a course that is not real
        out.append(macro.Request(c, rng.randint(max(1, p.current_semester - 1), min(9, p.last_semester + 1))))
    return out


def plant(rng: random.Random, kind: str, p: StudentProfile, kg: KnowledgeGraph):
    """Add a conflict whose rule names we know. Returns (requests, profile, expected) where each expected item is a
    group name, or 'course:' meaning an entry starting with that text."""
    codes = sorted(kg.courses)
    sems = list(range(p.current_semester, p.last_semester + 1))
    if kind == "same_course_twice" and len(sems) >= 2:
        c = rng.choice(codes)
        a, b = rng.sample(sems, 2)
        return [macro.Request(c, a), macro.Request(c, b)], p, [macro.Request(c, a).group, macro.Request(c, b).group]
    if kind == "mutex_same_semester" and len(sems) >= 1:
        pairs = sorted({tuple(sorted(x)) for x in list(p.mutex_course_pairs) + kg.mutex})
        if pairs:
            a, b = rng.choice(pairs)
            s = rng.choice(sems)
            return [macro.Request(a, s), macro.Request(b, s)], p, [macro.Request(a, s).group, macro.Request(b, s).group]
    if kind == "completed_course":
        done = sorted(p.completed_courses)
        if done:
            c = rng.choice(done)
            return [macro.Request(c, rng.choice(sems or [p.current_semester]))], p, [f"{c}:"]
    if kind == "past_the_end":
        c = rng.choice(codes)
        r = macro.Request(c, p.last_semester + 1)
        return [r], p, [r.group]
    return [], p, []


def check_case(kg, st, base_sid, rules, rng, idx: int) -> dict:
    p = random_profile(rng, st.profile(base_sid), kg)
    states = st.planning_states(base_sid)
    kind = PLANTS[idx % len(PLANTS)] if idx % 4 == 0 else None
    reqs = random_requests(rng, p, kg) if rng.random() < 0.5 else []
    expected: list[str] = []
    if kind:
        extra, p, expected = plant(rng, kind, p, kg)
        reqs = reqs + extra
        if not extra:
            kind = None
    r_rules = dict(rules)
    if rng.random() < 0.15:
        r_rules["max_credits_per_sem"] = rng.choice([0, 1, 2, 3])
    goal = kg.goals[p.goal_id]
    case = dict(idx=idx, base=base_sid, planted=kind, requests=[(r.course, r.semester) for r in reqs])
    t0 = time.perf_counter()
    try:
        res = macro.solve_macro(p, goal, kg, states, requests=reqs, rules=r_rules)
    except RuntimeError as e:  # the rules alone cannot be met: the planner says so; not a rule break
        case.update(outcome="rules_alone_infeasible", ms=(time.perf_counter() - t0) * 1000, note=str(e)[:200])
        return case
    except Exception as e:  # anything else is a crash
        case.update(outcome="crash", ms=(time.perf_counter() - t0) * 1000, note=f"{type(e).__name__}: {e}"[:300])
        return case
    case["ms"] = (time.perf_counter() - t0) * 1000
    case["outcome"] = res.status
    problems: list[str] = []
    v = verify_plan({"semesters": res.semesters, "programme": res.programme}, p, kg, states, r_rules)
    if v:
        problems.append("verifier rejected the plan: " + "; ".join(v[:3]))
    if res.status == "INFEASIBLE_RELAXED":
        for want in expected:
            hit = any(m.startswith(want) for m in res.mus) if want.endswith(":") else want in res.mus
            if not hit:
                problems.append(f"planted conflict {want!r} missing from conflict set {res.mus}")
        for d in res.dropped_requests:
            if d not in res.mus:
                problems.append(f"dropped request {d} not named in the conflict set")
        planned = {c: s for s, cs in res.semesters.items() for c in cs}
        for r in reqs:
            if r.group not in res.dropped_requests and r.group not in res.mus and planned.get(r.course) != r.semester:
                problems.append(f"request {r.course} in S{r.semester} was neither kept nor reported")
        problems += minimal_core_problems(p, goal, kg, states, reqs, r_rules)
    elif expected and kind != "completed_course":
        problems.append(f"planted {kind} but the plan came back OK")
    case["planted_found"] = bool(kind) and not any(x.startswith("planted") for x in problems)
    case["problems"] = problems
    return case


def minimal_core_problems(p, goal, kg, states, reqs, rules) -> list[str]:
    """Own check of the deletion filter: the core must be unsolvable, and every rule in it must be needed."""
    cands, _ = macro.candidates(p, goal, kg, states, reqs)
    model = macro._Model(p, goal, kg, states, cands, reqs, {**DEFAULT_RULES, **rules})
    groups = sorted(model.groups)
    if len(groups) > MINIMAL_MAX_GROUPS:
        SKIPPED["minimality"] += 1  # one solve per rule: too slow on the real catalogue, counted so it is not hidden
        return []
    ok, _ = model.solve(groups, first=True)
    if ok:
        return []  # relaxed only by an earlier step (programme requirements); nothing to check at this level
    core = macro.mus(model, groups)
    out = []
    if model.solve(core, first=True)[0]:
        out.append(f"core {core} is solvable, so it is not a conflict")
    for g in core:
        if not model.solve([x for x in core if x != g], first=True)[0]:
            out.append(f"core {core} is not minimal: {g} can be removed")
    return out


def run(n: int, seed: int, world: str, budget_s: float | None = None) -> dict:
    SKIPPED.clear()
    kg, st, sids, rules = (mock_world if world == "mock" else real_world)()
    cases, t_start = [], time.perf_counter()
    for i in range(n):
        if budget_s and time.perf_counter() - t_start > budget_s:
            break  # a slow world: report the cases that ran
        rng = random.Random(f"{seed}-{i}")
        sid = sids[i % len(sids)]
        cases.append(check_case(kg, st, sid, rules, rng, i))
    n = len(cases)
    ms = sorted(c["ms"] for c in cases)
    planted = [c for c in cases if c.get("planted")]
    bad = [c for c in cases if c.get("problems") or c["outcome"] == "crash"]
    return dict(
        world=world,
        seed=seed,
        cases=n,
        slowest=[dict(idx=c["idx"], ms=round(c["ms"]), outcome=c["outcome"], requests=len(c["requests"])) for c in sorted(cases, key=lambda c: -c["ms"])[:5]],
        outcomes=dict(Counter(c["outcome"] for c in cases)),
        cases_with_a_problem=len(bad),
        violation_rate=round(len(bad) / n, 4),
        planted_cases=len(planted),
        planted_found=sum(1 for c in planted if c.get("planted_found")),
        ms=dict(p50=round(statistics.median(ms), 1), p99=round(ms[int(0.99 * (len(ms) - 1))], 1), max=round(ms[-1], 1)),
        minimality_check_skipped=SKIPPED["minimality"],
        failures=bad[:25],
    )


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--budget-s", type=float, default=None, help="stop after this many seconds")
    ap.add_argument("--world", choices=["mock", "real"], default="mock")
    a = ap.parse_args(argv)
    res = run(a.n, a.seed, a.world, a.budget_s)
    OUT.mkdir(exist_ok=True)
    (OUT / f"fuzz_macro_{a.world}_{a.seed}.json").write_text(json.dumps(res, indent=1, default=list))
    f = res.pop("failures")
    print(json.dumps(res, indent=1))
    for c in f[:10]:
        print(f"seed {a.seed} case {c['idx']} {c['outcome']}: {c.get('problems') or c.get('note')}")


if __name__ == "__main__":
    main()
