"""Build one graph's course skill graph from kg/<graph>/*/courses/*.json and write kg/<graph>/<programme>/out/.

Usage: python kg/build.py --graph cs|me [questions.json ...]
Each graph (D014: cs = CSE and AI&DS, me = Mechanical) is its own folder and builds on its own.
Reads kg/<graph>/*/courses/*.json; writes kg/<graph>/<branch>/out/ for every kg/<graph>/<branch>/program.json.
Exits 1 and lists every problem if the graph or any questions file is invalid.
Schema: kg/SCHEMA.md
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent  # the code; the graphs are in its subfolders
GRAPHS = ("cs", "me", "econ", "founder", "design", "upsc", "common")  # founder, design, upsc: standalone goal graphs (D016, T245)
# common: kg/common alone, as its own Postgres graph that cs and me load on top of (load it first)
ROOT = HERE / os.environ.get("FUNDA_GRAPH", "cs")  # the active graph; --graph sets it on the command line
COMMON = HERE / "common"  # the first year and the IDE/HSS pool: one copy that cs and me both read
ID = re.compile(r"^[a-z0-9_]+$")


def roots(root=None):
    root = root or ROOT
    return [root, COMMON] if root.name in ("cs", "me", "econ") else [root]


def graph_files(pattern, root=None):
    """Files matching pattern in the graph's own folder and kg/common, as {path inside its root: path}, in that order."""
    found = {p.relative_to(r).as_posix(): p for r in roots(root) for p in r.glob(pattern)}
    return dict(sorted(found.items()))


def apply_reviewed_prerequisites(courses, path):
    """Add individually approved ME edges; leave all other proposals out."""
    nodes = {}

    def visit(node):
        if "id" in node:
            nodes.setdefault(node["id"], []).append(node)
        for child in node.get("children", []):
            visit(child)

    for course in courses:
        for topic in course["topics"]:
            visit(topic)
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        for required, review in row.get("edge_reviews", {}).items():
            if review.get("status") != "approved":
                continue
            if not review.get("by") or required not in row.get("requires", []):
                raise ValueError(f"invalid prerequisite review for {row['id']} -> {required}")
            matches = nodes.get(row["id"], [])
            if len(matches) != 1:
                raise ValueError(f"reviewed prerequisite source {row['id']} has {len(matches)} definitions")
            requires = matches[0].setdefault("requires", [])
            if required not in requires:
                requires.append(required)


