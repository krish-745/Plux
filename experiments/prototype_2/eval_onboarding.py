"""The onboarding evaluation harness (ONBOARDING.md 9). Made-up students only: it shows the machinery works, never
that students learn.

    python -m experiments.prototype_2.eval_onboarding [--students 12] [--seed 7] [--goal goal_software_engineer]

Each arm runs in its own Postgres schema (the kg_* tables are read from public), on the same students, seeds and
question budget, through the real Engine, Diagnostic and answer path. Students have a known true relative ability per
skill and answer through the same 3PL curve the engine assumes. Two cohorts: one whose ability follows the prerequisite
graph, one whose does not, so spreading cannot win only because students were built the same way.

Arms, stacked:
    legacy+random     the old if-else starting guess, questions in a random order
    strongest+random  one source only, random order
    combined+random   the new combiner (no spreading, no own level), random order
    +picker           ... with the adaptive picker
    +3a               ... with one-way spreading on onboarding answers
    +3a+self          ... with the student's own level (the product)
    +3b               the picker, plus a two-way linked update read after the check (harness-only, ONBOARDING.md 6.2)

Writes experiments/prototype_2/out/onboarding_eval.json and prints a table.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg

from experiments.prototype_2 import belief, item_params, store
from experiments.prototype_2.config import Config
from experiments.prototype_2.diagnostic import Diagnostic, Pick
from experiments.prototype_2.engine import Engine, replay
from experiments.prototype_2.onboarding import Onboarding
from experiments.prototype_2.prior import CourseGrade

T0 = datetime(2026, 7, 1, 9, tzinfo=UTC)
CHECKPOINTS = (0, 4, 8, 12)
OUT = Path(__file__).with_name("out") / "onboarding_eval.json"

ARMS: dict[str, dict] = {
    "legacy+random": {"cfg": {"prior_mode": "legacy", "var_max": 1.5}, "picker": "random"},
    "strongest+random": {"cfg": {"prior_mode": "strongest", "rho_spread_up": 0.0, "rho_spread_down": 0.0,
                                 "rho_self_area": 0.0, "rho_self_all": 0.0}, "picker": "random"},
    "combined+random": {"cfg": {"rho_spread_up": 0.0, "rho_spread_down": 0.0, "rho_self_area": 0.0,
                                "rho_self_all": 0.0}, "picker": "random"},
    "+picker": {"cfg": {"rho_spread_up": 0.0, "rho_spread_down": 0.0, "rho_self_area": 0.0, "rho_self_all": 0.0},
                "picker": "adaptive"},
    "+3a": {"cfg": {"rho_self_area": 0.0, "rho_self_all": 0.0}, "picker": "adaptive"},
    "+3a+self": {"cfg": {}, "picker": "adaptive"},
    "+3b": {"cfg": {"rho_spread_up": 0.0, "rho_spread_down": 0.0, "rho_self_area": 0.0, "rho_self_all": 0.0},
            "picker": "adaptive", "linked": True},
}

LINK_STRONG, LINK_WEAK, LINK_FADE, LINK_HOPS = 0.5, 0.15, 0.5, 3  # 3b's strings


def h01(*parts) -> float:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16) / 0xFFFFFFFFFFFF


# ------------------------------------------------------------------------------------------------ made-up students

@dataclass
class SimStudent:
    sid: str
    kind: str  # normal | overclaimer | underclaimer | guesser
    cohort: str  # graph | free
    true_r: dict[str, float]
    grades: list[CourseGrade] = field(default_factory=list)
    claims: dict[str, str] = field(default_factory=dict)


def topo(skills: list[str], kg: store.KG) -> list[str]:
    inside, order, seen = set(skills), [], set()

    def visit(k: str, stack: set[str]) -> None:
        if k in seen or k in stack:
            return
        stack.add(k)
        for p in kg.prereqs(k):
            if p in inside:
                visit(p, stack)
        stack.discard(k)
        seen.add(k)
        order.append(k)

    for k in sorted(skills):
        visit(k, set())
    return order


def make_students(n: int, seed: int, skills: list[str], kg: store.KG, programme_courses: list[str]) -> list[SimStudent]:
    kinds = ["normal", "normal", "overclaimer", "underclaimer", "guesser", "normal"]
    order = topo(skills, kg)
    out = []
    for i in range(n):
        cohort = "graph" if i % 2 == 0 else "free"
        rng = random.Random(f"{seed}-{i}")
        level = rng.gauss(0.0, 0.7)
        area = {}
        r = {}
        for k in order:
            a = kg.area(k)
            if a not in area:
                area[a] = rng.gauss(0.0, 0.4)
            x = level + area[a] + rng.gauss(0.0, 0.5)
            if cohort == "graph":
                pre = [r[p] for p in kg.prereqs(k) if p in r]
                if pre:
                    x = min(x, min(pre) + 0.3)  # no advanced skill without its basics
            r[k] = x
        kind = kinds[(i // 2) % len(kinds)]  # every kind in both cohorts
        s = SimStudent(f"sim{seed}_{i}", kind, cohort, r)
        for c in programme_courses:
            ks = [k for k in kg.course_skills(c) if k in r]
            if ks:
                m = sum(r[k] for k in ks) / len(ks)
                s.grades.append(CourseGrade(c, min(1.0, max(0.0, 0.70 + 0.15 * (m + rng.gauss(0, 0.3)))),
                                            T0 - timedelta(days=120)))
        top = sorted(r, key=lambda k: (h01(s.sid, k), k))[:15]
        for k in top:
            if kind == "overclaimer":
                s.claims[k] = "confident"
            elif kind == "underclaimer" and r[k] > 0.3:
                s.claims[k] = "never"
            elif kind == "normal":
                s.claims[k] = "confident" if r[k] > 0.5 else "rusty" if r[k] > -0.3 else "never"
        out.append(s)
    return out


def p_true(s: SimStudent, eng: Engine, q: str, k: str) -> tuple[float, float]:
    diff, fmt, n_opt = eng.kg.question(q)
    c = item_params.guess_floor(fmt, n_opt, eng.cfg)
    if s.kind == "guesser":
        return c, c
    b = eng.core.items.b(q)
    theta = eng.core.b_ref(k) + s.true_r.get(k, 0.0)
    return belief.p_right(theta, eng.cfg.a_default, b, c), c


# ------------------------------------------------------------------------------------------------ arms

def random_pick(eng: Engine, d: Diagnostic, sid: str, pool: dict[str, float], asked: set[str], n: int) -> Pick | None:
    """The baseline: a random askable pool skill, a random unasked quick question on it."""
    skills = sorted(pool, key=lambda k: (h01(sid, k, n), k))
    for k in skills:
        qs = [(q, f) for q, f in eng.kg.quick_questions(k, d.formats) if q not in asked]
        if qs:
            q, f = min(qs, key=lambda x: (h01(sid, x[0]), x[0]))
            return Pick(k, q, f, "", "random")
    return None


def linked_estimates(eng: Engine, sid: str, views: dict, at: datetime) -> dict[str, tuple[float, float]]:
    """3b, harness only: each tested skill's move since its starting guess passes to untested linked skills, one-way
    strong (a rise to the basics below, a fall to the skills above) and weak the other way, fading per hop."""
    rows = eng.conn.execute("""SELECT DISTINCT ON (skill_id) skill_id, theta_before FROM p2_answer_log
                               WHERE student_id = %s AND weight > 0 ORDER BY skill_id, id""", (sid,)).fetchall()
    first = dict(rows)
    states = store.load_states(eng.conn, sid)
    moves = {j: (states[j].theta - first[j]) for j in first if j in states}
    out = {}
    for k, v in views.items():
        r, var = v.theta - v.state.b_ref, v.var
        if v.n_answers > 0:
            out[k] = (r, var)
            continue
        shift, shrink = 0.0, 0.0
        below = eng.kg.within(k, LINK_HOPS, up=False)  # skills built on k
        above = eng.kg.within(k, LINK_HOPS, up=True)  # k's basics
        for j, d in moves.items():
            if j in below:  # k is a basic of j
                rho = LINK_STRONG if d > 0 else LINK_WEAK
                hops = below[j]
            elif j in above:  # k is built on j
                rho = LINK_STRONG if d < 0 else LINK_WEAK
                hops = above[j]
            else:
                continue
            f = rho * LINK_FADE ** (hops - 1)
            shift += f * d
            shrink += f * f
        out[k] = (r + shift, max(eng.cfg.var_floor_prior, var * (1 - min(0.6, shrink))))
    return out


# ------------------------------------------------------------------------------------------------ measures

def measure(eng: Engine, s: SimStudent, skills: list[str], at: datetime, linked: bool) -> dict:
    views = dict(zip(skills, eng.read_many(s.sid, skills, at), strict=True))
    est = linked_estimates(eng, s.sid, views, at) if linked else {
        k: (v.theta - v.state.b_ref, v.var) for k, v in views.items()}
    tested = {k for k, v in views.items() if v.n_answers > 0}
    err = {"tested": [], "untested": []}
    inside = 0
    known_ok = 0
    for k in skills:
        r, var = est[k]
        err["tested" if k in tested else "untested"].append((r - s.true_r[k]) ** 2)
        inside += s.true_r[k] >= r - eng.cfg.lcb_z * math.sqrt(var)
        est_known = belief.sigmoid(r - eng.cfg.lcb_z * math.sqrt(var)) >= eng.cfg.known_cautious
        true_known = belief.sigmoid(s.true_r[k]) >= eng.cfg.known_cautious
        known_ok += est_known == true_known
    return {"rmse_tested": math.sqrt(sum(err["tested"]) / len(err["tested"])) if err["tested"] else None,
            "rmse_untested": math.sqrt(sum(err["untested"]) / len(err["untested"])) if err["untested"] else None,
            "rmse_all": math.sqrt(sum(err["tested"] + err["untested"]) / len(skills)),
            "band75": inside / len(skills), "known_right": known_ok / len(skills),
            "proven_untested": sum(1 for k, v in views.items() if v.n_answers == 0 and v.status in ("proven", "due")),
            "proven_any": sum(1 for v in views.values() if v.status in ("proven", "due"))}


def run_student(eng: Engine, ob: Onboarding, s: SimStudent, goal: str, skills: list[str], arm: dict,
                programme: tuple[str, int]) -> dict:
    ob.save_facts(s.sid, T0, programme=programme[0], semester=programme[1], goals=[(goal, True)], claims=s.claims,
                  grades=s.grades, grade_source="record")
    d = ob.diag
    pool = d.goal_pool(goal)
    rng = random.Random(s.sid)
    at = T0 + timedelta(minutes=1)
    marks, picks, asked = {}, [], set()
    for n in range(eng.cfg.diag_max_questions + 1):
        if n in CHECKPOINTS:
            marks[n] = measure(eng, s, skills, at, arm.get("linked", False))
        if n == eng.cfg.diag_max_questions:
            break
        pick = d.next(s.sid, at) if arm["picker"] == "adaptive" else random_pick(eng, d, s.sid, pool, asked, n)
        if pick is None:
            break
        asked.add(pick.question_id)
        p, c = p_true(s, eng, pick.question_id, pick.skill_id)
        not_covered = s.kind != "guesser" and p < c + 0.1 and rng.random() < 0.5
        right = (not not_covered) and rng.random() < p
        ob.answer(s.sid, pick.question_id, right, at, time_spent_s=40.0, not_covered=not_covered)
        picks.append(pick.question_id)
        at += timedelta(minutes=1)
    last = max(marks)
    for n in CHECKPOINTS:
        marks.setdefault(n, marks[last])
    claimed_low = [k for k, lv in s.claims.items() if lv == "confident" and s.true_r[k] < -0.3]
    corrected = None
    if s.kind == "overclaimer":
        views = eng.read_many(s.sid, sorted(claimed_low), at) if claimed_low else []
        tested = [v for v in views if v.n_answers > 0]
        corrected = all(v.mastery < 0.6 for v in tested) if tested else None
    return {"sid": s.sid, "kind": s.kind, "cohort": s.cohort, "picks": picks, "marks": marks,
            "overclaimer_corrected": corrected,
            "replay_ok": replay(eng.conn, s.sid) == store.load_states(eng.conn, s.sid)}


def arm_schema(url: str, changes: dict) -> psycopg.Connection:
    conn = psycopg.connect(url)
    schema = f"p2e_{uuid.uuid4().hex[:10]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}, public")
    conn.commit()
    store.migrate(conn)
    conn.execute('INSERT INTO p2_config (active, note, "values") VALUES (true, %s, %s)',
                 ("eval arm", json.dumps({**Config().to_json(), **changes})))
    conn.commit()
    return conn


def summarise(results: list[dict]) -> dict:
    out = {}
    for cohort in ("graph", "free", "all"):
        rs = [r for r in results if cohort == "all" or r["cohort"] == cohort]
        row = {}
        for n in CHECKPOINTS:
            for key in ("rmse_all", "rmse_untested", "rmse_tested", "band75", "known_right"):
                vals = [r["marks"][n][key] for r in rs if r["marks"][n][key] is not None]
                row[f"{key}@{n}"] = round(sum(vals) / len(vals), 4) if vals else None
        out[cohort] = row
    out["checks"] = {
        "proven_untested": sum(r["marks"][12]["proven_untested"] for r in results),
        "guesser_proven": sum(r["marks"][12]["proven_any"] for r in results if r["kind"] == "guesser"),
        "overclaimers_corrected": [r["overclaimer_corrected"] for r in results if r["kind"] == "overclaimer"],
        "replay_ok": all(r["replay_ok"] for r in results),
    }
    return out


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--students", type=int, default=12)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--goal", default="goal_software_engineer")
    ap.add_argument("--skills", type=int, default=300, help="goal skills measured (a fixed hash sample)")
    ap.add_argument("--arms", default=",".join(ARMS))
    args = ap.parse_args(argv)
    url = store.database_url()
    with psycopg.connect(url) as c0:
        kg = store.KG(c0)
        needs = kg.goal_needs(args.goal)
        skills = sorted(needs, key=lambda k: (h01(args.seed, k), k))[: args.skills]
        world = sorted(set(skills) | {p for k in skills for p in kg.prereqs(k)}
                       | {p for k in needs for p in kg.within(k, 2, True)})
        prog = ("cse", 3)
        earlier = [c for c, (sem, progs) in sorted(kg.core_courses().items())
                   if sem and sem < prog[1] and prog[0] in progs][:3]
        students = make_students(args.students, args.seed, world, kg, earlier)
    report = {"goal": args.goal, "students": args.students, "seed": args.seed, "skills_measured": len(skills),
              "arms": {}}
    for name in args.arms.split(","):
        arm = ARMS[name]
        conn = arm_schema(url, arm["cfg"])
        schema = conn.execute("SELECT current_schema()").fetchone()[0]
        try:
            eng = Engine(conn)
            ob = Onboarding(eng)
            results = [run_student(eng, ob, s, args.goal, skills, arm, prog) for s in students]
            report["arms"][name] = {"summary": summarise(results), "students": results}
            print(f"{name:18s} done", file=sys.stderr)
        finally:
            conn.rollback()
            conn.execute(f"DROP SCHEMA {schema} CASCADE")
            conn.commit()
            conn.close()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1, default=str))
    print(table(report))
    return report


def table(report: dict) -> str:
    lines = ["| arm | cohort | RMSE all @0 | @4 | @8 | @12 | untested @12 | tested @12 | 75% band @12 "
             "| known right @12 |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, a in report["arms"].items():
        for cohort in ("graph", "free"):
            r = a["summary"][cohort]
            lines.append(f"| {name} | {cohort} | {r['rmse_all@0']} | {r['rmse_all@4']} | {r['rmse_all@8']} | "
                         f"{r['rmse_all@12']} | {r['rmse_untested@12']} | {r['rmse_tested@12']} | {r['band75@12']} | "
                         f"{r['known_right@12']} |")
    lines.append("")
    lines += [f"- {name}: {a['summary']['checks']}" for name, a in report["arms"].items()]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
