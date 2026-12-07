"""The planner's graph, read from the kg_* tables in Postgres (plan R8). Stream 5's planner is not edited.

`load(programme)` returns what `experiments.kg.kglib.load(programme)` returns: {program, courses, nodes, edges},
edge keys `from`/`to` (Postgres has `src`/`dst`). A `cs` programme (cse, aids) loads the `cs` graph plus the `common`
part; `me` loads `me` plus `common`.

What migration 009 covers: `elective_slots` (kg_programme_slots) and each course's L-T-P-C and summer flag.
What it does not cover, and how this module fills the gap:
- `base_source()` (SOURCE.json, the stream 4 commit the files came from): the tables hold no commit, so it says
  "postgres" and counts the rows instead.
- `program.program_name` and `department` (program.json): not in Postgres; a small table of the three programmes below.
- topic nodes' `source` (syllabus or inferred): kg_skills has it, kg_topics doesn't, so topics get None.
- `status` on question, note and goal nodes (proposed or approved): not in Postgres, so it is left out.
- a node's programme `course_id`: if its defining course is unavailable or unstored, use the lowest local
  course id above it via part_of.
Still on disk, and not covered by R8: `realdata.load_external` (kg/cs/ext and goals.json) and the cards sample.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from prototype.api import db
from prototype.api.config import ROOT
from prototype.api.engine2.picker import TRUSTED

PROGRAMMES = {  # program.json minus semesters and electives (not in Postgres)
    "cse": ("B.Tech in Computer Science and Engineering", "Computer Science and Engineering", "cs"),
    "aids": ("B.Tech in Artificial Intelligence and Data Science", "Computer Science and Engineering", "cs"),
    "me": ("B.Tech in Mechanical Engineering", "Mechanical Engineering", "me"),
    "econ": ("BS in Economics", "Humanities and Social Sciences", "econ"),
}
SHARED = "common"
WEIGHTED = ("tests", "covers", "needs")  # the edge types whose graph.json edge carries `w`


def _num(x):
    """Decimal or float to the int or float JSON would hold: 10 not 10.0, 2.5 as 2.5."""
    if x is None:
        return None
    f = float(x)
    return int(f) if f == int(f) else f


def _rows(conn, sql, args=()):
    with conn.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def load(programme: str, conn=None) -> dict:
    """The graph for one programme. `conn` is an open psycopg connection with dict rows; default is the app's."""
    if conn is None:
        with db.cursor() as cur:
            return load(programme, cur.connection)
    if programme not in PROGRAMMES:
        raise KeyError(f"unknown programme {programme!r}: {sorted(PROGRAMMES)}")
    name, dept, main = PROGRAMMES[programme]
    graphs = [main, SHARED]

    courses = _rows(
        conn,
        "SELECT id, name, course_type, semester, ltpc, credits, summer FROM kg_courses "
        "WHERE %s = ANY(programmes) AND course_type <> 'External' ORDER BY semester, id", (programme,))
    out_courses = []
    for c in courses:
        d = {"course_id": c["id"], "course_name": c["name"], "course_type": c["course_type"],
             "semester": c["semester"], "ltpc": c["ltpc"], "credits": _num(c["credits"])}
        if c["summer"]:
            d["summer"] = True
        out_courses.append(d)
    wanted = {c["course_id"] for c in out_courses}

    # every part_of edge of the two graphs: walk down from the programme's courses
    raw = _rows(
        conn,
        "SELECT e.src, e.dst, e.type, e.w FROM kg_edges e JOIN kg_nodes n ON n.id = e.src "
        "WHERE n.graph = ANY(%s) AND e.type <> 'same_as' ORDER BY e.id", (graphs,))
    kids = defaultdict(list)
    for e in raw:
        if e["type"] == "part_of":
            kids[e["dst"]].append(e["src"])
    seen, stack = set(), list(wanted)
    while stack:
        for k in kids.get(stack.pop(), ()):
            if k not in seen:
                seen.add(k)
                stack.append(k)

    # Skills store the defining course (009). Topics and skills defined elsewhere use local part_of coverage.
    skill_rows = {r["id"]: r for r in _rows(
        conn, "SELECT n.id, s.name, s.source, s.course_id, true AS leaf FROM kg_skills s JOIN kg_nodes n ON n.id = s.id "
        "WHERE n.graph = ANY(%s) UNION ALL "
        "SELECT n.id, t.name, NULL, NULL, false FROM kg_topics t JOIN kg_nodes n ON n.id = t.id "
        "WHERE n.graph = ANY(%s) AND t.kind = 'topic'", (graphs, graphs))}
    parents = defaultdict(list)
    for e in raw:
        if e["type"] == "part_of":
            parents[e["src"]].append(e["dst"])
    memo: dict[str, set] = {}

    def up(i):
        if i in memo:
            return memo[i]
        memo[i] = set()
        acc = set()
        for p in parents.get(i, ()):
            acc |= {p} if p in wanted else up(p)
        memo[i] = acc
        return acc

    nodes = []
    for i in sorted(seen):
        r = skill_rows.get(i)
        if r is None:
            continue
        cid = r["course_id"] if r["course_id"] in wanted else min(up(i))
        nodes.append({"id": i, "name": r["name"], "source": r["source"], "course_id": cid, "is_leaf": r["leaf"]})

    # Authored questions can join a course through a direct test of one of its skill leaves.
    generated_course = {}
    for edge in raw:
        skill = skill_rows.get(edge["dst"])
        if edge["type"] == "tests" and edge["dst"] in seen and skill and skill["leaf"]:
            generated_course.setdefault(edge["src"], skill["course_id"])

    # A paper belongs to its source document's course, and a derived question to its note's course.
    for q in _rows(
        conn,
        "SELECT q.id, q.source, q.format, q.trust, s.marks, COALESCE(d.course_code, dn.course_code) AS course_id, "
        "q.bank_version = (SELECT max(version) FROM bank_releases) AS active_bank "
        "FROM kg_questions q JOIN kg_nodes n ON n.id = q.id "
        "LEFT JOIN kg_question_sources s ON s.question_id = q.id LEFT JOIN documents d ON d.id = s.document_id "
        "LEFT JOIN kg_edges de ON de.src = q.id AND de.type = 'derived_from' "
        "LEFT JOIN kg_notes nn ON nn.id = de.dst LEFT JOIN documents dn ON dn.id = nn.document_id "
        # a question that needs a missing figure never enters the engine's item pool (R-039)
        "WHERE q.kind = 'question' AND NOT q.needs_figure AND n.graph = ANY(%s) ORDER BY q.id", (graphs,)):
        course = q["course_id"]
        if (course is None and q["source"] == "generated" and q["trust"] in TRUSTED
                and q["format"] in ("mcq", "msq", "numeric") and q["active_bank"]):
            course = generated_course.get(q["id"])
        if course in wanted:
            nodes.append({"id": q["id"], "type": "question", "course_id": course, "source_kind": q["source"],
                          "format": q["format"], "marks": _num(q["marks"])})
    # GENERATE_QUESTION=on: judge-verified generated items join as questions on their skill's course (qgen_bank.py)
    from prototype.api import qgen_bank

    generated_edges = []
    with conn.cursor() as cur:
        generated = qgen_bank.fetch(cur)
    for g in generated:
        r = skill_rows.get(g["skill"])
        cid = (r["course_id"] if r else None) or (min(up(g["skill"])) if up(g["skill"]) else None)
        if g["skill"] in seen and cid in wanted:
            nodes.append({"id": g["id"], "type": "question", "course_id": cid, "source_kind": "derived",
                          "format": qgen_bank.fmt(g), "marks": None})
            generated_edges.append({"from": g["id"], "type": "tests", "to": g["skill"], "w": 1.0})
    for n in _rows(
        conn,
        "SELECT k.id, k.name, d.course_code AS course_id FROM kg_notes k JOIN kg_nodes n ON n.id = k.id "
        "JOIN documents d ON d.id = k.document_id WHERE n.graph = ANY(%s) ORDER BY k.id", (graphs,)):
        if n["course_id"] in wanted:
            nodes.append({"id": n["id"], "type": "note", "course_id": n["course_id"], "title": n["name"]})
    for g in _rows(
        conn,
        "SELECT k.id, k.name FROM kg_goals k JOIN kg_nodes n ON n.id = k.id WHERE n.graph = %s ORDER BY k.id", (main,)):
        nodes.append({"id": g["id"], "type": "goal", "name": g["name"]})

    ids = {n["id"] for n in nodes}
    edges = []
    for e in raw:
        if e["src"] in ids and (e["dst"] in ids or e["dst"] in wanted):
            d = {"from": e["src"], "type": e["type"], "to": e["dst"]}
            if e["type"] in WEIGHTED:
                d["w"] = round(float(e["w"]), 4)
            edges.append(d)
    edges += generated_edges
    # graph.json's order, which ties in the planner can follow: part_of and requires by (from, to), then the item
    # edges (stable), then each goal's `needs` by weight, heaviest first, then id
    rank = {"part_of": 0, "requires": 1, "tests": 2, "derived_from": 2, "covers": 3, "needs": 4}
    edges.sort(key=lambda e: (rank[e["type"]], e["from"], e["to"]) if e["type"] in ("part_of", "requires")
               else (rank[e["type"]], e["from"], -e["w"], e["to"]) if e["type"] == "needs" else (rank[e["type"]],))
    return {"program": {"program_id": programme, "program_name": name, "department": dept},
            "courses": out_courses, "nodes": nodes, "edges": edges}


