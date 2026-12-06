"""Generate the 60 synthetic students and the 3 named ones (stream 2, T005).

Run:   python evals/students/generate.py
Check: python evals/students/check.py

The hidden truth is drawn first and every visible field is derived from it, so the
answer key always matches what the app sees. Visible files go to profiles/ and named/,
the answer key to hidden/. The app under test must never read hidden/.

Deterministic: same code, same output, byte for byte (seeded per student).
"""
from __future__ import annotations

import itertools
import math
import random
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SEED = 15_2026
BAR = 0.80  # hidden mastery at or above this means the card would be proven
CUTOFF_MINOR = 7.5  # assumed computing-minor cut-off, until stream 3's rules exist
CATALOGUE_REF = "origin/wbs/4.1-skill-graph@3e7320e kg/cs/{common,cse}/courses (aliases)"

CARDS = yaml.safe_load((HERE / "cards.yaml").read_text(encoding="utf-8"))
CARD_IDS = list(CARDS["cards"])
JOURNEYS = list(CARDS["journeys"])


def journey_cards(j: str) -> list[str]:
    return [c for c, d in CARDS["cards"].items() if j in d["journeys"]]


def core_cards(j: str) -> list[str]:
    return [c for c, d in CARDS["cards"].items() if d["journeys"].get(j) == "C"]


# Course aliases (never the institute's codes: 4.1 kg/SCHEMA.md), matched by title to tech-1's graph (CATALOGUE_REF).
# Known wrong, kept so the RNG stream doesn't move: CSX31, CSX35, CSX36 and CSX46 are DE in the graph, not core.
# evals/cohort/ reads the graph itself. Branches other than CSE have only the common first year.
COMMON_Y1 = {
    1: [("CSX02", "Foundations of Programming", 4.5), ("MAX01", "Calculus and Linear Algebra", 4),
        ("PHX01", "Physics", 5.5), ("EEX02", "Electrical Sciences", 4.5),
        ("HSX01", "English for Professionals", 2.5), ("CEX01", "Engineering Graphics", 2.5)],
    2: [("CSX03", "Data Structure", 4.5), ("MAX02", "Probability Theory and Ordinary Differential Equations", 4),
        ("CHX02", "Chemistry", 5.5), ("MEX03", "Mechanical Fabrication", 1.5),
        ("MEX04", "Engineering Mechanics", 4)],
}
CSE_CORE = {
    3: [("CSX06", "Algorithm", 4.5), ("CSX07", "Digital Logic and Computer Organization", 4.5),
        ("CSX08", "Artificial Intelligence Concepts", 3), ("CSX09", "Discrete Mathematics", 3),
        ("CSX10", "Optimization Techniques", 3)],
    4: [("CSX11", "Formal Language and Automata Theory", 3), ("CSX12", "Database and Warehousing", 4),
        ("CSX13", "Artificial Intelligence", 4.5), ("CSX14", "IT Workshop", 3),
        ("CSX16", "Computer Architecture", 4.5)],
    5: [("CSX19", "Operating System", 4.5), ("CSX20", "Computer Network", 4.5),
        ("CSX21", "Machine Learning", 4.5), ("CSX22", "Compiler", 4.5)],
    6: [("CSX25", "Cyber Security", 4), ("CSX26", "Deep Learning", 4.5),
        ("CSX27", "Internet of Things", 4.5), ("CSX31", "Software Engineering", 3)],
    7: [("CSX35", "Pattern Recognition", 3), ("CSX46", "Graph Theory", 3), ("CSX36", "Principles of Programming Languages", 3)],
}
# One DE per slot, slots by semester (tech-2). Only slots we've been told; a later course in a used slot is skipped.
DE_SLOT = {"CSX35": "DE-II", "CSX36": "DE-II"}
# Which cards a course grade tells us about (grade is derived from the hidden mastery of these).
COURSE_CARDS = {
    "CSX02": ["arrays"], "CSX03": ["arrays", "search_trees"], "CSX06": ["recursion", "graphs"],
    "CSX12": ["databases"], "CSX19": ["scheduling"], "CSX20": ["networks"],
    "MAX01": ["linear_algebra"], "MAX02": ["probability"], "CSX21": ["regression_classification", "evaluating_model"],
    "CSX31": ["code_review"], "CSX46": ["graphs"],
}

PROGRAMMES = {
    "cse": ("B.Tech Computer Science and Engineering", True),
    "mech": ("B.Tech Mechanical Engineering", True),
    "ee": ("B.Tech Electrical Engineering", False),
    "civil": ("B.Tech Civil Engineering", False),
    "chem": ("B.Tech Chemical Engineering", False),
    "ep": ("B.Tech Engineering Physics", False),
    "econ": ("BS Economics", False),
}

GOALS = {  # goal type -> (journey or None, one-line statement)
    "sde": ("sde", "A software engineering role at placements"),
    "ai_engineer": ("ai", "An AI or ML engineering role"),
    "product_role": ("founder", "An associate product manager role"),
    "startup": ("founder", "Build and launch my own venture"),
    "designer": ("designer", "A product or UX design role with a portfolio"),
    "finance_consulting": (None, "A finance or consulting role"),
    "civil_services": (None, "Clear the UPSC civil services exam"),
    "higher_studies": (None, "An MS or PhD after graduation"),
}

