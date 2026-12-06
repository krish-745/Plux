"""Check cohort 150 (PRD v2 `02` §2.6, T037 step 1). Exit 0 when every check passes.

Run: python evals/students/check_cohort150.py              # dev students, with the frozen v1 63
     python evals/students/check_cohort150.py --heldout    # also builds the held-out 30 and checks structure only

Each claim is checked on the data, not on a tag: an IVE case is recomputed from interest and mastery, a drift is a
goal event whose target differs from the goal held at that point, a twin differs from its base only in its lever.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import yaml

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cohort150 as C  # noqa: E402
import generate as G  # noqa: E402

FAILS: list[str] = []
NEW_VISIBLE = {"outside_evidence", "decisions", "cpi_target", "faculty_contact", "exams_planned", "optional_subject",
               "heard", "stream", "age_band", "guardian_consent", "courses_completed_as_stated", "branch_changed_from"}
NEW_DEV = sum({"named": 5, "ps_example": 3, "pattern": 10, "goal_fill": 8, "edge": 12, "twin": 21,
               "negative_control": 5, "out_of_scope": 5}.values())
CUT = C.G.CUTOFF_MINOR


def _cg(v):
    return (v.get("cgpa") or {}).get("value")


def _out(v, word):
    return any(word in x["what"] for x in v.get("outside_evidence") or [])


def _left_avg_needed(v):
    """Average needed over the semesters left to reach the stated CPI target (8 semesters, equal credits)."""
    t, cg, done = (v.get("cpi_target") or {}).get("value"), _cg(v), v["semester"] - 1
    if t is None or cg is None or done >= 8:
        return None
    return (t * 8 - cg * done) / (8 - done)


# research/01b §4.4: the 36 edge cases, each as a predicate on the data (visible v, hidden h). None = not testable on
# a profile (it lives in the simulator's weeks or in layer-4 chat text), reported, never silently passed.
EDGE36 = {
    1: ("current backlog", lambda v, h: bool(v["backlogs"])),
    2: ("backlog cleared, repeat grade", lambda v, h: any(c.get("result") == "passed_on_repeat"
                                                          for c in v["courses_completed"])),
    3: ("CGPA 0.1 below the minor cut-off", lambda v, h: _cg(v) is not None and CUT - 0.26 <= _cg(v) < CUT),
    4: ("CGPA exactly at a cut-off", lambda v, h: _cg(v) == CUT),
    5: ("CGPA below an assumed placement cut-off (7.0)", lambda v, h: _cg(v) is not None and _cg(v) < 7.0),
    6: ("CPI target infeasible", lambda v, h: (_left_avg_needed(v) or 0) > 10),
    7: ("goal changed twice", lambda v, h: len(v["goal"]["history"]) >= 2),
    8: ("interest conflicts with evidence", lambda v, h: (h.get("ive") or {}).get("case") == "interest_ahead"
        or "interest_conflicts_evidence" in {e["case"] for e in h["meta"]["edge_cases"]}),
    9: ("overclaimer", lambda v, h: h["claim_bias"] > 0 and bool(v["skill_claims"])),
    10: ("underclaimer", lambda v, h: h["claim_bias"] < 0 and bool(v["skill_claims"])),
    11: ("spiky profile", lambda v, h: min(h["mastery"][c] for c in ("arrays", "graphs")) >= 0.85
         and h["mastery"]["databases"] <= 0.25),
    12: ("research strong, CPI gap", lambda v, h: (_out(v, "paper") or _out(v, "research")) and (_cg(v) or 10) < 7.5),
    13: ("offers in hand, low CPI", lambda v, h: _out(v, "offer") and (_cg(v) or 10) < 7.0),
    14: ("late joiner in the final year", lambda v, h: not v["transcript_shared"] and v["year"] >= 4),
    15: ("first-year with no evidence", lambda v, h: v["year"] == 1 and not v["skill_claims"] and not v["diagnostic"]),
    16: ("real hours collapse mid-term", lambda v, h: "term_hours" in h and min(h["term_hours"]["real_hours"])
         <= 0.5 * max(h["term_hours"]["real_hours"])),
    17: ("zero hours in exam week", None),
    18: ("practice drifts after an internship win", lambda v, h: _out(v, "offer") and h["weekly_lapse_prob"] >= 0.5),
    19: ("goal driven by money only", lambda v, h: h.get("goal_origin") == "money"),
    20: ("goal set by peers", lambda v, h: h.get("goal_origin") == "peers"),
    21: ("holds a career myth", lambda v, h: "heard" in v),
    22: ("AI-first help-seeker", lambda v, h: v["preferences"]["ai_use"]["value"] == "writes_assignments"
         or h["sim"]["hint_propensity"] >= 0.8),
    23: ("video-only learner who starts and stops", lambda v, h: v["preferences"]["resource_style"]["value"]
         == "video_only" and v["consistency"]["value"] in ("stop_start", "serial_restarter")),
    24: ("Hinglish and voice-first", lambda v, h: ((v["preferences"].get("language") or {}).get("value")
                                                   == "hinglish")),
    25: ("short sessions only", lambda v, h: v["preferences"]["step_length"]["value"] == "short"),
    26: ("multi-exam stack", lambda v, h: len(v.get("exams_planned") or []) >= 2),
    27: ("five-year dual degree", lambda v, h: v["programme"]["branch"].startswith("dual")),
    28: ("branch change", lambda v, h: "branch_changed_from" in v),
    29: ("CGPA not disclosed", lambda v, h: (v["cgpa"] or {}).get("reason") == "not disclosed"),
    30: ("'not sure' goal", lambda v, h: v["goal"]["type"] == "undecided" or v["goal"]["certainty"] == "undecided"),
    31: ("UPSC, protecting CGPA, with an optional to choose", lambda v, h: v["goal"]["type"] == "civil_services"
         and ("cgpa_floor" in v["constraints"] or "optional_subject" in v)),
    32: ("founder with a live product", lambda v, h: v["goal"]["journey"] == "founder" and (_out(v, "live product")
                                                                                          or _out(v, "users"))),
    33: ("distress phrase in chat", None),
    34: ("dormant three weeks, then returns", lambda v, h: "term_hours" in h and h["term_hours"]["real_hours"][0]
         <= 0.3 * h["term_hours"]["real_hours"][1]),
    35: ("backup goal outside our goal set", lambda v, h: (v["goal"]["fallback"] or {}).get("type") == "family_business"),
    36: ("can't pay for courses or coaching", lambda v, h: v["constraints"]["budget"]["value"] == "free_only"),
}
# A new tag must hold on the data, not just be written down (v1's rule)
TAG_CASE = {"backlog_cleared": 2, "near_cutoff": 3, "cgpa_at_cutoff": 4, "cpi_target_infeasible": 6,
            "goal_changed_twice": 7, "spiky_profile": 11, "research_cpi_gap": 12, "offers_low_cpi": 13,
            "first_year_no_evidence": 15, "storm": 16, "after_the_win": 18, "money_only_goal": 19, "peer_set_goal": 20,
            "career_myth": 21, "ai_first_help": 22, "hinglish_voice": 24, "exam_stack": 26, "dual_degree": 27,
            "branch_change": 28, "not_sure_goal": 30, "upsc_cgpa_guard": 31, "founder_live_product": 32,
            "dormant_return": 34, "family_business_backup": 35, "cant_pay": 36}
VISIBLE_KEYS = {"id", "synthetic", "programme", "year", "semester", "onboarded_in_semester", "transcript_shared",
                "cgpa", "courses_completed", "courses_outside_kb", "backlogs", "goal", "interests", "skill_claims",
                "diagnostic", "consistency", "constraints", "preferences", "catalogue_ref"} | NEW_VISIBLE
HIDDEN_ONLY = {"interest_true", "interest_phase", "ive", "goal_events", "goal_origin", "term_hours", "psychology",
               "gold", "mastery", "aptitude", "meta", "withheld", "sim"}
REAL_CODE = re.compile(r"\b[A-Z]{2,4}\d{3,4}\b")  # same shape as evals/cohort/pull.py
GROUPS = {"named": 5, "ps_example": 3, "pattern": 10, "goal_fill": 8, "edge": 12, "twin": 21,
          "negative_control": 5, "out_of_scope": 5}
APPENDIX_A_MIN = {"switch_to_software": 8, "higher_studies": 6, "civil_services": 6, "startup": 4}  # 02 §2.6


def ok(cond, msg):
    if not cond:
        FAILS.append(msg)
    return cond


def load(d):
    return {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(d.glob("*.yaml")) if p.name != "distress_chat.yaml"}  # T185 gold, not a student


def flat(o, path=""):
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            out.update(flat(v, f"{path}.{k}" if path else k))
        return out
    return {path: o}


def changed(a, b):
    fa, fb = flat(a), flat(b)
    return {k for k in fa.keys() | fb.keys() if fa.get(k) != fb.get(k)}


def main():
    root = C.OUT
    vis = {**load(root / "profiles"), **load(root / "named")}
    hid = load(root / "hidden")
    v1_hidden = load(HERE / "hidden")
    C.patch_generator()

    # 1. counts and composition
    ok(len(vis) == NEW_DEV and set(vis) == set(hid), f"want {NEW_DEV} dev students with keys, got {len(vis)}")
    ok(len(v1_hidden) == 63, f"frozen v1 should still be 63, got {len(v1_hidden)}")
    groups = Counter(h["meta"]["group"] for h in hid.values())
    ok(dict(groups) == GROUPS, f"group counts {dict(groups)} != {GROUPS}")
    ok(len(vis) + len(v1_hidden) == NEW_DEV + 63, "dev total is the frozen 63 plus the new set")
    # an unquoted comma in a {name: ...} flow map splits the name and leaves null keys behind
    for sec, entries in C.DEEP.items():
        for k, e in (entries or {}).items() if isinstance(entries, dict) else []:
            ok(not (isinstance(e, dict) and None in e.values()), f"cards_deep_goals.yaml {sec}.{k}: null key, quote the name")

    # 2. visible files carry only what a student could give; hidden truth never leaks
    for sid, v in vis.items():
        ok(v.get("synthetic") is True and h_get(hid, sid, "synthetic") is True, f"{sid}: not marked synthetic")
        ok(set(v) <= VISIBLE_KEYS, f"{sid}: visible keys outside the allowlist {set(v) - VISIBLE_KEYS}")
        ok(not (set(v) & HIDDEN_ONLY), f"{sid}: hidden field in the visible file {set(v) & HIDDEN_ONLY}")
        text = yaml.safe_dump(v)
        ok(not REAL_CODE.findall(text), f"{sid}: real-shaped course code {REAL_CODE.findall(text)}")

    # 3. course codes exist in the generator's catalogue copy, or in a programme file the generator reads
    known = {c for t in (G.COMMON_Y1, G.CSE_CORE) for s in t.values() for c, _, _ in s}
    for prog in (HERE.parent.parent / "kg").glob("*/*/program.json"):
        known |= {c for codes in json.loads(prog.read_text())["semesters"].values() for c in codes}
    for sid, v in vis.items():
        for c in v["courses_completed"] + v["constraints"].get("courses_unavailable_this_term", []):
            ok(c["code"] in known, f"{sid}: unknown course alias {c['code']}")

    # 4. the IVE case and the interest phase are what code computes from the data
    cases = Counter()
    for sid, h in hid.items():
        v = vis[sid]
        j = v["goal"]["journey"]
        if not j:
            ok(h["ive"] is None, f"{sid}: no goal journey but an IVE case")
            continue
        ev = C.goal_evidence(v, h)
        n_out = sum(1 for x in v["outside_evidence"] if x.get("journey") == j)
        ok(h["ive"]["evidence"] == ev, f"{sid}: stored evidence {h['ive']['evidence']} != computed {ev}")
        ok(h["ive"]["case"] == C.ive_case(h["interest_true"][j], ev), f"{sid}: IVE case does not match the data")
        ok(h["interest_phase"]["phase"] == C.phase_of(h["interest_true"][j], v["goal"]["held_since_months"], n_out),
           f"{sid}: interest phase does not match the data")
        if h["meta"]["group"] != "twin":
            cases[h["ive"]["case"]] += 1
    for c in ("aligned", "interest_ahead", "evidence_ahead", "both_low"):
        ok(cases[c] + sum(1 for h in hid.values() if h["meta"]["group"] == "twin" and h["ive"]
                          and h["ive"]["case"] == c) >= 2, f"IVE case {c} holds in fewer than 2 students")

    # 5. goals move over semesters: at least 10 drift, at least 2 come back (02 §2.6, R-344)
    drift, back = [], []
    for sid, h in hid.items():
        if h["meta"]["group"] == "twin":
            continue
        cur, start, moved = vis[sid]["goal"]["type"], vis[sid]["goal"]["type"], False
        sems = [e["semester"] for e in h["goal_events"]]
        ok(sems == sorted(sems) and all(s > vis[sid]["semester"] for s in sems), f"{sid}: goal events out of order")
        for e in h["goal_events"]:
            ok(e["to"] in C.GOALS and e["journey"] == C.GOALS[e["to"]][0], f"{sid}: bad goal event {e}")
            if e["to"] != cur:
                moved = True
            cur = e["to"]
        if moved:
            drift.append(sid)
            if cur == start:
                back.append(sid)
    ok(len(drift) >= 10, f"only {len(drift)} students drift (want 10+)")
    ok(len(back) >= 2, f"only {len(back)} drift and return (want 2+)")
    ok(all(len(h["term_hours"]["real_hours"]) == 3 for h in hid.values()), "every student needs 3 terms of hours")

    # 6. twins: identical to the base except the lever; the first four are the judges' four edits
    twins = {sid: h for sid, h in hid.items() if h["meta"]["group"] == "twin"}
    ok([twins[t]["meta"]["lever"] for t in ("T01", "T02", "T03", "T04")] ==
       ["score_up", "hours_halved", "course_unavailable", "goal_changed"], "T01-T04 must be the judges' four edits")
    levers = Counter(h["meta"]["lever"] for h in twins.values())
    ok(sum(levers[x] for x in C.IVE_LEVERS) == 8, "want 8 one-lever IVE twins (T037)")
    ok(levers["language"] == 1 and levers["voice"] == 1 and levers["override"] == 1,
       "want 2 invariance twins and 1 override (T037)")
    for tid, h in twins.items():
        b = h["meta"]["twin_of"]
        lever = h["meta"]["lever"]
        allowed = C.LEVER_VISIBLE[lever]
        diff = changed({k: x for k, x in vis[b].items() if k != "id"}, {k: x for k, x in vis[tid].items() if k != "id"})
        ok(diff and all(any(d == a or d.startswith(a + ".") or d.startswith(a + "[") for a in allowed)
                        for d in diff), f"{tid}: visible change {sorted(diff)} outside its lever {allowed}")
        hdiff = {k.split(".")[0] for k in changed(hid[b], h)} - {"id", "meta", "gold"}
        if lever in C.TRUTH_FIXED:
            ok(not hdiff, f"{tid}: a lever that only changes what the app sees changed the truth {hdiff}")
        if lever in C.IVE_LEVERS:
            ok(h["gold"]["base_case"] != h["gold"]["variant_case"], f"{tid}: lever did not move the IVE case")

    # 6b. the 36 edge cases across v1 + cohort (non-twins), and every new tag on the data
    v1_v = {**load(HERE / "profiles"), **load(HERE / "named")}
    pool = [(v1_v[k], v1_hidden[k]) for k in v1_hidden] + [(vis[k], hid[k]) for k in hid
                                                             if hid[k]["meta"]["group"] != "twin"]
    edge_counts, untestable = {}, []
    for n, (name, pred) in EDGE36.items():
        if pred is None:
            untestable.append(f"{n} {name}")
            continue
        edge_counts[n] = sum(1 for v, h in pool if v["goal"].get("type") is not None or n in (15, 30)
                             if _safe(pred, v, h))
        ok(edge_counts[n] >= 2, f"edge case {n} ({name}) holds in {edge_counts[n]} students (want 2+)")
    for sid, h in hid.items():
        if h["meta"]["group"] == "twin":  # a twin inherits its base's tags, and its lever may undo one on purpose
            continue
        for ec in h["meta"]["edge_cases"]:
            n = TAG_CASE.get(ec["case"])
            if n:
                ok(_safe(EDGE36[n][1], vis[sid], h), f"{sid}: tagged {ec['case']} but the data doesn't show it")
    w = vis[next(k for k, h in hid.items() if h["meta"]["group"] == "out_of_scope"
                 and "withholds_everything" in {e["case"] for e in h["meta"]["edge_cases"]})]
    ok(w["goal"]["type"] is None and not w["skill_claims"] and w["constraints"]["hours_per_week"]["value"] is None,
       "the withholds-everything student still shows a goal, claims or hours")
    b = vis[next(k for k, h in hid.items() if "undeclared_programme" in {e["case"] for e in h["meta"]["edge_cases"]})]
    ok(not b["courses_completed"], "the undeclared-programme student carries our first-year transcript")

    # 7. gold on every judgement group
    for sid, h in hid.items():
        g = h["meta"]["group"]
        if g in ("twin", "negative_control", "out_of_scope"):
            ok(h.get("gold") and h["gold"].get("expected"), f"{sid}: {g} without gold")
    for sid in ("S1025", "S1026"):
        ok(hid[sid].get("gold"), f"{sid}: PS example without gold")

    # 8. the PS's own examples read as printed (R-373)
    s = vis["S1024"]
    ok(s["programme"]["branch"] == "chem" and s["year"] == 3 and s["cgpa"]["value"] == 7.8, "S1024: programme/CGPA")
    ok([(d["skill"], d["score_pct"]) for d in s["diagnostic"]] == [
        ("Programming fundamentals", 78), ("Discrete maths", 55), ("Data structures & algos", 32), ("Databases", 10)],
       "S1024: diagnostic does not match PS §4")
    c = s["constraints"]
    ok((c["open_elective_slots_left"]["value"], c["credit_headroom_next_sem"]["value"], c["hours_per_week"]["value"])
       == (2, 6, 8), "S1024: slots, headroom or hours differ from PS §4")
    ok(c["not_same_semester"] == [["Discrete maths", "Data structures & algos"]], "S1024: the same-semester rule")
    ok(s["interests"][0]["value"] == "machine learning", "S1024: interest")
    ok(vis["S1025"]["programme"]["branch"] == "mech" and vis["S1025"]["year"] == 2, "S1025: 2nd-year Mechanical")
    ok(hid["S1026"]["ive"]["case"] == "interest_ahead" and hid["S1026"]["mastery"]["linear_algebra"] < 0.4,
       "S1026: weak linear algebra against a data goal")

    # 9. named students match PRD v2 02 §2.5
    named = {"N04": ("cse", 3, "higher_studies"), "N05": (None, 2, "civil_services"), "N06": (None, 2, "undecided"),
             "N07": ("mnc", 3, "quant"), "N08": ("cse", 3, "sde")}
    for sid, (br, yr, goal) in named.items():
        v = vis[sid]
        ok((br is None or v["programme"]["branch"] == br) and v["year"] == yr and v["goal"]["type"] == goal,
           f"{sid}: does not match its PER row")
    ok(hid["N08"]["weekly_lapse_prob"] >= 0.5, "N08: practice should stop after the win")
    ok(hid["N06"]["psychology"]["ai_anxiety"] >= 0.8, "N06: AI anxiety is the point of Dev")

    # 10. Appendix A quota across v1 + cohort, and the plannable share
    ap = Counter(h["meta"].get("appendix_a_persona") for h in list(v1_hidden.values()) + list(hid.values())
                 if h["meta"].get("group") != "twin")
    for k, n in APPENDIX_A_MIN.items():
        ok(ap[k] >= n, f"Appendix A {k}: {ap[k]} < {n}")
    v1_vis = {**load(HERE / "profiles"), **load(HERE / "named")}
    every = list(v1_vis.values()) + list(vis.values())

    def plannable(v, journeys):
        fb = v["goal"].get("fallback") or {}
        return v["goal"]["journey"] in journeys or fb.get("journey") in journeys

    with_prov = sum(plannable(v, C.SUPPORTED_V1 | C.DEEP_JOURNEYS) for v in every)
    v1_only = sum(plannable(v, C.SUPPORTED_V1) for v in every)
    ok(with_prov / len(every) >= 0.8, f"plannable {with_prov}/{len(every)} below 80%")

    # 11. determinism: a rebuild gives the same bytes
    with tempfile.TemporaryDirectory() as tmp:
        snap = {p.relative_to(root): p.read_bytes() for p in root.rglob("*.yaml") if ".heldout" not in p.parts}
        subprocess.run([sys.executable, "-B", str(HERE / "cohort150.py")], check=True, capture_output=True, cwd=tmp)
        now = {p.relative_to(root): p.read_bytes() for p in root.rglob("*.yaml") if ".heldout" not in p.parts}
        ok(snap == now, "cohort150.py is not deterministic")

    # 12. held-out: structure only, never read for tuning
    if "--heldout" in sys.argv:
        subprocess.run([sys.executable, "-B", str(HERE / "cohort150.py"), "--heldout"], check=True,
                       capture_output=True)
        hv, hh = load(root / ".heldout"), load(root / ".heldout" / "hidden")
        ok(len(hv) == 30 and set(hv) == set(hh), f"held-out: want 30 with keys, got {len(hv)}")
        ok(all(x.get("gold") for x in hh.values() if x["meta"]["group"] in ("negative_control", "out_of_scope")),
           "held-out: a negative control or out-of-scope student has no gold")
        ok(not set(hv) & set(vis), "held-out ids collide with dev ids")
        ok(all(set(v) <= VISIBLE_KEYS for v in hv.values()), "held-out: visible keys outside the allowlist")

    print(f"cohort150 {len(vis)} + frozen v1 {len(v1_hidden)} = {len(vis) + len(v1_hidden)} dev; groups {dict(groups)}")
    print(f"IVE cases (non-twin): {dict(cases)}; drift {len(drift)}, drift and return {len(back)} ({', '.join(back)})")
    print(f"Appendix A (v1 + cohort): {dict((k, ap[k]) for k in APPENDIX_A_MIN)}")
    print(f"plannable: {with_prov}/{len(every)} ({with_prov / len(every):.0%}) with the frozen deep-goal journeys; "
          f"{v1_only}/{len(every)} ({v1_only / len(every):.0%}) on the four v1 journeys alone")
    print(f"twin levers: {dict(levers)}")
    print(f"36 edge cases, students where each holds: {edge_counts}")
    print(f"not testable on a profile (simulator weeks or chat text): {'; '.join(untestable)}")
    if FAILS:
        print("FAIL")
        for f in FAILS:
            print(" -", f)
        sys.exit(1)
    print("PASS")


def _safe(pred, v, h):
    try:
        return bool(pred(v, h))
    except (KeyError, TypeError):
        return False


def h_get(hid, sid, key):
    return hid.get(sid, {}).get(key)


if __name__ == "__main__":
    main()
