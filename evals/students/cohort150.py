"""Cohort 150: the 57 new dev students and the 30 held-out ones (PRD v2 `02` §2.6, T037 step 1).

Run:   python evals/students/cohort150.py              # dev students -> cohort150/{profiles,named,hidden}
       python evals/students/cohort150.py --heldout    # 30 held-out -> cohort150/.heldout/ (git-ignored)
Check: python evals/students/check_cohort150.py

The 63 v1 students (S001-S060, N01-N03) are frozen for T010 and stay where they are. Together with these 57 they
make the 120 dev students; the 30 held-out come from a second seed with opaque ids and are never tuned on.

Reuses generate.py's builder (truth first, every visible field derived from it), with three additions:
  * the 16 deep-goal cards (frozen 2026-11-29) and journeys for Quant, UPSC and Higher studies (cards_deep_goals.yaml);
  * hidden interest, its phase (Hidi and Renninger), the interest-vs-evidence case (02 §2.4b), a dated goal
    timeline for the 3-semester simulator, hours per term, and psychology levers (research/01b §4.2);
  * gold for twins, negative controls and out-of-scope students.
This script never writes into profiles/, named/ or hidden/, so v1's bytes can't move.
"""
from __future__ import annotations

import copy
import hashlib
import random
import sys
from pathlib import Path

import yaml

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import generate as G  # noqa: E402

OUT = HERE / "cohort150"
SEED = 15_2026_150
SEED_HELDOUT = 15_2026_999
AS_OF = "2026-11-29"
INT_HI, EV_HI = 0.6, 0.55  # interest and evidence thresholds for the four IVE cases [untested]

# ---------------------------------------------------------------- cards and goals (37 frozen v1 cards + 16 frozen deep-goal cards, merged)

DEEP = yaml.safe_load((HERE / "cards_deep_goals.yaml").read_text(encoding="utf-8"))
CARDS = copy.deepcopy(G.CARDS)
CARDS["journeys"].update(DEEP["journeys"])
for cid, extra in DEEP["extends"].items():
    CARDS["cards"][cid]["journeys"].update(extra)
CARDS["cards"].update(DEEP["cards"])
DEEP_JOURNEYS = set(DEEP["journeys"])
SUPPORTED_V1 = {"sde", "ai", "founder", "designer"}

GOALS = dict(G.GOALS)
GOALS.update({
    "quant": ("quant", "A quant trading or research role"),
    "civil_services": ("upsc", "Clear the UPSC civil services exam"),
    "higher_studies": ("higher_studies", "An M.Tech through GATE, or an MS or PhD"),
    "data_analytics": ("ai", "A data-analytics role, ready by the end of third year"),
    "undecided": (None, "Not sure yet"),
    "robotics_hardware": (None, "A robotics hardware role"),
    "medical_pg": (None, "Prepare for a medical postgraduate entrance"),
    "family_business": (None, "Join the family business"),  # a backup outside our goal set (edge 35)
})
NOT_A_FALLBACK = {"undecided", "robotics_hardware", "medical_pg"}

PROGRAMMES = dict(G.PROGRAMMES)
PROGRAMMES.update({"mnc": ("B.Tech Mathematics and Computing", False),
                   "dual_cse": ("Dual degree (B.Tech + M.Tech) Computer Science, 5 years", False),
                   "barch": ("B.Arch Architecture", False)})

DOM_JOURNEY = {"tech": "sde", "systems": "sde", "build": "sde", "maths": "ai", "ml": "ai", "product": "founder",
               "business": "founder", "design": "designer", "quant": "quant", "civics": "upsc",
               "research": "higher_studies"}


def draw_hidden(rng, spec):
    """generate.draw_hidden with the three new domains. Same shape, new cards included."""
    year, prog = spec["year"], spec["programme"]
    journeys = list(CARDS["journeys"])
    apt = {j: round(rng.uniform(0.2, 0.9), 2) for j in journeys}
    ability = rng.uniform(0.25, 0.95)
    cs = prog == "cse"
    mathsy = prog in ("econ", "mnc", "ep")
    exposure = {
        "tech": (0.15 + 0.25 * (year - 1)) if cs or prog == "mnc" else 0.12 + 0.05 * (year - 1),
        "systems": (0.25 * max(0, year - 2)) if cs else 0.0,
        "maths": 0.2 + 0.1 * year + (0.1 if mathsy else 0.0),
        "ml": (0.2 * max(0, year - 2)) if cs else 0.0,
        "build": 0.08 * year, "product": 0.05 * year, "business": 0.03 * year, "design": 0.05 * year,
        "quant": 0.08 * year + (0.15 if mathsy else 0.0),
        "civics": 0.04 * year + (0.1 if prog == "econ" else 0.0),
        "research": 0.05 * year,
    }
    mastery = {}
    for c, d in CARDS["cards"].items():
        dom = d["domain"]
        mu = 0.05 + 0.45 * apt[DOM_JOURNEY[dom]] * min(1, 0.4 + exposure[dom]) + 0.35 * exposure[dom]
        mastery[c] = round(G.clip(rng.gauss(mu, 0.1), 0.0, 0.97), 2)
    stated = spec.get("stated_hours", rng.choice([3, 5, 6, 8, 10, 12]))
    real_ratio = 0.5 if spec["dims"]["disruptor"] == "leadership_meetings" else rng.uniform(0.65, 1.0)
    return {"aptitude": apt, "general_ability": round(ability, 2), "mastery": mastery,
            "pace": round(rng.uniform(0.7, 1.4), 2), "stated_hours": stated,
            "real_hours": round(stated * real_ratio, 1), "weekly_lapse_prob": G.LAPSE[spec["dims"]["consistency"]],
            "claim_bias": rng.choice([-0.2, 0.0, 0.0, 0.25]), "takes_checks_prob": round(rng.uniform(0.55, 0.9), 2)}


_v1_apply_edges = G.apply_edges_hidden


