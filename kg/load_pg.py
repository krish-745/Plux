"""Load the checked kg/ JSON into Postgres (kg/SCHEMA.md, Postgres section; kb/migrations/004_graph.sql).

Called by `uv run --project kb python kg/build.py --load [--reset]` after every build check has passed.
- Fills the kg_* tables only when they are empty, so admin edits survive a restart; --reset empties and reloads them.
- One transaction: a failed load leaves the database as it was.
- Text (question, note, answers) comes from work/06_text/ when it exists, with the packaged extraction available
  for a clean checkout.
- Difficulty is the 1 to 10 rank of the model rating in work/10_difficulty/ratings.json (pipeline/DIFFICULTY.md);
  questions with no rating (stems) get none.
"""
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
# callers that load this file by path (prototype/api/db.py) need kg/ for the later imports; appended, so nothing is shadowed
sys.path.append(str(Path(__file__).resolve().parent))
try:
    from paths import WORK  # noqa: E402  work/<graph>/, see paths.py
except ImportError:  # a seed-only copy (build.py --load-seed) ships kg/ without pipeline/; text then comes from the seed
    WORK = Path(__file__).resolve().parent.parent / "work" / os.environ.get("FUNDA_GRAPH", "cs")

HERE = Path(__file__).resolve().parent
GRAPH = os.environ.get("FUNDA_GRAPH", "cs")  # the active graph (D014); build.py --graph sets it
ROOT = HERE / GRAPH
assert GRAPH in ("cs", "me", "econ", "founder", "design", "upsc", "common"), GRAPH  # also guards the graph name pasted into the seed queries
TEXT = WORK / "06_text"
RULES_DIR = HERE.parent / "seed" / "rules"
COURSE_COLUMNS = RULES_DIR / "course_columns.jsonl"
RULES_SOURCES = RULES_DIR / "sources.csv"
FALLBACK_ALIASES = HERE.parent / "prototype" / "api" / "seed" / "course_alias.json"
COURSE_TYPE_MAP = {
    "Core": "Core",
    "DE": "DE",
    "IDE": "IDE",
    "External": "External",
    "HSS": "IDE",
    "SPEC": "DE",
    "minor": "IDE",
}


def map_course_type(raw_type: str) -> str:
    """Map seed/rules/course_columns.jsonl course_type onto kg_courses.course_type."""
    if raw_type not in COURSE_TYPE_MAP:
        raise ValueError(f"unknown course_type {raw_type!r}")
    return COURSE_TYPE_MAP[raw_type]


def _default_alias_fn():
    """Use pipeline/codes.py to_alias() when the private alias table exists, else the packaged alias map."""
    try:
        import codes  # pipeline/codes.py
    except ImportError:
        codes = None
    if codes is not None and codes.ALIASES.is_file():
        return codes.to_alias
    if FALLBACK_ALIASES.is_file():
        tab = json.loads(FALLBACK_ALIASES.read_text(encoding="utf-8"))
        if codes is not None:
            return lambda s: codes.rewrite(s, tab)
        return lambda s: tab.get(s, s)
    return lambda s: s


def _rule_source_locators(sources_path: Path) -> dict[str, str]:
    if not sources_path.is_file():
        return {}
    import csv
    with sources_path.open(encoding="utf-8", newline="") as fh:
        return {
            row["source_key"]: row["locator"]
            for row in csv.DictReader(fh)
            if row.get("source_key") and row.get("locator")
        }


def course_columns_by_alias(
    columns_path: Path | None = None,
    sources_path: Path | None = None,
    alias_fn=None,
) -> tuple[dict[str, dict], list[str]]:
    """Map seed/rules/course_columns.jsonl rows onto kg_courses aliases via pipeline/codes.py to_alias().

    Returns (by_alias, unmapped_codes). Never invents an alias when none is recorded.
    """
    columns_path = COURSE_COLUMNS if columns_path is None else Path(columns_path)
    sources_path = RULES_SOURCES if sources_path is None else Path(sources_path)
    if not columns_path.is_file():
        return {}, []
    to_alias = _default_alias_fn() if alias_fn is None else alias_fn
    locators_by_source = _rule_source_locators(sources_path)
    grouped: dict[str, list[dict]] = defaultdict(list)
    unmapped: set[str] = set()
    for line in columns_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        code = row["course_code"]
        alias = to_alias(code)
        if alias == code:
            unmapped.add(code)
            continue
        grouped[alias].append(row)

    out: dict[str, dict] = {}
    for alias, group in sorted(grouped.items()):
        offers = {r["semester_offered"].strip().lower() for r in group if r.get("semester_offered")}
        if "both" in offers or {"odd", "even"} <= offers:
            semester_offered = "both"
        elif offers:
            semester_offered = next(iter(offers))
        else:
            semester_offered = None
        modes = [r["mode"].strip() for r in group if r.get("mode")]
        published_modes = [m for m in modes if m != "not published"]
        mode = published_modes[0] if published_modes else (modes[0] if modes else None)
        locs = {
            locators_by_source.get(r.get("source", ""), r.get("source", ""))
            for r in group if r.get("source")
        }
        dates = [r["as_of"].strip() for r in group if r.get("as_of")]
        verifiers = [(r.get("verified_by") or "").strip() for r in group]
        verified_by = ", ".join(sorted(set(verifiers))) if verifiers and all(verifiers) else "proposed"
        out[alias] = {
            "mode": mode,
            "semester_offered": semester_offered,
            "source_locator": "; ".join(sorted(locs)) if locs else None,
            "as_of": max(dates) if dates else None,
            "verified_by": verified_by,
            "course_type": map_course_type(group[0]["course_type"]) if group[0].get("course_type") else None,
        }
    return out, sorted(unmapped)


def _text(name):
    p = TEXT / f"{name}.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    table, id_field, value_field = {
        "questions": ("kg_questions", "id", "question_text"),
        "notes": ("kg_notes", "id", "note_text"),
        "answers": ("kg_answers", "question_id", None),
    }[name]
    return {row[id_field]: row[value_field] if value_field else row for row in _packaged_rows(table)}


def _packaged_rows(table, *, shared=True):
    graphs = ("common", GRAPH) if shared and GRAPH in ("cs", "me", "econ") else (GRAPH,)
    return [row for graph in graphs for row in _json(SEED / graph / f"{table}.json")]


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


BANK = HERE.parent / "bank" / "out"
HELD_GENERATED_ITEMS = HERE / "gates" / "held_generated_items.json"
# The archive audit used v35 before the priority branch assigned it a different payload.
PYQ_ONLY_V35_SHA = "5c9f7941b931e3acd8851b9242f3b2d3a1012352ad148c1ea7f6363c96f432dc"
# A retained database may have loaded the local T104 candidate before hardening.
INITIAL_V39_SHA = "aa499536e5ca10beb8f02a8af0adef0e0f8f517a65849109b73d4909dfd48335"
FIRST_PRIORITY_FAMILIES = ("priority_software", "priority_ai")


def held_generated_ids():
    """Generated items kept out of the shipped bank until reviewed (Merge-7)."""
    return set(_json(HELD_GENERATED_ITEMS).get("ids", []))


def bank_items(graph=None, *, include_common=False):
    """Return validated generated questions owned by the requested graph (the active graph by default)."""
    if not BANK.is_dir():
        return []
    sys.path.insert(0, str(HERE.parent))
    from bank.common import check_item, graph_of, is_quick_family, item_graph
    graph = graph or GRAPH
    held = held_generated_ids()
    items, errors = [], []
    for path in sorted(BANK.glob("*.jsonl")):
        routed = is_quick_family(path.stem)
        if not routed and graph_of(path.stem) != graph:
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            item = json.loads(line)
            if item.get("id") in held:
                continue
            if routed:
                if item.get("family") != path.stem:
                    errors.append(f"{item.get('id')}: family does not match {path.name}")
                    continue
                try:
                    owner = item_graph(item)
                except ValueError as exc:
                    errors.append(f"{item.get('id')}: {exc}")
                    continue
                if owner != graph and not (include_common and owner == "common"):
                    continue
            errors.extend(f"{item.get('id')}: {e}" for e in check_item(item))
            items.append(item)
    if errors:
        raise SystemExit(f"bank/out: {len(errors)} problems, first: {errors[:5]}")
    return items


NOTES = HERE.parent / "bank" / "notes"