def elective_slots(programme: str, conn=None) -> dict[str, str]:
    """course code -> elective slot (DE-I ...), from kg_programme_slots; what realdata.elective_slots reads from program.json."""
    sql = "SELECT slot, course_id FROM kg_programme_slots WHERE programme = %s ORDER BY slot, course_id"
    if conn is None:
        with db.cursor() as cur:
            cur.execute(sql, (programme,))
            rows = cur.fetchall()
    else:
        rows = _rows(conn, sql, (programme,))
    # Economics specialisations span semesters 7-8 and share courses (HSX58 is in two tracks), so their three track
    # lists are one elective group, SPEC, whose size comes from the published rule (R049, see make_world).
    return {r["course_id"]: (SPEC if programme == "econ" and r["slot"].startswith("Spec-") else r["slot"]) for r in rows}


SPEC = "Spec"  # the BS Economics specialisation electives (R049: at least four courses in semesters VII-VIII)


def _spec_rule():
    from experiments.prototype_1_3.rules import REAL_RULES

    release = REAL_RULES.get("academic_rules")
    return release.scalar("elective_specialisation") if release else None


def spec_size() -> int | None:
    """How many specialisation courses the published release requires (R049), or None when it is not verified."""
    row = _spec_rule()
    return row.row["value"]["min_courses"] if row else None