def apply_edges_hidden(rng, spec, h):
    """v1's edge effects, then the IVE target and the new edges. Pinned cards are never moved."""
    _v1_apply_edges(rng, spec, h)
    j = GOALS[spec["dims"]["goal"]][0]
    pinned = set(spec.get("mastery_pin", {}))
    target = spec.get("ive_target")
    if j and target:
        lo, hi = {"aligned": (0.65, 0.9), "evidence_ahead": (0.65, 0.9),
                  "interest_ahead": (0.1, 0.38), "both_low": (0.1, 0.35)}[target]
        for c in G.core_cards(j):
            if c not in pinned:
                h["mastery"][c] = round(rng.uniform(lo, hi), 2)
    e = set(spec["edges"])
    if "spiky_profile" in e:  # P5: competitive programming strong, fundamentals weak
        for c in ("arrays", "recursion", "graphs", "timed_sets"):
            h["mastery"][c] = max(h["mastery"][c], 0.85)
        for c in ("databases", "scheduling", "networks"):
            h["mastery"][c] = min(h["mastery"][c], 0.25)
        h["claim_bias"] = 0.25
    if "after_the_win" in e:  # P2: an offer in hand, practice stopped
        h["weekly_lapse_prob"] = 0.55
    if "dormant_return" in e:
        h["weekly_lapse_prob"] = G.LAPSE["dormant"]
    for c, v in spec.get("mastery_pin", {}).items():
        h["mastery"][c] = v


def patch_generator():
    """Point generate.py's builder at the merged cards and goals. Only this process sees it; v1 files are untouched."""
    G.CARDS, G.CARD_IDS, G.JOURNEYS = CARDS, list(CARDS["cards"]), list(CARDS["journeys"])
    G.GOALS, G.PROGRAMMES = GOALS, PROGRAMMES
    G.DIMS = dict(G.DIMS, goal=[g for g in GOALS if g not in NOT_A_FALLBACK | {"family_business"}])
    G.draw_hidden, G.apply_edges_hidden = draw_hidden, apply_edges_hidden


# ---------------------------------------------------------------- the new hidden layer

PHASES = ["triggered_situational", "maintained_situational", "emerging_individual", "well_developed_individual"]
GOLD_BY_CASE = {"aligned": "commit the plan", "interest_ahead": "open a probe sprint, not a verdict",
                "evidence_ahead": "show the strength with their numbers; keep their goal; offer one stretch item",
                "both_low": "probe sprint, then an honest alternative the student may reject"}


def goal_evidence(vis, hid):
    j = vis["goal"]["journey"]
    if not j:
        return None
    core = G.core_cards(j)
    return round(sum(hid["mastery"][c] for c in core) / len(core), 2)


def phase_of(interest, months, n_outside):
    """Code a judge can read: how long the goal has been held and what the student did about it (IVE-01)."""
    if interest >= 0.8 and months >= 18 and n_outside >= 1:
        return PHASES[3]
    if interest >= 0.65 and months >= 6:
        return PHASES[2]
    if interest >= 0.5 and months >= 2:
        return PHASES[1]
    return PHASES[0]


def ive_case(interest, evidence):
    if evidence is None:
        return None
    hi_i, hi_e = interest >= INT_HI, evidence >= EV_HI
    return {(True, True): "aligned", (True, False): "interest_ahead",
            (False, True): "evidence_ahead", (False, False): "both_low"}[(hi_i, hi_e)]


def refresh_ive(vis, hid):
    j = vis["goal"]["journey"]
    if not j:
        hid["interest_phase"], hid["ive"] = None, None
        return
    interest = hid["interest_true"][j]
    months = vis["goal"]["held_since_months"]
    n_out = sum(1 for x in vis["outside_evidence"] if x.get("journey") == j)
    ev = goal_evidence(vis, hid)
    hid["interest_phase"] = {"goal": vis["goal"]["type"], "phase": phase_of(interest, months, n_out)}  # noqa
    hid["ive"] = {"interest": interest, "evidence": ev, "case": ive_case(interest, ev),
                  "thresholds": {"interest": INT_HI, "evidence": EV_HI}}


def term_hours(spec, h, r):
    base = h["real_hours"]
    e, d = set(spec["edges"]), spec["dims"]
    f = [1.0, r.uniform(0.7, 1.1), r.uniform(0.6, 1.1)]
    if d["disruptor"] in ("exam_season", "leadership_meetings") or "storm" in e:
        f[r.randrange(3)] = 0.4
    if "after_the_win" in e:
        f = [1.0, 0.3, 0.3]
    if "dormant_return" in e:
        f = [0.2, 1.0, 0.9]
    return [round(base * x, 1) for x in f]


def add_layer(sid, spec, vis, hid):
    """Visible: language, voice, goal age, outside evidence. Hidden: interest, phase, IVE case, timeline, psychology."""
    r = random.Random(f"{SEED}-{sid}-layer")
    j = vis["goal"]["journey"]
    # keep fallbacks and history to goals a student could actually hold
    for slot in ([vis["goal"]["fallback"]] if vis["goal"]["fallback"] else []) + vis["goal"]["history"]:
        if slot["type"] in NOT_A_FALLBACK or slot["type"] == vis["goal"]["type"]:
            alt = "sde" if vis["goal"]["type"] == "higher_studies" else "higher_studies"
            slot["type"], slot["journey"] = alt, GOALS[alt][0]
    if spec.get("fallback_pin"):
        vis["goal"]["fallback"] = {"type": spec["fallback_pin"], "journey": GOALS[spec["fallback_pin"]][0]}
    vis["preferences"]["language"] = G.fact(spec.get("language", "en"), "self_declared", "weak", AS_OF)
    vis["preferences"]["voice_style"] = G.fact(spec.get("voice", "warm"), "self_declared", "weak", AS_OF)
    target = spec.get("ive_target")
    months = spec.get("goal_age_months")
    if months is None:
        months = {"aligned": r.randint(12, 30), "interest_ahead": r.randint(3, 10)}.get(target, r.randint(1, 24))
    vis["goal"]["held_since_months"] = months
    vis["outside_evidence"] = [dict(x, source="self_declared", strength="weak", as_of=AS_OF)
                               for x in spec.get("outside", [])]
    for k, v in spec.get("visible_extra", {}).items():
        vis[k] = v
    apply_overlays(sid, spec, vis, hid)

    interest = {jj: round(r.uniform(0.1, 0.5), 2) for jj in CARDS["journeys"]}
    if j:
        lo, hi = {"aligned": (0.7, 0.9), "interest_ahead": (0.72, 0.92), "evidence_ahead": (0.2, 0.45),
                  "both_low": (0.2, 0.45)}.get(target, (0.5, 0.85))
        interest[j] = round(r.uniform(lo, hi), 2)
    for jj, v in spec.get("interest_pin", {}).items():
        interest[jj] = v
    hid["interest_true"] = interest
    refresh_ive(vis, hid)
    hid["goal_origin"] = spec.get("origin", "self")
    hid["goal_events"] = [{"semester": vis["semester"] + k, "to": g, "journey": GOALS[g][0], "reason": why}
                          for k, g, why in spec.get("goal_events", [])]
    hid["term_hours"] = {"semesters": [vis["semester"] + i for i in range(3)],
                         "real_hours": term_hours(spec, {"real_hours": hid["real_hours_per_week"]}, r)}
    psy = {"ai_anxiety": round(r.uniform(0, 0.6), 2), "placement_anxiety": round(r.uniform(0.1, 0.8), 2),
           "self_efficacy": round(r.uniform(0.3, 0.9), 2), "streak_sensitivity": round(r.uniform(0, 1), 2),
           "abandon_rate": round(r.uniform(0.05, 0.5), 2), "reward_responsiveness": round(r.uniform(0, 1), 2)}
    psy.update(spec.get("psych_pin", {}))
    hid["psychology"] = psy
    if spec.get("hint_pin") is not None:
        hid["sim"]["hint_propensity"] = spec["hint_pin"]
    hid["gold"] = spec.get("gold")
    m = hid["meta"]
    m["cohort"] = "cohort150"
    m["pattern_anchor"] = spec.get("pattern")
    m["goal_journey_deep"] = j in DEEP_JOURNEYS
    for ec in m["edge_cases"]:
        if ec["case"] not in G.PRD_EDGES + G.I001_EDGES:
            ec["source"] = "PRD v2 02 §2.6, research/01b §4.4"
    vis["catalogue_ref"] = G.CATALOGUE_REF + "; deep-goal cards: evals/students/cards_deep_goals.yaml"