def bank_notes(graph=None):
    """Our own notes (bank/notes/<card>/*.md: front matter id, title, graph, covers, sources) of the active graph, as
    (sources, {path: [note]}, {id: text}). Each note is its own source document (sha256 of the file, LF), so it loads
    and seeds like any other note."""
    import hashlib
    import yaml
    graph = graph or GRAPH
    srcs, files, texts = [], {}, {}
    for p in sorted(NOTES.glob("*/*.md")):
        raw = p.read_text(encoding="utf-8").replace("\r\n", "\n")
        _, front, body = raw.split("---\n", 2)
        meta = yaml.safe_load(front)
        if meta.get("graph") != graph:
            continue
        course = meta.get("course_code")
        sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        sid = f"bsrc_{sha[:12]}"
        srcs.append({"id": sid, "sha256": sha, "kind": "project_note", "course_id": course, "label": meta["title"], "pages": None})
        files[p.relative_to(HERE.parent).as_posix()] = [{
            "id": meta["id"], "course_id": course, "from_source": sid, "title": meta["title"], "pages": [],
            "covers": meta["covers"], "review": {"status": "proposed", "tagged_by": "bank"}}]
        texts[meta["id"]] = body.strip()
    return srcs, files, texts


def hints():
    """{question id: (nudge, step)}: rungs 1 and 2 of R-034 (rung 3 is the solution), see hint_check.sources."""
    from hint_check import sources
    return {qid: (h["nudge"], h["step"]) for qid, h in sources().items()}


def frozen_ranks(raw, *, include_unrated=False):
    """R-133 (PRD v2 04f §5): an item keeps the 1 to 10 band the latest bank release gave it, so adding items never
    moves an existing item's band; only items new since that release are ranked (against everything, by
    difficulty_ranks). Graph views can include published bands without the original ratings files.
    FUNDA_REBAND=1 re-ranks everything, for a deliberate re-banding in a new release."""
    fresh = difficulty_ranks(raw)
    rel = sorted((HERE / "releases").glob("bank_v*.json"), key=lambda p: int(p.stem.split("_v")[1]))
    if os.environ.get("FUNDA_REBAND") or not rel:
        return fresh
    prev = json.loads(rel[-1].read_text(encoding="utf-8"))["bands"]
    ranks = {k: prev.get(k, v) for k, v in fresh.items()}
    return prev | ranks if include_unrated else ranks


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


def rows(courses, graph, programs, sources, qfiles, nfiles, goals, shared_goals=()):
    """Everything to insert, as plain tuples, so it can be checked without a database."""
    leaf = {n["id"]: n for n in graph["nodes"]}
    progs = defaultdict(set)
    for p in programs:
        for codes in list(p["semesters"].values()) + list(p.get("electives", {}).values()):
            for c in codes:
                progs[c].add(p["program_id"])
    qtext, ntext, answers = _text("questions"), _text("notes"), _text("answers")
    ntext.update(bank_notes()[2])
    recovered = {note["id"] for path, notes in nfiles.items() if path.startswith("intake/notes/")
                 for note in notes}
    if recovered:
        for graph_name in (GRAPH, "common") if GRAPH in ("cs", "me", "econ") else (GRAPH,):
            seed_notes = HERE.parent / "seed_data" / "kg" / graph_name / "kg_notes.json"
            with seed_notes.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.startswith("{"):
                        row = json.loads(line.rstrip().rstrip(","))
                        if row["id"] in recovered:
                            ntext[row["id"]] = row["note_text"]
        if not recovered <= ntext.keys():
            raise ValueError("Recovered note text is missing from the seed")
    # The raw CS build includes common; load() filters rows already loaded there.
    bank = bank_items(include_common=GRAPH == "cs")
    hint = {r["question_id"]: (r["nudge"], r["step"]) for r in _packaged_rows("kg_hints")}
    hint.update(hints())
    # generated items carry their raw score on the same 4-part rubric as the model ratings, so they rank on one scale
    diff = frozen_ranks({**ratings(), **{it["id"]: it["difficulty_raw"] for it in bank}},
                        include_unrated=not (WORK / "10_difficulty" / "ratings.json").exists())
    aliases = skill_aliases()
    source_sha = {s["id"]: s["sha256"] for s in sources}
    published_year = {(r["question_id"], r["sha256"]): r["year"] for r in _packaged_rows("kg_question_sources")}

    # origin (D016): internal or external on every node except skills and goals (None)
    ext_course = {c["course_id"] for c in courses if c.get("origin") == "external"}
    col_meta, _ = course_columns_by_alias()
    nodes, courses_r, topics_r, skills_r, goals_r = [], [], [], [], []
    for c in courses:
        if c["course_id"] in ext_course:  # an area of new skills: a grouping, not a course anyone takes
            nodes.append((c["course_id"], "area", "external"))
            topics_r.append((c["course_id"], "area", c["course_name"]))
            continue
        nodes.append((c["course_id"], "course", "internal"))
        meta = col_meta.get(c["course_id"], {})
        courses_r.append((c["course_id"], c["course_name"], c["course_id"], sorted(progs[c["course_id"]]),
                          c["semester"], map_course_type(c["course_type"]), c["credits"], has_lab(c.get("ltpc")), None, None,
                          c.get("ltpc"), c.get("summer", False), meta.get("mode"), meta.get("semester_offered"),
                          meta.get("source_locator"), meta.get("as_of"), meta.get("verified_by")))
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
                year = q.get("year")
                if year is None:
                    year = published_year.get((q["id"], source_sha[q["from_source"]]))
                qsources_r.append((q["id"], q["from_source"], q.get("exam"), year, q.get("number"),
                                   q.get("marks"), q.get("paper_marks")))
            a = answers.get(q["id"])
            if a and a.get("answer") is not None:
                answers_r.append((q["id"], a.get("options"), a["answer"], a.get("solution")))
    grading_r = []
    for it in bank:
        nodes.append((it["id"], "question", "internal"))
        questions_r.append((it["id"], "question", "generated", it["format"], it["question_text"], diff.get(it["id"]), None))
        answers_r.append((it["id"], it.get("options"), it["answer"], it["solution"]))
        grading_r.append((it["id"], it.get("tolerance"), it.get("log_tolerance"), it.get("distractor_reasons"),
                          it["checked_by"], json.dumps(it["source"]) if it.get("source") else None, it.get("signals")))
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
    for it in bank:
        for t in it["tests"]:
            edges[(it["id"], t["skill"], "tests")] = t["w"]
    for notes in nfiles.values():
        for n in notes:
            for c in n["covers"]:
                edges[(n["id"], c["skill"], "covers")] = c["w"]
    for g in goals:
        for l in g["skills"]:
            if l.get("graph", GRAPH) == GRAPH:
                edges[(g["id"], l["skill"], "needs")] = l["w"]
    for g in shared_goals:
        for l in g["skills"]:
            if l.get("graph") == GRAPH:
                edges[(g["id"], l["skill"], "needs")] = l["w"]

    # External courses and files (kg/ext.py): a course node each, a resource node per file
    from ext import ext_sources, load_resources
    xsources = ext_sources(ROOT)
    sha_of = {s["id"]: s["sha256"] for s in xsources}
    rp = WORK / "ext" / "06_text" / "resources.json"  # outside 06_text: link.py rewrites that folder
    rtext = (json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else
             {r["id"]: r["summary"] for r in _packaged_rows("kg_resources")})
    resources_r = []
    for f in load_resources(ROOT).values():
        c = f["course"]
        nodes.append((c["id"], "course", "external"))
        courses_r.append((c["id"], c["name"], c["id"], [], None, "External", None, False, c.get("url"), c.get("licence"), None, False, None, None, None, None, None))
        for r in f["resources"]:
            nodes.append((r["id"], "resource", "external"))
            source = (None, None, None) if r.get("reference_only") else (
                sha_of.get(r.get("from_source")), r.get("solution_sha256"), rtext.get(r["id"]))
            resources_r.append((r["id"], r["title"], r["role"], r.get("ord"), r.get("url"), r.get("licence"),
                                *source, r.get("duration_s"), r.get("nc"), r.get("attribution")))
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
            "questions": questions_r, "qsources": qsources_r, "answers": answers_r, "grading": grading_r,
            "hints": [(q[0], *h) for q in questions_r if q[1] == "question" and (h := hint.get(q[0]))], "notes": notes_r,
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