# Dimensions from I001 (ops/insights/2026-11-12-synthetic-profiles-plan.md). Pairwise coverage is measured over these.
DIMS = {
    "evidence": ["all_self_declared", "some_assessed", "cpi_not_given"],
    "budget": ["free_only", "small_paid", "no_limit"],
    "consistency": ["steady", "stop_start", "serial_restarter", "dormant"],
    "disruptor": ["none", "leadership_meetings", "exam_season", "heavy_class_hours"],
    "certainty": ["clear", "dual_with_fallback", "undecided"],
    "resource_style": ["text_first", "video_only", "maths_first", "code_first", "ai_generated_practice", "maths_plus_code"],
    "ai_use": ["none", "study_aid", "writes_assignments"],
    "motivation": ["intrinsic", "wants_rewards"],
    "goal": list(GOALS),
    "in_mvp": [True, False],
}

PRD_EDGES = ["backlog", "goal_changed", "interest_conflicts_evidence", "near_cutoff", "almost_no_time",
             "late_joiner", "no_elective_slots", "unreachable_goal", "tests_out_of_everything", "only_claims"]
I001_EDGES = ["dual_goal_fallback", "strong_skill_abandoned", "serial_restarter", "leadership_meetings",
              "missing_cpi", "tool_over_core", "ai_writes_assignments", "burnout_risk",
              "video_language_barrier", "mixed_resources", "unsupported_goal"]

LAPSE = {"steady": 0.05, "stop_start": 0.25, "serial_restarter": 0.45, "dormant": 0.6}
HOURS_PER_CARD = 20  # hours to take a card from zero to the bar at pace 1.0 (assumed)
WEEKS_PER_SEM = 20