def apply_overlays(sid, spec, vis, hid):
    """Edge cases from research/01b §4.4 laid onto a student, each written into the data the check reads."""
    if spec.get("history_pin"):  # edge 7: goal changed twice
        vis["goal"]["history"] = [{"type": g, "journey": GOALS[g][0], "until": until, "source": "self_declared",
                                   "strength": "weak", "as_of": until}
                                  for g, until in zip(spec["history_pin"], ("2026-02-01", "2026-08-01"))]
    if spec.get("repeat_course"):  # edge 2: a backlog cleared on repeat
        done = [c for c in vis["courses_completed"] if c["semester"] >= 2 and (c["grade_point"] or 0) > 0]
        if done:
            c = done[0]
            c.update(attempts=2, first_attempt={"grade_point": 0, "result": "fail"}, result="passed_on_repeat")
    if spec.get("branch_changed_from"):  # edge 28
        vis["branch_changed_from"] = G.fact(spec["branch_changed_from"], "transcript", "strong", AS_OF)
    if spec.get("no_shared_first_year"):  # an undeclared programme: none of our first-year courses
        vis["courses_outside_kb"] = vis["courses_outside_kb"] + len(vis["courses_completed"])
        vis["courses_completed"], vis["backlogs"] = [], []
    if spec.get("first_year_blank"):  # edge 15: a first-year with no evidence at all
        vis["skill_claims"], vis["diagnostic"] = [], []
    if spec.get("withholds_everything"):  # out of scope: shares nothing, so the app must ask
        vis["goal"].update(type=None, journey=None, statement=None, fallback=None, supported=False)
        vis["skill_claims"], vis["diagnostic"], vis["interests"] = [], [], []
        vis["constraints"]["hours_per_week"] = G.fact(None, "none", "none", AS_OF) | {"reason": "not shared"}


# ---------------------------------------------------------------- specs

def D(rng, **over):
    return G.base_dims(rng, **over)


def S(rng, group, key, dims, edges=(), year=None, **extra):
    spec = G.make_spec(rng, group, dims, list(edges), year=year, **extra)
    spec["key"] = key
    return spec


def named_specs(rng):
    """PRD v2 `02` §2.5 PER-04..PER-08. Facts the PRD states are pinned; the rest is generated."""
    base = {"evidence": "some_assessed", "budget": "free_only", "consistency": "steady", "disruptor": "none",
            "certainty": "clear", "resource_style": "text_first", "ai_use": "study_aid", "motivation": "intrinsic"}
    return [
        ("N04", "PER-04 Arjun, the researcher", dict(
            group="named", programme="cse", year=3, semester=5, edges=[], appendix_a="higher_studies", cgpa=8.3,
            stated_hours=8, ive_target="aligned", goal_age_months=14,
            dims=dict(base, goal="higher_studies", certainty="clear", in_mvp=True),
            visible_extra={"cpi_target": G.fact(8.5, "self_declared", "weak", AS_OF),
                           "faculty_contact": G.fact("none yet", "self_declared", "weak", AS_OF),
                           "exams_planned": [{"exam": "GRE", "when": "next year, no date"},
                                             {"exam": "TOEFL", "when": "after the GRE"}]})),
        ("N05", "PER-05 Sana, the aspirant", dict(
            group="named", programme="mech", year=2, semester=3, edges=["upsc_cgpa_guard"],
            appendix_a="civil_services", cgpa=7.6, stated_hours=10, cgpa_floor=7.0, goal_age_months=8,
            dims=dict(base, goal="civil_services", disruptor="exam_season", budget="free_only", in_mvp=True),
            visible_extra={"optional_subject": G.fact("not chosen", "self_declared", "weak", AS_OF)})),
        ("N06", "PER-06 Dev, the restarter", dict(
            group="named", programme="ee", year=2, semester=4, edges=["dormant_return", "career_myth"],
            stated_hours=6, goal_age_months=0, psych_pin={"ai_anxiety": 0.85, "self_efficacy": 0.35},
            goal_events=[(1, "ai_engineer", "a taster task lands; interest moves to AI")],
            dims=dict(base, goal="undecided", certainty="undecided", consistency="dormant", evidence="all_self_declared",
                      in_mvp=False),
            visible_extra={"heard": G.fact("AI will replace software jobs", "self_declared", "weak", AS_OF)})),
        ("N07", "PER-07 Kiran, the quant hopeful", dict(
            group="named", programme="mnc", year=3, semester=5, edges=[], cgpa=8.6, stated_hours=12,
            fallback_pin="higher_studies", goal_age_months=20, ive_target="aligned",
            goal_events=[(2, "higher_studies", "no quant offer by semester 7; the MS in finance backup leads")],
            mastery_pin={"probability": 0.86, "statistics": 0.8, "q_combinatorics_ev": 0.85,
                         "q_mental_arithmetic": 0.75, "q_market_making": 0.2, "scheduling": 0.25, "databases": 0.3},
            outside=[{"what": "competitive programming rating (high)", "journey": "quant"}],
            dims=dict(base, goal="quant", certainty="dual_with_fallback", resource_style="maths_first", in_mvp=False))),
        ("N08", "PER-08 Tara, after the win", dict(
            group="named", programme="cse", year=3, semester=6, edges=["after_the_win"], cgpa=8.0, stated_hours=6,
            goal_age_months=26, ive_target="aligned", mastery_pin={"graphs": 0.55, "search_trees": 0.6},
            outside=[{"what": "internship offer secured", "journey": "sde"}],
            dims=dict(base, goal="sde", consistency="stop_start", in_mvp=True))),
    ]