def load(conn, data, sources, reset=False, *, commit=True):
    """Insert `data` (from rows()) in one transaction. Returns {table: rows inserted}.
    cs and me leave out what the common graph already holds: its nodes, and edges with both ends in it. What stays
    of a kg/common item is theirs (the few first-year questions that test only a CS skill, links to their own skills)."""
    _clear(conn, reset)
    if GRAPH in ("cs", "me", "econ"):
        have = {r[0] for r in conn.execute("SELECT id FROM kg_nodes WHERE graph = 'common'")}
        data = {k: v if k in ("documents", "slots") else [r for r in v if not (r[0] in have and r[1] in have)] if k == "edges"
                else [r for r in v if r[0] not in have] for k, v in data.items()}
    # documents: add only the missing ones, never change an existing row (stream 3 owns the table)
    published = {r["sha256"]: r for r in _packaged_rows("documents")}
    documents = [
        {**published.get(sha, {}), "sha256": sha, "title": title, "doc_type": kind, "course_code": course,
         "page_count": pages or published.get(sha, {}).get("page_count", pages), "bucket": "kg_seed"}
        for sha, title, kind, course, pages in data["documents"]
    ]
    cols = SEED_TABLES[0][2].split(", ")
    _load_block(conn, [("documents", cols, json.dumps(documents), len(documents))])
    doc = dict(conn.execute("SELECT sha256, id FROM documents WHERE sha256 = ANY(%s)",
                            ([d[0] for d in data["documents"]],)).fetchall())
    doc_of = {s["id"]: doc[s["sha256"]] for s in sources}

    def copy(table, cols, rws):
        with conn.cursor().copy(f"COPY {table} ({', '.join(cols)}) FROM STDIN") as cp:
            for r in rws:
                cp.write_row(r)

    copy("kg_nodes", ("id", "kind", "origin", "graph"), [(*r, GRAPH) for r in data["nodes"]])
    copy("kg_courses", ("id", "name", "course_code", "programmes", "semester", "course_type", "credits", "has_lab",
                        "url", "licence", "ltpc", "summer", "mode", "semester_offered", "source_locator", "as_of",
                        "verified_by"), data["courses"])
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
    copy("kg_answer_grading", ("question_id", "tolerance", "log_tolerance", "distractor_reasons", "checked_by", "source", "signals"),
         data.get("grading", []))
    copy("kg_hints", ("question_id", "nudge", "step"), data.get("hints", []))
    copy("kg_notes", ("id", "name", "document_id", "pages", "note_text"), [(r[0], r[1], doc_of[r[2]], *r[3:]) for r in data["notes"]])
    by_sha = {s["sha256"]: doc[s["sha256"]] for s in sources}
    copy("kg_resources", ("id", "name", "role", "ord", "url", "licence", "document_id", "solution_sha256", "summary", "duration_s", "nc", "attribution"),
         [(*r[:6], by_sha.get(r[6]), *r[7:]) for r in data.get("resources", [])])
    copy("kg_edges", ("src", "dst", "type", "w"), data["edges"])
    if any(WORK.parent.glob("*/04_chunks")):
        from note_parts import fill
        fill(conn, WORK.parent, [GRAPH])
    else:
        published_notes = {r["id"]: (r["sha256"], r["pages"], r["note_text"])
                           for r in _packaged_rows("kg_notes", shared=False)}
        sha_by_source = {s["id"]: s["sha256"] for s in sources}
        unchanged = {nid for nid, _, source, pages, txt in data["notes"]
                     if txt and published_notes.get(nid) == (sha_by_source[source], pages, txt)}
        copy("kg_note_parts", ("note_id", "ord", "pages", "part_text"), [
            (r["note_id"], r["ord"], r["pages"], r["part_text"])
            for r in _packaged_rows("kg_note_parts", shared=False) if r["note_id"] in unchanged
        ])
    if commit:
        conn.commit()
    return {k: len(v) for k, v in data.items()}


# --- The seed: every graph as plain JSON (seed_data/kg/<graph>/<table>.json), so anyone can fill a database without kg/
# JSON, work/ or the pipeline (PS section 6 and the endterm guidelines: seed data as plain CSV / JSON files in seed_data/).
# Graphs load in SEED_ORDER (common first, cs, me and econ sit on it); each graph's folder holds only that graph's nodes
# (kg_nodes.graph) and edges (kg_edges.graph, kb/migrations/010).
# Each file is a JSON array of row objects, one row per line, keyed by column name, in a fixed order (same graphs, same bytes).
# Rows that point at a document carry its sha256, not its uuid, so the seed loads into a database whose documents table
# already has other rows (stream 3). documents rows leave out dev_path and course_raw (raw paths and codes).
SEED = HERE.parent / "seed_data" / "kg"
SEED_ORDER = ("common", "cs", "me", "econ", "founder", "design", "upsc")
# Sort text keys bytewise in every export, regardless of the database's locale.
SEED_TABLES = [  # (table, export query, columns on import); order respects the foreign keys
    ("documents", "SELECT sha256, title, doc_type, bucket, department, course_code, exam_year, semester, exam_kind, page_count"
                  " FROM documents WHERE id IN (SELECT document_id FROM kg_notes WHERE id IN {own}"
                  " UNION SELECT document_id FROM kg_question_sources WHERE question_id IN {own}"
                  " UNION SELECT document_id FROM kg_resources WHERE id IN {own})"
                  ' ORDER BY sha256 COLLATE "C"',
     "sha256, title, doc_type, bucket, department, course_code, exam_year, semester, exam_kind, page_count"),
    ("kg_nodes", "SELECT id, kind, origin, graph FROM kg_nodes WHERE graph = '{g}'"
                 ' AND origin IS DISTINCT FROM \'upload\' ORDER BY id COLLATE "C"', "id, kind, origin, graph"),
    ("kg_courses", "SELECT id, name, course_code, programmes, semester, course_type, credits, has_lab, url, licence, ltpc, summer, mode, semester_offered, source_locator, as_of, verified_by"
                   ' FROM kg_courses WHERE id IN {own} ORDER BY id COLLATE "C"',
     "id, name, course_code, programmes, semester, course_type, credits, has_lab, url, licence, ltpc, summer, mode, semester_offered, source_locator, as_of, verified_by"),
    ("kg_programme_slots", "SELECT programme, slot, course_id, graph FROM kg_programme_slots WHERE graph = '{g}'"
                           ' ORDER BY programme COLLATE "C", slot COLLATE "C", course_id COLLATE "C"',
     "programme, slot, course_id, graph"),
    ("kg_topics", 'SELECT id, kind, name FROM kg_topics WHERE id IN {own} ORDER BY id COLLATE "C"', "id, kind, name"),
    ("kg_skills", 'SELECT id, name, aliases, course_id, source FROM kg_skills WHERE id IN {own} ORDER BY id COLLATE "C"',
     "id, name, aliases, course_id, source"),
    ("kg_goals", 'SELECT id, name FROM kg_goals WHERE id IN {own} ORDER BY id COLLATE "C"', "id, name"),
    ("kg_questions", "SELECT id, kind, source, format, question_text, difficulty, stem_id FROM kg_questions"
                     ' WHERE id IN {own} ORDER BY kind COLLATE "C" DESC, id COLLATE "C"',  # stems first
     "id, kind, source, format, question_text, difficulty, stem_id"),
    ("kg_question_sources", "SELECT s.question_id, d.sha256, s.exam, s.year, s.number, s.marks, s.paper_marks"
                            " FROM kg_question_sources s JOIN documents d ON d.id = s.document_id"
                            ' WHERE s.question_id IN {own} ORDER BY s.question_id COLLATE "C"',
     "question_id, sha256, exam, year, number, marks, paper_marks"),
    ("kg_answers", "SELECT question_id, options, answer, solution FROM kg_answers"
                   ' WHERE question_id IN {own} ORDER BY question_id COLLATE "C"',
     "question_id, options, answer, solution"),
    ("kg_answer_grading", "SELECT question_id, tolerance, log_tolerance, distractor_reasons, checked_by, source, signals"
                          ' FROM kg_answer_grading WHERE question_id IN {own} ORDER BY question_id COLLATE "C"',
     "question_id, tolerance, log_tolerance, distractor_reasons, checked_by, source, signals"),
    ("kg_hints", 'SELECT question_id, nudge, step FROM kg_hints WHERE question_id IN {own} ORDER BY question_id COLLATE "C"',
     "question_id, nudge, step"),
    ("kg_notes", "SELECT n.id, n.name, d.sha256, n.pages, n.note_text FROM kg_notes n"
                 ' JOIN documents d ON d.id = n.document_id WHERE n.id IN {own} ORDER BY n.id COLLATE "C"',
     "id, name, sha256, pages, note_text"),
    ("kg_note_parts", 'SELECT note_id, ord, pages, part_text FROM kg_note_parts WHERE note_id IN {own}'
                      ' ORDER BY note_id COLLATE "C", ord',
     "note_id, ord, pages, part_text"),
    ("kg_resources", "SELECT r.id, r.name, d.sha256, r.role, r.ord, r.url, r.licence, r.solution_sha256, r.summary, r.duration_s, r.nc, r.attribution"
                     ' FROM kg_resources r LEFT JOIN documents d ON d.id = r.document_id'
                     ' WHERE r.id IN {own} ORDER BY r.id COLLATE "C"',
     "id, name, sha256, role, ord, url, licence, solution_sha256, summary, duration_s, nc, attribution"),
    ("kg_edges", "SELECT src, dst, type, w FROM kg_edges WHERE graph = '{g}' AND src NOT IN (SELECT id FROM kg_nodes"
                 " WHERE origin = 'upload')"
                 ' ORDER BY type COLLATE "C", src COLLATE "C", dst COLLATE "C"', "src, dst, type, w"),
]
BY_SHA = {"kg_question_sources": "document_id", "kg_notes": "document_id", "kg_resources": "document_id"}  # sha256 column -> uuid on import
REQUIRED_TEXT = {"kg_notes": ("id", "note_text"), "kg_questions": ("id", "question_text")}
EXISTING_CONTENT = {
    **REQUIRED_TEXT,
    "kg_note_parts": (("note_id", "ord"), "part_text", "pages"),
    "kg_answers": ("question_id", "answer", "options", "solution"),
    "kg_hints": ("question_id", "nudge", "step"),
    "kg_resources": ("id", "summary"),
}


