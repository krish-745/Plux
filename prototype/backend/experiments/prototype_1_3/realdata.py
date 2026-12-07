"""Real team data in the prototype's shapes (an experiment, stream 5).

Reads, never copies, what other streams own:
- stream 4's graph (`experiments/kg`): leaf skills, `requires`, courses, and the question and note tags.
- stream 2's synthetic students (`evals/students`, pulled by `pull_students.sh` into git-ignored `data/real/`).
- the sample card map in `engine/data/cards.sample.json` (T007), which turns journeys into goals.

Every number or rule that is this module's own choice sits in a named constant below, so a reader can
see which part of the integration is data and which part is a guess.
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

import yaml

from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3 import ordinance as O

ROOT = Path(__file__).resolve().parents[2]
CARDS_SAMPLE = ROOT / "engine" / "data" / "cards.sample.json"
STUDENTS_DIR = Path(__file__).resolve().parent / "data" / "real" / "students"
ALIAS_FILE = STUDENTS_DIR.parent / "course_alias.json"

# ---- choices made here, not found in the data ----
GOAL_LEVEL = 0.70  # the mock seed's level for a goal topic
SUPPORT_WEIGHT = 0.5  # a support card counts half of a core card; stretch cards are left out (engine weight 0)
MIN_PREREQ_LINKS = None  # None: no course-to-course prerequisites are invented (leaf `requires` still apply). An int N: a course needs another when N of its leaves require that course's leaves
UNKNOWN_GRADE = None  # the course is complete, with no grade on record
LEGACY_UNKNOWN_GRADE = 0.5  # older profiles stored a bare pass for an undisclosed grade
READING_MINUTES = 20  # one note
EXERCISE_MINUTES = 30  # one past question worked through (unused since question_minutes; kept for reference)
EXERCISE_FLOOR_MINUTES = 10  # a worked exercise with its solution read takes at least this
QUIZ_MINUTES = 10  # mock-style fallback only; real questions take their minutes from question_minutes()
# Question time. The graph has no time per question, so it is estimated: marks x MINUTES_PER_MARK where the question
# has marks (past papers), else the median marks of its format x MINUTES_PER_MARK. 1.8 is a 100-mark end-semester
# paper over 3 hours: an assumption until the real exam durations are known (the graph does not hold them).
MINUTES_PER_MARK = 1.8
MIN_QUESTION_MINUTES = 2
QUICK_FORMATS = ("mcq", "msq", "short")  # what a check asks first (product call, 2026-11-14)
CLAIM_LEVEL = {
    "beginner": 0.25,
    "intermediate": 0.55,
    "advanced": 0.85,
}  # midpoints of the generator's 0.35 / 0.70 cut-offs
# The profile's resource_style -> the planner's modalities (StudentProfile.preferred_modalities). The planner knows
# short_video (videos first in a topic's resources), reading (a text that teaches first) and practice (practice first).
MODALITIES = ("short_video", "reading", "practice")
RESOURCE_STYLE_MODALITIES = {
    "video_only": ["short_video"],
    "text_first": ["reading"],
    "maths_first": ["reading"],
    "code_first": ["practice", "reading"],
    "maths_plus_code": ["reading", "practice"],
    "ai_generated_practice": ["practice"],
}
DEFAULT_MODALITIES = ["short_video"]  # StudentProfile's own default, for a profile that names no style


def modalities(prefs: dict | None) -> list[str]:
    """A profile's learning preference as the planner's modalities. A language barrier on videos drops video."""
    prefs = prefs or {}
    style = (prefs.get("resource_style") or {}).get("value")
    out = list(RESOURCE_STYLE_MODALITIES.get(style, DEFAULT_MODALITIES))
    if (prefs.get("video_language_barrier") or {}).get("value") is True:
        out = [m for m in out if m != "short_video"] or ["reading"]
    return out


# Harness goal type -> planner goal ID.
TYPE_GOAL = {
    "sde": "GOAL_SDE",
    "ai_engineer": "GOAL_AI",
    "startup": "GOAL_FOUNDER",
    "product_role": "GOAL_FOUNDER",
    "designer": "GOAL_DESIGNER",
    "quant": "GOAL_QUANT",
    "gate_cs": "GOAL_GATE_CS",
    "higher_studies": "GOAL_HIGHER_STUDIES",
    "finance_consulting": "GOAL_FINANCE",
    "civil_services": "GOAL_CIVIL_SERVICES",
}
# the harness names the journeys sde, ai, product, designer; the engine sample calls product "founder"
JOURNEY_OF_GOAL = {"GOAL_SDE": "sde", "GOAL_FOUNDER": "product", "GOAL_AI": "ai", "GOAL_DESIGNER": "designer"}
ENGINE_JOURNEY = {"founder": "product"}
GOAL_NAMES = {
    "GOAL_SDE": "Software engineer",
    "GOAL_FOUNDER": "Product or founder",
    "GOAL_AI": "AI engineer",
    "GOAL_DESIGNER": "Designer",
    "GOAL_HIGHER_STUDIES": "Higher studies",
    "GOAL_GATE_CS": "GATE Computer Science",
    "GOAL_QUANT": "Quantitative trading and research",
    "GOAL_FINANCE": "Finance or consulting",
    "GOAL_CIVIL_SERVICES": "Civil services",
}
# A department elective of the only branch we have (CSE) is an elective choice for everyone else, and the solver's
# slot cap applies only to Open_Elective. Mapping DE to Dept_Elective left the cap unused (found on S025).
COURSE_TYPE = {"Core": "Core", "DE": "Open_Elective", "IDE": "Open_Elective", "Minor": "Minor", "HSS": "Open_Elective"}


# Data exceptions on graph 1d32a5d, each to be settled by its owner:
# - CSX65 (summer internship, 0-0-12) runs in the summer, so it adds no weekly contact hours to semester 7. Counted,
#   it puts semester 7 at 36 hours, over the ordinance's 32 (8.4(b)), for every CSE student.
# - IKX01 joined the first year in that graph, after stream 2 made the synthetic students, so none has it on record.
#   As an 8.4(a) prerequisite it would block every third-year course for every student. It stays a compulsory course
#   (a backlog where its semester has passed) but does not gate the third year until the students are regenerated.
# - CSX64 (capstone, semester 6), CSX65 (summer internship) and CSX66 (project I, semester 7) are cores of the graph
#   that the generator's CSE catalogue (evals/students/generate.py CSE_CORE) never had, so no record can show them.
SUMMER_COURSES = {"CSX65"}
NOT_YET_ON_STUDENT_RECORDS = {"IKX01", "CSX64", "CSX65", "CSX66"}


class GraphIndex:
    """Parent and child maps over a kg graph.json, with leaves per node and per course."""

    def __init__(self, graph: dict):
        self.nodes = {n["id"]: n for n in graph["nodes"] if n.get("type") not in ("question", "note", "goal")}
        self.children: dict[str, list[str]] = defaultdict(list)
        for e in graph["edges"]:
            if e["type"] == "part_of":
                self.children[e["to"]].append(e["from"])
        self._leaves: dict[str, list[str]] = {}

    def leaves(self, node: str) -> list[str]:
        """Leaf skills under a topic or a course id, in a stable order."""
        if node in self._leaves:
            return self._leaves[node]
        if self.nodes.get(node, {}).get("is_leaf"):
            out = [node]
        else:
            out, seen, stack = [], set(), [node]
            while stack:
                x = stack.pop()
                for c in self.children.get(x, []):
                    if c in seen or c not in self.nodes:
                        continue
                    seen.add(c)
                    (out.append(c) if self.nodes[c].get("is_leaf") else stack.append(c))
            out.sort()
        self._leaves[node] = out
        return out


def load_cards(path: Path = CARDS_SAMPLE) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["cards"]


def card_leaves(cards: list[dict], idx: GraphIndex) -> dict[str, list[str]]:
    """Card id -> its leaf skills. Topics the graph doesn't have are skipped, and reported by `check_cards`."""
    out = {}
    for c in cards:
        ls = sorted({lf for t in c["topics"] if t in idx.nodes for lf in idx.leaves(t)})
        out[c["id"]] = ls
    return out


