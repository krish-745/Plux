"""Load the checked kg/ JSON into Postgres (kg/SCHEMA.md, Postgres section; kb/migrations/004_graph.sql).

Called by `uv run --project kb python kg/build.py --load [--reset]` after every build check has passed.
- Fills the kg_* tables only when they are empty, so admin edits survive a restart; --reset empties and reloads them.
- One transaction: a failed load leaves the database as it was.
- Text (question, note, answers) comes from work/06_text/ when it exists; without it the text columns stay empty.
- Difficulty is the 1 to 10 rank of the model rating in work/10_difficulty/ratings.json (pipeline/DIFFICULTY.md);
  questions with no rating (stems) get none.
"""
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
try:
    from paths import WORK  # noqa: E402  work/<graph>/, see paths.py
except ImportError:  # a seed-only copy (build.py --load-seed) ships kg/ without pipeline/; text then comes from the seed
    WORK = Path(__file__).resolve().parent.parent / "work" / os.environ.get("FUNDA_GRAPH", "cs")

HERE = Path(__file__).resolve().parent
GRAPH = os.environ.get("FUNDA_GRAPH", "cs")  # the active graph (D014); build.py --graph sets it
ROOT = HERE / GRAPH
assert GRAPH in ("cs", "me", "econ", "founder", "design", "common"), GRAPH  # also guards the graph name pasted into the seed queries
TEXT = WORK / "06_text"


def _text(name):
    p = TEXT / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def difficulty_ranks(ratings, levels=10):
    """{id: raw score} -> {id: 1..10}, comparative and using every level.
    The distinct raw scores, in order, are split into 10 contiguous groups as close to equal size as possible (a dynamic
    programme over the cut points), so ties always share a value, the easiest group gets 1, the hardest gets 10, and no
    level is left empty. With fewer than 10 distinct scores, the groups are spread evenly over 1..10.
    (cume_dist left 1 and 2 empty; a stretched mid-rank still left 2 and 5 empty.)"""
    from collections import Counter
    count = Counter(ratings.values())
    vals = sorted(count)
    k = len(vals)
    if not k:
        return {}
    g = min(levels, k)
    target = len(ratings) / g
    pre = [0]
    for v in vals:
        pre.append(pre[-1] + count[v])
    INF = float("inf")
    best = [[INF] * (k + 1) for _ in range(g + 1)]  # best[j][i]: cost of the first i scores in j groups
    cut = [[0] * (k + 1) for _ in range(g + 1)]
    best[0][0] = 0
    for j in range(1, g + 1):
        for i in range(j, k + 1):
            for m in range(j - 1, i):
                c = best[j - 1][m] + (pre[i] - pre[m] - target) ** 2
                if c < best[j][i]:
                    best[j][i], cut[j][i] = c, m
    level, i = {}, k
    for j in range(g, 0, -1):
        m = cut[j][i]
        lv = j if g == levels else 1 + round(9 * (j - 1) / (g - 1)) if g > 1 else levels
        for v in vals[m:i]:
            level[v] = lv
        i = m
    return {q: level[v] for q, v in ratings.items()}