def seed_content_gaps(graph, table, rows, path, *, removed_resources=(), reference_resources=()):
    """Report missing text and loss of already packaged content by stable ID."""
    id_field, *fields = EXISTING_CONTENT[table]

    def row_id(row):
        if isinstance(id_field, tuple):
            return "/".join(str(row[key]) for key in id_field)
        return row[id_field]

    current = {row_id(row): row for row in rows}

    def populated(value):
        return bool(value.strip()) if isinstance(value, str) else bool(value)

    gaps = set()
    if table in REQUIRED_TEXT:
        field = fields[0]
        gaps.update((item, field) for item, row in current.items()
                    if row.get("kind") != "stem" and not populated(row.get(field)))
    for old in _json(path / graph / f"{table}.json"):
        item = row_id(old)
        row = current.get(item, {})
        if table == "kg_resources" and ((item in removed_resources and item not in current)
                                        or (item in reference_resources and item in current
                                            and not any(row.get(k) for k in ("sha256", "solution_sha256", "summary")))):
            continue
        gaps.update((item, field) for field in fields if populated(old.get(field)) and not populated(row.get(field)))
    return sorted(gaps)


def goal_seed_gaps(source_goals, exported):
    """Report goals or needs edges lost while exporting the graphs currently loaded."""
    loaded = set(exported)
    gaps = []
    nodes = {graph: {row["id"] for row in tables.get("kg_nodes", [])}
             for graph, tables in exported.items()}
    goals = {graph: {row["id"] for row in tables.get("kg_goals", [])}
             for graph, tables in exported.items()}
    edges = {graph: {(row["src"], row["dst"], row["type"])
                     for row in tables.get("kg_edges", [])}
             for graph, tables in exported.items()}
    for owner, declared in source_goals.items():
        if owner not in loaded:
            continue
        for goal in declared:
            goal_id = goal["id"]
            if goal_id not in nodes[owner]:
                gaps.append(f"{owner}/kg_nodes: missing goal node {goal_id}")
            if goal_id not in goals[owner]:
                gaps.append(f"{owner}/kg_goals: missing goal {goal_id}")
            for link in goal["skills"]:
                target_graph = link.get("graph", owner)
                # The edge trigger assigns cross-graph edges to the non-common end.
                edge_graph = target_graph if owner == "common" else owner
                if edge_graph in loaded and (goal_id, link["skill"], "needs") not in edges[edge_graph]:
                    gaps.append(f"{edge_graph}/kg_edges: missing needs edge {goal_id}->{link['skill']}")
    return gaps


def source_goal_files():
    """Read declared goals by owning graph for the structural seed export guard."""
    result = {}
    for graph in SEED_ORDER:
        path = HERE / graph / "goals.json"
        if path.exists():
            result[graph] = _json(path)
    return result


def reviewed_resource_exceptions(graph):
    """Only validated rights decisions may deliberately remove resource content."""
    root = HERE / graph
    policy = root / "ext" / "resource_rights.json"
    from ext import load_resources

    projected = {r["id"]: r for f in load_resources(root).values() for r in f["resources"]}
    if not policy.exists():
        return set(), set()
    rights = _json(policy)
    removed = {rid for rid in rights if rid not in projected}
    references = {rid for rid in rights if rid in projected and projected[rid].get("reference_only")}
    return removed, references


def resource_rights_violations(rows, removed, references):
    return [r["id"] for r in rows if r["id"] in removed or
            (r["id"] in references and any(r.get(k) for k in ("sha256", "solution_sha256", "summary")))]


def export_seed(conn, path=SEED):
    """Write every loaded graph to `path`/<graph>/<table>.json, in SEED_ORDER. Returns {graph: {table: rows}}."""
    counts = {}
    payloads = {}
    exported = {}
    errors = []
    for g in SEED_ORDER:
        if not _loaded(conn, g):
            continue
        counts[g] = {}
        exported[g] = {}
        for table, query, _ in SEED_TABLES:
            # live uploads (origin 'upload', kb/src/kb/ingest) are admin data, never part of the seed
            query = query.format(g=g, own=f"(SELECT id FROM kg_nodes WHERE graph = '{g}' AND origin IS DISTINCT FROM 'upload')")
            rws = [r for (r,) in conn.execute(f"SELECT row_to_json(t)::text FROM ({query}) t")]
            exported[g][table] = [json.loads(row) for row in rws]
            if table in EXISTING_CONTENT:
                removed, references = reviewed_resource_exceptions(g) if table == "kg_resources" else (set(), set())
                parsed = [json.loads(row) for row in rws]
                if table == "kg_resources":
                    violations = resource_rights_violations(parsed, removed, references)
                    if violations:
                        errors.append(f"{g}/{table}: {len(violations)} resources violate reviewed rights")
                gaps = seed_content_gaps(g, table, parsed, path,
                                         removed_resources=removed, reference_resources=references)
                if gaps:
                    examples = ", ".join(f"{item}.{field}" for item, field in gaps[:3])
                    errors.append(f"{g}/{table}: {len(gaps)} missing fields ({examples})")
            text = "[\n" + ",\n".join(rws) + "\n]\n" if rws else "[]\n"
            payloads[path / g / f"{table}.json"] = text.encode("utf-8")
            counts[g][table] = len(rws)
    errors.extend(goal_seed_gaps(source_goal_files(), exported))
    if errors:
        raise ValueError("Seed export has incomplete content. Restore the extracted text and existing answers first.\n"
                         + "\n".join(errors))
    for file, payload in payloads.items():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(payload)  # bytes: no CRLF on Windows
    return counts


def read_seed(path=SEED):
    """{graph: [(table, cols, rows as JSON text, row count)]} for the graphs in `path`, in SEED_ORDER."""
    graphs = {}
    for g in SEED_ORDER:
        if (path / g).is_dir():
            graphs[g] = []
            for table, _, cols in SEED_TABLES:
                f = path / g / f"{table}.json"
                text = f.read_text(encoding="utf-8") if f.exists() else "[]"  # a seed made before the table existed
                graphs[g].append((table, cols.split(", "), text, len(json.loads(text))))
    return graphs


def load_seed(conn, path=SEED, reset=False, only=None, *, commit=True, record_release=True):
    """Fill the database from the seed in one transaction: every graph in it, or those named in `only`. Without reset a
    graph already loaded is refused (admin edits); with reset it is replaced. Returns {graph: {table: rows}}."""
    blocks = read_seed(path)
    graphs = [g for g in SEED_ORDER if g in blocks and (only is None or g in only)]
    if reset:
        _clear_uploads(conn, graphs)  # first: it finds the uploads by their notes' graphs, which _clear deletes
        for g in reversed(graphs):  # cs and me go before the common they sit on
            if _loaded(conn, g):
                _clear(conn, True, g)
    counts = {}
    for g in graphs:
        _clear(conn, False, g)
        counts[g] = _load_block(conn, blocks[g])
    stamp(conn, graphs, path, record_release=record_release)
    if graphs:
        # Searches start before autovacuum has collected statistics for the seed.
        conn.execute("ANALYZE kg_nodes, kg_edges, kg_notes, kg_resources, kg_note_parts")
    if commit:
        conn.commit()
    return counts