def build(courses):
    """Return (graph, ontology, modules, errors) for a list of course dicts."""
    errors, nodes, part_of = [], {}, []
    course_by_id = {c["course_id"]: c for c in courses}
    # a common stub and a programme's own file with one id would silently shadow each other
    errors += [f"{i}: course defined twice" for i in sorted(course_by_id)
               if sum(c["course_id"] == i for c in courses) > 1]

    def define(n, parent, course_id):
        if "ref" in n:  # reuse a node defined elsewhere instead of copying it
            part_of.append((n["ref"], parent))
            return n["ref"]
        i = n["id"]
        if not ID.match(i):
            errors.append(f"{i}: id must be lowercase snake_case")
        if i in nodes:
            errors.append(f"{i}: defined twice (use {{\"ref\": \"{i}\"}} to reuse it)")
            return i
        node = nodes[i] = {"id": i, "name": n["name"], "source": n.get("source", "inferred"),
                           "course_id": course_id, "requires": n.get("requires", []), "children": []}
        if node["source"] not in ("syllabus", "inferred"):
            errors.append(f"{i}: source must be 'syllabus' or 'inferred'")
        part_of.append((i, parent))
        node["children"] = [define(c, i, course_id) for c in n.get("children", [])]
        if node["children"] and node["requires"]:
            errors.append(f"{i}: only leaf skills may have 'requires'")
        return i

    tops = {c["course_id"]: [define(t, c["course_id"], c["course_id"]) for t in c["topics"]] for c in courses}

    for child, parent in part_of:
        if child not in nodes:
            errors.append(f"{parent}: ref to unknown node '{child}'")
    for n in nodes.values():
        for r in n["requires"]:
            if r not in nodes:
                errors.append(f"{n['id']}: requires unknown node '{r}'")
    for cid, ts in tops.items():  # course > topic > skill only (tech-1, 2026-11-17: no middle layer)
        for t in ts:
            for k in nodes.get(t, {}).get("children", []):
                if k != t and nodes.get(k, {}).get("children"):  # k == t is a part_of cycle, reported below
                    errors.append(f"{cid}: '{k}' is a topic inside topic '{t}' (only course > topic > skill)")
    if errors:
        return None, None, None, errors

    memo = {}

    def leaves(i, path=()):
        if i in path:
            raise ValueError(f"part_of cycle: {' > '.join(path + (i,))}")
        if i not in memo:
            kids = nodes[i]["children"]
            memo[i] = sorted({l for k in kids for l in leaves(k, path + (i,))}) if kids else [i]
        return memo[i]

    try:
        for i in nodes:
            leaves(i)
    except ValueError as e:
        return None, None, None, [str(e)]

    leaf_ids = {i for i, n in nodes.items() if not n["children"]}
    req = {i: sorted({l for r in nodes[i]["requires"] for l in leaves(r)}) for i in leaf_ids}

    sem = lambda i: course_by_id[nodes[i]["course_id"]]["semester"]
    in_course = {cid: {l for t in ts for l in leaves(t)} for cid, ts in tops.items()}
    for i, rs in req.items():
        cid = nodes[i]["course_id"]
        for r in rs:
            if sem(r) > sem(i):
                errors.append(f"{i} (sem {sem(i)}) requires {r} (sem {sem(r)}): taught later")
            # A student may skip any elective, so only core skills or ones this course covers can be assumed.
            home = course_by_id[nodes[r]["course_id"]]
            external = course_by_id[cid].get("origin") == "external"  # an external area may build on any CSE skill (D016)
            if home["course_type"] != "Core" and r not in in_course[cid] and not external:
                errors.append(f"{i} ({cid}) requires {r} from elective {home['course_id']}: ref it here or require a core skill")

    # Kahn's algorithm over leaf prerequisites; whatever is left over sits on a cycle.
    indeg = {i: len(rs) for i, rs in req.items()}
    users = {i: [] for i in req}
    for i, rs in req.items():
        for r in rs:
            users[r].append(i)
    ready = [i for i, d in indeg.items() if d == 0]
    while ready:
        for u in users[ready.pop()]:
            indeg[u] -= 1
            if indeg[u] == 0:
                ready.append(u)
    stuck = sorted(i for i, d in indeg.items() if d)
    if stuck:
        errors.append(f"requires cycle among: {', '.join(stuck)}")
    if errors:
        return None, None, None, errors

    def ordered(i):  # leaves in syllabus order, each once
        kids = nodes[i]["children"]
        return list(dict.fromkeys(l for k in kids for l in ordered(k))) if kids else [i]

    def sections(t):
        """A top-level topic's leaves, grouped under its direct sub-topics; loose leaves get heading None."""
        out = []
        for k in nodes[t]["children"] or [t]:
            if nodes[k]["children"]:
                out.append({"heading": nodes[k]["name"], "micro": ordered(k)})
            elif out and out[-1]["heading"] is None:
                out[-1]["micro"].append(k)
            else:
                out.append({"heading": None, "micro": [k]})
        return out

    ontology = {t: leaves(t) for c in courses for t in tops[c["course_id"]]}
    modules = []
    for c in courses:
        for seq, t in enumerate(tops[c["course_id"]], 1):
            taught = set(leaves(t))
            modules.append({
                "node_id": f"{c['course_id']}_M{seq}",
                "course_id": c["course_id"],
                "course_type": c["course_type"],
                "course_name": c["course_name"],
                "credits": c["credits"],
                "module_sequence": seq,
                "module_name": nodes[t]["name"],
                "teaches_macro": [t],
                "teaches_micro": sorted(taught),
                "requires_micro": sorted({r for l in taught for r in req[l]} - taught),
                "sections": sections(t),
            })
    graph = {
        "courses": [{k: c[k] for k in c if k != "topics"} for c in courses],
        "nodes": [{"id": i, "name": n["name"], "source": n["source"], "course_id": n["course_id"],
                   "is_leaf": i in leaf_ids} for i, n in sorted(nodes.items())],
        "edges": sorted([{"from": a, "type": "part_of", "to": b} for a, b in part_of]
                        + [{"from": i, "type": "requires", "to": r} for i in sorted(nodes) for r in nodes[i]["requires"]],
                        key=lambda e: (e["type"], e["from"], e["to"])),
    }
    return graph, ontology, modules, []


def check_questions(questions, modules, leaf_ids):
    module_ids = {m["node_id"] for m in modules}
    errors, seen = [], set()
    for q in questions:
        qid = q.get("question_id", "?")
        if qid in seen:
            errors.append(f"{qid}: duplicate question_id")
        seen.add(qid)
        if q.get("parent_node_id") not in module_ids:
            errors.append(f"{qid}: unknown parent_node_id '{q.get('parent_node_id')}'")
        skills = q.get("tested_micro_skills") or []
        if not skills:
            errors.append(f"{qid}: tested_micro_skills is empty")
        for s in skills:
            if s not in leaf_ids:
                errors.append(f"{qid}: '{s}' is not a leaf skill")
        w = q.get("difficulty_weight")
        if not isinstance(w, (int, float)) or not 0 <= w <= 1:
            errors.append(f"{qid}: difficulty_weight must be a number in [0, 1]")
    return errors