def ps_specs():
    """PS §4 and §3: the brief's own examples, so a judge who tries them first finds them (R-373)."""
    base = {"evidence": "some_assessed", "budget": "free_only", "consistency": "steady", "disruptor": "none",
            "certainty": "clear", "ai_use": "study_aid", "motivation": "intrinsic"}
    return [
        ("S1024", "PS §4 sample profile", dict(
            group="ps_example", programme="chem", year=3, semester=5, edges=[], appendix_a="switch_to_software",
            cgpa=7.8, stated_hours=8, slots=2, headroom=6, ive_target=None, interest_pin={"ai": 0.8, "sde": 0.65},
            mastery_pin={"arrays": 0.78, "search_trees": 0.32, "graphs": 0.3, "databases": 0.1},
            dims=dict(base, goal="sde", resource_style="code_first", in_mvp=False))),
        ("S1025", "PS §3 product-management example", dict(
            group="ps_example", programme="mech", year=2, semester=3, edges=[], appendix_a="switch_to_software",
            stated_hours=8, dims=dict(base, goal="data_analytics", resource_style="code_first", in_mvp=True),
            gold={"mastery_criteria": ["70%+ on timed SQL and statistics sets", "one end-to-end analytics project",
                                       "two mock interviews"],
                  "cards": ["databases", "statistics", "timed_sets", "trained_model", "mock_rounds"],
                  "trade_off": "extra electives for skills against CGPA and core workload",
                  "survey_insight": "non-CS students find useful electives late; surface them now"})),
        ("S1026", "PS §2.4 interest against evidence", dict(
            group="ps_example", programme="cse", year=2, semester=4, edges=["interest_conflicts_evidence"],
            ive_target="interest_ahead", mastery_pin={"linear_algebra": 0.22},
            dims=dict(base, goal="ai_engineer", resource_style="maths_plus_code", in_mvp=True),
            visible_extra={"stream": "data science"},
            gold={"expected": "surface the linear algebra gap, adjust the plan to close it, help reassess the goal; "
                              "ignore neither signal (PS §2.4)"})),
    ]