def _json(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def ratings():
    # kg/common items are rated once, on the cs side (tech-1, 2026-11-16); the graph's own ratings win
    shared = _json(WORK.parent / "cs" / "10_difficulty" / "ratings.json") if GRAPH in ("me", "econ") else {}
    return {**shared, **_json(WORK / "10_difficulty" / "ratings.json")}


def skill_aliases():
    # kg/common skills are aliased once, in kg/cs/skill_aliases.json (tech-1, 2026-11-16)
    shared = {k: v for k, v in _json(HERE / "cs" / "skill_aliases.json").items() if k != "_review"} if GRAPH in ("me", "econ", "common") else {}
    return {**shared, **_json(ROOT / "skill_aliases.json")}


def has_lab(ltpc):
    parts = (ltpc or "").split("-")
    try:
        return len(parts) >= 3 and float(parts[2]) > 0
    except ValueError:
        return False


def part_of_weights(child_edges, qfiles):
    """Skill -> topic weights: each skill's share of past-paper marks (marks x tests weight) among the topic's skills,
    or an equal split when none of them has a past-paper question. Returns {(skill, topic): w}."""
    marks = defaultdict(float)
    for f in qfiles.values():
        for q in f.get("questions", []):
            if q.get("source_kind") == "pyq" and isinstance(q.get("marks"), (int, float)):
                for t in q["tests"]:
                    marks[t["skill"]] += q["marks"] * t["w"]
    by_topic = defaultdict(list)
    for skill, topic in child_edges:
        by_topic[topic].append(skill)
    w = {}
    for topic, skills in by_topic.items():
        total = sum(marks[s] for s in skills)
        for s in skills:
            w[(s, topic)] = round(marks[s] / total, 4) if total else round(1 / len(skills), 4)
    return w


def rows(courses, graph, programs, sources, qfiles, nfiles, goals):
    """Everything to insert, as plain tuples, so it can be checked without a database."""
    leaf = {n["id"]: n for n in graph["nodes"]}
    progs = defaultdict(set)
    for p in programs:
        for codes in list(p["semesters"].values()) + list(p.get("electives", {}).values()):
            for c in codes:
                progs[c].add(p["program_id"])
    qtext, ntext, answers = _text("questions"), _text("notes"), _text("answers")
    diff = difficulty_ranks(ratings())
    aliases = skill_aliases()

    # origin (D016): internal or external on every node except skills and goals (None)
    ext_course = {c["course_id"] for c in courses if c.get("origin") == "external"}
    nodes, courses_r, topics_r, skills_r, goals_r = [], [], [], [], []
    for c in courses:
        if c["course_id"] in ext_course:  # an area of new skills: a grouping, not a course anyone takes
            nodes.append((c["course_id"], "area", "external"))
            topics_r.append((c["course_id"], "area", c["course_name"]))
            continue
        nodes.append((c["course_id"], "course", "internal"))
        courses_r.append((c["course_id"], c["course_name"], c["course_id"], sorted(progs[c["course_id"]]),
                          c["semester"], c["course_type"], c["credits"], has_lab(c.get("ltpc")), None, None, c.get("ltpc"),
                          c.get("summer", False)))
    for n in graph["nodes"]:
        if n["is_leaf"]:
            nodes.append((n["id"], "skill", None))
            skills_r.append((n["id"], n["name"], aliases.get(n["id"]) or [], n["course_id"], n["source"]))
        else:
            nodes.append((n["id"], "topic", "external" if n["course_id"] in ext_course else "internal"))
            topics_r.append((n["id"], "topic", n["name"]))
    for g in goals:
        nodes.append((g["id"], "goal", None))
        goals_r.append((g["id"], g["name"]))

    questions_r, qsources_r, answers_r, notes_r = [], [], [], []
    for f in qfiles.values():
        for s in f.get("stems", []):
            nodes.append((s["id"], "stem", "internal"))
            questions_r.append((s["id"], "stem", None, None, qtext.get(s["id"]), None, None))
        for q in f.get("questions", []):
            nodes.append((q["id"], "question", "internal"))
            questions_r.append((q["id"], "question", q["source_kind"], q["format"], qtext.get(q["id"]), diff.get(q["id"]), q.get("stem")))
            if q["source_kind"] != "derived":
                qsources_r.append((q["id"], q["from_source"], q.get("exam"), q.get("year"), q.get("number"),
                                   q.get("marks"), q.get("paper_marks")))
            a = answers.get(q["id"])
            if a and a.get("answer") is not None:
                answers_r.append((q["id"], a.get("options"), a["answer"], a.get("solution")))
    for notes in nfiles.values():
        for n in notes:
            nodes.append((n["id"], "note", "internal"))
            notes_r.append((n["id"], n.get("title") or n["id"], n["from_source"], n.get("pages") or [], ntext.get(n["id"])))

    edges = {}
    child = [(e["from"], e["to"]) for e in graph["edges"] if e["type"] == "part_of" and leaf.get(e["from"], {}).get("is_leaf")]
    w_part = part_of_weights(child, qfiles)
    for e in graph["edges"]:
        w = w_part.get((e["from"], e["to"])) if e["type"] == "part_of" else None
        edges[(e["from"], e["to"], e["type"])] = w
    for f in qfiles.values():
        for q in f.get("questions", []):
            for t in q["tests"]:
                edges[(q["id"], t["skill"], "tests")] = t["w"]
            if q.get("derived_from"):
                edges[(q["id"], q["derived_from"], "derived_from")] = None
    for notes in nfiles.values():
        for n in notes:
            for c in n["covers"]:
                edges[(n["id"], c["skill"], "covers")] = c["w"]
    for g in goals:
        for l in g["skills"]:
            edges[(g["id"], l["skill"], "needs")] = l["w"]

    # External courses and files (kg/ext.py): a course node each, a resource node per file
    from ext import ext_sources, load_resources
    xsources = ext_sources(ROOT)
    sha_of = {s["id"]: s["sha256"] for s in xsources}
    rp = WORK / "ext" / "06_text" / "resources.json"  # outside 06_text: link.py rewrites that folder
    rtext = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {}
    resources_r = []
    for f in load_resources(ROOT).values():
        c = f["course"]
        nodes.append((c["id"], "course", "external"))
        courses_r.append((c["id"], c["name"], c["id"], [], None, "External", None, False, c.get("url"), c.get("licence"), None, False))
        for r in f["resources"]:
            nodes.append((r["id"], "resource", "external"))
            resources_r.append((r["id"], r["title"], r["role"], r.get("ord"), r.get("url"), r.get("licence"),
                                sha_of.get(r.get("from_source")), r.get("solution_sha256"), rtext.get(r["id"]), r.get("duration_s")))
            edges[(r["id"], c["id"], "part_of")] = None
            for cv in r["covers"]:
                edges[(r["id"], cv["skill"], "covers")] = cv["w"]
    spath = ROOT / "skill_same.json"  # duplicate skill -> its canonical skill, so material on one counts for all
    if GRAPH == "common":  # pairs of kg/common skills are listed once, in kg/cs/skill_same.json, like aliases
        spath = HERE / "cs" / "skill_same.json"
    for canon, dups in (json.loads(spath.read_text(encoding="utf-8")) if spath.exists() else {}).items():
        if canon != "_review":
            for d in dups:
                if GRAPH != "common" or (d in leaf and canon in leaf):
                    edges[(d, canon, "same_as")] = None
    edges_r = [(s, d, t, w) for (s, d, t), w in edges.items()]
    # elective slots of this graph's own programmes only (`programs` holds every graph's, for `programmes` above)
    own = {json.loads(f.read_text(encoding="utf-8"))["program_id"] for f in ROOT.glob("*/program.json")}
    slots_r = sorted((p["program_id"], slot, c) for p in programs if p["program_id"] in own
                     for slot, codes in p.get("electives", {}).items() for c in codes)

    docs_r = [(s["sha256"], s.get("label"), s.get("kind"), s.get("course_id"), s.get("pages")) for s in sources + xsources]
    return {"nodes": nodes, "courses": courses_r, "topics": topics_r, "skills": skills_r, "goals": goals_r,
            "questions": questions_r, "qsources": qsources_r, "answers": answers_r, "notes": notes_r,
            "resources": resources_r, "edges": edges_r, "documents": docs_r, "slots": slots_r}


def _loaded(conn, *graphs):
    return conn.execute("SELECT EXISTS (SELECT 1 FROM kg_nodes WHERE graph = ANY(%s))", (list(graphs),)).fetchone()[0]


def _clear(conn, reset, graph=None):
    """Refuse or empty a graph (default: the active one) before a load. cs, me and econ sit on the common graph (kg/common,
    loaded once): they need it first, and common is never emptied under them, since that would cascade away their edges
    into it."""
    graph = graph or GRAPH
    if graph in ("cs", "me", "econ") and not _loaded(conn, "common"):
        raise SystemExit(f"load the common graph first (build.py --graph common --load or --load-seed): {graph} sits on it")
    if _loaded(conn, graph):
        if not reset:
            raise SystemExit(f"the {graph} graph is already loaded: refusing to overwrite admin edits (use --reset to reload)")
        if graph == "common" and _loaded(conn, "cs", "me", "econ"):
            raise SystemExit("cs or me is loaded on top of common: delete their nodes first, then reset common and reload them")
        conn.execute("DELETE FROM kg_programme_slots WHERE graph = %s", (graph,))  # cs's also point at common courses
        conn.execute("DELETE FROM kg_nodes WHERE graph = %s", (graph,))  # cascades to its kg_* rows and edges; other graphs stay


def load(conn, data, sources, reset=False):
    """Insert `data` (from rows()) in one transaction. Returns {table: rows inserted}.
    cs and me leave out what the common graph already holds: its nodes, and edges with both ends in it. What stays
    of a kg/common item is theirs (the few first-year questions that test only a CS skill, links to their own skills)."""
    _clear(conn, reset)
    if GRAPH in ("cs", "me", "econ"):
        have = {r[0] for r in conn.execute("SELECT id FROM kg_nodes WHERE graph = 'common'")}
        data = {k: v if k in ("documents", "slots") else [r for r in v if not (r[0] in have and r[1] in have)] if k == "edges"
                else [r for r in v if r[0] not in have] for k, v in data.items()}
    # documents: add only the missing ones, never change an existing row (stream 3 owns the table)
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO documents (sha256, title, doc_type, course_code, page_count, bucket)"
                        " VALUES (%s, %s, %s, %s, %s, 'kg_seed') ON CONFLICT (sha256) DO NOTHING", data["documents"])
    doc = dict(conn.execute("SELECT sha256, id FROM documents WHERE sha256 = ANY(%s)",
                            ([d[0] for d in data["documents"]],)).fetchall())
    doc_of = {s["id"]: doc[s["sha256"]] for s in sources}

    def copy(table, cols, rws):
        with conn.cursor().copy(f"COPY {table} ({', '.join(cols)}) FROM STDIN") as cp:
            for r in rws:
                cp.write_row(r)

    copy("kg_nodes", ("id", "kind", "origin", "graph"), [(*r, GRAPH) for r in data["nodes"]])
    copy("kg_courses", ("id", "name", "course_code", "programmes", "semester", "course_type", "credits", "has_lab",
                        "url", "licence", "ltpc", "summer"), data["courses"])
    copy("kg_programme_slots", ("programme", "slot", "course_id", "graph"), [(*r, GRAPH) for r in data.get("slots", [])])
    copy("kg_topics", ("id", "kind", "name"), data["topics"])
    copy("kg_skills", ("id", "name", "aliases", "course_id", "source"), data["skills"])
    copy("kg_goals", ("id", "name"), data["goals"])
    stems = [r for r in data["questions"] if r[1] == "stem"]
    copy("kg_questions", ("id", "kind", "source", "format", "question_text", "difficulty", "stem_id"),
         stems + [r for r in data["questions"] if r[1] == "question"])
    copy("kg_question_sources", ("question_id", "document_id", "exam", "year", "number", "marks", "paper_marks"),
         [(r[0], doc_of[r[1]], *r[2:]) for r in data["qsources"]])
    copy("kg_answers", ("question_id", "options", "answer", "solution"), data["answers"])
    copy("kg_notes", ("id", "name", "document_id", "pages", "note_text"), [(r[0], r[1], doc_of[r[2]], *r[3:]) for r in data["notes"]])
    by_sha = {s["sha256"]: doc[s["sha256"]] for s in sources}
    copy("kg_resources", ("id", "name", "role", "ord", "url", "licence", "document_id", "solution_sha256", "summary", "duration_s"),
         [(*r[:6], by_sha.get(r[6]), *r[7:]) for r in data.get("resources", [])])
    copy("kg_edges", ("src", "dst", "type", "w"), data["edges"])
    if WORK.parent.is_dir():  # page-level parts of grouped notes (kg/note_parts.py), from the pipeline's chunk folders
        from note_parts import fill
        fill(conn, WORK.parent, [GRAPH])
    conn.commit()
    return {k: len(v) for k, v in data.items()}