def remove_held_generated_items(conn):
    """Remove held items imported before the packaging guard, including their bank rows and edges."""
    held = held_generated_ids()
    if not held:
        return 0
    return conn.execute(
        """DELETE FROM kg_nodes n USING kg_questions q
           WHERE n.id = q.id AND q.source = 'generated' AND n.id = ANY(%s)""",
        (sorted(held),),
    ).rowcount


def load_new_course_notes(conn, path=SEED, *, graph="cs"):
    """Add packaged course notes to an initialized graph while preserving existing rows."""
    folder = path / graph
    documents = {r["sha256"]: r for r in _json(folder / "documents.json")
                 if r["doc_type"] == "project_note" and r["course_code"]}
    candidates = {r["id"]: r for r in _json(folder / "kg_notes.json") if r["sha256"] in documents}
    if not candidates:
        return 0
    conn.execute("SELECT pg_advisory_xact_lock(hashtext('funda:course-note-seed'))")
    present = {r[0] for r in conn.execute("SELECT id FROM kg_nodes WHERE id = ANY(%s)", (list(candidates),))}
    pending = candidates.keys() - present
    if not pending:
        return 0
    hashes = {candidates[note_id]["sha256"] for note_id in pending}
    rows = {
        "documents": [documents[sha] for sha in sorted(hashes)],
        "kg_nodes": [r for r in _json(folder / "kg_nodes.json") if r["id"] in pending],
        "kg_notes": [candidates[note_id] for note_id in sorted(pending)],
        "kg_edges": [r for r in _json(folder / "kg_edges.json") if r["src"] in pending and r["type"] == "covers"],
    }
    sections = [(table, cols.split(", "), json.dumps(rows[table]), len(rows[table]))
                for table, _, cols in SEED_TABLES if table in rows]
    _load_block(conn, sections)
    return len(pending)



def load_priority_bank_batch(conn, path=SEED, *, version=35):
    """Apply an additive priority-bank release to its pinned predecessor."""
    import release

    families = {35: FIRST_PRIORITY_FAMILIES, 37: ("priority_remaining",)}[version]
    previous_version = version - 1
    previous = _json(release.OUT / f"bank_v{previous_version}.json")
    manifest = _json(release.OUT / f"bank_v{version}.json")
    _, latest_path = release.latest()
    latest = _json(latest_path)
    if not manifest or latest["bank_sha"] != release.bank_sha(
        sorted(folder.name for folder in path.iterdir() if folder.is_dir()), path
    ):
        return 0

    conn.execute("SELECT pg_advisory_xact_lock(hashtext('funda:priority-bank-batch'))")
    prior_bank = conn.execute(
        """SELECT 1 FROM bank_releases WHERE version = %s AND sha = %s
           AND NOT EXISTS (SELECT 1 FROM bank_releases WHERE version = %s AND sha <> %s)""",
        (previous_version, previous["bank_sha"], version, manifest["bank_sha"]),
    ).fetchone()
    if not prior_bank:
        return 0

    new_ids = set(manifest["bands"]) - set(previous["bands"])
    added = _load_priority_items(conn, path, families, new_ids, version)
    promoted = conn.execute(
        "UPDATE kg_questions SET bank_version = %s WHERE bank_version = %s", (version, previous_version)
    )
    if added or promoted.rowcount:
        record_bank_release(conn, version, manifest)
    return added


def _load_priority_items(conn, path, families, new_ids, version):
    import release

    prefixes = tuple(f"g_{family}_" for family in families)
    questions = {
        q["id"]: q for q in release.read("cs", "kg_questions", path) if q["id"].startswith(prefixes)
    }
    if not questions or questions.keys() != new_ids:
        raise ValueError(f"v{version} additions differ from the packaged priority batch")
    existing = dict(conn.execute(
        "SELECT id, bank_version FROM kg_questions WHERE id = ANY(%s)", (sorted(new_ids),)
    ))
    if existing.keys() == new_ids and all(v is not None and v >= version for v in existing.values()):
        return 0
    if conn.execute("SELECT 1 FROM kg_nodes WHERE id = ANY(%s)", (sorted(new_ids),)).fetchone():
        raise ValueError(f"a priority question ID already exists in the pre-v{version} database")

    folder = path / "cs"
    rows = {
        "kg_nodes": [r for r in _json(folder / "kg_nodes.json") if r["id"] in new_ids],
        "kg_questions": list(questions.values()),
        "kg_edges": [r for r in _json(folder / "kg_edges.json") if r["src"] in new_ids and r["type"] == "tests"],
    }
    for table in ("kg_answers", "kg_answer_grading", "kg_hints"):
        rows[table] = [r for r in _json(folder / f"{table}.json") if r["question_id"] in new_ids]
    sections = [(table, cols.split(", "), json.dumps(rows[table]), len(rows[table]))
                for table, _, cols in SEED_TABLES if table in rows]
    _load_block(conn, sections)

    raw = {item["id"]: item["difficulty_raw"] for family in families
           for item in map(json.loads, (BANK / f"{family}.jsonl").read_text(encoding="utf-8").splitlines())}
    checked = {q["id"] for q, fails, _, _, tier in release.judge("cs", path)
               if q["id"] in new_ids and not fails and tier == "machine-checked"}
    if checked != new_ids:
        raise ValueError("a packaged priority question failed release verification")
    with conn.cursor() as cur:
        cur.executemany(
            """UPDATE kg_questions SET trust = 'machine-checked', needs_figure = false,
               bank_version = %s, raw_difficulty = %s WHERE id = %s""",
            [(version, raw[qid], qid) for qid in sorted(new_ids)],
        )
    return len(new_ids)


def apply_g3_quarantine(conn):
    """Apply serving quarantines and retain the legacy v33-to-v34 trust upgrade."""
    import release

    # All ordinary serving paths already use needs_figure as their displayability guard.
    serving = sorted(release.serving_quarantine())
    conn.execute(
        """UPDATE kg_questions SET trust = 'proposed', needs_figure = true
           WHERE id = ANY(%s) AND (trust <> 'proposed' OR NOT needs_figure)""",
        (serving,),
    )

    old, new = 33, 34
    previous = _json(release.OUT / f"bank_v{old}.json")
    current = _json(release.OUT / f"bank_v{new}.json")
    pending = current.get("g3_receipts", {}).get("quarantined_item_ids", [])
    if not pending:
        return
    conn.execute(
        """UPDATE kg_questions SET trust = 'proposed'
           WHERE id = ANY(%s) AND trust = 'machine-checked'
             AND (bank_version IS NULL OR bank_version < %s)""",
        (pending, new),
    )
    if conn.execute("""SELECT 1 FROM bank_releases WHERE version = %s AND sha = %s
                       AND EXISTS (SELECT 1 FROM kg_questions WHERE bank_version = %s)""",
                    (old, previous["bank_sha"], old)).fetchone():
        conn.execute("UPDATE kg_questions SET bank_version = %s WHERE bank_version = %s", (new, old))
        record_bank_release(conn, new, current)


