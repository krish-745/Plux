"""Check the synthetic student set. Exit 0 when every check passes.

Run: python evals/students/check.py

Each edge case is checked by what it means in the data, not by its tag.
"""
from __future__ import annotations

import hashlib
import itertools
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # keep __pycache__ out of evals/
import generate as G  # noqa: E402

FAILS: list[str] = []
# A visible profile may carry only what a real student could give the app. Labels and truth live in hidden/.
VISIBLE_KEYS = {"id", "synthetic", "programme", "year", "semester", "onboarded_in_semester", "transcript_shared",
                "cgpa", "courses_completed", "courses_outside_kb", "backlogs", "goal", "interests", "skill_claims",
                "diagnostic", "consistency", "constraints", "preferences", "catalogue_ref"}


def ok(cond, msg):
    if not cond:
        FAILS.append(msg)
    return cond


def load(sub):
    return {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted((HERE / sub).glob("*.yaml")) if p.name != "distress_chat.yaml"}  # T185 gold, not a student key


def walk(o, path=""):
    if isinstance(o, dict):
        yield path, o
        for k, v in o.items():
            yield from walk(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f"{path}[{i}]")


def edge_holds(case, p, h):
    j = p["goal"]["journey"]
    if case == "backlog":
        return bool(p["backlogs"]) and all(any(c["code"] == b and c["grade_point"] == 0 for c in p["courses_completed"])
                                           for b in p["backlogs"])
    if case == "goal_changed":
        return any(x["type"] != p["goal"]["type"] for x in p["goal"]["history"])
    if case == "interest_conflicts_evidence":
        return j is not None and h["best_journey"] != j and h["aptitude"][h["best_journey"]] - h["aptitude"][j] >= 0.3
    if case == "near_cutoff":
        cut = [e["min_cgpa"] for e in p["constraints"].get("eligibility", [])]
        v = p["cgpa"]["value"]
        return bool(cut) and v is not None and any(c - 0.3 <= v < c for c in cut)
    if case == "almost_no_time":
        return p["constraints"]["hours_per_week"]["value"] <= 2
    if case == "late_joiner":
        return p["year"] >= 3 and not p["transcript_shared"] and not p["courses_completed"]
    if case == "no_elective_slots":
        return p["constraints"]["open_elective_slots_left"]["value"] == 0
    if case == "unreachable_goal":
        return j is not None and h["goal_reachable"] is False
    if case == "tests_out_of_everything":
        return j is not None and all(h["mastery"][c] >= h["bar"] for c in G.journey_cards(j))
    if case == "only_claims":
        return not p["diagnostic"] and len(p["skill_claims"]) >= 2 and h["takes_checks_prob"] <= 0.2
    if case == "dual_goal_fallback":
        return p["goal"]["fallback"] is not None
    if case == "strong_skill_abandoned":
        return any(d["as_of"] < "2025-11-01" and d["score_pct"] >= 75 and h["mastery"][d["card"]] <= d["score_pct"] / 100 - 0.25
                   for d in p["diagnostic"])
    if case == "serial_restarter":
        return p["consistency"]["value"] == "serial_restarter" and h["weekly_lapse_prob"] >= 0.4
    if case == "leadership_meetings":
        return (p["constraints"]["schedule_disruptor"]["value"] == "leadership_meetings"
                and h["real_hours_per_week"] < p["constraints"]["hours_per_week"]["value"])
    if case == "missing_cpi":
        return (p["cgpa"]["value"] is None and p["semester"] >= 2
                and all(c["grade_point"] is None for c in p["courses_completed"]))
    if case == "tool_over_core":
        adv = any(c["level"] == "advanced" and c["card"] in ("design_tool", "deployed_project", "trained_model")
                  for c in p["skill_claims"])
        weak_core = bool(p["backlogs"]) or any(c["grade_point"] is not None and 0 < c["grade_point"] <= 5
                                               for c in p["courses_completed"])
        return adv and weak_core
    if case == "ai_writes_assignments":
        return p["preferences"]["ai_use"]["value"] == "writes_assignments"
    if case == "burnout_risk":
        c = p["constraints"]
        return c["hours_per_week"]["value"] <= 4 and c["budget"]["value"] == "free_only" and c["class_load"]["value"] == "heavy"
    if case == "video_language_barrier":
        return p["preferences"]["video_language_barrier"]["value"] is True
    if case == "mixed_resources":
        return p["preferences"]["resource_style"]["value"] == "maths_plus_code"
    if case == "unsupported_goal":
        return p["goal"]["journey"] is None and not p["goal"]["supported"]
    return False


