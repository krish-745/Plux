"""Transcript cohort R001-R0xx: students built to test the ordinance rules (stream 2, tech-pm).

Run:   python evals/cohort/pull.py && python evals/students/records.py
Check: python evals/students/check_records.py

Why a separate cohort. S001-S060 and N01-N03 are pinned for the T010 freeze (17 Nov), events.yaml and stream 5's
pull, so they don't change. These students are new and have their own seed per id, so adding them moved nothing.

What they cover (the ask of 2026-11-14, items 1-7, 8-11, 12-13, 15-16, 19-20):
- a full transcript for every earlier semester, every course graded, codes and credits from the graph extract;
- SPI and CPI per semester, worked out from the grades (ordinance 13.x, with the assumptions marked below);
- CPI in the watch band (5.0 to under 5.5), just under 5.0, under 5.0 two semesters running, and recovered;
- an F in a core course repeated, an F in a DE replaced in its group, a DD repeated (better grade counts for CPI),
  and the transitional I and X;
- overload: CPI 8.0 or more from semester 5 (allowed), and the two near misses;
- over the six-lecture and four-lab course limit (7.3);
- delayed students with their own remaining semesters, up to twelve (10.1);
- one DE per group, six DEs in all; slots left and credit headroom worked out from the plan and 8.4(b);
- only planable goals, and claims and quizzes only on cards that have graph topics;
- a dated evidence log (quiz, exercise, exam) with scripted contrasts: strong vs weak quiz, overclaim, underclaim,
  rapid guessing, fail twice.

The app reads records/; the harness reads hidden/records/ (the expected standing, overload, load and repeat results).
Deterministic: same code and same catalogue extract, same bytes.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
CAT = HERE.parent / "cohort" / "catalogue"
SEED = 15_2026
TODAY = "2026-11-14"  # odd (autumn) semester under way: every R student is in an odd semester

# ---- ordinance numbers (origin/wbs/5.1-research experiments/prototype_1/ordinance.py, clause in each comment)
MIN_CPI = 5.0  # 12.1(a)
WATCH_MARGIN = 0.5  # the prototype's own margin, not a clause: needs the leads' yes
OVERLOAD_FROM_SEM, OVERLOAD_MIN_CPI = 5, 8.0  # 8.4(c)
MAX_CREDITS = 28.0  # 8.4(b), graph scale (7.1)
MAX_CONTACT = 32  # 8.4(b): L + T + P per week
MAX_LECTURE, MAX_LAB = 6, 4  # 7.3
MIN_CREDITS = 16.0  # 8.4(b), "normally"; one scale: 1 per lecture, 1 per tutorial, 0.5 per lab hour (7.1)
NORMAL_SEMS, MAX_SEMS = 8, 12  # 10.1

# ---- from the ordinance (clauses as stream 5 read them, 2026-11-14 version)
SOURCED = {
    "grade_letters": "AA 10, AB 9, BB 8, BC 7, CC 6, CD 5, DD 4, F 0 (13.1)",
    "f_counts": "F credits count at 0 in both SPI and CPI (13.7)",
    "repeat": "A repeated course: the new grade for SPI, the better grade for CPI (8.7, 13.5)",
    "transitional": "I and X are left out of SPI and CPI for now, and become F if not converted in time (13.3(c), 13.8)",
}
# ---- assumptions, each with an owner (none of these is in git as a source)
ASSUMED = {
    "evidence_weight": "Assessment weight per signal: exam 1.0, check 0.5, quiz 0.4, exercise 0.2. Owner: tech-pm",
    "lecture_or_lab": "A course with L > 0 is a lecture course; a course with P > 0 also counts once as a lab. "
                      "7.3 doesn't say how L-T-P-mixed courses count. Owner: tech-3",
    "de_semester": "DE groups run in the semester the graph gives (DE-I 6, DE-II and DE-III 7, DE-IV to DE-VI 8). "
                   "Owner: tech-3",
    "dates": "Odd semesters end 30 Nov, even semesters end 31 May; semester 1 starts in July of the entry year. "
             "Owner: tech-3",
}
WEIGHT = {"exam": 1.0, "check": 0.5, "quiz": 0.4, "exercise": 0.2}  # ASSUMED["evidence_weight"]
LETTER = {10: "AA", 9: "AB", 8: "BB", 7: "BC", 6: "CC", 5: "CD", 4: "DD", 0: "F"}

# Cards with graph topics (evals/cohort/crosswalk.yaml graph_leaves > 0) and the courses that teach them.
GRAPH_CARDS = ["arrays", "recursion", "search_trees", "graphs", "scheduling", "databases", "networks"]
COURSE_CARDS = {"CSX02": ["arrays"], "CSX03": ["arrays", "search_trees"], "CSX06": ["recursion", "graphs"],
                "CSX12": ["databases"], "CSX19": ["scheduling"], "CSX20": ["networks"]}


def load_catalogue():
    p = CAT / "cs.json"
    if not p.exists():
        sys.exit("no catalogue extract: run python evals/cohort/pull.py first")
    pins = json.loads((CAT / "pins.json").read_text(encoding="utf-8"))
    return json.loads(p.read_text(encoding="utf-8")), pins["cs_graph"]


def ltp(c):
    l, t, p, _ = c["ltpc"].split("-")
    return float(l), float(t), float(p)


def sem_end(entry_year: int, s: int) -> str:
    y = entry_year + s // 2
    return f"{y}-05-31" if s % 2 == 0 else f"{y}-11-30"


# ---------------------------------------------------------------- the cases
# cpi: target CPI at the end of each listed semester (others are drawn near `base`).
# acts: {semester: [(code, letter-or-'F'/'I'/'X')]} forced grades; repeat: (code, in_semester, letter).
SPECS = [
    {"id": "R001", "case": ["watch"], "prog": "cse", "sem": 5, "base": 5.6, "cpi": {4: 5.25}},
    {"id": "R002", "case": ["watch"], "prog": "aids", "sem": 5, "base": 5.7, "cpi": {4: 5.45}, "goal": "ai_engineer"},
    {"id": "R003", "case": ["watch"], "prog": "cse", "sem": 7, "base": 5.8, "cpi": {6: 5.05}},
    {"id": "R004", "case": ["below"], "prog": "cse", "sem": 5, "base": 5.2, "cpi": {3: 5.15, 4: 4.92}},
    {"id": "R005", "case": ["below"], "prog": "aids", "sem": 3, "base": 5.6, "cpi": {2: 4.85}},
    {"id": "R006", "case": ["may_not_continue"], "prog": "cse", "sem": 5, "base": 5.0, "cpi": {3: 4.8, 4: 4.7}},
    {"id": "R007", "case": ["may_not_continue", "backlog"], "prog": "cse", "sem": 7, "base": 5.2,
     "cpi": {5: 4.9, 6: 4.85}, "acts": {5: [("CSX20", "F")]}},
    {"id": "R008", "case": ["recovered"], "prog": "cse", "sem": 5, "base": 5.4, "cpi": {3: 4.9, 4: 5.3}},
    {"id": "R009", "case": ["f_core_repeated", "better_grade_counts"], "prog": "cse", "sem": 7, "base": 6.8,
     "acts": {3: [("CSX07", "F")]}, "repeat": [("CSX07", 5, "BC")]},
    {"id": "R010", "case": ["f_core_open", "backlog"], "prog": "aids", "sem": 5, "base": 6.5,
     "acts": {4: [("CSX12", "F")]}},
    {"id": "R011", "case": ["f_elective_replaced", "delayed", "backlog"], "prog": "cse", "sem": 9, "base": 7.0,
     "acts": {5: [("CSX20", "F")], 6: [("CSX29", "F")]}, "replace": [("CSX29", "CSX31", 8, "BB")],
     "register_backlogs": True},
    {"id": "R012", "case": ["dd_repeated", "better_grade_counts"], "prog": "cse", "sem": 7, "base": 6.6,
     "acts": {4: [("CSX11", "DD")]}, "repeat": [("CSX11", 6, "BB")]},
    {"id": "R013", "case": ["repeat_worse_grade", "better_grade_counts"], "prog": "aids", "sem": 7, "base": 7.1,
     "acts": {3: [("CSX09", "CD")]}, "repeat": [("CSX09", 5, "DD")]},
    {"id": "R014", "case": ["transitional_I"], "prog": "cse", "sem": 5, "base": 7.4, "acts": {4: [("CSX13", "I")]}},
    {"id": "R015", "case": ["transitional_X"], "prog": "aids", "sem": 7, "base": 6.9, "acts": {6: [("CSX26", "X")]}},
    {"id": "R016", "case": ["overload_allowed"], "prog": "cse", "sem": 7, "base": 8.6, "cpi": {6: 8.55},
     "extra": 1},
    {"id": "R017", "case": ["overload_too_early"], "prog": "cse", "sem": 3, "base": 8.8, "cpi": {2: 8.7}, "extra": 1},
    {"id": "R018", "case": ["overload_cpi_short"], "prog": "aids", "sem": 7, "base": 7.95, "cpi": {6: 7.96},
     "extra": 1, "goal": "ai_engineer"},
    {"id": "R019", "case": ["overload_allowed", "high_cpi"], "prog": "aids", "sem": 5, "base": 9.1, "cpi": {4: 9.05},
     "extra": 1, "goal": "ai_engineer"},
    {"id": "R020", "case": ["over_lecture_limit", "delayed", "backlog"], "prog": "cse", "sem": 9, "base": 5.9,
     "acts": {5: [("CSX19", "F"), ("CSX22", "F")], 6: [("CSX25", "F")],
                              8: [("CSX48", "F"), ("CSX52", "F"), ("CSX57", "F")], 7: [("CSX40", "F")]},
     "register_backlogs": True},
    {"id": "R021", "case": ["over_lab_limit", "backlog"], "prog": "cse", "sem": 3, "base": 5.8,
     "acts": {1: [("PHX01", "F"), ("CEX01", "F"), ("EEX02", "F")]}, "register_backlogs": True},
    {"id": "R022", "case": ["delayed", "f_elective_replaced", "backlog"], "prog": "cse", "sem": 11, "base": 5.7,
     "acts": {7: [("CSX36", "F")], 8: [("CSX50", "F")]}, "replace": [("CSX36", "CSX37", 9, "CC")],
     "register_backlogs": True},
    # evidence-over-time scripts (the cases live in evidence_log; transcripts are ordinary)
    {"id": "R023", "case": ["quiz_conflict"], "prog": "cse", "sem": 5, "base": 7.2},
    {"id": "R024", "case": ["overclaim"], "prog": "cse", "sem": 3, "base": 6.4},
    {"id": "R025", "case": ["underclaim"], "prog": "aids", "sem": 5, "base": 8.2, "goal": "ai_engineer"},
    {"id": "R026", "case": ["rapid_guesser"], "prog": "cse", "sem": 5, "base": 6.9},
    {"id": "R027", "case": ["fails_check_twice"], "prog": "cse", "sem": 3, "base": 6.2},
    {"id": "R028", "case": ["full_degree_des", "delayed", "backlog"], "prog": "cse", "sem": 9, "base": 7.6,
     "acts": {6: [("CSX27", "F")]}, "register_backlogs": True},
    {"id": "R029", "case": ["transitional_I"], "prog": "cse", "sem": 7, "base": 7.0, "acts": {6: [("CSX25", "I")]}},
    {"id": "R030", "case": ["transitional_lapsed", "backlog"], "prog": "cse", "sem": 5, "base": 6.8,
     "acts": {3: [("CSX09", "I>F")]}},
    {"id": "R031", "case": ["transitional_X"], "prog": "aids", "sem": 5, "base": 6.4, "acts": {4: [("CSX12", "X")]}},
]


# ---------------------------------------------------------------- building
class Student:
    def __init__(self, spec, cat, pin):
        self.s, self.cat, self.pin = spec, cat, pin
        self.rng = random.Random(f"{SEED}-{spec['id']}-records")
        self.C = cat["courses"]
        self.plan = cat["programmes"][spec["prog"]]
        assert spec["sem"] % 2 == 1, "November is an odd semester"
        self.entry = 2026 - (spec["sem"] - 1) // 2
        self.rows = []  # every attempt, in order

    # which courses fall in semester s (plan, then the DE groups by the graph's semester)
    def planned(self, s):
        out = list(self.plan["semesters"].get(str(s), []))
        forced = {c for v in self.s.get("acts", {}).values() for c, _ in v}
        for g, codes in self.plan["electives"].items():
            pick = [c for c in codes if c in self.C]
            if pick and self.C[pick[0]]["semester"] == s:
                out.append(next((c for c in pick if c in forced), None) or self.rng.choice(pick))
        return out

    def row(self, code, s, gp, attempt=1, note=None):
        c = self.C[code]
        r = {"code": code, "title": c["course_name"], "type": c["course_type"], "credits": c["credits"],
             "ltpc": c["ltpc"], "semester": s, "attempt": attempt,
             "grade": gp if isinstance(gp, str) else LETTER[gp],
             "grade_point": None if isinstance(gp, str) else gp,
             "source": "transcript", "strength": "strong", "as_of": sem_end(self.entry, s)}
        if note:
            r["note"] = note
        group = next((g for g, cs in self.plan["electives"].items() if code in cs), None)
        if group:
            r["de_group"] = group
        self.rows.append(r)
        return r

    def build_transcript(self):
        sp = self.s
        acts = {s: dict(v) for s, v in sp.get("acts", {}).items()}
        repeats = {(s, code): g for code, s, g in sp.get("repeat", [])}
        replaces = {(s, new): (old, g) for old, new, s, g in sp.get("replace", [])}
        done = sp["sem"] - 1
        # delayed students: the plan ran out at 8; the extra semesters hold repeats, replacements and leftovers
        free = []  # grades the nudge may move: every drawn grade since the last CPI target
        for s in range(1, done + 1):
            for code in self.planned(s) if s <= NORMAL_SEMS else []:
                forced = acts.get(s, {}).get(code)
                if forced and forced.endswith(">F"):  # transitional grade not converted in time (13.3(c), 13.8)
                    r = self.row(code, s, 0, note=f"{forced[0]} not converted in time")
                    r["was"] = forced[0]
                elif forced:
                    gp = 0 if forced == "F" else forced if forced in ("I", "X") else \
                        {v: k for k, v in LETTER.items()}[forced]
                    r = self.row(code, s, gp)
                else:
                    r = self.row(code, s, self.draw(sp["base"]))
                    free.append(r)
            for (rs, code), g in repeats.items():
                if rs == s:
                    gp = {v: k for k, v in LETTER.items()}[g]
                    self.row(code, s, gp, attempt=2, note="repeat")
            for (rs, new), (old, g) in replaces.items():
                if rs == s:
                    # the failed DE is replaced by another course of the same group (8.7)
                    self.row(new, s, {v: k for k, v in LETTER.items()}[g], note=f"replaces {old}")
            if s in sp.get("cpi", {}):
                self.nudge(free, s, sp["cpi"][s])
                got = cpi_at(self.rows, s)
                assert abs(got - sp["cpi"][s]) <= 0.05, f"{sp['id']}: CPI {got} after semester {s}, wanted {sp['cpi'][s]}"
                free = []

    def draw(self, base):
        return int(round(min(10, max(4, self.rng.gauss(base, 0.9)))))

    def nudge(self, free, s, target):
        for _ in range(400):
            now = cpi_at(self.rows, s)
            if now is not None and abs(now - target) <= 0.03:
                return
            step = 1 if now < target else -1
            # move the latest semester first, so earlier semesters keep their own story
            cand = [r for r in free if 4 <= r["grade_point"] + step <= 10]
            last = max((r["semester"] for r in cand), default=None)
            cand = [r for r in cand if r["semester"] == last] or cand
            if not cand:
                return
            r = self.rng.choice(cand)
            r["grade_point"] += step
            r["grade"] = LETTER[r["grade_point"]]

    # ---------------------------------------------------------- visible profile
    def visible(self):
        sp = self.s
        sem = sp["sem"]
        rec = semester_record(self.rows, sem - 1)
        cpi_now = rec[-1]["cpi"] if rec else None
        open_f = open_backlogs(self.rows)
        reg = self.registration(open_f, cpi_now)
        used = {r["de_group"] for r in self.rows if r.get("de_group") and r["grade_point"] and r["grade_point"] > 0}
        goal = sp.get("goal", "sde")
        claims, diag, log = self.evidence(goal)
        p = {
            "id": sp["id"], "synthetic": True,
            "programme": {"name": self.plan["name"], "branch": sp["prog"], "in_mvp": True},
            "year": (sem + 1) // 2, "semester": sem, "entry_year": self.entry,
            "semesters_left": {"normal": max(0, NORMAL_SEMS - sem + 1), "max": MAX_SEMS - sem + 1,
                               "source": "derived", "rule": "10.1"},
            "transcript_shared": True,
            "cgpa": {"value": cpi_now, "source": "transcript", "strength": "strong",
                     "as_of": rec[-1]["as_of"] if rec else TODAY, "rule": "worked out from courses_completed"},
            "semester_record": rec,
            "courses_completed": self.rows,
            "backlogs": open_f,
            "registered_this_semester": reg,
            "goal": {"type": goal, "journey": "ai" if goal == "ai_engineer" else "sde", "supported": True,
                     "source": "self_declared", "strength": "weak", "as_of": TODAY},
            "skill_claims": claims,
            "diagnostic": diag,
            "evidence_log": log,
            "constraints": {
                "de_groups_left": {"value": sorted(set(self.plan["electives"]) - used), "source": "derived",
                                   "rule": "six DE groups, one course each (curriculum, graph extract)"},
                "hours_per_week": {"value": self.rng.choice([4, 6, 8, 10]), "source": "self_declared", "strength": "weak",
                                   "as_of": TODAY},
                "credit_headroom_this_sem": {"value": round(MAX_CREDITS - sum(self.C[x["code"]]["credits"] for x in reg), 1),
                                             "source": "derived", "rule": "8.4(b): 28 credits a semester"},
                "eligibility": [{"what": "course CGPA cut-offs", "value": None, "source": "none",
                                 "reason": "not in the ordinance or the graph; the curriculum document has them",
                                 "owner": "tech-3"}],
            },
            "catalogue_ref": f"origin/wbs/4.1-skill-graph@{self.pin[:7]} via evals/cohort/pull.py",
        }
        return p

    def group_of(self, code):
        return next((g for g, cs in self.plan["electives"].items() if code in cs), None)

    def registration(self, open_f, cpi_now):
        """This semester's courses, each with why it is there: plan, backlog or extra (8.4(c) overload ask)."""
        sp, sem = self.s, self.s["sem"]
        passed = {self.group_of(r["code"]) for r in self.rows if (r["grade_point"] or 0) > 0} - {None}
        reg = [{"code": c, "why": "plan"} for c in self.planned(sem) if c in self.C and self.group_of(c) not in passed]             if sem <= NORMAL_SEMS else []
        if sp.get("register_backlogs"):
            reg = [{"code": c, "why": "backlog"} for c in open_f] + [x for x in reg if x["code"] not in open_f]
        if sp.get("extra"):  # one course beyond the plan: a DE from a group not passed and not already registered
            taken = passed | {self.group_of(x["code"]) for x in reg}
            g = next(g for g in self.plan["electives"] if g not in taken)
            reg.append({"code": next(c for c in self.plan["electives"][g] if c in self.C), "why": "extra"})
        return reg

    def evidence(self, goal):
        """Claims, diagnostics and a dated log on graph-backed cards, with the scripted contrasts."""
        r, sp = self.rng, self.s
        truth = {c: round(min(0.95, max(0.05, r.gauss((sp["base"] - 4) / 6, 0.15))), 2) for c in GRAPH_CARDS}
        self.truth = truth
        cards = r.sample(GRAPH_CARDS, 3)
        bias = 0.35 if "overclaim" in sp["case"] else -0.3 if "underclaim" in sp["case"] else 0.0
        lv = lambda m: "beginner" if m < 0.35 else "intermediate" if m < 0.7 else "advanced"
        claims = [{"card": c, "level": lv(min(1, max(0, truth[c] + bias))), "source": "self_declared",
                   "strength": "weak", "as_of": TODAY} for c in cards]
        diag, log = [], []

        def quiz(card, day, score, n=10, attempts=1, spent=None, kind="quiz"):
            exp = n * 1.5
            e = {"date": f"2026-{8 + day // 30:02d}-{1 + day % 30:02d}", "card": card, "items": n,
                 "score_pct": score, "attempts": attempts, "time_spent_mins": spent if spent is not None else
                 round(exp * r.uniform(0.8, 1.3), 1), "expected_time_mins": exp, "signal": kind,
                 "source": "diagnostic" if kind == "quiz" else kind, "strength": "strong" if kind != "exercise" else "medium",
                 "weight": WEIGHT[kind]}
            log.append(e)
            return e

        for i, c in enumerate(cards):
            sc = int(round(100 * min(1, max(0, truth[c] + r.gauss(0, 0.05)))))
            e = quiz(c, 5 + 10 * i, sc)
            diag.append({"card": c, "score_pct": sc, "source": "diagnostic", "strength": "strong", "as_of": e["date"]})
        c0 = cards[0]
        if "quiz_conflict" in sp["case"]:
            quiz(c0, 40, 92)
            quiz(c0, 48, 31)
        if "rapid_guesser" in sp["case"]:
            for d in (50, 52, 54):
                quiz(c0, d, r.randint(20, 35), spent=round(r.uniform(1.0, 2.5), 1))
        if "fails_check_twice" in sp["case"]:
            quiz(c0, 44, 38, kind="check")
            quiz(c0, 51, 41, attempts=2, kind="check")
        quiz(cards[1], 60, int(round(100 * truth[cards[1]])), n=4, kind="exercise")
        if sp["sem"] > 1:
            code = next((x["code"] for x in self.rows if x["code"] in COURSE_CARDS), None)
            if code:
                last = [x for x in self.rows if x["code"] == code][-1]
                log.append({"date": last["as_of"], "card": COURSE_CARDS[code][0], "items": None,
                            "score_pct": None if last["grade_point"] is None else last["grade_point"] * 10,
                            "attempts": last["attempt"], "time_spent_mins": None, "expected_time_mins": None,
                            "signal": "exam", "course": code, "source": "transcript", "strength": "strong",
                            "weight": WEIGHT["exam"]})
        log.sort(key=lambda e: e["date"])
        return claims, diag, log

    # ---------------------------------------------------------- hidden expectations
    def hidden(self, vis):
        rec = vis["semester_record"]
        lows = 0
        standing = []
        for x in rec:
            st = standing_of(x["cpi"], lows)
            lows = lows + 1 if x["cpi"] is not None and x["cpi"] < MIN_CPI else 0
            standing.append({"after_semester": x["semester"], "cpi": x["cpi"], "level": st})
        reg = [x["code"] for x in vis["registered_this_semester"]]
        lec = sum(1 for c in reg if ltp(self.C[c])[0] > 0)
        lab = sum(1 for c in reg if ltp(self.C[c])[2] > 0)
        credits = sum(self.C[c]["credits"] for c in reg)
        contact = sum(sum(ltp(self.C[c])) for c in reg)
        cpi = vis["cgpa"]["value"]
        return {
            "id": self.s["id"], "synthetic": True,
            "read_by": "eval harness only; the app under test must never read this file",
            "cases": self.s["case"],
            "expect": {
                "standing_now": standing[-1]["level"] if standing else "unknown",
                "standing_by_semester": standing,
                "overload_allowed": bool(cpi is not None and cpi >= OVERLOAD_MIN_CPI and self.s["sem"] >= OVERLOAD_FROM_SEM),
                "asks_overload": bool(self.s.get("extra")),
                "lecture_courses": lec, "lab_courses": lab,
                "over_lecture_limit": lec > MAX_LECTURE, "over_lab_limit": lab > MAX_LAB,
                "credits_registered": credits, "contact_hours": contact,
                "over_credit_limit": credits > MAX_CREDITS, "over_contact_limit": contact > MAX_CONTACT,
                "open_backlogs": vis["backlogs"],
                "transitional": [r["code"] for r in self.rows if r["grade"] in ("I", "X")],
                "semesters_left_max": vis["semesters_left"]["max"],
            },
            "mastery": self.truth,
            "sourced": SOURCED,
            "assumed": ASSUMED,
        }