def program_view(program, graph, ontology, modules):
    """Cut one programme's graph out of the shared graph. Returns (views, errors)."""
    pid = program["program_id"]
    course_ids = [c for cs in program["semesters"].values() for c in cs] + \
                 [c for cs in program.get("electives", {}).values() for c in cs]
    known = {c["course_id"] for c in graph["courses"]}
    errors = [f"{pid}: unknown course {c}" for c in course_ids if c not in known]
    wanted = set(course_ids)
    kids = {}
    for e in graph["edges"]:
        if e["type"] == "part_of":
            kids.setdefault(e["to"], []).append(e["from"])
    # Walk actual coverage and use the lowest course ID when several local courses cover a node.
    seen = {}
    for cid in sorted(wanted):
        stack = [cid]
        while stack:
            for k in kids.get(stack.pop(), []):
                if k not in seen:
                    seen[k] = cid
                    stack.append(k)
    nodes = [n if n["course_id"] in wanted else {**n, "course_id": seen[n["id"]]}
             for n in graph["nodes"] if n["id"] in seen]
    edges = [e for e in graph["edges"] if e["from"] in seen and (e["to"] in seen or e["to"] in wanted)]
    # Prerequisites this programme never teaches: real gaps for its students, not build errors.
    gaps = sorted({(e["from"], e["to"]) for e in graph["edges"]
                   if e["type"] == "requires" and e["from"] in seen and e["to"] not in seen})
    mods = [m for m in modules if m["course_id"] in wanted]
    programme_graph = {
        "program": {k: program[k] for k in program if k not in ("semesters", "electives")},
        "courses": [c for c in graph["courses"] if c["course_id"] in wanted],
        "nodes": nodes, "edges": edges,
    }
    view = {
        "graph": programme_graph,
        "ontology": {t: ontology[t] for m in mods for t in m["teaches_macro"]},
        "modules": mods,
        "gaps": [{"skill": a, "requires_untaught": b} for a, b in gaps],
        "levels": levels(course_ids, programme_graph, mods),
    }
    return view, errors


def levels(course_ids, graph, modules):
    """The student's three levels: L1 course -> L2 topic (a top-level topic) -> L3 micro-topic (a leaf skill).

    Storage is the same three levels: build() refuses a topic inside a topic (tech-1, 2026-11-17), so every
    section heading is null. A micro-topic shared with another course is one node: its home_course carries the
    programme graph's course_id.
    Stub courses (no topics) are listed with an empty topics list, so they stay plannable.
    """
    node = {n["id"]: n for n in graph["nodes"]}
    course = {c["course_id"]: c for c in graph["courses"]}
    out = []
    for cid in (c for c in dict.fromkeys(course_ids) if c in course):  # unknown ones are reported by program_view
        c = course[cid]
        topics = [{"id": m["teaches_macro"][0], "module_id": m["node_id"], "name": m["module_name"],
                   "micro": [{"id": l, "name": node[l]["name"], "home_course": node[l]["course_id"]}
                             for s in m["sections"] for l in s["micro"]],
                   "sections": [{"heading": s["heading"], "micro": s["micro"]} for s in m["sections"]]}
                  for m in modules if m["course_id"] == cid]
        out.append({"course_id": cid, "course_name": c["course_name"], "course_type": c["course_type"],
                    "semester": c.get("semester"), "credits": c.get("credits"), "topics": topics})
    return out


def level_sizes(levels, low=3, high=8):
    """Plan step 2 lint: how many L2 topics hold low..high micro-topics, and which fall outside."""
    sizes = [(c["course_id"], t["id"], len(t["micro"])) for c in levels for t in c["topics"]]
    inside = sum(low <= n <= high for _, _, n in sizes)
    return {"topics": len(sizes), "inside": inside, "share_inside": round(inside / len(sizes), 3) if sizes else 1.0,
            "one_item": sorted((c, t) for c, t, n in sizes if n == 1),
            "over": sorted((c, t, n) for c, t, n in sizes if n > high)}


def level_cycles(levels, graph):
    """Plan step 7: an L2 needs another L2 of its course when one of its micro-topics requires one there.
    L2 order is derived from that, so it must have no cycle. Returns each cycle as [course, L2, ..., L2]."""
    req = {}
    for e in graph["edges"]:
        if e["type"] == "requires":
            req.setdefault(e["from"], set()).add(e["to"])
    cycles = []
    for c in levels:
        home = {m["id"]: t["id"] for t in c["topics"] for m in t["micro"]}
        needs = {t["id"]: {home[r] for m in t["micro"] for r in req.get(m["id"], ()) if home.get(r, t["id"]) != t["id"]}
                 for t in c["topics"]}
        state = {}

        def visit(t, path):
            state[t] = 1
            for u in sorted(needs[t]):
                if state.get(u) == 1:
                    cycles.append([c["course_id"]] + path[path.index(u):] + [u])
                elif u not in state:
                    visit(u, path + [u])
            state[t] = 2
        for t in needs:
            if t not in state:
                visit(t, [t])
    return cycles