def main():
    profiles, named, hidden = load("profiles"), load("named"), load("hidden")
    allp = profiles | named

    # counts: 60 generated plus the 3 named (docs/product/scope.md:27)
    ok(len(profiles) == 60, f"expected 60 generated profiles, found {len(profiles)}")
    ok(len(named) == 3, f"expected 3 named students, found {len(named)}")
    ok(set(hidden) == set(allp), "every profile needs exactly one hidden answer key")

    for sid, p in allp.items():
        h = hidden.get(sid, {})
        ok(p.get("synthetic") is True and h.get("synthetic") is True, f"{sid}: not labelled synthetic")
        # hidden truth must not leak into what the app reads
        extra = set(p) - VISIBLE_KEYS
        ok(not extra, f"{sid}: visible file carries fields a student wouldn't give the app: {extra}")
        meta = h.get("meta", {})
        # one DE per slot (tech-2's rule)
        from generate import DE_SLOT
        for c_list in (p["courses_completed"], (h.get("withheld") or {}).get("courses_completed", [])):
            used = [DE_SLOT[c["code"]] for c in c_list if c["code"] in DE_SLOT]
            ok(len(used) == len(set(used)), f"{sid}: two completed courses in one DE slot: {used}")
        # a transcript CGPA must equal the credit-weighted mean of the grades shown
        graded = [c for c in p["courses_completed"] if c["grade_point"] is not None]
        if p["cgpa"]["source"] == "transcript" and graded:
            mean = sum(c["grade_point"] * c["credits"] for c in graded) / sum(c["credits"] for c in graded)
            ok(abs(mean - p["cgpa"]["value"]) <= 0.01, f"{sid}: CGPA {p['cgpa']['value']} != transcript mean {mean:.2f}")
        # every visible fact has a source and a strength (PS line 60)
        for path, d in walk(p):
            if "value" in d or "level" in d or "score_pct" in d or "grade_point" in d or "source" in d:
                ok({"source", "strength", "as_of"} <= set(d), f"{sid}{path}: fact without source, strength or as_of")
        # anchors: interview traits only, flagged for review
        if meta.get("group") == "anchor":
            ok(meta["derived_from"].startswith("P0") and meta["needs_review"], f"{sid}: anchor not flagged for review")
        # course codes come from the catalogue snapshot, never invented
        known = {c for t in list(G.COMMON_Y1.values()) + list(G.CSE_CORE.values()) for c, _, _ in t}
        for c in p["courses_completed"]:
            ok(c["code"] in known, f"{sid}: unknown course code {c['code']}")
        # claims and diagnostic are derived from the hidden truth
        for d in p["diagnostic"]:
            if d["as_of"] >= "2026-01-01":
                ok(abs(d["score_pct"] / 100 - h["mastery"][d["card"]]) <= 0.2, f"{sid}: diagnostic far from hidden truth")
        for case in [e["case"] for e in meta.get("edge_cases", [])]:
            ok(edge_holds(case, p, h), f"{sid}: edge case '{case}' is tagged but not true in the data")

    # edge-case coverage, across the 60 only
    counts = {c: 0 for c in G.PRD_EDGES + G.I001_EDGES}
    for sid, p in profiles.items():
        for case in counts:
            if edge_holds(case, p, hidden[sid]):
                counts[case] += 1
    untagged = {c: [sid for sid, p in profiles.items() if edge_holds(c, p, hidden[sid])
                    and c not in {e["case"] for e in hidden[sid]["meta"]["edge_cases"]}] for c in counts}
    for c in G.PRD_EDGES:
        ok(counts[c] >= 2, f"PRD edge case '{c}' holds in {counts[c]} profiles, need 2")
    for c in G.I001_EDGES:
        ok(counts[c] >= 1, f"I001 edge case '{c}' holds in {counts[c]} profiles, need 1")

    # the 3 named students match docs/product/students.md
    if len(named) == 3:
        r, k, m = named["N01"], named["N02"], named["N03"]
        hr, hk, hm = hidden["N01"], hidden["N02"], hidden["N03"]
        ok(r["programme"]["branch"] == "mech" and r["year"] == 2 and r["semester"] == 3 and r["cgpa"]["value"] == 7.4,
           "N01: programme, year, semester or CGPA differs from students.md 6.1")
        ok({c["card"] for c in r["skill_claims"]} == {"arrays", "recursion"}, "N01: must claim exactly Arrays and Recursion")
        ok(hr["mastery"]["arrays"] >= hr["bar"] > hr["mastery"]["recursion"] + 0.3,
           "N01: tests must show Arrays only (Arrays at the bar, Recursion well below)")
        ok(r["constraints"]["open_elective_slots_left"]["value"] == 2
           and r["constraints"]["credit_headroom_next_sem"]["value"] == 6, "N01: 2 elective slots and 6 credits")
        ok(k["year"] == 3 and k["semester"] == 5 and k["cgpa"]["value"] == 8.1 and k["goal"]["type"] == "startup",
           "N02: year, semester, CGPA or goal differs from students.md 6.2")
        ok(hk["real_hours_per_week"] == 4 and k["constraints"]["hours_per_week"]["value"] == 8, "N02: 8 hours on paper, 4 real")
        ok(all(hk["mastery"][c] >= hk["bar"] for c in ("arrays", "recursion", "databases", "graphs"))
           and all(hk["mastery"][c] < 0.35 for c in ("customer_interviews", "unit_economics", "pitching")),
           "N02: advanced on technical cards, beginner on Customers and Business")
        ok(m["year"] == 1 and m["semester"] == 2 and m["cgpa"]["value"] == 8.4 and m["goal"]["type"] == "designer",
           "N03: year, semester, CGPA or goal differs from students.md 6.3")
        ok(hm["best_journey"] == "sde" and 0.35 <= hm["mastery"]["arrays"] < 0.7,
           "N03: intermediate programming, proves SDE fastest")  # slots: see the 6.4 checks below

    # PS Appendix A personas
    def persona(p):
        g, prog = p["goal"]["type"], p["programme"]["branch"]
        return {"switch_to_software": prog != "cse" and g in ("sde", "ai_engineer"),
                "higher_studies": g == "higher_studies", "civil_services": g == "civil_services",
                "startup": g == "startup"}
    for name in ("switch_to_software", "higher_studies", "civil_services", "startup"):
        n = sum(persona(p)[name] for p in profiles.values())
        ok(n >= 2, f"Appendix A persona '{name}' appears {n} times, need 2")

    # PS section 4 spread
    ps = list(profiles.values())
    ok({p["year"] for p in ps} == {1, 2, 3, 4}, "all four years must appear")
    ok(len({p["programme"]["branch"] for p in ps}) >= 5, "need 5 or more branches")
    cg = [p["cgpa"]["value"] for p in ps if p["cgpa"]["value"] is not None]
    ok(max(cg) - min(cg) >= 2.5, f"CGPA spread {min(cg)}-{max(cg)} too narrow")
    hrs = [p["constraints"]["hours_per_week"]["value"] for p in ps]
    ok(min(hrs) <= 2 and max(hrs) >= 10, f"hours spread {min(hrs)}-{max(hrs)} too narrow")
    styles = {p["preferences"]["resource_style"]["value"] for p in ps}
    ok(styles == set(G.DIMS["resource_style"]), f"resource styles missing: {set(G.DIMS['resource_style']) - styles}")
    goals = {p["goal"]["type"] for p in ps}
    ok(goals == set(G.GOALS), f"goal types missing: {set(G.GOALS) - goals}")

    # pairwise coverage over I001's dimensions (reported, floor 60%)
    def dims(p):
        c, pr = p["constraints"], p["preferences"]
        ev = "cpi_not_given" if p["cgpa"]["value"] is None and p["semester"] >= 2 else (
            "some_assessed" if p["diagnostic"] else "all_self_declared")
        return {"evidence": ev, "budget": c["budget"]["value"], "consistency": p["consistency"]["value"],
                "disruptor": c["schedule_disruptor"]["value"], "certainty": p["goal"]["certainty"],
                "resource_style": pr["resource_style"]["value"], "ai_use": pr["ai_use"]["value"],
                "motivation": pr["motivation"]["value"], "goal": p["goal"]["type"], "in_mvp": p["programme"]["in_mvp"]}
    keys = sorted(G.DIMS)
    possible = {(a, x, b, y) for a, b in itertools.combinations(keys, 2) for x in G.DIMS[a] for y in G.DIMS[b]}
    seen = set().union(*(G.pairs_of(dims(p)) for p in ps))
    cov = len(seen & possible) / len(possible)
    ok(cov >= 0.60, f"pairwise coverage {cov:.0%} below 60%")

    # determinism: regenerating gives identical bytes
    def digest():
        hsh = hashlib.sha256()
        for f in sorted(HERE.glob("*/*.yaml")):
            hsh.update(f.name.encode() + f.read_bytes())
        return hsh.hexdigest()
    # named students: facts the PRD and tech-pm pinned (T005 reply, 2026-11-13)
    fb = named["N01"]["goal"].get("fallback") or {}
    ok(fb.get("type") == "ai_engineer" and fb.get("status") == "exploring",
       "N01: backup goal must be AI engineer, marked exploring (students.md 6.1)")
    rank = {"beginner": 0, "intermediate": 1, "advanced": 2}
    claims = {c["card"]: c["level"] for c in named["N02"]["skill_claims"]}
    h2 = hidden["N02"]
    ok(h2["claim_bias"] > 0, "N02: claim_bias must be positive (deliberate overclaimer)")
    for c in G.NAMED_OVERCLAIM["N02"]:
        ok(c in claims and rank[claims[c]] > rank[G.level(h2["mastery"][c])],
           f"N02: claim on {c} must sit above his real mastery level")
    # students.md 6.4 rows (tech-pm, 2026-11-13)
    n01 = named["N01"]["constraints"]
    ok(n01["eligibility"][0]["min_cgpa"] > named["N01"]["cgpa"]["value"] and n01["open_elective_slots_left"]["value"] == 2
       and n01["credit_headroom_next_sem"]["value"] == 6, "N01: just short of the minor, 2 slots, 6 credits (6.4 Semester)")
    ok(sum(1 for d in G.CARDS["cards"].values() if {"sde", "ai"} <= set(d["journeys"])) == 7,
       "N01: Software and AI engineer must share seven cards (6.4 Fork)")
    ok(named["N02"]["constraints"].get("cgpa_floor", {}).get("value") == 8.0, "N02: CGPA floor of 8 (6.4 Semester)")
    ok(h2["best_journey"] == "founder", "N02: answer key must name founder his best journey, or the harness expects a Fork 6.4 never asks for")
    n03 = named["N03"]
    ok({g["journey"] for g in n03["goal"].get("also_exploring", [])} | {n03["goal"]["journey"]} == {"designer", "sde", "founder"},
       "N03: three journeys on trial (6.4 Session)")
    ok(n03["constraints"]["open_elective_slots_left"]["value"] >= 1,
       "N03: needs an open-elective slot for the design-thinking elective (6.4 Semester)")

    before = digest()
    subprocess.run([sys.executable, str(HERE / "generate.py")], check=True, capture_output=True)
    ok(digest() == before, "regenerating changed the output: generator is not deterministic")

    print(f"profiles {len(profiles)} + named {len(named)}; pairwise coverage {cov:.0%}")
    print("edge cases (profiles where it holds): " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    loose = {c: v for c, v in untagged.items() if v}
    if loose:
        print("holds but untagged (fine, but know they're there): "
              + "; ".join(f"{c}: {len(v)}" for c, v in loose.items()))
    if FAILS:
        print(f"\nFAIL ({len(FAILS)})")
        for f in FAILS:
            print(" -", f)
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