CARD_UNITS = ROOT / "kg" / "packs" / "cards.yaml"  # stream 4's card-to-skill crosswalk for every goal's cards


def load_card_units(path: Path = CARD_UNITS) -> dict[str, list[str]]:
    """Card id -> the KG skill ids it covers, across every goal pack (quant, designer, founder, upsc, ms, gate).
    A card in two packs (customer_interviews: founder and designer) gets the union. Empty when the file is absent."""
    if not path.exists():
        return {}
    out: dict[str, set[str]] = {}
    for cards in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).values():
        for card, spec in (cards or {}).items():
            out.setdefault(card, set()).update((spec or {}).get("units") or [])
    return {c: sorted(u) for c, u in out.items()}


def extend_card_leaves(c2l: dict[str, list[str]], kg: KnowledgeGraph,
                       units: dict[str, list[str]] | None = None) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """The sample card map covers 23 cards (SDE and founder topics), so a quant, design or AI claim never became a
    belief. Add each card's crosswalk units: in-course skills (kg.micro) join the card's leaves, and skills outside
    the syllabus (a goal's ext targets: founder, design, quant drills) come back apart, as (leaves, outside)."""
    units = load_card_units() if units is None else units
    ext = {t for targets in kg.ext_goal_targets.values() for t in targets}
    leaves = {c: list(v) for c, v in c2l.items()}
    outside: dict[str, list[str]] = {}
    for card, us in units.items():
        inside = [u for u in us if u in kg.micro]
        if inside:
            leaves[card] = sorted(set(leaves.get(card, [])) | set(inside))
        out = [u for u in us if u in ext and u not in kg.micro]
        if out:
            outside[card] = out
    return leaves, outside