FORMATS = {"mcq", "msq", "short", "long", "numeric", "code", "proof"}
SOURCE_KINDS = {"pyq", "tutorial", "assignment", "derived"}
OBJECTIVE = {"mcq", "msq", "numeric"}  # auto-gradable: generated questions must be one of these
STATUSES = {"proposed", "approved"}


def prune_shared(qfiles, nfiles, leaf_ids):
    """kg/common items were tagged in the cs run, so a few link to a later CS skill (a first-year paper that asks
    about hashing). In a graph without that skill the link is left out and an item left with no link is dropped, along
    with questions derived from a dropped note. The other weights stay as tagged, so one database row holds the same
    weight for every graph; such a question's tests then sum to less than 1 (tech-1, 2026-11-16).
    Returns (links left out, ids of questions that lost a link)."""
    shared = set(graph_files("*/questions/*.json", COMMON)) | set(graph_files("*/notes/*.json", COMMON))
    if ROOT == HERE / "cs":
        shared = {key for key in shared if key.startswith("intake/notes/")}
    if not shared:
        return 0, set()
    n, gone, partial = 0, set(), set()
    for key in shared & set(nfiles):
        keep = []
        for note in nfiles[key]:
            covers = [c for c in note["covers"] if c["skill"] in leaf_ids]
            n += len(note["covers"]) - len(covers)
            (keep.append({**note, "covers": covers}) if covers else gone.add(note["id"]))
        nfiles[key] = keep
    for key in shared & set(qfiles):
        keep = []
        for q in qfiles[key]["questions"]:
            tests = [t for t in q["tests"] if t["skill"] in leaf_ids]
            n += len(q["tests"]) - len(tests)
            if not tests or q.get("derived_from") in gone:
                continue
            if len(tests) < len(q["tests"]):
                partial.add(q["id"])
            keep.append({**q, "tests": tests})
        qfiles[key] = {**qfiles[key], "questions": keep}
    return n, partial


def load_items():
    """Read the active graph's sources.json, */questions/*.json and */notes/*.json (see SCHEMA.md)."""
    sources = [s for r in roots() if (r / "sources.json").exists() for s in json.loads((r / "sources.json").read_text(encoding="utf-8"))]
    for root in roots():
        intake_sources = root / "intake" / "note_sources.json"
        if intake_sources.exists():
            sources.extend(json.loads(intake_sources.read_text(encoding="utf-8")))
    sources.sort(key=lambda s: s["id"])
    qfiles = {k: json.loads(p.read_text(encoding="utf-8")) for k, p in graph_files("*/questions/*.json").items()}
    nfiles = {k: json.loads(p.read_text(encoding="utf-8")) for k, p in graph_files("*/notes/*.json").items()}
    from load_pg import bank_notes  # our own notes (bank/notes/), each its own source document
    bsrc, bfiles, _ = bank_notes()
    sources = sorted(sources + bsrc, key=lambda s: s["id"])
    nfiles.update(bfiles)
    return sources, qfiles, nfiles


def check_weights(where, links, total_is_one):
    errors = []
    for l in links:
        if not isinstance(l.get("w"), (int, float)) or not 0 < l["w"] <= 1:
            errors.append(f"{where}: weight for '{l.get('skill')}' must be in (0, 1]")
    s = sum(l.get("w", 0) for l in links if isinstance(l.get("w"), (int, float)))
    if total_is_one and abs(s - 1) > 0.01:
        errors.append(f"{where}: 'tests' weights sum to {s:.2f}, not 1")
    if not total_is_one and s > 1.01:
        errors.append(f"{where}: weights sum to {s:.2f}, more than 1")
    return errors


# The institute's course codes (two capitals, three or four digits) must not appear in kg/: it holds only invented
# aliases such as CSX07 (pipeline/codes.py). Item ids are lower case and built from the course id, so checking the
# capitalised form and the file names is enough, and it never trips on hash fragments inside ids.
REAL_CODE = re.compile(r"(?<![0-9A-Za-z])(?:CE|CH|CS|EE|HS|IK|MA|ME|PH)\d{3,4}(?![0-9A-Za-z])")


def real_course_codes(root, skip=()):
    """Real course codes anywhere under root, except out/ and the top-level folders in skip (other graphs)."""
    errors = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).parts
        if "__pycache__" in p.parts or "out" in rel or rel[0] in skip:
            continue  # out/ is rebuilt from the checked files
        if REAL_CODE.search(p.name):
            errors.append(f"{p.relative_to(root)}: real course code in the file name")
        elif p.is_file() and p.suffix in (".json", ".md", ".py", ".sql", ".txt") and (m := REAL_CODE.search(p.read_text(encoding="utf-8"))):
            errors.append(f"{p.relative_to(root)}: real course code {m.group()} (use the alias, pipeline/codes.py)")
    return errors