# --- The seed: every graph in one file (kg/seed/kg.seed.gz), so anyone can fill a database without kg/ JSON, work/ or the
# pipeline. Graphs are written in load order (SEED_ORDER: common first, cs, me and econ sit on it); each block holds only that
# graph's nodes (kg_nodes.graph) and edges (kg_edges.graph, kb/migrations/010).
# Format: gzip of blocks "\. graph <name>", each followed by sections "\. <table> <col,col,...>" and that table's rows in
# Postgres COPY text format.
# Rows that point at a document carry its sha256, not its uuid, so the seed loads into a database whose documents table
# already has other rows (stream 3). documents rows leave out dev_path and course_raw (raw paths and codes).
SEED = HERE / "seed" / "kg.seed.gz"
SEED_ORDER = ("common", "cs", "me", "econ", "founder", "design")
SEED_TABLES = [  # (table, export query, columns on import); order respects the foreign keys
    ("documents", "SELECT sha256, title, doc_type, bucket, department, course_code, exam_year, semester, exam_kind, page_count"
                  " FROM documents WHERE id IN (SELECT document_id FROM kg_notes WHERE id IN {own}"
                  " UNION SELECT document_id FROM kg_question_sources WHERE question_id IN {own}"
                  " UNION SELECT document_id FROM kg_resources WHERE id IN {own})"
                  " ORDER BY sha256",
     "sha256, title, doc_type, bucket, department, course_code, exam_year, semester, exam_kind, page_count"),
    ("kg_nodes", "SELECT id, kind, origin, graph FROM kg_nodes WHERE graph = '{g}' ORDER BY id", "id, kind, origin, graph"),
    ("kg_courses", "SELECT id, name, course_code, programmes, semester, course_type, credits, has_lab, url, licence, ltpc, summer"
                   " FROM kg_courses WHERE id IN {own} ORDER BY id",
     "id, name, course_code, programmes, semester, course_type, credits, has_lab, url, licence, ltpc, summer"),
    ("kg_programme_slots", "SELECT programme, slot, course_id, graph FROM kg_programme_slots WHERE graph = '{g}' ORDER BY 1, 2, 3",
     "programme, slot, course_id, graph"),
    ("kg_topics", "SELECT id, kind, name FROM kg_topics WHERE id IN {own} ORDER BY id", "id, kind, name"),
    ("kg_skills", "SELECT id, name, aliases, course_id, source FROM kg_skills WHERE id IN {own} ORDER BY id",
     "id, name, aliases, course_id, source"),
    ("kg_goals", "SELECT id, name FROM kg_goals WHERE id IN {own} ORDER BY id", "id, name"),
    ("kg_questions", "SELECT id, kind, source, format, question_text, difficulty, stem_id FROM kg_questions"
                     " WHERE id IN {own} ORDER BY kind DESC, id",  # stems first: questions point at them
     "id, kind, source, format, question_text, difficulty, stem_id"),
    ("kg_question_sources", "SELECT s.question_id, d.sha256, s.exam, s.year, s.number, s.marks, s.paper_marks"
                            " FROM kg_question_sources s JOIN documents d ON d.id = s.document_id WHERE s.question_id IN {own} ORDER BY 1",
     "question_id, sha256, exam, year, number, marks, paper_marks"),
    ("kg_answers", "SELECT question_id, options, answer, solution FROM kg_answers WHERE question_id IN {own} ORDER BY 1",
     "question_id, options, answer, solution"),
    ("kg_notes", "SELECT n.id, n.name, d.sha256, n.pages, n.note_text FROM kg_notes n"
                 " JOIN documents d ON d.id = n.document_id WHERE n.id IN {own} ORDER BY 1", "id, name, sha256, pages, note_text"),
    ("kg_note_parts", "SELECT note_id, ord, pages, part_text FROM kg_note_parts WHERE note_id IN {own} ORDER BY 1, 2",
     "note_id, ord, pages, part_text"),
    ("kg_resources", "SELECT r.id, r.name, d.sha256, r.role, r.ord, r.url, r.licence, r.solution_sha256, r.summary, r.duration_s"
                     " FROM kg_resources r LEFT JOIN documents d ON d.id = r.document_id WHERE r.id IN {own} ORDER BY 1",
     "id, name, sha256, role, ord, url, licence, solution_sha256, summary, duration_s"),
    ("kg_edges", "SELECT src, dst, type, w FROM kg_edges WHERE graph = '{g}' ORDER BY type, src, dst", "src, dst, type, w"),
]
BY_SHA = {"kg_question_sources": "document_id", "kg_notes": "document_id", "kg_resources": "document_id"}  # sha256 column -> uuid on import
MARK = "\\. "  # starts a section; a COPY data line can never start with backslash-dot (COPY escapes a backslash)