def apply_pyq_review(conn, path=SEED):
    """Apply the v36 review and fill the first priority batch on the PYQ-only v35 branch."""
    import release
    from g1_shape import PYQ_CONTEXT_REVIEW, context_fingerprint

    old, new = 35, 36
    previous = _json(release.OUT / f"bank_v{old}.json")
    current = _json(release.OUT / f"bank_v{new}.json")
    if not current or not path.is_dir():
        return 0
    conn.execute("SELECT pg_advisory_xact_lock(hashtext('funda:priority-bank-batch'))")
    receipt = conn.execute(
        """SELECT sha FROM bank_releases WHERE version = %s AND sha = ANY(%s)
           AND EXISTS (SELECT 1 FROM kg_questions WHERE bank_version = %s)
           AND NOT EXISTS (SELECT 1 FROM bank_releases WHERE version = %s AND sha <> %s)
           FOR UPDATE""",
        (old, [previous["bank_sha"], PYQ_ONLY_V35_SHA], old, new, current["bank_sha"]),
    ).fetchone()
    if not receipt:
        return 0
    graphs = sorted(folder.name for folder in path.iterdir() if folder.is_dir())
    _, latest_path = release.latest()
    if release.bank_sha(graphs, path) != _json(latest_path)["bank_sha"]:
        return 0

    added = 0
    if receipt[0] == PYQ_ONLY_V35_SHA:
        # This variant has the same questions and review decisions as v36, apart from
        # the first priority batch and the guarded numeric-key normalizations below.
        baseline = _json(release.OUT / "bank_v34.json")
        new_ids = set(previous["bands"]) - set(baseline["bands"])
        added = _load_priority_items(conn, path, FIRST_PRIORITY_FAMILIES, new_ids, new)

    fixes = _json(HERE / "gates" / "pyq_key_normalizations.json")
    for item_id, evidence in fixes.items():
        conn.execute(
            """UPDATE kg_answers a SET answer = %s
               FROM kg_questions q
               WHERE a.question_id = q.id AND q.id = %s AND q.bank_version = %s
                 AND q.source = 'pyq' AND q.format = 'numeric' AND q.trust = 'proposed'
                 AND a.answer = %s""",
            (evidence["normalized"], item_id, old, evidence["previous"]),
        )

    verified = set(current["g3_receipts"]["prompt_bound_item_ids"])
    context = set(current["context_reviewed_item_ids"])
    review = verified | context
    quarantined = release.serving_quarantine()
    changed = 0
    for graph in SEED_ORDER:
        questions = {q["id"]: q for q in release.read(graph, "kg_questions", path)}
        ids = (review & questions.keys()) - quarantined
        if not ids:
            continue
        answers = {a["question_id"]: a for a in release.read(graph, "kg_answers", path)}
        for item_id in sorted(ids):
            question = questions[item_id]
            answer = answers.get(item_id, {})
            stem_id = question.get("stem_id")
            stem_text = questions.get(stem_id, {}).get("question_text")
            promote = item_id in verified
            clear_figure = item_id in context
            new_text = question["question_text"]
            old_text = new_text
            previous_digest = PYQ_CONTEXT_REVIEW.get(item_id, {}).get("previous_context_sha256")
            if clear_figure and previous_digest:
                prior = conn.execute(
                    "SELECT question_text FROM kg_questions WHERE id = %s AND bank_version = %s FOR UPDATE",
                    (item_id, old),
                ).fetchone()
                if prior and context_fingerprint(prior[0], stem_text or "") == previous_digest:
                    old_text = prior[0]
            result = conn.execute(
                """UPDATE kg_questions q
                   SET trust = CASE WHEN %s AND q.trust = 'proposed' THEN 'machine-checked' ELSE q.trust END,
                       needs_figure = q.needs_figure AND NOT %s,
                       bank_version = %s,
                       question_text = %s
                   WHERE q.id = %s AND q.bank_version = %s AND q.source = 'pyq'
                     AND q.format = %s AND q.question_text = %s
                     AND q.stem_id IS NOT DISTINCT FROM %s
                     AND (SELECT s.question_text FROM kg_questions s WHERE s.id = q.stem_id)
                         IS NOT DISTINCT FROM %s
                     AND (NOT %s OR ((NOT q.needs_figure OR %s) AND EXISTS (
                         SELECT 1 FROM kg_answers a WHERE a.question_id = q.id AND a.answer = %s
                             AND a.options IS NOT DISTINCT FROM %s::text[])))""",
                (promote, clear_figure, new, new_text, item_id, old, question["format"], old_text,
                 stem_id, stem_text, promote, clear_figure, answer.get("answer"), answer.get("options")),
            )
            changed += result.rowcount
    changed += conn.execute(
        "UPDATE kg_questions SET bank_version = %s WHERE bank_version = %s AND NOT (id = ANY(%s))",
        (new, old, sorted(review)),
    ).rowcount
    if added or changed:
        record_bank_release(conn, new, current)
    return added


def apply_pyq_repairs(conn, path=SEED):
    """Upgrade matching v37 rows to v38 without replacing admin edits or historical receipts."""
    import hashlib
    import release
    from keygates import prompt_fingerprint

    old, new = 37, 38
    previous = _json(release.OUT / f"bank_v{old}.json")
    current = _json(release.OUT / f"bank_v{new}.json")
    if not current or not path.is_dir():
        return 0
    conn.execute("SELECT pg_advisory_xact_lock(hashtext('funda:priority-bank-batch'))")
    if not conn.execute(
        """SELECT 1 FROM bank_releases WHERE version = %s AND sha = %s
           AND EXISTS (SELECT 1 FROM kg_questions WHERE bank_version = %s)
           AND NOT EXISTS (SELECT 1 FROM bank_releases WHERE version = %s AND sha <> %s)
           FOR UPDATE""",
        (old, previous["bank_sha"], old, new, current["bank_sha"]),
    ).fetchone():
        return 0
    graphs = sorted(folder.name for folder in path.iterdir() if folder.is_dir())
    seed_sha = release.bank_sha(graphs, path)
    version, latest_path = release.latest()
    if seed_sha != current["bank_sha"] and (version not in (39, 51) or seed_sha != _json(latest_path)["bank_sha"]):
        return 0

    repairs = _json(HERE / "gates" / "pyq_repairs_v38.json")
    if not repairs:
        return 0
    changed = 0
    for graph in sorted({evidence["graph"] for evidence in repairs.values()}):
        questions = {row["id"]: row for row in release.read(graph, "kg_questions", path)}
        answers = {row["question_id"]: row for row in release.read(graph, "kg_answers", path)}
        for item_id, evidence in repairs.items():
            if evidence["graph"] != graph:
                continue
            question, answer = questions[item_id], answers[item_id]
            stem = questions.get(question["stem_id"])
            if prompt_fingerprint(question, answer, stem) != evidence["replacement_prompt_sha256"]:
                raise ValueError(f"v38 replacement prompt differs from its receipt: {item_id}")
            if hashlib.sha256((answer["solution"] or "").encode()).hexdigest() != evidence["replacement_solution_sha256"]:
                raise ValueError(f"v38 replacement solution differs from its receipt: {item_id}")
            prior = conn.execute(
                """SELECT q.format, q.question_text, s.question_text, a.options, a.answer, a.solution
                   FROM kg_questions q
                   JOIN kg_answers a ON a.question_id = q.id
                   LEFT JOIN kg_questions s ON q.stem_id = s.id
                   JOIN kg_question_sources qs ON qs.question_id = q.id
                   JOIN documents d ON d.id = qs.document_id
                   WHERE q.id = %s AND q.source = 'pyq' AND q.bank_version = %s
                     AND q.trust = 'proposed' AND d.sha256 = %s
                   FOR UPDATE OF q, a""",
                (item_id, old, evidence["source_sha256"]),
            ).fetchone()
            if prior is None:
                continue
            fmt, text, parent_text, options, key, solution = prior
            digest = prompt_fingerprint(
                {"format": fmt, "question_text": text}, {"options": options, "answer": key},
                {"question_text": parent_text},
            )
            if digest != evidence["previous_prompt_sha256"]:
                continue
            if hashlib.sha256((solution or "").encode()).hexdigest() != evidence["previous_solution_sha256"]:
                continue
            conn.execute(
                "UPDATE kg_questions SET format = %s, question_text = %s, bank_version = %s WHERE id = %s",
                (question["format"], question["question_text"], new, item_id),
            )
            conn.execute(
                "UPDATE kg_answers SET options = %s, answer = %s, solution = %s WHERE question_id = %s",
                (answer["options"], answer["answer"], answer["solution"], item_id),
            )
            changed += 1
    changed += conn.execute(
        "UPDATE kg_questions SET bank_version = %s WHERE bank_version = %s AND NOT (id = ANY(%s))",
        (new, old, sorted(repairs)),
    ).rowcount
    if changed:
        record_bank_release(conn, new, current)
    return changed