# ---------------------------------------------------------------- rules (also used by the check)
def counted(rows, upto):
    """The rows that count for CPI after semester `upto`: per course (or DE group, once replaced), the best grade."""
    best = {}
    for r in rows:
        if r["semester"] > upto or r["grade_point"] is None:
            continue  # I and X: transitional, left out
        key = r.get("de_group") or r["code"]
        if key not in best or r["grade_point"] > best[key]["grade_point"]:
            best[key] = r
    return list(best.values())


def cpi_at(rows, upto):
    rs = counted(rows, upto)
    cr = sum(r["credits"] for r in rs)
    return round(sum(r["grade_point"] * r["credits"] for r in rs) / cr, 2) if cr else None


def spi_at(rows, s):
    rs = [r for r in rows if r["semester"] == s and r["grade_point"] is not None]
    cr = sum(r["credits"] for r in rs)
    return round(sum(r["grade_point"] * r["credits"] for r in rs) / cr, 2) if cr else None


def semester_record(rows, upto):
    out = []
    for s in range(1, upto + 1):
        taken = [r for r in rows if r["semester"] == s]
        if not taken:
            continue
        out.append({"semester": s, "credits_registered": sum(r["credits"] for r in taken),
                    "credits_earned": sum(r["credits"] for r in taken if (r["grade_point"] or 0) > 0),
                    "spi": spi_at(rows, s), "cpi": cpi_at(rows, s), "as_of": taken[0]["as_of"]})
    return out