def spec_tracks(conn=None) -> dict[str, list[str]]:
    """The specialisation tracks (R049's names) -> their courses, from kg_programme_slots' Spec-* lists. A named
    specialisation takes all its courses from one track."""
    sql = "SELECT slot, course_id FROM kg_programme_slots WHERE programme = 'econ' AND slot LIKE 'Spec-%%' ORDER BY slot, course_id"
    if conn is None:
        with db.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    else:
        rows = _rows(conn, sql)
    row = _spec_rule()
    names = row.row["value"]["tracks"] if row else []
    out: dict[str, list[str]] = {}
    for r in rows:
        suffix = r["slot"].removeprefix("Spec-")
        # R049 names the tracks ("Finance & Risk Management"); the slot lists carry a short form ("Finance-Risk")
        name = next((n for n in names if n.split()[0].casefold() == suffix.split("-")[0].casefold()), suffix)
        out.setdefault(name, []).append(r["course_id"])
    return out


def base_source(conn=None) -> dict:
    """Stand-in for kglib.base_source(): Postgres holds no commit, so name the source and count its nodes."""
    sql = "SELECT graph, count(*) AS n FROM kg_nodes GROUP BY graph ORDER BY graph"
    if conn is None:
        with db.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    else:
        rows = _rows(conn, sql)
    return {"commit": "postgres", "ref": "kg_* tables", "nodes": {r["graph"]: r["n"] for r in rows}}