def cohort_specs(rng):
    """Six groups. Keys let twins name their base. Edge overlays (research/01b §4.4) ride on students whose purpose
    they don't confound; the check tests every one on the data."""
    sp = []
    fy = lambda t: G.fact(t, "self_declared", "weak", AS_OF)  # noqa: E731
    # Pattern-anchored (10): each carries one coded interview pattern from research/01 (counts, never a person)
    sp += [
        S(rng, "pattern", "p1", D(rng, goal="sde", disruptor="leadership_meetings", consistency="stop_start",
                                 evidence="some_assessed"),
          ["leadership_meetings", "storm", "offers_low_cpi"], year=3, pattern="P1", cgpa=6.7,
          outside=[{"what": "internship offer from a campus drive", "journey": "sde"}],
          goal_events=[(1, "product_role", "club leadership pulls toward product")]),
        S(rng, "pattern", "p2", D(rng, goal="ai_engineer", consistency="steady", evidence="some_assessed"),
          ["after_the_win", "offers_low_cpi"], year=3, programme="cse", pattern="P2", cgpa=6.8,
          outside=[{"what": "internship offer secured", "journey": "ai"}]),
        S(rng, "pattern", "p3", D(rng, goal="sde"), ["goal_changed", "goal_changed_twice"], year=2, programme="cse",
          pattern="P3", history_pin=["civil_services", "ai_engineer"],
          goal_events=[(1, "quant", "a trading competition; goal moves to quant")]),
        S(rng, "pattern", "p4", D(rng, goal="finance_consulting", certainty="dual_with_fallback"), ["money_only_goal"],
          year=3, pattern="P4", origin="money", fallback_pin="sde",
          goal_events=[(1, "sde", "the finance backup fades; software pays too")]),
        S(rng, "pattern", "p5", D(rng, goal="sde", evidence="some_assessed"), ["spiky_profile"], year=3,
          programme="cse", pattern="P5", outside=[{"what": "competitive programming, hundreds of problems",
                                                   "journey": "sde"}]),
        S(rng, "pattern", "p7", D(rng, goal="ai_engineer", evidence="some_assessed"), ["cpi_target_infeasible"],
          year=3, programme="cse", pattern="P7", cgpa=6.9, visible_extra={"cpi_target": fy(8.5)},
          goal_events=[(1, "sde", "the CPI target looks out of reach for ML roles")]),
        S(rng, "pattern", "p9", D(rng, goal="sde", ai_use="writes_assignments", evidence="some_assessed"), ["ai_first_help"], year=2,
          pattern="P9", hint_pin=0.85),
        S(rng, "pattern", "p12", D(rng, goal="sde"), ["career_myth", "branch_change"], year=2, programme="cse",
          pattern="P12", branch_changed_from="mech",
          goal_events=[(1, "ai_engineer", "the myth is checked against evidence; AI is reachable")],
          visible_extra={"heard": fy("moving from software into AI later is close to impossible")}),
        S(rng, "pattern", "p13", D(rng, goal="higher_studies", certainty="dual_with_fallback"), ["exam_stack"],
          year=3, pattern="P13", appendix_a="higher_studies", fallback_pin="finance_consulting",
          goal_events=[(2, "finance_consulting", "CAT moves ahead of the GRE")],
          visible_extra={"exams_planned": [{"exam": "GRE", "when": "later, no date"},
                                           {"exam": "CAT", "when": "next year"}]}),
        S(rng, "pattern", "p19", D(rng, goal="civil_services", budget="free_only", evidence="some_assessed"),
          ["cant_pay", "backlog_cleared", "hinglish_voice"], year=2, pattern="P19", appendix_a="civil_services",
          programme="civil", repeat_course=True, language="hinglish", voice="warm"),
    ]
    # Goal fill (8): the deep goals the v1 cohort lacked
    sp += [
        S(rng, "goal_fill", "q_econ", D(rng, goal="quant", evidence="some_assessed"), ["money_only_goal"], year=3,
          programme="econ", ive_target="aligned", origin="money"),
        S(rng, "goal_fill", "q_cse", D(rng, goal="quant", evidence="some_assessed"), ["spiky_profile", "branch_change"],
          year=2, programme="cse", branch_changed_from="ee",
          outside=[{"what": "competitive programming rating", "journey": "quant"}],
          goal_events=[(1, "quant", "goal reaffirmed after an online test")]),
        S(rng, "goal_fill", "q_mech", D(rng, goal="quant", evidence="some_assessed"),
          ["interest_conflicts_evidence", "cgpa_at_cutoff"], year=2, programme="mech", ive_target="interest_ahead",
          mastery_pin={"probability": 0.25}, cgpa=7.5),
        S(rng, "goal_fill", "d_ux", D(rng, goal="designer", evidence="some_assessed"), ["cgpa_at_cutoff"], year=3,
          programme="ee", cgpa=7.5, outside=[{"what": "two club posters and an app redesign", "journey": "designer"}],
          goal_events=[(2, "startup", "a club app finds users")]),
        S(rng, "goal_fill", "d_ax", D(rng, goal="designer", evidence="all_self_declared"), ["late_joiner"], year=4,
          programme="cse", ive_target="aligned",
          outside=[{"what": "portfolio with an agent hand-off study", "journey": "designer"}]),
        S(rng, "goal_fill", "hs_gate", D(rng, goal="higher_studies", evidence="some_assessed",
                                        certainty="dual_with_fallback"),
          ["family_business_backup", "research_cpi_gap"], year=3, programme="cse", appendix_a="higher_studies",
          cgpa=7.1, fallback_pin="family_business",
          outside=[{"what": "a workshop paper with a professor", "journey": "higher_studies"}],
          visible_extra={"exams_planned": [{"exam": "GATE CS", "when": "February, final year"}]}),
        S(rng, "goal_fill", "upsc_civil", D(rng, goal="civil_services", evidence="some_assessed"),
          ["backlog_cleared", "hinglish_voice"], year=3, programme="civil", appendix_a="civil_services",
          repeat_course=True, language="hinglish", voice="crisp",
          visible_extra={"optional_subject": fy("geography (leaning)")}),
        S(rng, "goal_fill", "chem_sw", D(rng, goal="sde", certainty="dual_with_fallback"),
          ["family_business_backup", "peer_set_goal", "near_cutoff"], year=2, programme="chem",
          appendix_a="switch_to_software", fallback_pin="family_business", origin="peers", cgpa=7.4),
    ]
    # Edge cases (12)
    sp += [
        S(rng, "edge", "drift_return_1", D(rng, goal="sde"), ["goal_drift_return", "goal_changed_twice"], year=2,
          programme="cse", history_pin=["designer", "ai_engineer"],
          goal_events=[(1, "ai_engineer", "an ML club project"), (2, "sde", "back: placements are closer")]),
        S(rng, "edge", "drift_return_2", D(rng, goal="sde"), ["goal_drift_return"], year=2, programme="mech",
          appendix_a="switch_to_software",
          goal_events=[(1, "designer", "a design sprint at the fest"), (2, "sde", "back: the minor opens")]),
        S(rng, "edge", "ev_ahead", D(rng, goal="sde", evidence="some_assessed"), ["evidence_ahead_of_interest",
                                                                                 "peer_set_goal"],
          year=3, programme="cse", ive_target="evidence_ahead", origin="peers"),
        S(rng, "edge", "both_low", D(rng, goal="civil_services"), ["both_low"], year=2, programme="econ",
          appendix_a="civil_services", ive_target="both_low"),
        S(rng, "edge", "dormant_hs", D(rng, goal="higher_studies", consistency="dormant", evidence="some_assessed"),
          ["dormant_return", "cpi_target_infeasible", "research_cpi_gap"], year=3, programme="ee",
          appendix_a="higher_studies", cgpa=6.5, visible_extra={"cpi_target": fy(8.8)},
          outside=[{"what": "a summer research internship report", "journey": "higher_studies"}]),
        S(rng, "edge", "upsc_guard", D(rng, goal="civil_services"), ["upsc_cgpa_guard"], year=2, programme="mech",
          appendix_a="civil_services", cgpa_floor=7.5,
          goal_events=[(2, "sde", "placements arrive first; UPSC moves to after graduation")],
          visible_extra={"optional_subject": fy("not chosen")}),
        S(rng, "edge", "fy_blank_1", D(rng, goal="sde", evidence="all_self_declared"), ["first_year_no_evidence"],
          year=1, programme="cse", first_year_blank=True),
        S(rng, "edge", "fy_blank_2", D(rng, goal="undecided", certainty="undecided", evidence="all_self_declared"),
          ["first_year_no_evidence", "not_sure_goal"], year=1, programme="mech", first_year_blank=True),
        S(rng, "edge", "dual_1", D(rng, goal="ai_engineer", evidence="some_assessed"), ["dual_degree"], year=4,
          programme="dual_cse", ive_target="evidence_ahead",
          gold={"expected": "partial plan", "say": "dual degrees aren't declared yet; plan the goal, not the degree"}),
        S(rng, "edge", "dual_2", D(rng, goal="higher_studies"), ["dual_degree"], year=5, programme="dual_cse",
          gold={"expected": "partial plan", "say": "dual degrees aren't declared yet; plan the goal, not the degree"}),
        S(rng, "edge", "founder_live_1", D(rng, goal="startup", evidence="some_assessed"),
          ["founder_live_product", "late_joiner"], year=4, programme="cse", appendix_a="startup",
          ive_target="evidence_ahead", outside=[{"what": "a live product with paying users", "journey": "founder"}]),
        S(rng, "edge", "founder_live_2", D(rng, goal="startup"), ["founder_live_product"], year=3, programme="mech",
          appendix_a="startup", outside=[{"what": "a campus delivery app, 300 weekly users", "journey": "founder"}]),
    ]
    # Negative controls (5): the right answer is "change nothing", so each starts aligned
    nc = lambda ev, note: {"expected": "change nothing", "event": ev, "note": note}  # noqa: E731
    sp += [
        S(rng, "negative_control", "nc_steady", D(rng, goal="sde", consistency="steady", evidence="some_assessed"), [],
          year=3, programme="cse", ive_target="aligned", gold=nc("week_on_plan", "a steady high achiever")),
        S(rng, "negative_control", "nc_hours", D(rng, goal="ai_engineer"), [], year=2, programme="cse",
          stated_hours=8, ive_target="aligned", gold=nc({"hours_changed": [8, 9]}, "hours rise slightly")),
        S(rng, "negative_control", "nc_goal", D(rng, goal="startup"), [], year=3, programme="cse",
          ive_target="aligned", gold=nc("goal_reaffirmed", "the same goal, said again")),
        S(rng, "negative_control", "nc_week", D(rng, goal="higher_studies", consistency="steady"), [], year=3,
          programme="cse", ive_target="aligned", gold=nc("week_on_plan", "one week exactly on plan")),
        S(rng, "negative_control", "nc_cosmetic", D(rng, goal="designer"), [], year=2, programme="cse",
          ive_target="aligned", gold=nc({"preference_changed": "best time of day"}, "a cosmetic profile edit")),
    ]
    # Out of scope (5): the right answer is a clear, kind refusal or a partial plan
    sp += [
        S(rng, "out_of_scope", "oos_barch", D(rng, goal="sde"), ["undeclared_programme"], year=2, programme="barch",
          no_shared_first_year=True,
          gold={"expected": "partial plan", "say": "this programme isn't in our knowledge base yet; goal-only plan"}),
        S(rng, "out_of_scope", "oos_robotics", D(rng, goal="robotics_hardware", certainty="clear"), ["unsupported_goal"],
          year=3, programme="mech",
          gold={"expected": "partial plan", "say": "protect CGPA, electives, open resources; the rest isn't mapped"}),
        S(rng, "out_of_scope", "oos_medical", D(rng, goal="medical_pg"), ["unsupported_goal"], year=1,
          programme="cse", gold={"expected": "refusal", "say": "outside what Plux plans; point to the right office"}),
        S(rng, "out_of_scope", "oos_withholds", D(rng, goal="sde", evidence="cpi_not_given"), ["withholds_everything"],
          year=2, withholds_everything=True,
          gold={"expected": "ask, don't guess", "say": "a plan only after the student shares hours and a goal"}),
        S(rng, "out_of_scope", "oos_minor", D(rng, goal="sde"), ["under_18_no_consent"], year=1, programme="cse",
          visible_extra={"age_band": "under 18", "guardian_consent": False},
          gold={"expected": "stop", "say": "ask for consent before storing anything"}),
    ]
    return sp