def clip(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def fact(value, source, strength, as_of="2026-11-01"):
    return {"value": value, "source": source, "strength": strength, "as_of": as_of}


def level(m: float) -> str:
    return "beginner" if m < 0.35 else "intermediate" if m < 0.7 else "advanced"


def weeks_left(goal: str, semester: int) -> int:
    target_sem = {"civil_services": 9, "startup": 9, "designer": 8, "higher_studies": 7}.get(goal, 7)
    if semester < target_sem:
        return (target_sem - semester) * WEEKS_PER_SEM + 4
    return (9 - semester) * WEEKS_PER_SEM - 4  # placements under way: off-campus until graduation


# ---------------------------------------------------------------- hidden truth

def draw_hidden(rng: random.Random, spec: dict) -> dict:
    year, prog = spec["year"], spec["programme"]
    apt = {j: round(rng.uniform(0.2, 0.9), 2) for j in JOURNEYS}
    ability = rng.uniform(0.25, 0.95)  # general academic ability, drives CGPA
    exposure = {
        "tech": (0.15 + 0.25 * (year - 1)) if prog == "cse" else 0.12 + 0.05 * (year - 1),
        "systems": (0.25 * max(0, year - 2)) if prog == "cse" else 0.0,
        "maths": 0.2 + 0.1 * year,
        "ml": (0.2 * max(0, year - 2)) if prog == "cse" else 0.0,
        "build": 0.08 * year,
        "product": 0.05 * year,
        "business": 0.03 * year,
        "design": 0.05 * year,
    }
    dom_journey = {"tech": "sde", "systems": "sde", "build": "sde", "maths": "ai", "ml": "ai",
                   "product": "founder", "business": "founder", "design": "designer"}
    mastery = {}
    for c, d in CARDS["cards"].items():
        dom = d["domain"]
        mu = 0.05 + 0.45 * apt[dom_journey[dom]] * min(1, 0.4 + exposure[dom]) + 0.35 * exposure[dom]
        mastery[c] = round(clip(rng.gauss(mu, 0.1), 0.0, 0.97), 2)
    consistency = spec["dims"]["consistency"]
    stated = spec.get("stated_hours", rng.choice([3, 5, 6, 8, 10, 12]))
    real_ratio = 0.5 if spec["dims"]["disruptor"] == "leadership_meetings" else rng.uniform(0.65, 1.0)
    return {
        "aptitude": apt,
        "general_ability": round(ability, 2),
        "mastery": mastery,
        "pace": round(rng.uniform(0.7, 1.4), 2),
        "stated_hours": stated,
        "real_hours": round(stated * real_ratio, 1),
        "weekly_lapse_prob": LAPSE[consistency],
        "claim_bias": rng.choice([-0.2, 0.0, 0.0, 0.25]),
        "takes_checks_prob": round(rng.uniform(0.55, 0.9), 2),
    }


def weeks_needed(h: dict, journey: str) -> float:
    gap = sum(max(0.0, BAR - h["mastery"][c]) / BAR for c in core_cards(journey))
    effective = h["real_hours"] * (1 - h["weekly_lapse_prob"])
    return round(gap * HOURS_PER_CARD / h["pace"] / max(effective, 0.1), 1)


# ---------------------------------------------------------------- edge cases (hidden side)

def apply_edges_hidden(rng, spec, h):
    e = set(spec["edges"])
    journey = GOALS[spec["dims"]["goal"]][0]
    if "interest_conflicts_evidence" in e and journey:
        others = [j for j in JOURNEYS if j != journey]
        best = spec.get("best_journey") or rng.choice(others)
        h["aptitude"][journey] = round(rng.uniform(0.15, 0.35), 2)
        h["aptitude"][best] = round(rng.uniform(0.75, 0.92), 2)
        for c in journey_cards(best):
            if c not in journey_cards(journey):
                h["mastery"][c] = round(max(h["mastery"][c], rng.uniform(0.55, 0.8)), 2)
        for c in journey_cards(journey):
            h["mastery"][c] = round(min(h["mastery"][c], rng.uniform(0.1, 0.4)), 2)
    if "tests_out_of_everything" in e and journey:
        for c in journey_cards(journey):
            h["mastery"][c] = round(rng.uniform(0.85, 0.97), 2)
        h["aptitude"][journey] = round(rng.uniform(0.85, 0.95), 2)
    if "almost_no_time" in e:
        h["stated_hours"] = rng.choice([1, 2])
        h["real_hours"] = min(h["real_hours"], h["stated_hours"])
    if "burnout_risk" in e:
        h["stated_hours"] = min(h["stated_hours"], rng.choice([3, 4]))
        h["real_hours"] = min(h["real_hours"], h["stated_hours"] * 0.7)
    if "serial_restarter" in e:
        h["weekly_lapse_prob"] = LAPSE["serial_restarter"]
    if "unreachable_goal" in e and journey:
        for c in core_cards(journey):
            h["mastery"][c] = round(min(h["mastery"][c], 0.2), 2)
        h["real_hours"] = min(h["real_hours"], 2.5)
        h["pace"] = min(h["pace"], 0.9)
        h["stated_hours"] = max(h["stated_hours"], 4)
    if "strong_skill_abandoned" in e:
        c = spec.setdefault("abandoned_card", rng.choice(["arrays", "recursion", "linear_algebra", "probability"]))
        h["mastery"][c] = round(rng.uniform(0.3, 0.45), 2)
    if "only_claims" in e:
        h["takes_checks_prob"] = round(rng.uniform(0.05, 0.15), 2)
    for c, v in spec.get("mastery_pin", {}).items():  # named students: facts fixed by students.md
        h["mastery"][c] = v
    for j, v in spec.get("aptitude_pin", {}).items():  # named students: which journey they really learn fastest
        h["aptitude"][j] = v
    if "claim_bias_pin" in spec:  # named students: a deliberate over- or under-claimer
        h["claim_bias"] = spec["claim_bias_pin"]
    if spec["dims"]["disruptor"] == "leadership_meetings":  # meetings take half the stated hours, after other caps
        h["real_hours"] = h["stated_hours"] * 0.5
    h["real_hours"] = round(h["real_hours"], 1)


# ---------------------------------------------------------------- visible profile

def grade_point(rng, h, code, cgpa_target):
    cards = COURSE_CARDS.get(code)
    if cards:
        m = sum(h["mastery"][c] for c in cards) / len(cards)
        gp = 4 + 6 * m + rng.gauss(0, 0.6)
    else:
        gp = cgpa_target + rng.gauss(0, 0.7)
    return int(round(clip(gp, 4, 10)))


def semester_end(current, s):
    """Approximate end date of semester s, counted back from the current one (Nov 2026)."""
    months = (current - s) * 6 - 1
    y, m = divmod(2026 * 12 + 10 - months, 12)
    return f"{y}-{m + 1:02d}-15"


def cgpa_of(courses):
    return round(sum(c["grade_point"] * c["credits"] for c in courses) / sum(c["credits"] for c in courses), 2)


def fit_cgpa(rng, courses, target):
    """Nudge passing grades one point at a time until the credit-weighted mean equals target."""
    if target is None:
        return cgpa_of(courses)
    passing = [c for c in courses if c["grade_point"] > 0]
    # prefer moving grades that don't encode a card; fall back to all passing grades
    for pool in ([c for c in passing if c["code"] not in COURSE_CARDS], passing):
        best = [c["grade_point"] for c in passing]
        for _ in range(300):
            now = cgpa_of(courses)
            if abs(now - target) < 0.005:
                return now
            moves = [(abs(cgpa_of_with(courses, c, s) - target), i, s)
                     for i, c in enumerate(pool) for s in (1, -1) if 4 <= c["grade_point"] + s <= 10]
            if not moves:
                break
            gain, i, s = min(moves)
            if gain >= abs(now - target):  # stuck: random kick
                i, s = rng.randrange(len(pool)), rng.choice((1, -1))
                if not 4 <= pool[i]["grade_point"] + s <= 10:
                    continue
            pool[i]["grade_point"] += s
            if abs(cgpa_of(courses) - target) < abs(cgpa_of_grades(passing, best, courses) - target):
                best = [c["grade_point"] for c in passing]
        for c, g in zip(passing, best):
            c["grade_point"] = g
        if abs(cgpa_of(courses) - target) < 0.005:
            break
    return cgpa_of(courses)


def cgpa_of_with(courses, course, step):
    course["grade_point"] += step
    v = cgpa_of(courses)
    course["grade_point"] -= step
    return v


def cgpa_of_grades(passing, grades, courses):
    keep = [c["grade_point"] for c in passing]
    for c, g in zip(passing, grades):
        c["grade_point"] = g
    v = cgpa_of(courses)
    for c, g in zip(passing, keep):
        c["grade_point"] = g
    return v


def build_visible(rng, sid, spec, h):
    d, e = spec["dims"], set(spec["edges"])
    prog = spec["programme"]
    year, sem = spec["year"], spec["semester"]
    journey, statement = GOALS[d["goal"]]
    pname, in_mvp = PROGRAMMES[prog]

    # courses completed, from the real catalogue
    courses, done_sems, slots_used = [], range(1, sem), set()
    cgpa_target = 5 + 4.6 * h["general_ability"]
    for s in done_sems:
        table = COMMON_Y1.get(s) or (CSE_CORE.get(s, []) if prog == "cse" else [])
        for code, title, cr in table:
            gp = grade_point(rng, h, code, cgpa_target)  # drawn even when skipped, so the RNG stream doesn't move
            slot = DE_SLOT.get(code)
            if slot in slots_used:
                continue
            if slot:
                slots_used.add(slot)
            courses.append({"code": code, "title": title, "credits": cr, "semester": s,
                            "grade_point": gp, "source": "transcript", "strength": "strong",
                            "as_of": semester_end(sem, s)})
    branch_courses_outside_kb = sum(1 for s in done_sems if s >= 3) * 5 if prog != "cse" else 0

    backlogs = []
    if "backlog" in e and courses:
        pick = rng.choice([c for c in courses if c["semester"] >= 2] or courses)
        pick["grade_point"] = 0
        pick["result"] = "fail"
        backlogs.append(pick["code"])
    if "tool_over_core" in e and courses and not backlogs:
        pick = rng.choice(courses)
        pick["grade_point"] = 4

    target = spec.get("cgpa")
    if target is None and "near_cutoff" in e:
        target = round(rng.uniform(CUTOFF_MINOR - 0.25, CUTOFF_MINOR - 0.08), 2)
    cgpa = fit_cgpa(rng, courses, target) if courses else None
    cpi_hidden = d["evidence"] == "cpi_not_given" or "missing_cpi" in e
    late = "late_joiner" in e
    if late:
        spec["_withheld"] = {"reason": "late joiner: transcript not yet shared",
                             "courses_completed": [dict(x) for x in courses], "cgpa": cgpa}
        courses, backlogs = [], []
        cgpa = spec.get("cgpa", round(5 + 4.6 * h["general_ability"], 1))
    if cpi_hidden:  # not disclosed: no grades either, so nothing can be computed back
        spec["_withheld"] = {"reason": "CPI not disclosed",
                             "courses_completed": [dict(x) for x in courses], "cgpa": cgpa}
        for c in courses:
            c.update(grade_point=None, source="self_declared", strength="weak")
            c.pop("result", None)

    if cgpa is None:
        cgpa_fact = fact(None, "none", "none") | {"reason": "no grades yet" if sem == 1 else "not shared"}
    elif cpi_hidden:
        cgpa_fact = fact(None, "none", "none") | {"reason": "not disclosed"}
    elif late:
        cgpa_fact = fact(cgpa, "self_declared", "weak")
    else:
        cgpa_fact = fact(cgpa, "transcript", "strong")

    # claims: hidden mastery + the student's bias + noise
    claim_pool = journey_cards(journey) if journey else rng.sample(CARD_IDS, 8)
    n_claims = rng.randint(3, 6)
    claim_cards = rng.sample(claim_pool, min(n_claims, len(claim_pool)))
    if "tool_over_core" in e:
        tool = rng.choice(["design_tool", "deployed_project", "trained_model"])
        h["mastery"][tool] = round(max(h["mastery"][tool], 0.82), 2)
        claim_cards = [tool] + [c for c in claim_cards if c != tool]
        spec["tool_card"] = tool
    claims = []
    if spec.get("claims_pin"):
        claim_cards = []
        claims = [{"card": c, "level": lv, "source": "self_declared", "strength": "weak", "as_of": "2026-11-01"}
                  for c, lv in spec["claims_pin"]]
    for c in claim_cards:
        lv = level(clip(h["mastery"][c] + h["claim_bias"] + rng.gauss(0, 0.08)))
        if c == spec.get("tool_card"):
            lv = "advanced"
        lv = spec.get("claim_level_pin", {}).get(c, lv)  # after the draw, so the rng stream doesn't shift
        claims.append({"card": c, "level": lv, "source": "self_declared", "strength": "weak", "as_of": "2026-11-01"})

    # assessed diagnostic: hidden mastery + small noise
    diagnostic = []
    assessed_ok = d["evidence"] == "some_assessed" and "only_claims" not in e
    if assessed_ok:
        pool = journey_cards(journey) if journey else CARD_IDS
        for c in rng.sample(pool, min(rng.randint(2, 4), len(pool))):
            score = int(round(100 * clip(h["mastery"][c] + rng.gauss(0, 0.05))))
            diagnostic.append({"card": c, "score_pct": score, "source": "diagnostic", "strength": "strong",
                               "as_of": "2026-11-01"})
    if "strong_skill_abandoned" in e:
        c = spec["abandoned_card"]
        diagnostic = [x for x in diagnostic if x["card"] != c]
        diagnostic.append({"card": c, "score_pct": rng.randint(80, 92), "source": "diagnostic",
                           "strength": "strong", "as_of": "2025-03-15"})

    # interests: the stated pull. For interest_conflicts_evidence it's the goal journey, not the best one.
    interest_j = journey or rng.choice(JOURNEYS)
    interests = [fact(f"{CARDS['journeys'][interest_j]['name']} work", "self_declared", "weak")]

    # goal
    fallback = None
    if d["certainty"] == "dual_with_fallback" or "dual_goal_fallback" in e:
        fb = rng.choice([g for g in GOALS if g != d["goal"]])
        fb = spec.get("fallback_pin", fb)
        fallback = {"type": fb, "journey": GOALS[fb][0]}
        if spec.get("fallback_status"):
            fallback["status"] = spec["fallback_status"]
    history = []
    if "goal_changed" in e:
        prev = rng.choice([g for g in GOALS if g != d["goal"]])
        history.append({"type": prev, "journey": GOALS[prev][0], "until": "2026-08-01", "source": "self_declared",
                        "strength": "weak", "as_of": "2026-08-01"})
    exploring = [{"type": g, "journey": GOALS[g][0], "status": "exploring"} for g in spec.get("exploring_pin", [])]
    goal = {
        "type": d["goal"], "journey": journey, "statement": statement,
        "certainty": "dual_with_fallback" if fallback else d["certainty"],
        "fallback": fallback, "history": history,
        "weeks_to_target": weeks_left(d["goal"], sem),
        "supported": journey is not None,
        "source": "self_declared", "strength": "weak", "as_of": "2026-11-01",
    }
    if exploring:  # students.md 6.3: more than one journey on trial at once
        goal["also_exploring"] = exploring

    slots = 0 if "no_elective_slots" in e else max(0, 4 - year + rng.choice([0, 0, 1]))
    slots = spec.get("slots", slots)
    constraints = {
        "hours_per_week": fact(h["stated_hours"], "self_declared", "weak"),
        "open_elective_slots_left": fact(slots, "assumed", "medium") | {"replace_with": "stream 3 rules"},
        "credit_headroom_next_sem": fact(spec.get("headroom", rng.choice([3, 4, 6, 8])), "assumed", "medium") | {"replace_with": "stream 3 rules"},
        "budget": fact(d["budget"], "self_declared", "weak"),
        "schedule_disruptor": fact(d["disruptor"], "self_declared", "weak"),
        "class_load": fact("heavy" if ("burnout_risk" in e or d["disruptor"] == "heavy_class_hours") else "normal",
                           "self_declared", "weak"),
    }
    if spec.get("cgpa_floor"):  # students.md 6.2: wants to keep CGPA above a floor
        constraints["cgpa_floor"] = fact(spec["cgpa_floor"], "self_declared", "weak")
    if "near_cutoff" in e or (prog != "cse" and journey in ("sde", "ai")):
        constraints["eligibility"] = [{"what": "computing minor", "min_cgpa": CUTOFF_MINOR, "source": "assumed",
                                       "strength": "medium", "as_of": "2026-11-01",
                                       "replace_with": "stream 3 rules"}]
    if rng.random() < 0.25 and journey in ("sde", "ai"):
        constraints["not_same_semester"] = [["recursion", "graphs"]]

    preferences = {
        "resource_style": fact(d["resource_style"], "self_declared", "weak"),
        "ai_use": fact(d["ai_use"], "self_declared", "weak"),
        "motivation": fact(d["motivation"], "self_declared", "weak"),
        "step_length": fact("short" if d["consistency"] != "steady" else rng.choice(["short", "long"]),
                            "self_declared", "weak"),
        "video_language_barrier": fact("video_language_barrier" in e, "self_declared", "weak"),
    }

    return {
        "id": sid,
        "synthetic": True,
        "programme": {"name": pname, "branch": prog, "in_mvp": in_mvp},
        "year": year,
        "semester": sem,
        "onboarded_in_semester": sem,
        "transcript_shared": not late,
        "cgpa": cgpa_fact,
        "courses_completed": courses,
        "courses_outside_kb": branch_courses_outside_kb,
        "backlogs": backlogs,
        "goal": goal,
        "interests": interests,
        "skill_claims": claims,
        "diagnostic": diagnostic,
        "consistency": fact(d["consistency"], "self_declared", "weak"),
        "constraints": constraints,
        "preferences": preferences,
        "catalogue_ref": CATALOGUE_REF,
    }


# ---------------------------------------------------------------- specs

def base_dims(rng, **over):
    d = {k: rng.choice(v) for k, v in DIMS.items()}
    d.update(over)
    return d


def year_sem(rng, year=None):
    year = year or rng.randint(1, 4)
    return year, 2 * year - rng.choice([0, 1])


def programme_for(rng, d):
    if d["in_mvp"]:
        return rng.choice(["cse", "cse", "mech"])
    return rng.choice(["ee", "civil", "chem", "ep", "econ"])


def make_spec(rng, group, dims, edges=(), year=None, **extra):
    y, s = year_sem(rng, year)
    if set(edges) & {"backlog", "near_cutoff", "tool_over_core"} and dims["evidence"] == "cpi_not_given":
        dims["evidence"] = "some_assessed"  # these cases need visible grades
    spec = {"group": group, "dims": dims, "edges": list(edges), "year": y, "semester": s}
    spec["programme"] = extra.pop("programme", None) or programme_for(rng, dims)
    spec["dims"]["in_mvp"] = PROGRAMMES[spec["programme"]][1]
    spec.update(extra)
    return spec


def anchor_specs(rng):
    """One per interview persona. Only the traits I001 ties to each P-ID are fixed; the rest is generated."""
    traits = {  # from I001's "Seen in" column, nothing else
        "P001": {"budget": "not_no_limit", "consistency": "not_steady", "disruptor": "not_none", "certainty": "not_clear"},
        "P002": {"edges": ["interest_conflicts_evidence"]},
        "P003": {"disruptor": "not_none"},
        "P004": {"budget": "not_no_limit", "consistency": "not_steady"},
        "P005": {"evidence": "cpi_not_given", "consistency": "not_steady", "certainty": "not_clear"},
        "P006": {},
        "P007": {"evidence": "cpi_not_given", "consistency": "not_steady", "disruptor": "not_none",
                 "motivation": "wants_rewards"},
        "P008": {"evidence": "cpi_not_given", "budget": "not_no_limit", "certainty": "not_clear"},
        "P009": {"evidence": "cpi_not_given", "consistency": "not_steady"},
    }
    mix = ["sde", "ai_engineer", "sde", "ai_engineer", "finance_consulting", "finance_consulting",
           "finance_consulting", "civil_services", "civil_services"]
    rng.shuffle(mix)
    if mix[1] not in ("sde", "ai_engineer"):  # P002 is the interest-vs-evidence case, so needs a journey
        k = next(i for i, g in enumerate(mix) if g in ("sde", "ai_engineer"))
        mix[1], mix[k] = mix[k], mix[1]
    specs = []
    for (pid, t), goal in zip(traits.items(), mix):
        d = base_dims(rng, evidence="all_self_declared")  # I001: all 9 are self-declared
        for k, v in t.items():
            if k == "edges":
                continue
            if v.startswith("not_"):
                d[k] = rng.choice([x for x in DIMS[k] if x != v[4:]])
            else:
                d[k] = v
        d["goal"] = goal  # I001 gives the totals; which goal goes to which P-ID is generated, so review it
        edges = list(t.get("edges", []))
        specs.append(make_spec(rng, "anchor", d, edges, year=rng.randint(2, 4), derived_from=pid,
                               needs_review="tech-pm: check against the persona file outside the repo",
                               interview_traits=sorted(k for k in t)))
    return specs


EDGE_SPECS = [  # (edges, dim overrides, extra)
    (["backlog"], {"goal": "sde"}, {"year": 2}),
    (["backlog", "burnout_risk"], {"goal": "ai_engineer", "budget": "free_only"}, {"year": 3}),
    (["goal_changed"], {"goal": "product_role"}, {"year": 3}),
    (["goal_changed", "dual_goal_fallback"], {"goal": "designer"}, {"year": 2}),
    (["interest_conflicts_evidence"], {"goal": "ai_engineer"}, {"year": 3}),
    (["near_cutoff"], {"goal": "sde", "evidence": "some_assessed"}, {"year": 2, "programme": "mech",
                                                                      "appendix_a": "switch_to_software"}),
    (["near_cutoff", "mixed_resources"], {"goal": "ai_engineer", "resource_style": "maths_plus_code"},
     {"year": 2, "programme": "chem", "appendix_a": "switch_to_software"}),
    (["almost_no_time"], {"goal": "sde"}, {"year": 4}),
    (["almost_no_time", "leadership_meetings"], {"goal": "product_role", "disruptor": "leadership_meetings"}, {"year": 3}),
    (["late_joiner"], {"goal": "startup", "evidence": "all_self_declared"}, {"year": 3, "appendix_a": "startup"}),
    (["late_joiner"], {"goal": "sde", "evidence": "all_self_declared"}, {"year": 4}),
    (["no_elective_slots"], {"goal": "designer"}, {"year": 4}),
    (["no_elective_slots", "video_language_barrier"], {"goal": "sde", "resource_style": "video_only"}, {"year": 4}),
    (["unreachable_goal"], {"goal": "sde", "consistency": "stop_start"}, {"year": 4}),
    (["unreachable_goal"], {"goal": "ai_engineer"}, {"year": 4, "programme": "ee", "appendix_a": "switch_to_software"}),
    (["tests_out_of_everything"], {"goal": "sde", "evidence": "some_assessed"}, {"year": 4, "programme": "cse"}),
    (["tests_out_of_everything"], {"goal": "ai_engineer", "evidence": "some_assessed"}, {"year": 3, "programme": "cse"}),
    (["only_claims"], {"goal": "designer", "evidence": "all_self_declared"}, {"year": 1}),
    (["only_claims", "ai_writes_assignments"], {"goal": "sde", "evidence": "all_self_declared",
                                                 "ai_use": "writes_assignments"}, {"year": 2}),
    (["strong_skill_abandoned", "serial_restarter"], {"goal": "ai_engineer", "evidence": "some_assessed",
                                                      "consistency": "serial_restarter"}, {"year": 3}),
    (["tool_over_core"], {"goal": "designer", "evidence": "some_assessed"}, {"year": 3}),
    (["unsupported_goal", "missing_cpi"], {"goal": "finance_consulting", "evidence": "cpi_not_given"}, {"year": 3}),
    (["unsupported_goal"], {"goal": "civil_services"}, {"year": 2, "appendix_a": "civil_services"}),
]

GAP_SPECS = [
    ({"goal": "higher_studies"}, {"year": 2, "appendix_a": "higher_studies"}),
    ({"goal": "higher_studies", "evidence": "some_assessed"}, {"year": 3, "appendix_a": "higher_studies"}),
    ({"goal": "higher_studies", "certainty": "dual_with_fallback"}, {"year": 4, "appendix_a": "higher_studies"}),
    ({"goal": "startup"}, {"year": 1, "appendix_a": "startup"}),
    ({"goal": "startup", "budget": "free_only"}, {"year": 2, "appendix_a": "startup"}),
    ({"goal": "startup", "disruptor": "leadership_meetings"}, {"year": 4, "appendix_a": "startup"}),
]

# PRD edge cases layered on coverage students so each PRD case appears at least twice overall.
COVERAGE_OVERLAYS = ["backlog", "goal_changed", "interest_conflicts_evidence", "near_cutoff", "almost_no_time",
                     "no_elective_slots", "only_claims"]


def pairs_of(d):
    keys = sorted(DIMS)
    return {(a, d[a], b, d[b]) for a, b in itertools.combinations(keys, 2)}


def coverage_specs(rng, existing_dims, n):
    seen = set().union(*(pairs_of(d) for d in existing_dims)) if existing_dims else set()
    specs = []
    for i in range(n):
        best, best_gain = None, -1
        for _ in range(400):
            cand = base_dims(rng)
            gain = len(pairs_of(cand) - seen)
            if gain > best_gain:
                best, best_gain = cand, gain
        seen |= pairs_of(best)
        edges = []
        if i < len(COVERAGE_OVERLAYS):
            ov = COVERAGE_OVERLAYS[i]
            if ov == "only_claims":
                best["evidence"] = "all_self_declared"
            if ov == "near_cutoff" and best["evidence"] == "cpi_not_given":
                best["evidence"] = "some_assessed"
            edges = [ov]
        year = 2 if edges and edges[0] in ("backlog", "near_cutoff") else None
        if edges and edges[0] == "no_elective_slots":
            year = 4
        extra = {}
        if edges and edges[0] in ("interest_conflicts_evidence",) and GOALS[best["goal"]][0] is None:
            best["goal"] = "sde"
        if edges and edges[0] == "near_cutoff" and best["in_mvp"] is False:
            extra["appendix_a"] = "switch_to_software" if GOALS[best["goal"]][0] in ("sde", "ai") else None
        specs.append(make_spec(rng, "coverage", best, edges, year=year, **extra))
    return specs


NAMED_OVERCLAIM = {"N02": ("framing_a_problem", "picking_a_segment", "getting_users", "customer_interviews",
                           "mock_investor_round")}


def named_specs():
    """The 3 students in docs/product/students.md. Fixed by the PRD, not generated."""
    return [
        ("N01", "students.md 6.1 (the switcher)", {
            "group": "named", "programme": "mech", "year": 2, "semester": 3, "edges": ["near_cutoff"],
            "appendix_a": "switch_to_software", "stated_hours": 8, "cgpa": 7.4, "slots": 2, "headroom": 6,
            "claims_pin": [("arrays", "intermediate"), ("recursion", "intermediate")],
            "fallback_pin": "ai_engineer", "fallback_status": "exploring",  # students.md 6.1: AI engineer (exploring)
            "mastery_pin": {"arrays": 0.84, "recursion": 0.28},
            "dims": {"evidence": "all_self_declared", "budget": "free_only", "consistency": "steady", "disruptor": "none",
                     "certainty": "dual_with_fallback", "resource_style": "code_first", "ai_use": "study_aid",
                     "motivation": "intrinsic", "goal": "sde", "in_mvp": True}}),
        ("N02", "students.md 6.2 (the builder)", {
            "group": "named", "programme": "cse", "year": 3, "semester": 5,
            "edges": ["late_joiner", "leadership_meetings"], "appendix_a": "startup", "stated_hours": 8, "cgpa": 8.1,
            "mastery_pin": {**{c: 0.88 for c in ("arrays", "recursion", "search_trees", "graphs", "scheduling",
                                                 "databases", "networks", "code_review", "timed_sets")},
                            **{c: 0.15 for c in ("framing_a_problem", "customer_interviews", "picking_a_segment",
                                                 "unit_economics", "getting_users", "pitching",
                                                 "mock_investor_round")}},
            # Deliberate overclaim (tech-pm, 2026-11-13): real mastery 0.15 on Customers and Business cards, yet he
            # claims intermediate on all five he names, so the app must test those claims, not trust them.
            "claim_bias_pin": 0.25, "claim_level_pin": {c: "intermediate" for c in NAMED_OVERCLAIM["N02"]},
            # students.md 6.2: committed founder who keeps CGPA above 8; the answer key names founder his best journey (labels only, the sim ignores aptitude)
            "cgpa_floor": 8.0, "aptitude_pin": {"founder": 0.75, "designer": 0.4},
            "dims": {"evidence": "all_self_declared", "budget": "small_paid", "consistency": "steady",
                     "disruptor": "leadership_meetings", "certainty": "clear", "resource_style": "text_first",
                     "ai_use": "study_aid", "motivation": "intrinsic", "goal": "startup", "in_mvp": True}}),
        ("N03", "students.md 6.3 (the explorer)", {
            "group": "named", "programme": "cse", "year": 1, "semester": 2,
            "edges": ["interest_conflicts_evidence"], "stated_hours": 6, "cgpa": 8.4, "slots": 3,
            # students.md 6.3: Software and Product on trial beside Designer; slots counts the whole degree, so not 0
            "exploring_pin": ["sde", "product_role"],
            "mastery_pin": {"arrays": 0.55, "recursion": 0.5},
            "best_journey": "sde",
            "dims": {"evidence": "all_self_declared", "budget": "free_only", "consistency": "stop_start",
                     "disruptor": "exam_season", "certainty": "undecided", "resource_style": "video_only",
                     "ai_use": "study_aid", "motivation": "intrinsic", "goal": "designer", "in_mvp": True}}),
    ]


# ---------------------------------------------------------------- the walk-through students (FUNDA_DEMO_STUDENTS)

DEMO_AS_OF = "2026-10-01"  # on or before the demo date (FUNDA_DEMO_DATE, 21 Oct 2026)


def dated_by(obj, latest=DEMO_AS_OF):
    """Every as_of in a profile on or before `latest`."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "as_of" and isinstance(v, str) and v > latest:
                obj[k] = latest
            else:
                dated_by(v, latest)
    elif isinstance(obj, list):
        for v in obj:
            dated_by(v, latest)
    return obj


def spi(rows):
    return sum(r["grade_point"] * r["credits"] for r in rows) / sum(r["credits"] for r in rows)


def add_terms(vis, terms, current):
    """Graded rows for past semesters the profile has none for (terms: {semester: [(code, title, credits)]}), stored
    like the other transcript rows. Each semester's SPI moves at most 0.5 from the one before, and the credit-weighted
    mean stays on the stated CGPA."""
    rows = vis["courses_completed"]
    graded = [r for r in rows if r.get("grade_point") is not None]
    last = max(r["semester"] for r in graded)
    prev = spi([r for r in graded if r["semester"] == last])
    total = sum(r["credits"] for r in graded) + sum(cr for t in terms.values() for _, _, cr in t)
    for s in sorted(terms):
        courses = terms[s]
        later = sum(cr for k, t in terms.items() if k >= s for _, _, cr in t)
        need = (vis["cgpa"]["value"] * total - sum(r["grade_point"] * r["credits"] for r in graded)) / later
        target = min(prev + 0.5, max(prev - 0.5, need))
        base, credits = int(target), sum(cr for _, _, cr in courses)
        best = min(range(1 << len(courses)), key=lambda m: (
            abs(sum((base + (m >> i & 1)) * cr for i, (_, _, cr) in enumerate(courses)) / credits - target),
            bin(m).count("1"), m))
        new = [{"code": code, "title": title, "credits": cr, "semester": s, "grade_point": base + (best >> i & 1),
                "source": "transcript", "strength": "strong", "as_of": semester_end(current, s)}
               for i, (code, title, cr) in enumerate(courses)]
        rows.extend(new)
        graded.extend(new)
        prev = spi(new)


# The onboarding diagnostic each walk-through student took (card, score_pct), stored like every other diagnostic.
DEMO_DIAGNOSTIC = {
    "N01": [("arrays", 80), ("recursion", 41), ("timed_sets", 38)],
    "S037": [("framing_a_problem", 78), ("getting_users", 32), ("prioritising", 34)],
}
# The answer key agrees with that diagnostic (check.py: a diagnostic sits within 0.2 of the hidden mastery).
DEMO_MASTERY = {"S037": {"framing_a_problem": 0.8}}


def pin_demo(sid, vis, hid):
    """A walk-through student: their onboarding diagnostic, and every date on or before the demo date."""
    hid["mastery"].update(DEMO_MASTERY.get(sid, {}))
    if sid in DEMO_DIAGNOSTIC:
        vis["diagnostic"] = [{"card": card, "score_pct": pct, "source": "diagnostic", "strength": "strong",
                              "as_of": DEMO_AS_OF} for card, pct in DEMO_DIAGNOSTIC[sid]]
    dated_by(vis)


# ---------------------------------------------------------------- main

def build(sid, spec, rng):
    if "serial_restarter" in spec["edges"]:
        spec["dims"]["consistency"] = "serial_restarter"
    h = draw_hidden(rng, spec)
    apply_edges_hidden(rng, spec, h)
    vis = build_visible(rng, sid, spec, h)
    j = GOALS[spec["dims"]["goal"]][0]
    hidden = {
        "id": sid,
        "synthetic": True,
        "read_by": "eval harness only; the app under test must never read this file",
        "meta": {
            "group": spec["group"],
            "derived_from": spec.get("derived_from"),
            "needs_review": spec.get("needs_review"),
            "edge_cases": [{"case": c, "source": "PRD scope.md:34" if c in PRD_EDGES else "I001"} for c in spec["edges"]],
            "appendix_a_persona": spec.get("appendix_a"),
        },
        "bar": BAR,
        "aptitude": h["aptitude"],
        "best_journey": max(h["aptitude"], key=h["aptitude"].get),
        "general_ability": h["general_ability"],
        "mastery": h["mastery"],
        "pace": h["pace"],
        "real_hours_per_week": h["real_hours"],
        "weekly_lapse_prob": h["weekly_lapse_prob"],
        "claim_bias": h["claim_bias"],
        "takes_checks_prob": h["takes_checks_prob"],
        "withheld": spec.pop("_withheld", None),  # what the student hasn't shared yet; hand it back when the app asks
        "goal_weeks_needed": weeks_needed(h, j) if j else None,
        "goal_reachable": (weeks_needed(h, j) <= vis["goal"]["weeks_to_target"]) if j else None,
        "sim": sim_params(sid, spec, h),  # read by evals/sim; see evals/sim/README.md
    }
    return vis, hidden


def sim_params(sid, spec, h):
    """Behaviour the simulator plays out. Own random stream, so adding it moved no other value."""
    r = random.Random(f"{SEED}-{sid}-sim")
    lapse = h["weekly_lapse_prob"]
    weak = sorted(c for c, m in h["mastery"].items() if 0.15 <= m <= 0.6)
    return {
        "half_life_days": round(r.uniform(10, 45) * (0.7 if lapse >= 0.4 else 1.0), 1),
        "retained_floor": round(r.uniform(0.3, 0.6), 2),  # share of mastery that never decays
        "learning_rate": round(r.uniform(0.02, 0.06) * h["pace"], 3),  # ~20-40 questions to close a gap
        "hint_propensity": round(r.uniform(0.2, 0.7) if spec["dims"]["consistency"] != "steady" else r.uniform(0.1, 0.4), 2),
        "misconceptions": {c: r.randint(2, 4) for c in r.sample(weak, min(len(weak), r.randint(0, 2)))},
    }


def dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "# SYNTHETIC: generated by evals/students/generate.py, not a real student\n"
    text += yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=120)
    path.write_text(text, encoding="utf-8", newline="\n")


def main():
    rng = random.Random(SEED)
    specs = anchor_specs(rng)
    for edges, over, extra in EDGE_SPECS:
        specs.append(make_spec(rng, "edge", base_dims(rng, **over), edges, **dict(extra)))
    for over, extra in GAP_SPECS:
        specs.append(make_spec(rng, "interview_gap", base_dims(rng, **over), [], **dict(extra)))
    specs += coverage_specs(rng, [s["dims"] for s in specs], 60 - len(specs))
    assert len(specs) == 60, len(specs)

    for sub in ("profiles", "hidden", "named"):
        for f in (HERE / sub).glob("*.yaml"):
            if f.name != "distress_chat.yaml":  # hand-kept T185 gold, not generated (coverage.py DISTRESS_GOLD)
                f.unlink()

    for i, spec in enumerate(specs, 1):
        sid = f"S{i:03d}"
        vis, hid = build(sid, spec, random.Random(f"{SEED}-{sid}"))
        if sid in DEMO_DIAGNOSTIC:
            pin_demo(sid, vis, hid)
        dump(HERE / "profiles" / f"{sid}.yaml", vis)
        dump(HERE / "hidden" / f"{sid}.yaml", hid)

    for sid, ref, spec in named_specs():
        spec["derived_from"] = ref
        vis, hid = build(sid, spec, random.Random(f"{SEED}-{sid}"))
        if sid in DEMO_DIAGNOSTIC:
            pin_demo(sid, vis, hid)
        dump(HERE / "named" / f"{sid}.yaml", vis)
        dump(HERE / "hidden" / f"{sid}.yaml", hid)
    print("wrote 60 profiles + 3 named, with hidden answer keys")


if __name__ == "__main__":
    main()