def check_cards(cards: list[dict], idx: GraphIndex) -> list[str]:
    return [f"card {c['id']}: topic {t} not in the graph" for c in cards for t in c["topics"] if t not in idx.nodes]


def harness_journeys(path: Path | None = None) -> dict[str, dict[str, str]] | None:
    """Card -> journey -> C or S from the harness's `cards.yaml` (the app may read it), or None if not pulled."""
    path = path or STUDENTS_DIR / "cards.yaml"
    if not path.exists():
        return None
    return {cid: c["journeys"] for cid, c in load_yaml(path)["cards"].items()}


def _journey_weights(
    cards: list[dict], c2l: dict[str, list[str]], harness: dict[str, dict[str, str]] | None
) -> dict[str, dict[str, float]]:
    """Journey -> leaf -> weight: 1.0 for a core card, 0.5 for a support card; stretch cards are left out.

    Topics come from the engine sample's card map. Which journeys a card belongs to comes from the harness's
    `cards.yaml` when it is pulled (it names all four journeys); otherwise from the engine sample (sde and founder).
    """
    w = {"C": 1.0, "S": SUPPORT_WEIGHT}
    out: dict[str, dict[str, float]] = defaultdict(dict)
    for c in cards:
        if harness is not None:
            member = harness.get(c["id"], {})
        else:
            member = {
                ENGINE_JOURNEY.get(j["journey_id"], j["journey_id"]): {"core": "C", "support": "S"}.get(j["weight"], "")
                for j in c["journeys"]
            }
        for journey, level in member.items():
            if level not in w:
                continue
            for lf in c2l[c["id"]]:
                out[journey][lf] = max(out[journey].get(lf, 0.0), w[level])
    return out


KG_GOAL = {  # stream 4's goal nodes
    "goal_software_engineer": "GOAL_SDE",
    "goal_ai_engineer": "GOAL_AI",
    "goal_gate_cs": "GOAL_GATE_CS",
    "goal_quant": "GOAL_QUANT",
}