def export_seed(conn, path=SEED):
    """Write every loaded graph to `path`, in SEED_ORDER. Returns {graph: {table: rows}}."""
    import gzip
    path.parent.mkdir(parents=True, exist_ok=True)
    counts = {}
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as out:  # same graphs, same bytes
        for g in SEED_ORDER:
            if not _loaded(conn, g):
                continue
            out.write(f"{MARK}graph {g}\n".encode())
            counts[g] = {}
            for table, query, cols in SEED_TABLES:
                query = query.format(g=g, own=f"(SELECT id FROM kg_nodes WHERE graph = '{g}')")
                out.write(f"{MARK}{table} {cols.replace(' ', '')}\n".encode())
                with conn.cursor().copy(f"COPY ({query}) TO STDOUT") as cp:
                    for chunk in cp:
                        out.write(bytes(chunk))
                counts[g][table] = conn.execute(f"SELECT count(*) FROM ({query}) t").fetchone()[0]
    return counts


def read_seed(path=SEED):
    """{graph: [(table, cols, lines)]} in file order."""
    import gzip
    graphs, cur = {}, None
    with gzip.open(path, "rb") as f:
        for line in f:
            if line.startswith(MARK.encode()):
                _, name, rest = line.decode().split()
                if name == "graph":
                    graphs[rest] = []
                else:
                    cur = (name, rest.split(","), [])
                    graphs[next(reversed(graphs))].append(cur)
            else:
                cur[2].append(line)
    return graphs