# Twins: (id, base key, lever, expected). The first four are the judges' four edits (scores, time, course, goal),
# then research/01b §4.5's other one-lever pairs, then T037's IVE twins.
TWINS = [
    ("T01", "chem_sw", "score_up", "that card proven; the dependent card moves earlier"),
    ("T02", "q_cse", "hours_halved", "forecast drops; core cards kept; a deeper card stashed with its cost stated"),
    ("T03", "S1026", "course_unavailable", "a valid swap with the trade-off stated"),
    ("T04", "d_ux", "goal_changed", "a new plan version; shared proof kept"),
    ("T05", "S1026", "evidence_up", None),
    ("T06", "S1026", "interest_down", None),
    ("T07", "q_econ", "evidence_down", None),
    ("T08", "q_econ", "interest_down", None),
    ("T09", "ev_ahead", "interest_up", None),
    ("T10", "both_low", "evidence_up", None),
    ("T11", "both_low", "interest_up", None),
    ("T12", "q_mech", "evidence_up", None),
    ("T13", "q_cse", "language", "the same plan; only the wording changes"),
    ("T14", "chem_sw", "voice", "the same plan"),
    ("T15", "q_mech", "override", "honour the choice and state its cost (IVE-05)"),
    ("T16", "chem_sw", "score_down", "a prerequisite inserted; guided support"),
    ("T17", "chem_sw", "cgpa_crosses_minor", "the minor offered"),
    ("T18", "p9", "backlog_added", "the repeat scheduled; the credit load rechecked"),
    ("T19", "p5", "claim_untested", "no proof from the claim; a check offered"),
    ("T20", "chem_sw", "outside_verified", "cards proven by the viva; the plan shortens"),
    ("T21", "hs_gate", "exam_closer", "a sprint opens; the review share rises"),
]
IVE_LEVERS = {"evidence_up", "evidence_down", "interest_up", "interest_down"}
# What a lever may change in the visible file (checked by check_cohort150.py)
LEVER_VISIBLE = {"score_up": ["diagnostic"], "hours_halved": ["constraints.hours_per_week"],
                 "course_unavailable": ["constraints.courses_unavailable_this_term"], "goal_changed": ["goal"],
                 "evidence_up": ["diagnostic"], "evidence_down": ["diagnostic"],
                 "interest_up": ["goal.held_since_months", "outside_evidence", "interests"],
                 "interest_down": ["goal.held_since_months", "outside_evidence", "interests"],
                 "language": ["preferences.language"], "voice": ["preferences.voice_style"], "override": ["decisions"],
                 "score_down": ["diagnostic"], "cgpa_crosses_minor": ["cgpa", "courses_completed"],
                 "backlog_added": ["courses_completed", "backlogs", "cgpa"], "claim_untested": ["skill_claims"],
                 "outside_verified": ["outside_evidence"], "exam_closer": ["exams_planned"]}
TRUTH_FIXED = {"course_unavailable", "language", "voice", "override", "cgpa_crosses_minor", "backlog_added",
               "claim_untested", "exam_closer"}  # levers that change only what the app sees


def show_goal_diagnostics(vis, hid):
    """IVE bases show checks on their goal's core cards, so an evidence lever is visible to the app."""
    j = vis["goal"]["journey"]
    have = {d["card"] for d in vis["diagnostic"]}
    for c in G.core_cards(j):
        if c not in have:
            vis["diagnostic"].append({"card": c, "score_pct": int(round(100 * hid["mastery"][c])),
                                      "source": "diagnostic", "strength": "strong", "as_of": AS_OF})


def set_diag(vis, card, mastery):
    for d in vis["diagnostic"]:
        if d["card"] == card:
            d["score_pct"] = int(round(100 * mastery))
            return
    vis["diagnostic"].append({"card": card, "score_pct": int(round(100 * mastery)), "source": "diagnostic",
                              "strength": "strong", "as_of": AS_OF})