def kg_goal_weights(graph: dict, leafset: set[str]) -> dict[str, dict[str, float]]:
    """Goal id -> leaf -> relevance, from the graph's `needs` edges (model-rated, `proposed` until checked)."""
    out: dict[str, dict[str, float]] = defaultdict(dict)
    for e in graph["edges"]:
        if e["type"] == "needs" and e["from"] in KG_GOAL and e["to"] in leafset:
            out[KG_GOAL[e["from"]]][e["to"]] = float(e["w"])
    return out


def elective_slots(program_id: str) -> dict[str, str]:
    """course code -> DE slot (DE-I..DE-VI), from the programme file's `electives`. Empty if there is none."""
    from experiments.kg import kglib

    path = kglib.GRAPHS / program_id / "program.json"
    if not path.exists():
        return {}
    electives = json.loads(path.read_text(encoding="utf-8")).get("electives", {})
    return {code: slot for slot, codes in electives.items() for code in codes}


def format_median_marks(graph: dict) -> dict[str, float]:
    """Median marks per question format, over the questions that have marks."""
    import statistics

    by: dict[str, list[float]] = defaultdict(list)
    for n in graph["nodes"]:
        if n.get("type") == "question" and n.get("marks") is not None:
            by[n.get("format") or "?"].append(float(n["marks"]))
    return {f: statistics.median(v) for f, v in by.items()}


def question_minutes(node: dict, medians: dict[str, float]) -> tuple[int, str]:
    """(minutes, basis) for one question node: from its marks, else from its format's median marks."""
    if node.get("marks") is not None:
        marks, basis = float(node["marks"]), "marks"
    elif node.get("format") in medians:
        marks, basis = medians[node["format"]], "format median"
    else:
        return QUIZ_MINUTES, "default"
    return max(MIN_QUESTION_MINUTES, round(marks * MINUTES_PER_MARK)), basis