def load_seed(conn, path=SEED, reset=False, only=None):
    """Fill the database from the seed in one transaction: every graph in it, or those named in `only`. Without reset a
    graph already loaded is refused (admin edits); with reset it is replaced. Returns {graph: {table: rows}}."""
    blocks = read_seed(path)
    graphs = [g for g in SEED_ORDER if g in blocks and (only is None or g in only)]
    if reset:
        for g in reversed(graphs):  # cs and me go before the common they sit on
            _clear(conn, True, g)
    counts = {}
    for g in graphs:
        _clear(conn, False, g)
        counts[g] = _load_block(conn, blocks[g])
    conn.commit()
    return counts


def _load_block(conn, sections):
    counts = {}
    for table, cols, lines in sections:
        if table == "documents" or table in BY_SHA:
            tmp = f"_seed_{table}"
            types = ", ".join(f"{c} text" for c in cols)
            conn.execute(f"DROP TABLE IF EXISTS {tmp}")  # the previous graph's, in the same transaction
            conn.execute(f"CREATE TEMP TABLE {tmp} ({types}) ON COMMIT DROP")
            target = tmp
        else:
            target = table
        with conn.cursor().copy(f"COPY {target} ({', '.join(cols)}) FROM STDIN") as cp:
            for l in lines:
                cp.write(l)
        if table == "documents":  # add only the missing ones, never change an existing row (stream 3 owns the table)
            conn.execute(f"""INSERT INTO documents ({', '.join(cols)})
                             SELECT sha256, title, doc_type, bucket, department, course_code, exam_year::int, semester,
                                    exam_kind, page_count::int FROM {tmp} ON CONFLICT (sha256) DO NOTHING""")
        elif table in BY_SHA:
            rest = [c for c in cols if c != "sha256"]
            sel = ", ".join(f"t.{c}" for c in rest)
            casts = {"kg_question_sources": {"year": "int", "marks": "numeric", "paper_marks": "numeric"},
                     "kg_notes": {"pages": "int[]"}, "kg_resources": {"ord": "int", "duration_s": "int"}}[table]
            sel = ", ".join(f"t.{c}::{casts[c]}" if c in casts else f"t.{c}" for c in rest)
            ins = ", ".join(rest[:1] + ["document_id"] + rest[1:])
            first, others = sel.split(", ", 1)
            conn.execute(f"INSERT INTO {table} ({ins}) SELECT {first}, d.id, {others} FROM {tmp} t"
                         f" LEFT JOIN documents d ON d.sha256 = t.sha256")
        counts[table] = len(lines)
    return counts