def apply_t123_pyq_repairs(conn, path=SEED):
    """Repair matching pre-v42 PYQs without changing active bank membership."""
    import release
    from g1_shape import context_fingerprint, context_review_matches
    from keygates import prompt_fingerprint

    repairs = _json(HERE / "gates" / "pyq_repairs_t123.json")
    if not repairs:
        return
    quarantined = release.serving_quarantine()
    rows = conn.execute(
        """SELECT q.id, n.graph, q.format, q.question_text, s.question_text,
                  q.needs_figure, a.answer, a.options
           FROM kg_questions q JOIN kg_nodes n ON n.id = q.id
           JOIN kg_answers a ON a.question_id = q.id
           LEFT JOIN kg_questions s ON s.id = q.stem_id
           WHERE q.id = ANY(%s) AND q.bank_version <= 41 AND q.source = 'pyq'
             AND q.kind = 'question'
           ORDER BY q.id FOR UPDATE OF q, a""",
        (sorted(repairs),),
    ).fetchall()
    if not rows or not path.is_dir():
        return
    version, manifest = release.latest()
    graphs = sorted(folder.name for folder in path.iterdir() if folder.is_dir())
    if version < 43 or release.bank_sha(graphs, path) != _json(manifest)["bank_sha"]:
        return

    grading = {row["question_id"]: row for graph in {r["graph"] for r in repairs.values()}
               for row in release.read(graph, "kg_answer_grading", path)}
    for item, graph, fmt, question_text, stem_text, needs_figure, answer, options in rows:
        evidence = repairs[item]
        if item in quarantined:
            # A historical key normalization can update a held row in place.
            # Require the serving guard and leave its format and hold intact.
            if (not needs_figure or evidence["kind"] != "key_normalization"
                    or evidence["before"]["format"] != evidence["after"]["format"]):
                continue
        if graph != evidence["graph"] or not conn.execute(
            """SELECT 1 FROM kg_question_sources s JOIN documents d ON d.id = s.document_id
               WHERE s.question_id = %s AND d.sha256 = %s AND s.number = %s""",
            (item, evidence["source_sha256"], evidence["source_question_number"]),
        ).fetchone():
            continue
        if evidence["kind"] == "context_review":
            stem_text = stem_text or ""
            question = {"id": item, "source": "pyq"}
            if (not needs_figure or context_fingerprint(question_text, stem_text) != evidence["context_sha256"]
                    or not context_review_matches(question, question_text, stem_text)):
                continue
            conn.execute("UPDATE kg_questions SET needs_figure = false WHERE id = %s", (item,))
        else:
            digest = prompt_fingerprint(
                {"format": fmt, "question_text": question_text},
                {"answer": answer, "options": options},
                {"question_text": stem_text},
            )
            if digest != evidence["prompt_sha256"]:
                continue
            after = evidence["after"]
            if fmt != after["format"]:
                conn.execute("UPDATE kg_questions SET format = %s WHERE id = %s", (after["format"], item))
            if (answer, options) != (after["answer"], after["options"]):
                conn.execute("UPDATE kg_answers SET answer = %s, options = %s WHERE question_id = %s",
                             (after["answer"], after["options"], item))
        conn.execute("DELETE FROM kg_answer_grading WHERE question_id = %s", (item,))
        if item in grading:
            cols = next(cols for table, _, cols in SEED_TABLES if table == "kg_answer_grading")
            _load_block(conn, [("kg_answer_grading", cols.split(", "), json.dumps([grading[item]]), 1)])


def fill_verified_source_metadata(conn):
    # Algorithms Lecture 9: exact source SHA-256 and 32 physical PDF pages.
    conn.execute(
        "UPDATE documents SET page_count = 32 WHERE sha256 = %s AND COALESCE(page_count, 0) = 0",
        ("98a65423a8eb54cb6ca708ca50455ce230d7ec8b9e8127652d5cc51d2a3b7eeb",),
    )
    dates = _json(HERE / "gates" / "pyq_source_metadata.json")
    dates.update(_json(HERE / "gates" / "pyq_archive_exam_dates.json"))
    for sha, evidence in dates.items():
        conn.execute(
            """UPDATE documents
               SET exam_year = COALESCE(exam_year, %s),
                   page_count = COALESCE(NULLIF(page_count, 0), %s)
               WHERE sha256 = %s AND (exam_year IS NULL OR exam_year = %s)""",
            (evidence["year"], evidence["pages"], sha, evidence["year"]),
        )
        conn.execute(
            """UPDATE kg_question_sources s SET year = %s
               FROM documents d
               WHERE s.document_id = d.id AND d.sha256 = %s
                 AND d.exam_year = %s AND s.year IS NULL""",
            (evidence["year"], sha, evidence["year"]),
        )


def activate_bank_v39(conn, path=SEED):
    """Advance the packaged v38 membership after the verified repairs and metadata fill."""
    import release

    version, path_to_manifest = release.latest()
    if version != 39 or not path.is_dir():
        return
    receipts = dict(conn.execute("SELECT version, sha FROM bank_releases WHERE version >= 38"))
    current = _json(path_to_manifest)
    active = receipts.get(39)
    if any(v > version for v in receipts) or active not in (None, INITIAL_V39_SHA, current["bank_sha"]):
        return
    previous = _json(release.OUT / "bank_v38.json")
    from_v38 = receipts.get(38) == previous["bank_sha"] and conn.execute(
        "SELECT 1 FROM kg_questions WHERE bank_version = 38 LIMIT 1"
    ).fetchone()
    if not from_v38 and active != INITIAL_V39_SHA:
        return
    graphs = sorted(p.name for p in path.iterdir() if p.is_dir())
    if release.bank_sha(graphs, path) != current["bank_sha"]:
        return
    if from_v38:
        members = [q["id"] for graph in graphs for q in release.read(graph, "kg_questions", path)
                   if q["kind"] == "question"]
        conn.execute("UPDATE kg_questions SET bank_version = 39 WHERE bank_version = 38 AND id = ANY(%s)", (members,))
    if active != current["bank_sha"]:
        record_bank_release(conn, version, current)


def record_bank_release(conn, version, manifest):
    conn.execute("""INSERT INTO bank_releases (version, sha, manifest) VALUES (%s, %s, %s)
                    ON CONFLICT (version) DO UPDATE SET sha = EXCLUDED.sha, manifest = EXCLUDED.manifest, loaded_at = now()""",
                 (version, manifest["bank_sha"], json.dumps(manifest)))


def activate_quant_bank(conn, path=SEED):
    """Upgrade an older seeded DB (v46 or any receipt below the newest release) to the newest release manifest,
    the way the base pins its release (release.latest()), without replacing live graph or student data."""
    import release

    version, manifest_path = release.latest()
    if version is None or version < 56 or not path.is_dir():
        return
    active = conn.execute("SELECT version, sha FROM bank_releases ORDER BY version DESC LIMIT 1").fetchone()
    if active is None or active[0] >= version:
        return
    prior_path = release.OUT / f"bank_v{active[0]}.json"
    prior = _json(prior_path) if prior_path.exists() else None
    if not prior or active[1] != prior["bank_sha"]:
        return
    manifest = _json(manifest_path)
    graphs = sorted(folder.name for folder in path.iterdir() if folder.is_dir())
    if manifest["bank_sha"] != release.bank_sha(graphs, path):
        return

    area = "x_l1_quant"
    topics = release.read("cs", "kg_topics", path)
    skills = [row for row in release.read("cs", "kg_skills", path) if row["course_id"] == area]
    edges = release.read("cs", "kg_edges", path)
    topic_ids = {edge["src"] for edge in edges if edge["dst"] == area and edge["type"] == "part_of"}
    skill_ids = {row["id"] for row in skills}
    ids = topic_ids | skill_ids

    def quant_edge(edge):
        src, dst, kind = edge["src"], edge["dst"], edge["type"]
        if kind == "needs":
            return src == "goal_quant"
        if kind == "requires":
            return src in skill_ids
        return kind == "part_of" and (dst in topic_ids or (dst == area and src in topic_ids))

    rows = {
        "kg_nodes": [row for row in release.read("cs", "kg_nodes", path) if row["id"] in ids],
        "kg_topics": [row for row in topics if row["id"] in topic_ids],
        "kg_skills": skills,
        "kg_edges": [edge for edge in edges if quant_edge(edge)],
    }
    with conn.cursor() as cur:
        for table, _, cols in SEED_TABLES:
            if table not in rows:
                continue
            conflict = ("(src, dst, type) DO UPDATE SET w = EXCLUDED.w"
                        if table == "kg_edges" else "(id) DO NOTHING")
            cur.execute(f"INSERT INTO {table} ({cols}) SELECT {cols}"
                        f" FROM json_populate_recordset(NULL::{table}, %s::json) ON CONFLICT {conflict}",
                        (json.dumps(rows[table]),))
    # Later releases may add items (v58 adds 258): load those rows too; the rest keeps its membership.
    pending = set(manifest["bands"]) - set(prior["bands"])
    pending -= {i for i, in conn.execute("SELECT id FROM kg_questions WHERE id = ANY(%s)", (sorted(pending),))}
    touched = []
    for graph in SEED_ORDER:
        questions = [q for q in release.read(graph, "kg_questions", path) if q["id"] in pending]
        if not questions:
            continue
        touched.append(graph)
        ids = {q["id"] for q in questions}
        add = {"kg_questions": questions}
        for table in ("kg_answers", "kg_answer_grading", "kg_hints"):
            add[table] = [row for row in release.read(graph, table, path) if row["question_id"] in ids]
        add["kg_nodes"] = [row for row in release.read(graph, "kg_nodes", path) if row["id"] in ids]
        add["kg_edges"] = [row for row in release.read(graph, "kg_edges", path) if row["src"] in ids]
        _load_block(conn, [(table, cols.split(", "), json.dumps(add[table]), len(add[table]))
                           for table, _, cols in SEED_TABLES if table in add])
    if pending:
        stamp(conn, touched, path, only_ids=pending, record_release=False)
    conn.execute("UPDATE kg_questions SET bank_version = %s WHERE bank_version = %s", (version, active[0]))
    record_bank_release(conn, version, manifest)