def load_external(graph_dir: str = "cs", *, root: Path | None = None) -> dict:
    """External material (stream 4, D016): `<graph>/ext/`. Returns learning resources (by skill), the skills only the
    external areas define (with their prerequisites), and each goal's external targets from `goals.json`.
    Empty when the graph has no `ext/` folder."""
    from experiments.kg import kglib

    root = root if root is not None else kglib.BASE / graph_dir
    if not (root / "ext").is_dir():
        return {"learning": [], "ext_skills": [], "ext_goal_targets": {}}
    skills: dict[str, dict] = {}

    def walk(n: dict, parent: str) -> None:
        kids = n.get("children")
        if kids:
            for c in kids:
                walk(c, n.get("name", parent))
        elif "ref" not in n:
            skills[n["id"]] = {"id": n["id"], "name": n["name"], "area": parent, "requires": list(n.get("requires", []))}

    # graph 4de3343 named these area_*.json; graph fa769de names them x_l1_*.json (same shape)
    skill_files = sorted({*(root / "ext" / "courses").glob("area_*.json"), *(root / "ext" / "courses").glob("x_l1_*.json")})
    for f in skill_files:
        for t in json.loads(f.read_text(encoding="utf-8"))["topics"]:
            walk(t, t.get("name", ""))
    learning = []
    for f in sorted((root / "ext" / "resources").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        course = d["course"]["name"]
        for r in d["resources"]:
            if not r.get("url"):
                continue
            for cv in r["covers"]:
                learning.append(
                    dict(id=r["id"], skill=cv["skill"], role=r["role"], title=r["title"], url=r["url"],
                         licence=r.get("licence"), w=float(cv["w"]), course=course)
                )
    goals = json.loads((root / "goals.json").read_text(encoding="utf-8"))
    targets = {
        gid: {s["skill"]: float(s["w"]) for s in g["skills"] if s["skill"] in skills}
        for g in goals
        if (gid := EXT_GOAL.get(g["id"]))
    }
    return {"learning": learning, "ext_skills": list(skills.values()), "ext_goal_targets": targets}


EXT_GOAL = KG_GOAL


def build_seed(
    graph: dict,
    cards: list[dict] | None = None,
    goals_from: str = "kg",
    slots: dict[str, str] | None = None,
    external: bool = True,
    external_root: Path | None = None,
) -> dict:
    """A full prototype seed from stream 4's graph: leaves, courses, resources and journey goals.

    Academic rules are resolved by the planner at registration time. Keep the legacy first-year gate tagged
    separately from course prerequisite links, so a different programme never inherits this curriculum's gate.
    """
    cards = load_cards() if cards is None else cards
    idx = GraphIndex(graph)
    leaves = sorted(i for i, n in idx.nodes.items() if n.get("is_leaf"))
    leafset = set(leaves)

    # leaf prerequisites; a requirement on a topic means all of its leaves
    req: dict[str, set[str]] = {lf: set() for lf in leaves}
    for e in graph["edges"]:
        if e["type"] == "requires" and e["from"] in leafset:
            req[e["from"]].update(x for x in idx.leaves(e["to"]) if x in leafset and x != e["from"])

    # which course owns each leaf (the course that defines it)
    owner = {lf: idx.nodes[lf]["course_id"] for lf in leaves}
    by_course = {c["course_id"]: c for c in graph["courses"]}
    if slots is None:
        slots = elective_slots(graph.get("program", {}).get("program_id", ""))
    sem = {k: c["semester"] for k, c in by_course.items()}

    # ordinance 8.4(a): every first-year course is passed before a third-year course
    first_year_core = {
        k
        for k, c in by_course.items()
        if c["semester"] <= O.FIRST_YEAR_LAST_SEM and c["course_type"] == "Core" and k not in NOT_YET_ON_STUDENT_RECORDS
    }
    courses = []
    for code, c in sorted(by_course.items()):
        taught = idx.leaves(code)
        links: dict[str, int] = defaultdict(int)
        for lf in taught:
            for r in req.get(lf, ()):
                d = owner.get(r)
                if d and d != code and sem.get(d, 99) < sem[code]:
                    links[d] += 1
        # a summer course (the graph's summer flag: CSX65, MEX59, HSX65) runs before the term: no weekly contact hours
        summer = code in SUMMER_COURSES or c.get("summer")
        hours = 0.0 if summer else sum(float(x) for x in c["ltpc"].split("-")[:3])
        courses.append(
            dict(
                code=code,
                title=c["course_name"],
                credits=c["credits"],
                semester_offered="Odd" if c["semester"] % 2 else "Even",
                course_type=COURSE_TYPE.get(c["course_type"], "Open_Elective"),
                mode=(c.get("mode") or "").strip().casefold() or None,
                min_cgpa=0.0,
                semester=c["semester"],
                weekly_workload_hrs=hours,
                elective_slot=slots.get(code),
                first_year_prereqs=sorted(first_year_core - {code}) if c["semester"] >= O.THIRD_YEAR_FIRST_SEM else [],
                prereqs=sorted(
                    {d for d, n in links.items() if MIN_PREREQ_LINKS is not None and n >= MIN_PREREQ_LINKS}
                    | (first_year_core - {code} if c["semester"] >= O.THIRD_YEAR_FIRST_SEM else set())
                ),
                teaches={lf: (1.0 if idx.nodes[lf].get("source") == "syllabus" else 0.8) for lf in taught},
            )
        )

    # resources: a note that covers the leaf, and the past questions that test it
    notes_for: dict[str, list[tuple[float, str]]] = defaultdict(list)
    qs_for: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for e in graph["edges"]:
        if e["type"] == "covers" and e["to"] in leafset:
            notes_for[e["to"]].append((-e.get("w", 0.0), e["from"]))
        elif e["type"] == "tests" and e["to"] in leafset:
            qs_for[e["to"]].append((-e.get("w", 0.0), e["from"]))
    qnode = {n["id"]: n for n in graph["nodes"] if n.get("type") == "question"}
    medians = format_median_marks(graph)
    resources = []
    for lf in leaves:
        if notes_for[lf]:
            n = sorted(notes_for[lf])[0][1]
            resources.append(
                dict(
                    id=f"note_{n}__{lf}",
                    micro=lf,
                    activity="reading",
                    minutes=READING_MINUTES,
                    source=f"kg:{n}",
                    passive=True,
                    time_basis="default",
                )
            )
        qs = [q for _, q in sorted(qs_for[lf])]
        if qs:
            # the exercise: a worked question, a longer format where there is one
            ex = next((q for q in qs if qnode.get(q, {}).get("format") not in QUICK_FORMATS), qs[0])
            mins, basis = question_minutes(qnode.get(ex, {}), medians)
            resources.append(
                dict(
                    id=f"ex_{ex}__{lf}",
                    micro=lf,
                    activity="active_exercise",
                    minutes=max(mins, EXERCISE_FLOOR_MINUTES),
                    source=f"kg:{ex}",
                    passive=False,
                    format=qnode.get(ex, {}).get("format"),
                    time_basis=basis,
                )
            )
            # every question that tests the leaf is a quiz item, quick formats first; checks draw on these
            quiz = [q for q in qs if q != ex] or [ex]
            quiz.sort(key=lambda q: qnode.get(q, {}).get("format") not in QUICK_FORMATS)
            for q in quiz:
                mins, basis = question_minutes(qnode.get(q, {}), medians)
                resources.append(
                    dict(
                        id=f"quiz_{q}__{lf}",
                        micro=lf,
                        activity="quiz_item",
                        minutes=mins,
                        source=f"kg:{q}",
                        passive=False,
                        format=qnode.get(q, {}).get("format"),
                        time_basis=basis,
                    )
                )

    # goals from journeys; a journey the card map doesn't cover gets a goal with no topic map
    jw = _journey_weights(cards, card_leaves(cards, idx), harness_journeys())
    kgw = kg_goal_weights(graph, leafset) if goals_from == "kg" else {}
    goals = []
    for gid in GOAL_NAMES:
        # stream 4's rated `needs` edges where the graph has them (sde, ai); the card map for the other journeys
        wts = kgw.get(gid) or jw.get(JOURNEY_OF_GOAL.get(gid, ""), {})
        goals.append(
            dict(id=gid, name=GOAL_NAMES[gid], targets={lf: GOAL_LEVEL for lf in wts}, weights=dict(wts), milestones=[])
        )
    ext = load_external(root=external_root) if external else {"learning": [], "ext_skills": [], "ext_goal_targets": {}}
    # a learning resource for a skill the graph knows (a CSE leaf or an external skill); anything else is dropped
    known = leafset | {s["id"] for s in ext["ext_skills"]}
    ext["learning"] = [r for r in ext["learning"] if r["skill"] in known]
    return dict(
        learning=ext["learning"],
        ext_skills=ext["ext_skills"],
        ext_goal_targets=ext["ext_goal_targets"],
        programme=graph.get("program", {}).get("program_name"),
        first_year_courses=sorted(first_year_core),
        note="seed from stream 4's graph; goals from the graph's needs edges (sde, ai), else engine/data/cards.sample.json; invented parts: realdata.py",
        micro=[dict(id=lf, requires=sorted(req[lf])) for lf in leaves],
        courses=courses,
        resources=resources,
        goals=goals,
        milestones=[],
        mutex=[],
        substitutes=[],
    )


# ---- students ----


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def student_ids(root: Path = STUDENTS_DIR) -> list[str]:
    roots = (root, root / "cohort150")
    return sorted(
        {
            p.stem
            for cohort_root in roots
            for sub in ("profiles", "named")
            for p in (cohort_root / sub).glob("*.yaml")
        }
    )


def _visible_student_path(sid: str, root: Path) -> tuple[Path, Path]:
    """Return the app-visible profile and its scoring-only hidden truth, if the id is published."""
    if sid not in student_ids(root):
        raise ValueError(f"unknown visible student id: {sid}")
    for cohort_root in (root, root / "cohort150"):
        for sub in (("named", "profiles") if sid.startswith("N") else ("profiles", "named")):
            profile = cohort_root / sub / f"{sid}.yaml"
            if profile.is_file():
                return profile, cohort_root / "hidden" / f"{sid}.yaml"
    raise ValueError(f"unknown visible student id: {sid}")


def read_visible_student(sid: str, root: Path = STUDENTS_DIR) -> dict:
    """Read only a published visible profile; hidden and held-out paths are never app-readable."""
    profile_path, _ = _visible_student_path(sid, root)
    return load_yaml(profile_path)


def read_student(sid: str, root: Path = STUDENTS_DIR) -> tuple[dict, dict]:
    """(visible profile, hidden truth). The profile is what the app may read; the truth is for scoring only."""
    profile_path, hidden_path = _visible_student_path(sid, root)
    return load_yaml(profile_path), load_yaml(hidden_path)


def load_aliases(path: Path = ALIAS_FILE) -> dict[str, str]:
    """Real course code -> graph alias; empty if not built (then codes are used as they are)."""
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def is_strong_diagnostic(d: dict) -> bool:
    """A diagnostic the student took (source diagnostic) with strong evidence: the kind that can prove a topic. Course
    grades and self-claims are never this."""
    return d.get("source", "diagnostic") == "diagnostic" and d.get("strength") == "strong" and d.get("score_pct") is not None


def profile_dict(p: dict, kg: KnowledgeGraph, c2l: dict[str, list[str]], aliases: dict[str, str] | None = None) -> dict:
    """A harness profile as a `StudentProfile` dict. Only fields the app may see are read.

    Courses outside the graph are dropped (the profile counts them in `courses_outside_kb`). A completed course with
    no grade shown gets UNKNOWN_GRADE. A card claim becomes a claim on each leaf of that card.
    """
    c = p["constraints"]
    aliases = load_aliases() if aliases is None else aliases
    done = {}
    for x in p["courses_completed"]:
        code = aliases.get(x["code"], x["code"])
        if code in kg.courses:
            gp = x.get("grade_point")
            if gp is not None and gp < O.PASS_GRADE_POINT:
                continue  # an F is not a completed course (ordinance 13.2)
            done[code] = round(gp / 10.0, 3) if gp is not None else UNKNOWN_GRADE
    claims: dict[str, float] = {}
    for cl in p.get("skill_claims", []):
        for lf in c2l.get(cl["card"], []):
            claims[lf] = max(claims.get(lf, 0.0), CLAIM_LEVEL[cl["level"]])
    scores: dict[str, list[float]] = {}
    strong: dict[str, list[float]] = {}
    as_of: dict[str, str] = {}
    for d in p.get("diagnostic") or []:  # an earlier diagnostic: per card score, a prior on each of its leaves
        if d.get("score_pct") is None:
            continue
        for lf in c2l.get(d["card"], []):
            scores.setdefault(lf, []).append(float(d["score_pct"]) / 100.0)
            if is_strong_diagnostic(d):
                strong.setdefault(lf, []).append(float(d["score_pct"]) / 100.0)
            if d.get("as_of"):
                as_of[lf] = max(as_of.get(lf, ""), str(d["as_of"]))
    prior_diagnostic = {lf: round(sum(v) / len(v), 3) for lf, v in sorted(scores.items())}
    diagnostic_strong = {lf: round(sum(v) / len(v), 3) for lf, v in sorted(strong.items())}
    cg = p["cgpa"]["value"]
    raw_goal = p["goal"].get("type")
    hours = c["hours_per_week"]["value"]
    out = dict(
        student_id=p["id"],
        programme=p["programme"]["name"],
        year=p["year"],
        cgpa=float(cg) if cg is not None else 0.0,  # not disclosed
        cgpa_known=cg is not None,
        goal_id=TYPE_GOAL.get(raw_goal, ""),
        declared_goal_raw=raw_goal if raw_goal not in (None, "undecided") else None,
        completed_courses=done,
        self_declared_skills=claims,
        prior_diagnostic=prior_diagnostic,
        diagnostic_strong=diagnostic_strong,
        diagnostic_as_of=dict(sorted(as_of.items())),
        remaining_open_electives=int(c["open_elective_slots_left"]["value"]),
        next_sem_credit_headroom=int(c["credit_headroom_next_sem"]["value"]),
        weekly_hours_available=float(hours) if hours is not None else 8.0,
        preferred_modalities=modalities(p.get("preferences")),
        current_semester=p["semester"],
        last_semester=8,
    )
    if c["open_elective_slots_left"].get("source") == "assumed":  # an assumed count: the programme's IDE slots ahead win
        from experiments.prototype_1_3 import macro
        from experiments.prototype_1_3.schemas import StudentProfile

        ahead = macro.open_slots_ahead(StudentProfile(**out), kg)
        if ahead is not None:
            out["remaining_open_electives"] = ahead
    done_elsewhere, unknown = _not_on_record(p, out, kg)
    if done_elsewhere or unknown:
        out["courses_not_on_record"] = sorted(done_elsewhere | unknown)
        for code in done_elsewhere:
            out["completed_courses"][code] = UNKNOWN_GRADE
    return out


def _not_on_record(p: dict, out: dict, kg: KnowledgeGraph) -> tuple[set[str], set[str]]:
    """Compulsory courses whose semester has passed but which the seed record cannot show, so they are not backlogs:
    (completed with no grade, not completed).

    1. Branch courses outside the graph when the profile was made. The generator wrote only the shared first year
       for a non-CSE student and counted each later branch course in `courses_outside_kb` (completed, grade not
       given). The graph now holds those programmes, so without this their past cores read as failed. They are
       counted as completed with no grade, earliest semester first, never more than `courses_outside_kb`, and never
       a course the record lists (a failed course there stays a backlog).
    2. NOT_YET_ON_STUDENT_RECORDS: joined the graph after the records were made. Not completed, not a backlog.
    3. No transcript shared: the record is unknown, not failed. Not completed, not a backlog (the app asks for it).
    """
    from experiments.prototype_1_3 import macro
    from experiments.prototype_1_3.schemas import StudentProfile

    req = macro.requirements(StudentProfile(**out), kg)  # the module attribute: programmes.install scopes it
    if not req.backlog_cores:
        return set(), set()
    if p.get("transcript_shared") is False and not p.get("courses_completed"):
        return set(), {c for c in req.backlog_cores if c not in set(p.get("backlogs") or [])}
    on_record = {x["code"] for x in p.get("courses_completed", [])} | set(p.get("backlogs") or [])
    aliases = load_aliases()
    on_record |= {aliases.get(c, c) for c in on_record}
    late = sorted((kg.courses[c].semester, c) for c in req.backlog_cores
                  if c not in on_record and c not in NOT_YET_ON_STUDENT_RECORDS
                  and (kg.courses[c].semester or 0) > O.FIRST_YEAR_LAST_SEM)
    budget = int(p.get("courses_outside_kb") or 0)
    done_elsewhere = {c for _, c in late[:budget]}
    return done_elsewhere, {c for c in req.backlog_cores if c in NOT_YET_ON_STUDENT_RECORDS and c not in on_record}


def leaf_truth(h: dict, c2l: dict[str, list[str]], all_leaves: list[str], seed: int = 0) -> dict[str, float]:
    """Hidden mastery per leaf. A leaf in a card gets the card's mastery; any other leaf gets the student's
    general ability. Both get small seeded noise (sd 0.05) so leaves of one card differ."""
    rng = random.Random(f"{h['id']}-{seed}")
    out: dict[str, float] = {}
    for card, m in h["mastery"].items():
        for lf in c2l.get(card, []):
            out[lf] = max(out.get(lf, 0.0), m)
    ga = h["general_ability"]
    return {lf: min(1.0, max(0.0, out.get(lf, ga) + rng.gauss(0, 0.05))) for lf in all_leaves}
