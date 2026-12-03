"""Build one self-consistent synthetic dataset for the app's whole pipeline (an experiment, stream 5).

    python -m experiments.synth_e2e.build [--out experiments/synth_e2e/out]
    python -m experiments.synth_e2e.smoke

Converts what the team already has instead of inventing rows:
  - stream 4's CSE graph (`experiments/kg/base`, pulled from kg/ on wbs/4.2-me-graph) -> skills, courses, goals
  - stream 2's synthetic students (`experiments/prototype_1/data/real/students/profiles/`) -> students, evidence
  - the course alias file (real transcript code -> graph code), the ordinance constants, the card map

Output, under --out:
  seed/       the app's CSV tables, loadable with SEED_DIR=<out>/seed. Nothing hidden is in here.
  expected/   what the checks compare against (free-text sentences, allowed statuses, known gaps). Never loaded by the app.
  manifest.json   pinned inputs, counts, and which columns are real, derived or invented.

Every choice that is ours and not the data's is a named constant below. The students' hidden truth files are never read.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import yaml

from experiments.prototype_1_3 import ordinance as O
from experiments.prototype_1_3.realdata import (
    CLAIM_LEVEL,
    STUDENTS_DIR,
    UNKNOWN_GRADE,
    GraphIndex,
    card_leaves,
    check_cards,
    kg_goal_weights,
    load_aliases,
    load_cards,
)

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
KG_BASE = ROOT / "experiments" / "kg" / "base"
GRAPH = KG_BASE / "cs" / "cse" / "out" / "graph.json"

# ---- choices made here, not found in the data (each is also listed in manifest.json) ----
MIN_PREREQ_LINKS = 5  # a course needs an earlier one when this many of its leaves require that course's leaves
WEEKS_PER_TERM = 16  # profiles give weeks_to_target; one term is about this long
FIRST_YEAR_SEMS = O.FIRST_YEAR_LAST_SEM  # ordinance 8.4(a)
STORE_SCALE = 2  # credits are stored doubled so a half credit stays an integer (T014 lets plans carry half credits)
THIRD_YEAR_FIRST_SEM = O.THIRD_YEAR_FIRST_SEM
GOAL_ID = {"goal_software_engineer": "G-SDE", "goal_ai_engineer": "G-MLE"}  # the sample seed's ids, so aliases line up
GOAL_ALIASES = {
    "G-SDE": "sde;software engineer;swe;developer;software developer",
    "G-MLE": "ml engineer;machine learning;ai engineer;data scientist",
}
TYPE_GOAL = {"sde": "G-SDE", "ai_engineer": "G-MLE"}  # every other goal type has no goal in the graph (expect: clarify)
STYLE_FORMAT = {  # resource_style -> course format preference (FORMATS in app/llm/schemas.py)
    "code_first": "lab", "maths_plus_code": "lab", "text_first": "lecture", "maths_first": "lecture",
    "video_only": "online", "ai_generated_practice": "project",
}
DISRUPTOR_RULE = {  # schedule_disruptor -> a sentence a student might add (invented mapping)
    "leadership_meetings": "no 8am classes",
    "heavy_class_hours": "max 3 courses",
    "exam_season": "at most 18 credits",
    "none": "",
}
SDE_PHRASES = ["I want to become a software engineer", "Aiming for an SDE role", "I want a software developer job"]
AI_PHRASES = ["I want to become an ML engineer", "Aiming to be an AI engineer", "I want to work in machine learning"]
OTHER_PHRASES = {
    "startup": "I want to build and launch my own startup",
    "product_role": "I want to be an associate product manager",
    "designer": "I want a UX design role with a portfolio",
    "higher_studies": "I want to do an MS or PhD after this",
    "finance_consulting": "I want a finance or consulting role",
    "civil_services": "I am preparing for the UPSC civil services exam",
}
SLOTS = [  # (id, days, start, end): the sample's ten plus two more
    ("MWF-08", "Mon;Wed;Fri", 8, 9), ("MWF-09", "Mon;Wed;Fri", 9, 10), ("MWF-10", "Mon;Wed;Fri", 10, 11),
    ("MWF-11", "Mon;Wed;Fri", 11, 12), ("MWF-14", "Mon;Wed;Fri", 14, 15), ("MWF-15", "Mon;Wed;Fri", 15, 16),
    ("TT-08", "Tue;Thu", 8, 10), ("TT-10", "Tue;Thu", 10, 12), ("TT-12", "Tue;Thu", 12, 14),
    ("TT-14", "Tue;Thu", 14, 16), ("TT-16", "Tue;Thu", 16, 18), ("FR-14", "Fri", 14, 17),
]
CSE_ONLY = "CSE"
WINDOW_LAST_SEM = 6  # a student at or before this semester has offered terms ahead of them (control check)


def write_csv(path: Path, header: list[str], rows: list[list], comment: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        f.write(f"# {comment}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def build(out: Path) -> dict:
    graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    idx = GraphIndex(graph)
    seed = out / "seed"
    SYN = "SYNTHETIC: derived from the CSE graph and synthetic students by experiments/synth_e2e/build.py"

    courses = {c["course_id"]: c for c in graph["courses"]}
    all_leaves = [i for i, n in idx.nodes.items() if n.get("is_leaf")]
    leaves = sorted(i for i in all_leaves if idx.nodes[i].get("course_id") in courses)
    leafset = set(leaves)
    foreign_leaves = sorted(set(all_leaves) - leafset)  # owned by a course outside this programme's graph

    # ---- skills: domain = course, macro = a course's top-level topic, micro = a leaf ----
    parent_of: dict[str, list[str]] = defaultdict(list)
    for e in graph["edges"]:
        if e["type"] == "part_of":
            parent_of[e["from"]].append(e["to"])

    def top_of(node: str, owner: str) -> str | None:
        """The ancestor of `node` (inside its owning course) whose parent is the course itself."""
        seen = set()
        while node not in seen:
            seen.add(node)
            ps = [p for p in parent_of.get(node, []) if p == owner or idx.nodes.get(p, {}).get("course_id") == owner]
            if not ps:
                return None
            if ps[0] == owner:
                return node
            node = ps[0]
        return None

    skill_rows, macro_ids = [], set()
    for code, c in sorted(courses.items()):
        skill_rows.append([f"D-{code}", c["course_name"][:200], "domain", "", "institute", ""])
    for lf in leaves:
        owner = idx.nodes[lf]["course_id"]
        top = top_of(lf, owner)
        if top and top != lf and top not in macro_ids:
            macro_ids.add(top)
            skill_rows.append([top, idx.nodes[top]["name"][:200], "macro", f"D-{owner}", "institute", ""])
    for lf in leaves:
        owner = idx.nodes[lf]["course_id"]
        top = top_of(lf, owner)
        parent = top if top and top != lf else f"D-{owner}"
        skill_rows.append([lf, idx.nodes[lf]["name"][:200], "micro", parent, "institute", ""])
    # parents must precede children for the loader's foreign keys
    order = {"domain": 0, "macro": 1, "micro": 2}
    skill_rows.sort(key=lambda r: (order[r[2]], r[0]))
    write_csv(seed / "skill.csv", ["id", "name", "level", "parent_id", "source", "description"], skill_rows, SYN)

    # skill prerequisites: `requires` on a leaf; a topic target means all its leaves
    prereqs = set()
    for e in graph["edges"]:
        if e["type"] == "requires" and e["from"] in leafset:
            for t in idx.leaves(e["to"]):
                if t in leafset and t != e["from"]:
                    prereqs.add((e["from"], t))
    write_csv(seed / "skill_prereq.csv", ["skill_id", "needs_skill_id"], sorted(map(list, prereqs)), SYN)

    # ---- courses ----
    owner_of = {lf: idx.nodes[lf]["course_id"] for lf in leaves}
    links: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for a, b in prereqs:
        ca, cb = owner_of[a], owner_of[b]
        if ca != cb and courses[cb]["semester"] < courses[ca]["semester"]:
            links[ca][cb] += 1
    first_year_core = sorted(k for k, c in courses.items() if c["semester"] <= FIRST_YEAR_SEMS and c["course_type"] == "Core")
    course_rows, course_prereq, course_skill, module_rows, module_skill = [], set(), [], [], []
    for code, c in sorted(courses.items()):
        ltp = [float(x) for x in c["ltpc"].split("-")[:3]]
        hours, lab = int(sum(ltp)), ltp[2]
        fmt = "lab" if lab >= 3 else "lecture"
        core = c["course_type"] == "Core"
        programme = CSE_ONLY if core and c["semester"] > FIRST_YEAR_SEMS else ""
        difficulty = min(5, 1 + math.ceil(c["semester"] / 2))
        course_rows.append([code, c["course_name"], half_up(c["credits"] * STORE_SCALE), hours, fmt, difficulty, "institute",
                            programme, "true" if core else "false", "", "",
                            f"semester {c['semester']} {c['course_type']}; graph credits {c['credits']}, stored x{STORE_SCALE}, ltpc {c['ltpc']}"])
        for pre, n in links[code].items():
            if n >= MIN_PREREQ_LINKS:
                course_prereq.add((code, pre))
        if c["semester"] >= THIRD_YEAR_FIRST_SEM:
            course_prereq.update((code, f) for f in first_year_core if f != code)
        for lf in (x for x in idx.leaves(code) if x in leafset):
            course_skill.append([code, lf, 1.0 if idx.nodes[lf].get("source") == "syllabus" else 0.8, "seed"])
        for top in idx.children.get(code, []):
            n = idx.nodes.get(top)
            if not n:
                continue
            ls = [x for x in idx.leaves(top) if x in leafset]
            if ls:
                mid = f"M-{code}-{top}"[:64]
                module_rows.append([mid, code, n["name"][:200], ""])
                module_skill += [[mid, lf, 1.0, "seed"] for lf in ls]
    write_csv(seed / "course.csv",
              ["code", "title", "credits", "weekly_hours", "format", "difficulty", "source", "programme", "is_core",
               "min_cgpa", "min_year", "description"], course_rows, SYN)
    write_csv(seed / "course_prereq.csv", ["course_code", "prereq_code", "kind"],
              [[a, b, "prereq"] for a, b in sorted(course_prereq)], SYN)
    write_csv(seed / "course_skill.csv", ["course_code", "skill_id", "confidence", "tag_source"], course_skill, SYN)
    write_csv(seed / "module.csv", ["id", "course_code", "title", "description"], module_rows, SYN)
    write_csv(seed / "module_skill.csv", ["module_id", "skill_id", "confidence", "tag_source"], module_skill, SYN)

    # ---- calendar, timeslots, offerings (the graph has none of these: invented) ----
    cal = []
    for term in range(1, 9):
        year = 2023 + (term - 1) // 2
        if term % 2:
            cal.append([term, f"Year {(term + 1) // 2} Autumn", f"{year}-07-24", f"{year}-11-24"])
        else:
            cal.append([term, f"Year {term // 2} Spring", f"{year + 1}-01-15", f"{year + 1}-04-30"])
    write_csv(seed / "calendar.csv", ["term", "name", "start_date", "end_date"], cal, "INVENTED dates, 8 terms")
    write_csv(seed / "timeslot.csv", ["id", "days", "start_hour", "end_hour"], [list(s) for s in SLOTS], "INVENTED slots")
    by_term: dict[int, list[str]] = defaultdict(list)
    for code, c in sorted(courses.items()):
        by_term[c["semester"]].append(code)
        if c["course_type"] == "Core":
            for t in range(c["semester"] + 2, 9, 2):  # backlog retake sections (invented)
                by_term[t].append(code)
    day_slots = [x[0] for x in SLOTS if x[2] != 8]  # nothing core before 9
    offering = []
    for term, cs in sorted(by_term.items()):
        cores = [x for x in cs if courses[x]["course_type"] == "Core"]
        rest = [x for x in cs if courses[x]["course_type"] != "Core"]
        offering += [[x, term, day_slots[i % len(day_slots)]] for i, x in enumerate(cores)]
        offering += [[x, term, SLOTS[i % len(SLOTS)][0]] for i, x in enumerate(rest)]
    write_csv(seed / "offering.csv", ["course_code", "term", "timeslot_id"], offering,
              "Own-semester offering is real. INVENTED: a retake section of every Core course in later same-parity terms, and the timeslots (core never at 8am)")

    # ---- goals: only the two the graph has ----
    weights = kg_goal_weights(graph, leafset)
    all_needs = defaultdict(int)
    for e in graph["edges"]:
        if e["type"] == "needs" and e["from"] in GOAL_ID:
            all_needs[e["from"]] += 1
    goal_rows, goal_skill, dangling = [], [], {}
    for kg_id, gid in GOAL_ID.items():
        node = next(n for n in graph["nodes"] if n["id"] == kg_id)
        goal_rows.append([gid, node["name"], f"{node['name']} (graph status: {node.get('status')})", GOAL_ALIASES[gid]])
        w = weights[{"G-SDE": "GOAL_SDE", "G-MLE": "GOAL_AI"}[gid]]
        dangling[gid] = all_needs[kg_id] - len(w)
        goal_skill += [[gid, lf, min(5, max(1, half_up(x * 5)))] for lf, x in sorted(w.items())]
    write_csv(seed / "goal.csv", ["id", "name", "description", "aliases"], goal_rows, SYN + "; aliases INVENTED (as the sample seed)")
    write_csv(seed / "goal_skill.csv", ["goal_id", "skill_id", "weight"], goal_skill, SYN + "; weight = round(relevance*5), 1..5")

    # ---- institute rules (real: the ordinance, in graph credits) ----
    rules = [
        ["R-MAXCR", "max_credits_per_term", "institute", "", json.dumps({"value": int(O.MAX_CREDITS_PER_SEM * STORE_SCALE)}),
         f"At most {O.MAX_CREDITS_PER_SEM:g} credits in a term", f"Ordinance 8.4(b); course credits are stored x{STORE_SCALE} so half credits stay integers"],
        ["R-MAXHRS", "max_weekly_hours", "institute", "", json.dumps({"value": O.MAX_CONTACT_HOURS_PER_SEM}),
         "At most 32 contact hours a week", "Ordinance 7.3 / 8.4(b)"],
    ]
    write_csv(seed / "rule.csv", ["id", "kind", "scope", "student_id", "params", "description", "source"], rules, SYN)

    # facts the expected status is derived from (seed tables only, never from a run of the app)
    offered_in: dict[str, set[int]] = defaultdict(set)
    for code, term, _slot in offering:
        offered_in[code].add(term)
    goal_leaves = {gid: {r[1] for r in goal_skill if r[0] == gid} for gid in GOAL_ID.values()}
    teaches: dict[str, set[str]] = defaultdict(set)
    for code, lf, *_ in course_skill:
        teaches[code].add(lf)
    programme_of = {r[0]: r[7] for r in course_rows}

    # ---- students and evidence (profiles only; hidden truth is never opened) ----
    aliases = load_aliases()
    cards = load_cards()
    c2l = card_leaves(cards, idx)
    missing_topics = check_cards(cards, idx)
    student_rows, evidence, expected, stats = [], [], [], defaultdict(int)
    paths = sorted((STUDENTS_DIR / "profiles").glob("S*.yaml")) + sorted((STUDENTS_DIR / "named").glob("N*.yaml"))
    for path in paths:
        p = yaml.safe_load(path.read_text(encoding="utf-8"))
        sid = p["id"]
        branch = p["programme"]["branch"]
        programme = CSE_ONLY if branch == "cse" else branch.upper()
        cg = p["cgpa"]["value"]
        stats["no_cgpa"] += cg is None
        style = p["preferences"]["resource_style"]["value"]
        student_rows.append([sid, sid.lower(), programme, p["semester"], f"{cg if cg is not None else 0.0}",
                             O.MAX_CONTACT_HOURS_PER_SEM, json.dumps([STYLE_FORMAT[style]])])
        outside = 0
        for x in p["courses_completed"]:
            code = aliases.get(x["code"], x["code"])
            if code not in courses:
                outside += 1
                continue
            gp = x.get("grade_point")
            evidence.append([sid, "course_completed", "", code, x["semester"],
                             round(gp / 10.0, 3) if gp is not None else UNKNOWN_GRADE, "Transcript"])
        stats["courses_outside_graph"] += outside
        for d in p.get("diagnostic", []):
            for lf in c2l.get(d["card"], []):
                evidence.append([sid, "quiz", lf, "", "", round(d["score_pct"] / 100.0, 3), "Diagnostic"])
        for cl in p.get("skill_claims", []):
            for lf in c2l.get(cl["card"], []):
                evidence.append([sid, "claim", lf, "", "", CLAIM_LEVEL[cl["level"]], "Self-declared"])

        # the sentence this student types (built from their profile; phrasing choices are invented)
        gtype, n = p["goal"]["type"], int(sid[1:])
        weeks = p["goal"]["weeks_to_target"] or 64
        terms = max(1, min(8, math.ceil(weeks / WEEKS_PER_TERM)))
        horizon = (f"in {terms // 2} year" + ("s" if terms > 2 else "")) if terms % 2 == 0 else f"in {terms} semester" + ("s" if terms > 1 else "")
        supported = gtype in TYPE_GOAL
        if gtype == "sde":
            base = SDE_PHRASES[n % 3]
        elif gtype == "ai_engineer":
            base = AI_PHRASES[n % 3]
        else:
            base = OTHER_PHRASES[gtype]
        rule = DISRUPTOR_RULE[p["constraints"]["schedule_disruptor"]["value"]]
        goal_text = f"{base} {horizon}" if supported else base
        full = goal_text + (f", {rule}" if rule and supported else "")
        in_window = p["semester"] <= WINDOW_LAST_SEM
        passed = {r[3] for r in evidence if r[0] == sid and r[1] == "course_completed" and r[5] >= 0.4}
        lo, hi = p["semester"], min(8, p["semester"] + terms - 1)
        core_credit = {r[0]: r[2] for r in course_rows}
        unmet = [c for c in courses if courses[c]["course_type"] == "Core" and programme_of[c] in ("", programme) and c not in passed]
        unplaceable = [c for c in unmet if not any(lo <= t <= hi for t in offered_in[c])]
        over_cap = sum(core_credit[c] for c in unmet) > O.MAX_CREDITS_PER_SEM * STORE_SCALE * (hi - lo + 1)
        must_fail = bool(unplaceable) or over_cap  # a core course cannot be placed, or the unmet core exceeds the credit cap
        reachable = [c for c in courses if programme_of[c] in ("", programme) and c not in passed
                     and any(lo <= t <= hi for t in offered_in[c]) and teaches[c] & goal_leaves.get(TYPE_GOAL.get(gtype), set())]
        expected.append({
            "id": sid, "branch": branch, "semester": p["semester"], "goal_type": gtype, "text": full,
            "expected_status": (["infeasible"] if must_fail else ["plan"]) if supported else ["clarify"],
            "infeasible_because": ("core course with no offering in the window" if unplaceable else "unmet core exceeds the credit cap")
            if supported and must_fail else None,
            "expected_min_items": (1 if reachable else 0) if supported else None,
            "reachable_courses": len(reachable) if supported else None,
            "expected_goal": TYPE_GOAL.get(gtype), "expected_horizon_terms": terms if supported else None,
            "expected_rule": rule or None, "control": bool(supported and in_window and branch == "cse"),
            "control_text": goal_text, "catalogue_fit": "full" if branch == "cse" else "electives_only",
        })
        stats["supported"] += supported

    write_csv(seed / "student.csv", ["id", "handle", "programme", "current_term", "cgpa", "weekly_hours_cap", "preferred_formats"],
              student_rows, SYN + "; cgpa 0.0 where the profile hides it; preferred_formats INVENTED from resource_style")
    write_csv(seed / "evidence.csv", ["student_id", "kind", "skill_id", "course_code", "term", "score", "source"], evidence, SYN)

    # ---- expected/ (never loaded by the app) ----
    exp = out / "expected"
    exp.mkdir(parents=True, exist_ok=True)
    (exp / "students.yaml").write_text(
        "# Hidden half: what each student's sentence should lead to. The app must not read this directory.\n"
        + yaml.safe_dump({"students": expected}, sort_keys=False, allow_unicode=True), encoding="utf-8")
    gaps = known_gaps(stats, dangling, missing_topics, foreign_leaves)
    (exp / "known_gaps.yaml").write_text(yaml.safe_dump({"gaps": gaps}, sort_keys=False, allow_unicode=True), encoding="utf-8")
    adapt_freetext(exp)

    manifest = {
        "inputs": {
            "graph": json.loads((KG_BASE / "SOURCE.json").read_text()),
            "students": json.loads((STUDENTS_DIR / "SOURCE.json").read_text()),
            "alias_file": str(Path("experiments/prototype_1/data/real/course_alias.json")),
            "ordinance": "experiments/prototype_1/ordinance.py",
            "cards": "engine/data/cards.sample.json",
        },
        "counts": {"courses": len(course_rows), "skills": len(skill_rows), "leaf_skills": len(leaves),
                   "skill_prereqs": len(prereqs), "course_prereqs": len(course_prereq), "offerings": len(offering),
                   "goals": len(goal_rows), "goal_skills": len(goal_skill), "students": len(student_rows),
                   "evidence": len(evidence), "supported_goal_students": stats["supported"]},
        "dangling_goal_skills_dropped": dangling,
        "real": ["course codes, titles, semester, course type, ltpc", "skill tree, skill prerequisites", "goal-to-skill relevance (model-rated, proposed)",
                 "ordinance credit and contact-hour caps", "student transcripts, diagnostics, claims, goal type and horizon"],
        "derived": [f"credits = {STORE_SCALE} x graph credits, exact integers; cap {int(O.MAX_CREDITS_PER_SEM * STORE_SCALE)} (ordinance 8.4(b): {O.MAX_CREDITS_PER_SEM:g})", "weekly_hours = L+T+P", "format lab when P >= 3",
                    f"course prerequisites: >= {MIN_PREREQ_LINKS} leaf links, plus ordinance 8.4(a)", "goal weight = round(relevance*5)"],
        "invented": ["calendar dates", "timeslots and their assignment", "course difficulty (from semester)", "goal aliases",
                     "student preferred_formats (from resource_style)", "the sentence each student types", "DISRUPTOR_RULE mapping"],
        "not_in_data": ["course CGPA cut-offs", "milestones", "questions and resource text (kg/ has ids only)", "open electives"],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def known_gaps(stats: dict, dangling: dict, missing_topics: list[str], foreign: list[str]) -> list[dict]:
    return [
        {"id": "G1-code-guard", "where": "app/llm/parse.py:35 CODE_RE and app/pipeline.py CODE_TOKEN",
         "what": "both expect 3 digits; real codes are CSX21 (2 digits), so fake CSX99 passes and CSX21 is ignored"},
        {"id": "G2-unsupported-goals", "what": f"{60 - stats['supported']} of 60 students want a goal the graph lacks; expected status is clarify"},
        {"id": "G3-non-cse", "what": "non-CSE students see common first-year courses and electives only (catalogue is CSE)"},
        {"id": "G4-dangling-goal-skills", "what": f"goal skills dropped because they are not leaves of this graph: {dangling}"},
        {"id": "G4b-foreign-leaves", "what": f"{len(foreign)} leaf skills are owned by a course outside the CSE graph and were dropped", "items": foreign[:10]},
        {"id": "G5-no-cgpa", "what": f"{stats['no_cgpa']} students hide CGPA; stored as 0.0"},
        {"id": "G6-outside-graph", "what": f"{stats['courses_outside_graph']} completed courses are outside the graph and carry no evidence"},
        {"id": "G7-cards", "what": f"{len(missing_topics)} card topics are not in the graph", "items": missing_topics[:10]},
        {"id": "G9-not-exercised", "what": "replan, the model path, and the 34 free-text cases are not scored by smoke.py"},
        {"id": "G8-keyword-parser", "what": "keyword parser misses: 'nothing after 5pm', 'Fridays are off', 'baje', second course in a clause, not-X preferences"},
    ]


def adapt_freetext(exp: Path) -> None:
    """The 34-case adversarial draft, with goal ids mapped to this catalogue (expected only; student ids are the same)."""
    src = HERE / "freetext_cases.yaml"
    if not src.exists():
        return
    data = yaml.safe_load(src.read_text(encoding="utf-8"))
    ids = {"sde": "G-SDE", "ai_engineer": "G-MLE"}
    for c in data["cases"]:
        e = c.get("expect", {})
        if "goal_ids" in e:
            mapped = [ids[g] for g in e["goal_ids"] if g in ids]
            if len(mapped) != len(e["goal_ids"]) and not mapped:
                e["clarify"] = True
            e["goal_ids"] = sorted(mapped)
    (exp / "freetext_cases.yaml").write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE / "out")
    args = ap.parse_args()
    m = build(args.out)
    print(json.dumps(m["counts"], indent=1))


if __name__ == "__main__":
    main()