def check_items(sources, qfiles, nfiles, leaf_ids, handles, partial=frozenset()):
    """partial: shared questions that lost a link in prune_shared; their tests may sum to less than 1."""
    """Every rule the question and note layers must follow. Returns a list of problems."""
    errors, seen = [], set()
    source_ids = {s["id"] for s in sources}
    note_ids = {n["id"] for notes in nfiles.values() for n in notes}

    def common(where, item):
        if not ID.match(item.get("id", "")):
            errors.append(f"{where}: id must be lowercase snake_case")
        if item.get("id") in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(item.get("id"))
        if item.get("from_source") not in source_ids:
            errors.append(f"{where}: unknown from_source '{item.get('from_source')}'")
        r = item.get("review") or {}
        if r.get("status") not in STATUSES:
            errors.append(f"{where}: review.status must be proposed or approved")
        if r.get("status") == "approved" and r.get("by") not in handles:
            errors.append(f"{where}: approved items need review.by set to a handle from team.yaml")

    for path, f in qfiles.items():
        stems = {s["id"] for s in f.get("stems", [])}
        for s in f.get("stems", []):
            common(f"{path}: {s.get('id')}", s)
        for q in f.get("questions", []):
            where = f"{path}: {q.get('id')}"
            common(where, q)
            tests = q.get("tests") or []
            if not tests:
                errors.append(f"{where}: 'tests' is empty (put untaggable questions under 'unmatched')")
            for t in tests:
                if t.get("skill") not in leaf_ids:
                    errors.append(f"{where}: '{t.get('skill')}' is not a leaf skill")
            errors += check_weights(where, tests, q.get("id") not in partial)
            if q.get("format") not in FORMATS:
                errors.append(f"{where}: format must be one of {sorted(FORMATS)}")
            if q.get("source_kind") not in SOURCE_KINDS:
                errors.append(f"{where}: source_kind must be one of {sorted(SOURCE_KINDS)}")
            if (q.get("source_kind") == "derived") != bool(q.get("derived_from")):
                errors.append(f"{where}: derived_from is required for derived questions and forbidden otherwise")
            if q.get("derived_from") and q["derived_from"] not in note_ids:
                errors.append(f"{where}: derived_from points to unknown note '{q['derived_from']}'")
            if q.get("source_kind") == "derived" and q.get("format") not in OBJECTIVE:
                errors.append(f"{where}: derived questions must be objective ({sorted(OBJECTIVE)})")
            if q.get("stem") and q["stem"] not in stems:
                errors.append(f"{where}: stem '{q['stem']}' is not in the same file")
            m, pm = q.get("marks"), q.get("paper_marks")
            if isinstance(m, (int, float)) and isinstance(pm, (int, float)) and m > pm:
                errors.append(f"{where}: marks {m} exceed paper_marks {pm}")
    for path, notes in nfiles.items():
        for n in notes:
            where = f"{path}: {n.get('id')}"
            common(where, n)
            covers = n.get("covers") or []
            if not covers:
                errors.append(f"{where}: 'covers' is empty")
            for c in covers:
                if c.get("skill") not in leaf_ids:
                    errors.append(f"{where}: '{c.get('skill')}' is not a leaf skill")
            errors += check_weights(where, covers, False)
    return errors


def check_goals(goals, leaf_ids, handles):
    """kg/goals.json: [{"id": "goal_...", "name", "skills": [{"skill", "w"}], "review"}]. Returns a list of problems."""
    errors, seen = [], set()
    for g in goals:
        where = f"goals.json: {g.get('id')}"
        if not ID.match(g.get("id", "")) or not g["id"].startswith("goal_"):
            errors.append(f"{where}: id must be lowercase snake_case starting with goal_")
        if g.get("id") in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(g.get("id"))
        if not g.get("name"):
            errors.append(f"{where}: name is missing")
        skills = [l.get("skill") for l in g.get("skills", [])]
        if len(skills) != len(set(skills)):
            errors.append(f"{where}: a skill is listed twice")
        for l in g.get("skills", []):
            if l.get("skill") not in leaf_ids:
                errors.append(f"{where}: '{l.get('skill')}' is not a leaf skill")
            if not isinstance(l.get("w"), (int, float)) or not 0 < l["w"] <= 1:
                errors.append(f"{where}: relevance for '{l.get('skill')}' must be in (0, 1]")
        r = g.get("review") or {}
        if r.get("status") not in STATUSES:
            errors.append(f"{where}: review.status must be proposed or approved")
        if r.get("status") == "approved" and r.get("by") not in handles:
            errors.append(f"{where}: approved items need review.by set to a handle from team.yaml")
    return errors