def activate_bank_v51(conn, path=SEED):
    """Add the signed v51 items to a v37/v38 catalogue without replacing existing rows."""
    import release

    version, manifest_path = release.latest()
    if version != 51:
        return {}
    active = conn.execute("SELECT version, sha FROM bank_releases ORDER BY version DESC LIMIT 1").fetchone()
    current = _json(manifest_path)
    if active == (version, current["bank_sha"]):
        return {}
    if active is None or active[0] not in (37, 38):
        raise ValueError("Existing catalogue needs a verified v37 or v38 receipt before activating v51")
    previous = _json(release.OUT / f"bank_v{active[0]}.json")
    if active[1] != previous["bank_sha"]:
        raise ValueError("The existing bank receipt does not match the packaged upgrade source")
    graphs = sorted(folder.name for folder in path.iterdir() if folder.is_dir())
    if release.bank_sha(graphs, path) != current["bank_sha"]:
        raise ValueError("The packaged seed does not match bank v51")

    old_ids = set(previous["bands"])
    members = set(current["bands"])
    if not old_ids <= members:
        raise ValueError("Bank v51 removes IDs from the active release")
    additions = members - old_ids
    existing = dict(conn.execute(
        "SELECT id, bank_version FROM kg_questions WHERE id = ANY(%s)", (sorted(members),)
    ))
    if not old_ids <= existing.keys():
        raise ValueError("The active bank is missing historical questions")
    if any(existing[item] != version for item in additions & existing.keys()):
        raise ValueError("A new bank v51 question ID collides with an existing question")
    pending = additions - existing.keys()
    counts = {}
    for graph in SEED_ORDER:
        questions = [q for q in release.read(graph, "kg_questions", path) if q["id"] in pending]
        if not questions:
            continue
        ids = {q["id"] for q in questions}
        rows = {"kg_questions": questions}
        for table in ("kg_answers", "kg_answer_grading", "kg_hints"):
            rows[table] = [row for row in release.read(graph, table, path) if row["question_id"] in ids]
        rows["kg_nodes"] = [row for row in release.read(graph, "kg_nodes", path) if row["id"] in ids]
        rows["kg_edges"] = [row for row in release.read(graph, "kg_edges", path) if row["src"] in ids]
        sections = [(table, cols.split(", "), json.dumps(rows[table]), len(rows[table]))
                    for table, _, cols in SEED_TABLES if table in rows]
        counts[graph] = _load_block(conn, sections)["kg_questions"]
    if sum(counts.values()) != len(pending):
        raise ValueError("The packaged additions do not cover bank v51 membership")
    if pending:
        stamp(conn, counts, path, only_ids=pending, record_release=False)
    conn.execute(
        """UPDATE kg_questions SET bank_version = %s
           WHERE id = ANY(%s) AND bank_version IN (37, 38)""",
        (version, sorted(old_ids)),
    )
    if conn.execute("SELECT count(*) FROM kg_questions WHERE id = ANY(%s) AND bank_version = %s",
                    (sorted(members), version)).fetchone()[0] != len(members):
        raise ValueError("The active bank could not advance to complete v51 membership")
    record_bank_release(conn, version, current)
    return counts


def stamp(conn, graphs, path=SEED, *, only_ids=None, record_release=True):
    """Bank trust (R-026, R-039, kb/migrations/019), worked out from the seed files and the gates, never stored in the
    seed. bank_version is set only when the seed is the one the latest release was cut from."""
    import release
    version, last = release.latest()
    m = json.loads(last.read_text(encoding="utf-8")) if last else {}
    if m.get("bank_sha") != release.bank_sha(sorted(p.name for p in path.iterdir() if p.is_dir()), path):
        version = None
    raw = {it["id"]: it["difficulty_raw"] for p in sorted(BANK.glob("*.jsonl"))
           for it in map(json.loads, p.read_text(encoding="utf-8").splitlines())}
    quarantined = release.serving_quarantine()
    found = [(tier, "needs_figure" in fails or q["id"] in quarantined, version, raw.get(q["id"]), q["id"])
             for g in graphs for q, fails, _, _, tier in release.judge(g, path)
             if only_ids is None or q["id"] in only_ids]
    with conn.cursor() as cur:
        cur.executemany("UPDATE kg_questions SET trust = %s, needs_figure = %s, bank_version = %s, raw_difficulty = %s"
                        " WHERE id = %s", found)
    if record_release and version is not None:
        record_bank_release(conn, version, m)


def _clear_uploads(conn, graphs):
    """A reset gives back exactly the seed (PS section 6). Every live upload that wrote into one of these graphs is
    undone whole, in every graph it touched (all or nothing per upload), then its row goes. An upload document is
    deleted only when nothing references it: kg_question_sources and kg_resources point at documents with no ON DELETE,
    so deleting a cited one would abort the reset. A reset of every graph also empties the upload log and the model
    cache."""
    if not conn.execute("SELECT to_regclass('kg_uploads') IS NOT NULL").fetchone()[0]:
        return  # a database from before migration 015
    full = set(graphs) >= set(SEED_ORDER)
    has_graphs = conn.execute("SELECT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'kg_uploads'"
                              " AND column_name = 'graphs')").fetchone()[0]
    if full:
        ups = conn.execute("SELECT id, document_id FROM kg_uploads").fetchall()
    else:
        by_graphs = "OR u.graphs && %(g)s::text[]" if has_graphs else ""
        ups = conn.execute(f"""SELECT u.id, u.document_id FROM kg_uploads u WHERE u.graph = ANY(%(g)s)
                               {by_graphs}
                               OR EXISTS (SELECT 1 FROM kg_notes n JOIN kg_nodes k ON k.id = n.id
                                          WHERE n.document_id = u.document_id AND k.graph = ANY(%(g)s))""",
                           {"g": list(graphs)}).fetchall()
    docs = [d for _, d in ups if d]
    if docs:
        conn.execute("""DELETE FROM kg_nodes WHERE origin = 'upload'
                        AND id IN (SELECT id FROM kg_notes WHERE document_id = ANY(%s))""", (docs,))
    if ups:
        conn.execute("DELETE FROM kg_uploads WHERE id = ANY(%s)", ([u for u, _ in ups],))
    if full:
        conn.execute("DELETE FROM kg_llm_cache")
    conn.execute("""DELETE FROM documents d WHERE d.bucket = 'admin_upload'
                    AND NOT EXISTS (SELECT 1 FROM kg_notes WHERE document_id = d.id)
                    AND NOT EXISTS (SELECT 1 FROM kg_uploads WHERE document_id = d.id)
                    AND NOT EXISTS (SELECT 1 FROM kg_question_sources WHERE document_id = d.id)
                    AND NOT EXISTS (SELECT 1 FROM kg_resources WHERE document_id = d.id)""")


def _load_block(conn, sections):
    counts = {}
    for table, cols, text, n in sections:
        # Postgres casts each JSON value to the column's own type (json_populate_record over the table's row type)
        if table in BY_SHA:  # the file names the document by sha256; the table holds its uuid
            rest = [c for c in cols if c != "sha256"]
            conn.execute(f"INSERT INTO {table} ({', '.join(rest)}, document_id)"
                         f" SELECT {', '.join(f'r.{c}' for c in rest)}, d.id FROM json_array_elements(%s::json) e"
                         f" CROSS JOIN LATERAL json_populate_record(NULL::{table}, e) r"
                         f" LEFT JOIN documents d ON d.sha256 = e->>'sha256'", (text,))
        else:
            conflict = " ON CONFLICT (sha256) DO NOTHING" if table == "documents" else ""  # never change a stream-3 row
            conn.execute(f"INSERT INTO {table} ({', '.join(cols)}) SELECT {', '.join(cols)}"
                         f" FROM json_populate_recordset(NULL::{table}, %s::json){conflict}", (text,))
        counts[table] = n
    return counts