ALSO = ("me", "aids", "econ")  # programmes merged into the planner graph beside the main one, each student held to its own (programmes.py)


def merge(main: dict, other: dict) -> dict:
    """Two programme graphs as one: courses, nodes and edges unioned (the shared `common` graph appears in both)."""
    out = {**main, "courses": list(main["courses"]), "nodes": list(main["nodes"]), "edges": list(main["edges"])}
    have_c = {c["course_id"] for c in out["courses"]}
    have_n = {n["id"] for n in out["nodes"]}
    have_e = {(e["from"], e["to"], e["type"]) for e in out["edges"]}
    out["courses"] += [c for c in other["courses"] if c["course_id"] not in have_c]
    out["nodes"] += [n for n in other["nodes"] if n["id"] not in have_n]
    out["edges"] += [e for e in other["edges"] if (e["from"], e["to"], e["type"]) not in have_e]
    return out


def course_programmes(conn=None) -> dict[str, list[str]]:
    sql = "SELECT id, programmes FROM kg_courses WHERE course_type <> 'External'"
    if conn is None:
        with db.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    else:
        rows = _rows(conn, sql)
    return {r["id"]: list(r["programmes"] or []) for r in rows}


def _join_goal_needs(graph: dict, conn) -> None:
    # A goal and its target can be visible in different programme views.
    # Each load drops edges with a missing endpoint, so recover them after the merge.
    goals = [n["id"] for n in graph["nodes"] if n.get("type") == "goal"]
    leaves = [n["id"] for n in graph["nodes"] if n.get("is_leaf")]
    have = {(e["from"], e["to"]) for e in graph["edges"] if e["type"] == "needs"}
    rows = _rows(
        conn, "SELECT src, dst, w FROM kg_edges WHERE type = 'needs' "
        "AND src = ANY(%s) AND dst = ANY(%s) ORDER BY src, w DESC, dst", (goals, leaves)
    )
    graph["edges"].extend(
        {"from": row["src"], "to": row["dst"], "type": "needs", "w": round(float(row["w"]), 4)}
        for row in rows
        if (row["src"], row["dst"]) not in have
    )


def make_world(program: str = "cse", goals_from: str = "kg", conn=None, also=ALSO):
    """real_run.make_world with the graph and the elective slots from Postgres. Returns (KnowledgeGraph, card leaves).
    `also`: further programmes whose curricula join the graph (Mechanical), each student planned against their own."""
    from experiments.prototype_1_3 import realdata as R
    from experiments.prototype_1_3.graph import KnowledgeGraph
    from prototype.api import goal_graphs

    if conn is None:
        with db.cursor() as cur:
            return make_world(program, goals_from, cur.connection, also)

    also = tuple(p for p in dict.fromkeys(also) if p != program)
    g = load(program, conn)
    slots = elective_slots(program, conn)
    for p in also:
        g = merge(g, load(p, conn))
        slots = {**elective_slots(p, conn), **slots}
    if also:
        _join_goal_needs(g, conn)
    cards = R.load_cards()
    idx = R.GraphIndex(g)
    c2l = R.card_leaves(cards, idx)
    size = spec_size()
    if size is None:  # no verified rule says how many: leave the specialisation courses out of the slots, as before
        slots = {c: s for c, s in slots.items() if s != SPEC}
    seed = R.build_seed(g, cards, goals_from, slots=slots, external_root=ROOT / "kg" / "cs")
    if size is not None and SPEC in slots.values():
        seed["slot_sizes"] = {SPEC: size}
        seed["slot_tracks"] = {SPEC: spec_tracks(conn)}  # never mix tracks: R049's named specialisation
    if also:
        seed["course_programmes"] = course_programmes(conn)
        seed["programmes_loaded"] = [program, *also]
    kg = KnowledgeGraph(goal_graphs.merge_into(seed))  # founder and design goals' outside material
    c2l, _outside = R.extend_card_leaves(c2l, kg)  # every goal's cards, not only the 23 sample ones (fix 4)
    return kg, c2l