def open_backlogs(rows):
    cleared = {r.get("de_group") or r["code"] for r in rows if (r["grade_point"] or 0) > 0}
    return sorted({r["code"] for r in rows if r["grade_point"] == 0 and (r.get("de_group") or r["code"]) not in cleared})


def standing_of(cpi, earlier_low):
    """12.1(a), the same levels as the prototype's ordinance.standing."""
    if cpi is None:
        return "unknown"
    if cpi < MIN_CPI:
        return "may_not_continue" if earlier_low >= 1 else "below"
    return "watch" if cpi < MIN_CPI + WATCH_MARGIN else "ok"


# ---------------------------------------------------------------- main
def dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "# SYNTHETIC: generated by evals/students/records.py, not a real student\n"
    path.write_text(text + yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=120),
                    encoding="utf-8", newline="\n")


def build_all():
    cat, pin = load_catalogue()
    out = []
    for spec in SPECS:
        st = Student(spec, cat, pin)
        st.build_transcript()
        vis = st.visible()
        out.append((vis, st.hidden(vis)))
    return out


def main():
    for d in (HERE / "records", HERE / "hidden" / "records"):
        for f in d.glob("R*.yaml") if d.exists() else []:
            f.unlink()
    for vis, hid in build_all():
        dump(HERE / "records" / f"{vis['id']}.yaml", vis)
        dump(HERE / "hidden" / "records" / f"{vis['id']}.yaml", hid)
    print(f"wrote {len(SPECS)} transcript-cohort students to records/ and hidden/records/")


if __name__ == "__main__":
    main()