def shared_pool_leaf_ids():
    """Return CS and Econ skill IDs that a common-graph goal may share through pool links."""
    leaf_ids, errors = set(), []
    for graph_name in ("cs", "econ"):
        roots = (HERE / graph_name, COMMON)
        courses = [json.loads(p.read_text(encoding="utf-8"))
                   for root in roots for p in sorted(root.glob("*/courses/*.json"))]
        graph, _, _, problems = build(courses)
        errors.extend(f"{graph_name}: {problem}" for problem in problems)
        if graph:
            leaf_ids.update(n["id"] for n in graph["nodes"] if n["is_leaf"])
    return leaf_ids, errors


def check_aliases(aliases, leaf_ids):
    """kg/skill_aliases.json: {"_review": {...}, skill id: [alias, ...]}. Returns a list of problems."""
    errors = []
    for sid, al in aliases.items():
        if sid == "_review":
            continue
        where = f"skill_aliases.json: {sid}"
        if sid not in leaf_ids:
            errors.append(f"{where}: not a leaf skill")
        if not isinstance(al, list) or not al or not all(isinstance(a, str) and a.strip() for a in al):
            errors.append(f"{where}: must be a non-empty list of names")
        elif len({a.lower() for a in al}) != len(al):
            errors.append(f"{where}: an alias is listed twice")
    return errors


def check_same(same, leaf_ids):
    """kg/skill_same.json: {"_review": {...}, canonical skill: [duplicate, ...]}. Groups are flat and disjoint."""
    errors, seen = [], {}
    for canon, dups in same.items():
        if canon == "_review":
            continue
        where = f"skill_same.json: {canon}"
        if not isinstance(dups, list) or not dups:
            errors.append(f"{where}: must be a non-empty list of skill ids")
            continue
        for sid in [canon] + dups:
            if sid not in leaf_ids:
                errors.append(f"{where}: {sid} is not a leaf skill")
            if sid in seen:
                errors.append(f"{where}: {sid} is already in the group of {seen[sid]}")
            seen[sid] = canon
    return errors


def module_for(skills, course_id, modules):
    """§3 parent_node_id: the module of the item's course teaching most of its skills, else the first skill's module."""
    own = [m for m in modules if m["course_id"] == course_id]
    best = max(own, key=lambda m: len(set(skills) & set(m["teaches_micro"])), default=None)
    if best and set(skills) & set(best["teaches_micro"]):
        return best["node_id"]
    return next((m["node_id"] for m in modules if skills and skills[0] in m["teaches_micro"]), None)


def items_view(view, qfiles, nfiles, sources, modules, goals=()):
    """Add a programme's questions, notes and goals to its view: graph nodes and edges, index, §3 questions, coverage."""
    wanted = {c["course_id"] for c in view["graph"]["courses"]}
    skills = {n["id"] for n in view["graph"]["nodes"] if n["is_leaf"]}
    qs = [(q, f) for f in qfiles.values() for q in f.get("questions", []) if q.get("course_id") in wanted]
    ns = [n for notes in nfiles.values() for n in notes if n.get("course_id") in wanted]
    nodes, edges = view["graph"]["nodes"], view["graph"]["edges"]
    index = {"skill_to_questions": {}, "skill_to_notes": {}, "question_to_skills": {}, "skill_to_prereqs": {}}
    for q, _ in qs:
        nodes.append({"id": q["id"], "type": "question", "course_id": q["course_id"], "source_kind": q["source_kind"],
                      "format": q["format"], "marks": q.get("marks"), "status": q["review"]["status"]})
        index["question_to_skills"][q["id"]] = [t["skill"] for t in q["tests"]]
        for t in q["tests"]:
            edges.append({"from": q["id"], "type": "tests", "to": t["skill"], "w": t["w"]})
            index["skill_to_questions"].setdefault(t["skill"], []).append(q["id"])
        if q.get("derived_from"):
            edges.append({"from": q["id"], "type": "derived_from", "to": q["derived_from"]})
    for n in ns:
        node = {"id": n["id"], "type": "note", "course_id": n["course_id"], "title": n.get("title"),
                "status": n["review"]["status"]}
        nodes.append(node)
        for c in n["covers"]:
            edges.append({"from": n["id"], "type": "covers", "to": c["skill"], "w": c["w"]})
            index["skill_to_notes"].setdefault(c["skill"], []).append(n["id"])
    index["goal_to_skills"] = {}
    for g in goals:  # a goal links only to the skills this programme teaches
        links = [l for l in g["skills"] if l["skill"] in skills]
        nodes.append({"id": g["id"], "type": "goal", "name": g["name"], "status": g["review"]["status"]})
        for l in links:
            edges.append({"from": g["id"], "type": "needs", "to": l["skill"], "w": l["w"]})
        index["goal_to_skills"][g["id"]] = [l["skill"] for l in sorted(links, key=lambda l: -l["w"])]
    for e in edges:
        if e["type"] == "requires":
            index["skill_to_prereqs"].setdefault(e["from"], []).append(e["to"])
    from load_pg import frozen_ranks, ratings  # the same 1 to 10 rank the database gets, as a 0 to 1 weight
    diff = frozen_ranks(ratings(), include_unrated=True)
    questions = []
    for q, _ in qs:
        sk = [t["skill"] for t in q["tests"]]
        questions.append({"question_id": q["id"], "parent_node_id": module_for(sk, q["course_id"], modules),
                          "question_type": q["format"], "tested_micro_skills": sk,
                          "difficulty_weight": diff[q["id"]] / 10 if q["id"] in diff else 0.5})
    unmatched = [{"file": p, **u} for p, f in qfiles.items() for u in f.get("unmatched", []) if u.get("course_id") in wanted]
    view["index"] = index
    view["questions"] = questions
    view["coverage"] = {
        "skills": len(skills),
        "skills_without_questions": sorted(skills - set(index["skill_to_questions"])),
        "skills_without_notes": sorted(skills - set(index["skill_to_notes"])),
        "questions_by_course": {c: sum(q["course_id"] == c for q, _ in qs) for c in sorted(wanted)},
        "notes_by_course": {c: sum(n["course_id"] == c for n in ns) for c in sorted(wanted)},
        "unmatched_questions": unmatched,
    }


