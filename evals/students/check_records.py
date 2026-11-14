"""Check the transcript cohort (records/, hidden/records/). Prints PASS or the failures; exit 1 on failure.

Recomputes SPI, CPI and standing from the course rows on its own (it does not call records.py's rule functions), so
a bug in the generator can't hide behind the same bug in the check. Codes and credits are checked against the
pulled graph extract when it is present (evals/cohort/catalogue/, git-ignored); without it that part is skipped.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import records  # noqa: E402  (only for SPECS, build_all and constants, never the rule functions)

FAILS: list[str] = []
LOAD: dict[str, dict] = {}  # per student, the registration measured here from the catalogue
POINTS = {"AA": 10, "AB": 9, "BB": 8, "BC": 7, "CC": 6, "CD": 5, "DD": 4, "F": 0, "I": None, "X": None}
NEED = {  # case -> at least this many students where it holds on the data
    "watch": 3, "below": 2, "may_not_continue": 2, "recovered": 1, "f_core_repeated": 1, "f_core_open": 1,
    "f_elective_replaced": 2, "dd_repeated": 1, "repeat_worse_grade": 1, "transitional_I": 2, "transitional_X": 2, "transitional_lapsed": 1,
    "overload_allowed": 2, "overload_too_early": 1, "overload_cpi_short": 1, "over_lecture_limit": 1,
    "over_lab_limit": 1, "delayed": 2, "quiz_conflict": 1, "overclaim": 1, "underclaim": 1, "rapid_guesser": 1,
    "fails_check_twice": 1, "full_degree_des": 1, "over_credit_limit": 1, "over_contact_limit": 1,
}


def ok(cond, msg):
    if not cond:
        FAILS.append(msg)


def load(d):
    return {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(d.glob("R*.yaml"))}


def best_rows(rows, upto):
    best = {}
    for r in rows:
        pts = POINTS[r["grade"]]
        if r["semester"] > upto or pts is None:
            continue
        key = r.get("de_group") or r["code"]
        if key not in best or pts > POINTS[best[key]["grade"]]:
            best[key] = r
    return best.values()


def wmean(rows):
    cr = sum(r["credits"] for r in rows)
    return round(sum(POINTS[r["grade"]] * r["credits"] for r in rows) / cr, 2) if cr else None


def levels(cpis):
    out, low = [], 0
    for c in cpis:
        if c < 5.0:
            out.append("may_not_continue" if low else "below")
            low = 1
        else:
            out.append("watch" if c < 5.5 else "ok")
            low = 0
    return out


def holds(case, v, h):
    """Each case, tested on the data rather than the tag."""
    rows, e = v["courses_completed"], h["expect"]
    lv = [x["level"] for x in e["standing_by_semester"]]
    log = v["evidence_log"]
    diag = {d["card"]: d["score_pct"] for d in v["diagnostic"]}
    claims = {c["card"]: c["level"] for c in v["skill_claims"]}
    rank = {"beginner": 0, "intermediate": 1, "advanced": 2}
    band = lambda s: 0 if s < 35 else 1 if s < 70 else 2
    repeats = [r for r in rows if r["attempt"] > 1]
    extra = any(x["why"] == "extra" for x in v["registered_this_semester"])
    load = LOAD[v["id"]]
    first = lambda r: next(x for x in rows if x["code"] == r["code"] and x["attempt"] == 1)
    match case:
        case "watch" | "below" | "may_not_continue":
            return case in lv
        case "recovered":
            return any(a in ("below", "may_not_continue") and b in ("ok", "watch") for a, b in zip(lv, lv[1:]))
        case "f_core_repeated":
            return any(first(r)["grade"] == "F" and r["type"] == "Core" and POINTS[r["grade"]] for r in repeats)
        case "f_core_open":
            return any(r["grade"] == "F" and r["type"] == "Core" and r["code"] in v["backlogs"] for r in rows)
        case "f_elective_replaced":
            fails = [r for r in rows if r["grade"] == "F" and r.get("de_group")]
            return any(x.get("de_group") == f["de_group"] and x["code"] != f["code"] and POINTS[x["grade"]]
                       for f in fails for x in rows)
        case "dd_repeated":
            return any(first(r)["grade"] == "DD" for r in repeats)
        case "repeat_worse_grade":
            return any(POINTS[r["grade"]] < POINTS[first(r)["grade"]] for r in repeats)
        case "better_grade_counts":
            return bool(repeats)
        case "transitional_lapsed":  # 13.3(c), 13.8: an I or X not converted in time is an F
            return any(r.get("was") in ("I", "X") and r["grade"] == "F" and r["code"] in v["backlogs"] for r in rows)
        case "transitional_I" | "transitional_X":
            return any(r["grade"] == case[-1] for r in rows)
        case "overload_allowed":
            return extra and v["cgpa"]["value"] >= 8.0 and v["semester"] >= 5
        case "overload_too_early":
            return extra and v["cgpa"]["value"] >= 8.0 and v["semester"] < 5
        case "overload_cpi_short":
            return extra and v["semester"] >= 5 and v["cgpa"]["value"] < 8.0
        case "high_cpi":
            return v["cgpa"]["value"] >= 8.0 and v["semester"] >= 5
        case "over_lecture_limit" | "over_lab_limit" | "over_credit_limit" | "over_contact_limit":
            return load[case]
        case "delayed":  # past semester 8 with something left to finish
            return v["semester"] > 8 and v["semesters_left"]["max"] == 12 - v["semester"] + 1 and                 bool(v["registered_this_semester"])
        case "backlog":
            return bool(v["backlogs"])
        case "quiz_conflict":
            q = [x for x in log if x["signal"] == "quiz"]
            return any(a["card"] == b["card"] and a["score_pct"] >= 85 and b["score_pct"] <= 35 for a in q for b in q)
        case "overclaim" | "underclaim":
            gaps = [rank[claims[c]] - band(s) for c, s in diag.items() if c in claims]
            return any(g > 0 for g in gaps) if case == "overclaim" else any(g < 0 for g in gaps)
        case "rapid_guesser":
            return sum(1 for x in log if x["time_spent_mins"] and x["time_spent_mins"] < 0.3 * x["expected_time_mins"]) >= 3
        case "fails_check_twice":
            return sum(1 for x in log if x["signal"] == "check" and x["score_pct"] < 50) >= 2
        case "full_degree_des":
            groups = {r["de_group"] for r in rows if str(r.get("de_group")).startswith("DE-") and POINTS[r["grade"]]}
            return len(groups) == 6
    return False


def main():
    vis, hid = load(HERE / "records"), load(HERE / "hidden" / "records")
    ok(len(vis) == len(records.SPECS) and vis.keys() == hid.keys(), "every record needs a hidden key, and only those")

    cat = None
    if (records.CAT / "cs.json").exists():
        cat = json.loads((records.CAT / "cs.json").read_text(encoding="utf-8"))
    xw = yaml.safe_load((HERE.parent / "cohort" / "crosswalk.yaml").read_text(encoding="utf-8"))
    graph_cards = {c for c, d in xw["cards"].items() if (d or {}).get("graph_leaves")}

    counts = {c: 0 for c in NEED}
    for sid, v in vis.items():
        h, sem, rows = hid[sid], v["semester"], v["courses_completed"]
        ok("mastery" not in v and "expect" not in v, f"{sid}: hidden fields in the visible file")
        ok(v["year"] == (sem + 1) // 2, f"{sid}: year {v['year']} doesn't match semester {sem}")
        # 1: every earlier semester (to 8) has courses; 2: every course has a real grade
        want = set(range(1, min(sem - 1, records.NORMAL_SEMS) + 1))
        ok(want <= {r["semester"] for r in rows}, f"{sid}: semesters missing from the transcript")
        for r in rows:
            ok(r["grade"] in POINTS and POINTS[r["grade"]] == r["grade_point"], f"{sid} {r['code']}: grade and point disagree")
            # 20: dates follow the semester
            y = v["entry_year"] + r["semester"] // 2
            ok(r["as_of"] == f"{y}-{'05-31' if r['semester'] % 2 == 0 else '11-30'}", f"{sid} {r['code']}: date {r['as_of']}")
            # 8: codes and credits from the graph
            if cat:
                c = cat["courses"].get(r["code"])
                ok(c is not None and c["credits"] == r["credits"] and c["ltpc"] == r["ltpc"]
                   and v["programme"]["branch"] in c["programmes"], f"{sid} {r['code']}: not in the graph as given")
        # 10: one DE per group (passing), six in all
        # 10: one course per elective slot (DE, HSS, IDE), and at most six DEs
        passed_el = [r for r in rows if r.get("de_group") and POINTS[r["grade"]]]
        ok(len(passed_el) == len({r["de_group"] for r in passed_el}), f"{sid}: two passing courses in one elective slot")
        ok(sum(1 for r in passed_el if r["de_group"].startswith("DE-")) <= 6, f"{sid}: more than six DEs")
        for e in v["evidence_log"]:
            ok(e.get("weight") in (1.0, 0.5, 0.4, 0.2), f"{sid}: evidence_log entry without an assessment weight")
        # 3, 4: SPI and CPI per semester, worked out here
        for x in v["semester_record"]:
            s = x["semester"]
            ok(x["spi"] == wmean([r for r in rows if r["semester"] == s and POINTS[r["grade"]] is not None]),
               f"{sid}: SPI for semester {s}")
            ok(x["cpi"] == wmean(list(best_rows(rows, s))), f"{sid}: CPI for semester {s}")
        ok(v["cgpa"]["value"] == v["semester_record"][-1]["cpi"], f"{sid}: CGPA isn't the last CPI")
        # 5: standing by semester (12.1(a))
        cp = [x["cpi"] for x in v["semester_record"]]
        ok([x["level"] for x in h["expect"]["standing_by_semester"]] == levels(cp), f"{sid}: standing sequence")
        # 19: own horizon
        ok(v["semesters_left"]["max"] == 12 - sem + 1, f"{sid}: semesters_left")
        # registration: recomputed from the catalogue, then compared with the hidden expectation
        if cat:
            reg = [cat["courses"][x["code"]] for x in v["registered_this_semester"]]
            lt = [[float(n) for n in c["ltpc"].split("-")[:3]] for c in reg]
            m = {"lecture_courses": sum(1 for l in lt if l[0] > 0), "lab_courses": sum(1 for l in lt if l[2] > 0),
                 "credits_registered": sum(c["credits"] for c in reg), "contact_hours": sum(sum(l) for l in lt)}
            for k, val in m.items():
                ok(h["expect"][k] == val, f"{sid}: hidden {k} {h['expect'][k]} != {val} from the catalogue")
            LOAD[sid] = {"over_lecture_limit": m["lecture_courses"] > 6, "over_lab_limit": m["lab_courses"] > 4,
                         "over_credit_limit": m["credits_registered"] > 28, "over_contact_limit": m["contact_hours"] > 32}
            ok(v["constraints"]["credit_headroom_this_sem"]["value"] == round(28 - m["credits_registered"], 1),
               f"{sid}: credit headroom")
            groups = {g: cs for g, cs in cat["programmes"][v["programme"]["branch"]]["electives"].items()}
            gof = lambda code: next((g for g, cs in groups.items() if code in cs), None)
            passed_g = {gof(r["code"]) for r in rows if POINTS[r["grade"]]} - {None}
            reg_g = [gof(x["code"]) for x in v["registered_this_semester"] if gof(x["code"])]
            ok(len(reg_g) == len(set(reg_g)) and not set(reg_g) & passed_g,
               f"{sid}: registration repeats a DE group, or one already passed")
            ok(set(v["constraints"]["de_groups_left"]["value"]) == set(groups) - passed_g, f"{sid}: DE groups left")
            ok({x["code"] for x in v["registered_this_semester"] if x["why"] == "backlog"} == set(v["backlogs"])
               or not any(x["why"] == "backlog" for x in v["registered_this_semester"]), f"{sid}: backlog registration")
        else:
            LOAD[sid] = {k: h["expect"][k] for k in ("over_lecture_limit", "over_lab_limit", "over_credit_limit",
                                                       "over_contact_limit")}
        # 12, 13: planable goal, claims and quizzes on graph-backed cards
        ok(v["goal"]["type"] in ("sde", "ai_engineer") and v["goal"]["supported"], f"{sid}: goal can't be planned")
        cards = {c["card"] for c in v["skill_claims"]} | {d["card"] for d in v["diagnostic"]} | \
                {e["card"] for e in v["evidence_log"]}
        ok(cards <= graph_cards, f"{sid}: cards without graph topics {cards - graph_cards}")
        # 14: every log entry carries the fields adaptation needs
        for e in v["evidence_log"]:
            ok({"date", "card", "items", "score_pct", "attempts", "time_spent_mins", "expected_time_mins", "signal"} <= e.keys(),
               f"{sid}: evidence_log entry missing fields")
        ok(v["evidence_log"] == sorted(v["evidence_log"], key=lambda e: e["date"]), f"{sid}: evidence_log out of order")
        for c in h["cases"]:
            ok(holds(c, v, h), f"{sid}: case '{c}' doesn't hold on the data")
        for c in NEED:
            counts[c] += holds(c, v, h)
    for c, n in NEED.items():
        ok(counts[c] >= n, f"case '{c}' holds in {counts[c]} students, need {n}")
    # determinism
    if cat:
        for v, h in records.build_all():
            ok(v == vis.get(v["id"]) and h == hid.get(v["id"]), f"{v['id']}: regenerating gives a different file")

    print(f"  {len(vis)} transcript-cohort students; cases: " + ", ".join(f"{c} {n}" for c, n in counts.items()))
    if not cat:
        print("  SKIP  graph codes, credits and determinism: no catalogue extract (python evals/cohort/pull.py)")
    for f in FAILS:
        print(f"  FAIL  {f}")
    print("PASS" if not FAILS else f"FAIL ({len(FAILS)})")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