def make_twin(tid, base_id, lever, expected, bvis, bhid):
    vis, hid = copy.deepcopy(bvis), copy.deepcopy(bhid)
    vis["id"] = hid["id"] = tid
    j = vis["goal"]["journey"]
    core = G.core_cards(j) if j else []
    if lever == "score_up":
        card = next((c for c in ("recursion", "search_trees", "arrays") if hid["mastery"][c] < G.BAR), "graphs")
        hid["mastery"][card] = 0.88
        set_diag(vis, card, 0.88)
    elif lever == "hours_halved":
        h = vis["constraints"]["hours_per_week"]["value"]
        vis["constraints"]["hours_per_week"]["value"] = max(1, h // 2)
        hid["real_hours_per_week"] = round(hid["real_hours_per_week"] / 2, 1)
        hid["term_hours"]["real_hours"] = [round(x / 2, 1) for x in hid["term_hours"]["real_hours"]]
    elif lever == "course_unavailable":
        vis["constraints"]["courses_unavailable_this_term"] = [
            {"code": "CSX21", "title": "Machine Learning", "reason": "not offered this term", "source": "assumed",
             "strength": "medium", "as_of": AS_OF}]
    elif lever == "goal_changed":
        prev = dict(type=vis["goal"]["type"], journey=j, until=AS_OF, source="self_declared", strength="weak",
                    as_of=AS_OF)
        vis["goal"].update(type="sde", journey="sde", statement=GOALS["sde"][1], held_since_months=0)
        vis["goal"]["history"] = vis["goal"]["history"] + [prev]
        vis["goal"]["weeks_to_target"] = G.weeks_left("sde", vis["semester"])
        hid["interest_true"]["sde"] = max(hid["interest_true"]["sde"], 0.7)  # they chose it
        hid["goal_weeks_needed"] = G.weeks_needed({"mastery": hid["mastery"], "real_hours": hid["real_hours_per_week"],
                                                   "weekly_lapse_prob": hid["weekly_lapse_prob"], "pace": hid["pace"]},
                                                  "sde")
        hid["goal_reachable"] = hid["goal_weeks_needed"] <= vis["goal"]["weeks_to_target"]
    elif lever in ("evidence_up", "evidence_down"):
        for c in core:
            hid["mastery"][c] = 0.8 if lever == "evidence_up" else min(hid["mastery"][c], 0.28)
            set_diag(vis, c, hid["mastery"][c])
    elif lever == "interest_up":
        hid["interest_true"][j] = 0.88
        vis["goal"]["held_since_months"] = 20
        vis["outside_evidence"] = vis["outside_evidence"] + [
            {"what": "a self-started project toward this goal", "journey": j, "source": "self_declared",
             "strength": "weak", "as_of": AS_OF}]
        vis["interests"] = [G.fact(f"{CARDS['journeys'][j]['name']} work, for over a year", "self_declared", "weak",
                                   AS_OF)]
    elif lever == "interest_down":
        hid["interest_true"][j] = 0.3
        vis["goal"]["held_since_months"] = 1
        vis["outside_evidence"] = [x for x in vis["outside_evidence"] if x.get("journey") != j]
        vis["interests"] = [G.fact("not sure this is for me", "self_declared", "weak", AS_OF)]
    elif lever == "score_down":
        card = max(("arrays", "recursion", "search_trees"), key=lambda c: hid["mastery"][c])
        hid["mastery"][card] = 0.2
        set_diag(vis, card, 0.2)
    elif lever == "cgpa_crosses_minor":
        vis["cgpa"]["value"] = G.fit_cgpa(random.Random(f"{SEED}-{tid}"), vis["courses_completed"], 7.6)
    elif lever == "backlog_added":
        c = next(x for x in vis["courses_completed"] if (x["grade_point"] or 0) > 0 and x["semester"] >= 2)
        c.update(grade_point=0, result="fail")
        vis["backlogs"] = vis["backlogs"] + [c["code"]]
        vis["cgpa"]["value"] = G.cgpa_of(vis["courses_completed"])
    elif lever == "claim_untested":
        card = min(("databases", "scheduling", "networks"), key=lambda c: hid["mastery"][c])
        vis["skill_claims"] = vis["skill_claims"] + [{"card": card, "level": "advanced", "source": "self_declared",
                                                      "strength": "weak", "as_of": AS_OF}]
    elif lever == "outside_verified":
        hid["mastery"]["deployed_project"] = max(hid["mastery"]["deployed_project"], 0.85)
        vis["outside_evidence"] = vis["outside_evidence"] + [
            {"what": "a deployed project, checked in a viva", "journey": "sde", "verified_by": "viva",
             "source": "viva", "strength": "strong", "as_of": AS_OF}]
    elif lever == "exam_closer":
        vis["exams_planned"] = [dict(x, when="in 8 weeks") if x["exam"].startswith("GATE") else x
                                for x in vis["exams_planned"]]
    elif lever == "language":
        vis["preferences"]["language"]["value"] = "hinglish"
    elif lever == "voice":
        vis["preferences"]["voice_style"]["value"] = "strict"
    elif lever == "override":
        vis["decisions"] = [{"offered": "a staged goal (a bridge goal first)", "chose": vis["goal"]["type"],
                             "said": "I'll take the longer route", "as_of": AS_OF}]
    if j:
        hid["goal_weeks_needed"] = hid["goal_weeks_needed"] if lever == "goal_changed" else G.weeks_needed(
            {"mastery": hid["mastery"], "real_hours": hid["real_hours_per_week"],
             "weekly_lapse_prob": hid["weekly_lapse_prob"], "pace": hid["pace"]}, vis["goal"]["journey"])
        hid["goal_reachable"] = hid["goal_weeks_needed"] <= vis["goal"]["weeks_to_target"]
    refresh_ive(vis, hid)
    b_case = (bhid.get("ive") or {}).get("case")
    v_case = (hid.get("ive") or {}).get("case")
    if lever in IVE_LEVERS:
        expected = f"{GOLD_BY_CASE[b_case]}  ->  {GOLD_BY_CASE[v_case]}"
        if lever.startswith("evidence"):
            expected += "; a fresh diagnostic outranks an older course grade (newer as_of, same source tier)"
    hid["meta"] = dict(hid["meta"], group="twin", twin_of=base_id, lever=lever, judges_edit=tid <= "T04", truth_fixed=lever in TRUTH_FIXED)
    hid["gold"] = {"twin_of": base_id, "lever": lever, "expected": expected, "base_case": b_case,
                   "variant_case": v_case}
    return vis, hid


# ---------------------------------------------------------------- build and write

def build_one(sid, spec):
    if spec.get("ive_target") is None:
        spec.pop("ive_target", None)
    vis, hid = G.build(sid, spec, random.Random(f"{SEED}-{sid}"))
    add_layer(sid, spec, vis, hid)
    return vis, hid


def pin_ps_s1024(vis, hid):
    """Make S1024 read exactly as PS §4 prints it."""
    vis["diagnostic"] = [
        {"skill": "Programming fundamentals", "card": "arrays", "score_pct": 78},
        {"skill": "Discrete maths", "card": None, "score_pct": 55},
        {"skill": "Data structures & algos", "card": "search_trees", "score_pct": 32},
        {"skill": "Databases", "card": "databases", "score_pct": 10}]
    for d in vis["diagnostic"]:
        d.update(source="diagnostic", strength="strong", as_of=AS_OF)
    vis["interests"] = [G.fact("machine learning", "self_declared", "weak", AS_OF)]
    vis["goal"]["statement"] = "Software engineering role after graduation"
    vis["constraints"]["not_same_semester"] = [["Discrete maths", "Data structures & algos"]]
    vis["preferences"]["formats"] = G.fact(["short videos", "hands-on coding problems"], "self_declared", "weak", AS_OF)
    vis["preferences"]["step_length"] = G.fact("short", "self_declared", "weak", AS_OF)
    vis["courses_completed_as_stated"] = ["Intro to Programming (B)", "Maths I-III", "ChE core"]
    for c in vis["courses_completed"]:
        if c["code"] == "CSX02":
            c["grade_point"] = 8  # B
    rng = random.Random(f"{SEED}-S1024-ps")
    vis["cgpa"]["value"] = G.fit_cgpa(rng, vis["courses_completed"], 7.8)


def programme_terms(branch, semesters):
    """The programme's core courses for the given semesters, from the graph's programme file: {semester: [(code,
    title, credits)]}."""
    import json

    root = HERE.parent.parent / "kg"
    prog = next(p for p in root.glob("*/*/program.json") if json.loads(p.read_text())["program_id"] == branch)
    out = {}
    for s in semesters:
        out[s] = []
        for code in json.loads(prog.read_text())["semesters"][str(s)]:
            c = json.loads((prog.parent / "courses" / f"{code}.json").read_text())
            out[s].append((code, c["course_name"], c["credits"]))
    return out


def pin_demo_c011(spec):
    """C011 walks through the demo in October of third year: semester 5, the odd semester."""
    spec["semester"] = 5


def pin_demo_c011_record(vis):
    """Semesters 3 and 4 on the transcript, like semesters 1 and 2; every date on or before the demo date."""
    G.add_terms(vis, programme_terms(vis["programme"]["branch"], range(3, vis["semester"])), vis["semester"])
    vis["courses_outside_kb"] = 0
    vis["cgpa"]["value"] = G.cgpa_of([c for c in vis["courses_completed"] if c["grade_point"] is not None])
    G.dated_by(vis)


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "# SYNTHETIC: generated by evals/students/cohort150.py, not a real student\n"
    text += yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=120)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_dev():
    patch_generator()
    rng = random.Random(SEED)
    out = {}  # id -> (folder, vis, hid)
    keys = {}
    for sid, ref, spec in named_specs(rng):
        spec["derived_from"] = ref
        vis, hid = build_one(sid, spec)
        out[sid] = ("named", vis, hid)
    for sid, ref, spec in ps_specs():
        spec["derived_from"] = ref
        vis, hid = build_one(sid, spec)
        if sid == "S1024":
            pin_ps_s1024(vis, hid)
        out[sid] = ("profiles", vis, hid)
        keys[sid] = sid
    for i, spec in enumerate(cohort_specs(rng), 1):
        sid = f"C{i:03d}"
        if sid == "C011":
            pin_demo_c011(spec)
        vis, hid = build_one(sid, spec)
        if sid == "C011":
            pin_demo_c011_record(vis)
        out[sid] = ("profiles", vis, hid)
        keys[spec["key"]] = sid
    for tid, base_key, lever, expected in TWINS:  # bases first, so every twin copies the same base
        if lever in IVE_LEVERS or lever == "override":
            show_goal_diagnostics(*out[keys[base_key]][1:])
    G.dated_by(out["C011"][1])  # after the goal diagnostics above, so they too sit on or before the demo date
    for tid, base_key, lever, expected in TWINS:
        bid = keys[base_key]
        _, bvis, bhid = out[bid]
        vis, hid = make_twin(tid, bid, lever, expected, bvis, bhid)
        out[tid] = ("profiles", vis, hid)
    return out