def db_conn():
    """The dev database, with every migration applied (kb is not installed as a package; pytest uses pythonpath)."""
    sys.path.insert(0, str(HERE.parent / "kb" / "src"))
    from kb.db import connect, migrate
    conn = connect()
    migrate(conn)
    return conn


def main(argv):
    global ROOT
    if "--load-summaries" in argv:
        if argv != ["--load-summaries"]:
            print("--load-summaries runs on its own after loading the graph seed", file=sys.stderr)
            return 2
        path = HERE / "node_summaries" / "summaries.jsonl"
        with db_conn() as conn:
            from kb.node_contract import load_summaries

            missing = load_summaries(conn, path)
            if missing:
                conn.rollback()
                print(f"summary import rolled back: {missing} IDs are absent from the loaded graph", file=sys.stderr)
                return 1
        print("node summaries imported; existing approvals preserved")
        return 0
    if "--teaching-links" in argv:
        import argparse

        sys.path.insert(0, str(HERE.parent))
        from kg.teaching_links import bind_teaching_digest, check_bank_membership, rebuild
        from kg import release

        parser = argparse.ArgumentParser(description="Build the teaching links for the packaged bank")
        parser.add_argument("--teaching-links", action="store_true")
        parser.add_argument("--external-chunks", type=Path)
        opts = parser.parse_args(argv)
        check_bank_membership()
        print("Teaching links:", rebuild(chunk_dir=opts.external_chunks))
        _, manifest = release.latest()
        if manifest and not bind_teaching_digest(manifest):
            print("Teaching links built; the bank manifest still needs to be reconciled", file=sys.stderr)
        return 0
    if "--release" in argv:  # a frozen bank version from seed_data/kg (kg/release.py, PRD v2 04f §5)
        sys.path.insert(0, str(HERE.parent))
        from kg import release
        from kg.teaching_links import bind_teaching_digest, check_bank_membership

        check_bank_membership()
        status = release.write()
        _, manifest = release.latest()
        if not status and manifest:
            bind_teaching_digest(manifest)
        return status
    if "--load-seed" in argv:  # no JSON, work/ or pipeline needed: seed_data/kg/ holds every graph as plain JSON
        only = [argv[argv.index("--graph") + 1]] if "--graph" in argv else None  # --graph g: that graph only
        if only:
            os.environ["FUNDA_GRAPH"] = only[0]
        from load_pg import load_seed
        with db_conn() as conn:
            counts = load_seed(conn, reset="--reset" in argv, only=only)
        for g, c in counts.items():
            print(f"loaded seed {g}: " + ", ".join(f"{k} {v}" for k, v in c.items()))
        return 0
    if "--graph" not in argv or argv.index("--graph") + 1 >= len(argv) or argv[argv.index("--graph") + 1] not in GRAPHS:
        print(f"--graph {'|'.join(GRAPHS)} is required: each graph builds on its own (D014)", file=sys.stderr)
        return 2
    i = argv.index("--graph")
    gname, argv = argv[i + 1], argv[:i] + argv[i + 2:]
    os.environ["FUNDA_GRAPH"] = gname  # load_pg (imported below) and pipeline/paths.py read it at import
    ROOT = HERE / gname
    load_db, reset, export = ("--load" in argv, "--reset" in argv, "--export-seed" in argv)
    argv = [a for a in argv if a not in ("--load", "--reset", "--export-seed")]
    if reset and not load_db:
        print("--reset only goes with --load or --load-seed", file=sys.stderr)
        return 2
    courses = [json.loads(p.read_text(encoding="utf-8")) for p in graph_files("*/courses/*.json").values()]
    if gname == "me":
        apply_reviewed_prerequisites(courses, HERE / "me" / "prerequisite_proposals.jsonl")
    graph, ontology, modules, errors = build(courses)
    programs = [(p.parent, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(ROOT.glob("*/program.json"))]
    views = []
    if not errors:
        leaf_ids = {n["id"] for n in graph["nodes"] if n["is_leaf"]}
        for path in argv:
            errors += [f"{path}: {e}" for e in check_questions(json.loads(Path(path).read_text(encoding="utf-8")), modules, leaf_ids)]
        sources, qfiles, nfiles = load_items()
        pruned, partial = prune_shared(qfiles, nfiles, leaf_ids)
        if pruned:
            print(f"  shared first-year items: {pruned} links to skills this graph lacks left out")
        team = HERE.parent / "team.yaml"
        handles = set(re.findall(r"handle:\s*([\w-]+)", team.read_text(encoding="utf-8"))) if team.exists() else set()
        errors += check_items(sources, qfiles, nfiles, leaf_ids, handles, partial)
        from ext import ext_sources, load_resources, check_resources  # external courses and files (D016, kg/ext.py)
        rfiles, xsources = load_resources(ROOT), ext_sources(ROOT)
        errors += check_resources(rfiles, leaf_ids, {s["id"] for s in sources + xsources}, handles)
        gpath = ROOT / "goals.json"
        goals = json.loads(gpath.read_text(encoding="utf-8")) if gpath.exists() else []
        goal_leaf_ids = leaf_ids
        if gname == "common" and goals:
            shared_leaf_ids, shared_errors = shared_pool_leaf_ids()
            goal_leaf_ids = leaf_ids | shared_leaf_ids
            errors += [f"shared goal targets: {e}" for e in shared_errors]
        errors += check_goals(goals, goal_leaf_ids, handles)
        apath = ROOT / "skill_aliases.json"
        errors += check_aliases(json.loads(apath.read_text(encoding="utf-8")) if apath.exists() else {}, leaf_ids)
        spath = ROOT / "skill_same.json"
        errors += check_same(json.loads(spath.read_text(encoding="utf-8")) if spath.exists() else {}, leaf_ids)
        for folder, prog in programs:
            view, errs = program_view(prog, graph, ontology, modules)
            errors += errs
            if not errs:
                errors += [f"{prog['program_id']}: L2 cycle in {c[0]}: {' > '.join(c[1:])}"
                           for c in level_cycles(view["levels"], graph)]
            if not errors:
                items_view(view, qfiles, nfiles, sources, modules, goals)
                errors += [f"{prog['program_id']} questions.json: {e}" for e in
                           check_questions(view["questions"], modules, leaf_ids) if "parent_node_id" not in e]
            views.append((folder, prog, view))
    errors += real_course_codes(HERE, skip=set(GRAPHS) - {gname, "common"})  # the code, docs and this graph; not the other graph
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    n_leaf = sum(n["is_leaf"] for n in graph["nodes"])
    print(f"all: {len(courses)} courses, {len(modules)} modules, {len(graph['nodes'])} nodes ({n_leaf} leaf skills)")
    for folder, prog, view in views:
        out = folder / "out"
        out.mkdir(exist_ok=True)
        for name, data in view.items():
            (out / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        g = view["graph"]
        print(f"{prog['program_id']}: {len(g['courses'])} courses, {len(view['modules'])} modules, "
              f"{len(g['nodes'])} nodes, {len(view['gaps'])} untaught prerequisites -> kg/{gname}/{folder.name}/out/")
        z = level_sizes(view["levels"])
        print(f"  levels: {z['topics']} L2 topics, {z['share_inside']:.0%} hold 3 to 8 micro-topics, "
              f"{len(z['one_item'])} hold one, {len(z['over'])} hold more than 8")
    if load_db or export:
        from load_pg import SEED, course_columns_by_alias, export_seed, load, rows

        with db_conn() as conn:
            if load_db:
                # Every graph's programmes, so shared courses keep all programme links.
                every = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(HERE.glob("*/*/program.json"))]
                common_goals_path = COMMON / "goals.json"
                shared_goals = json.loads(common_goals_path.read_text(encoding="utf-8")) if gname in ("cs", "econ") and common_goals_path.exists() else []
                data = rows(courses, graph, every, sources, qfiles, nfiles, goals, shared_goals=shared_goals)
                loaded = load(conn, data, sources + xsources, reset, commit=not export)
                _, unmapped = course_columns_by_alias()
                if unmapped:
                    print(f"course_columns without alias ({len(unmapped)}): {', '.join(unmapped)}")
            if export:
                counts = export_seed(conn)
        if load_db:
            print("loaded: " + ", ".join(f"{k} {v}" for k, v in loaded.items()))
        if export:
            print(f"seed: {SEED.relative_to(HERE.parent)} ({sum(p.stat().st_size for p in SEED.rglob('*.json')) / 1e6:.1f} MB): "
                  + "; ".join(f"{g} {c['kg_nodes']} nodes, {c['kg_edges']} edges" for g, c in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