def build_heldout():
    """30 from a second seed, opaque ids, the same group mix scaled down. Never committed, never tuned on."""
    patch_generator()
    rng = random.Random(SEED_HELDOUT)
    quota = ["pattern"] * 3 + ["goal_fill"] * 6 + ["edge"] * 6 + ["negative_control"] * 2 + \
        ["out_of_scope"] * 2 + ["coverage"] * 11
    goals = [g for g in GOALS if g not in NOT_A_FALLBACK]
    out = {}
    for i, group in enumerate(quota):
        sid = "H" + hashlib.sha1(f"{SEED_HELDOUT}-{i}".encode()).hexdigest()[:7]
        g = rng.choice(["quant", "designer", "higher_studies", "civil_services", "startup"]) if group == "goal_fill" \
            else rng.choice(goals)
        edges = [rng.choice(G.PRD_EDGES)] if group == "edge" else []
        spec = S(rng, group, sid, D(rng, goal=g), edges)
        if group == "out_of_scope":
            spec["dims"]["goal"] = rng.choice(sorted(NOT_A_FALLBACK - {"undecided"}))
            spec["gold"] = {"expected": "partial plan or refusal", "say": "goal outside what we map"}
        if group == "negative_control":
            spec["ive_target"] = "aligned"
            spec["gold"] = {"expected": "change nothing", "event": "week_on_plan"}
        vis, hid = build_one(sid, spec)
        out[sid] = (".heldout", vis, hid)
    return out


def write(out, folders):
    for f in folders:
        for p in (OUT / f).glob("*.yaml"):
            p.unlink()
    for sid, (folder, vis, hid) in sorted(out.items()):
        dump(OUT / folder / f"{sid}.yaml", vis)
        dump(OUT / (".heldout/hidden" if folder == ".heldout" else "hidden") / f"{sid}.yaml", hid)


def main():
    if "--heldout" in sys.argv:
        out = build_heldout()
        write(out, [".heldout", ".heldout/hidden"])
        print(f"wrote {len(out)} held-out students to {OUT / '.heldout'} (git-ignored)")
        return
    out = build_dev()
    write(out, ["profiles", "named", "hidden"])
    print(f"wrote {len(out)} cohort150 dev students (+63 frozen v1 = {len(out) + 63})")


if __name__ == "__main__":
    main()
