"""Multi-level KG experiment (A, C, D) on CS1101 -> CS1201 -> CS2101. Isolated and non-destructive.

Writes only: AGE graph `exp_mlkg` (dropped and rebuilt by this script), schema `exp` (same),
and a JSON result file. Reads: the team skill graph (KG_DIR) and existing chunks. No LLM calls.

Usage: PYTHONPATH=kb/src python experiments/mlkg/run_exp.py <KG_DIR>/cse/out/graph.json <out.json>
"""
import json
import re
import sys
import time
from collections import defaultdict

import networkx as nx

from kb.db import connect

COURSES = ["CS1101", "CS1201", "CS2101"]
DOMAINS = {  # level 1 is a curated seed, not from any source document
    "dom_computing": ("Computing", ["CS1101", "CS1201", "CS2101"]),
    "dom_mathematics": ("Mathematics", []),
}
MATH_HINT = re.compile(r"(recurrence|induction|asymptotic|probabil|logarithm|summation|proof|master theorem)", re.I)
G = "exp_mlkg"


def q(conn, cypher: str):
    return conn.execute(f"SELECT * FROM cypher('{G}', $$ {cypher} $$) AS (r agtype)").fetchall()


def esc(s: str) -> str:
    return s.replace("\\", " ").replace("'", " ").replace("$", " ")


def main(graph_json: str, out_path: str):
    kg = json.load(open(graph_json, encoding="utf-8"))
    nodes = {n["id"]: n for n in kg["nodes"]}
    courses = {c["course_id"]: c for c in kg["courses"]}
    part = [(e["from"], e["to"]) for e in kg["edges"] if e["type"] == "part_of"]
    req = [(e["from"], e["to"]) for e in kg["edges"] if e["type"] == "requires"]

    # subset = every node rolling up into the 3 courses, plus everything they require (transitively)
    P = nx.DiGraph(part)
    keep = {n for n in P if any(c in nx.descendants(P, n) or n == c for c in COURSES)} - set(courses)
    R = nx.DiGraph(req)
    for n in list(keep):
        if n in R:
            keep |= nx.descendants(R, n)
    keep = {n for n in keep if n in nodes}
    res = {"subset": {"skill_or_topic_nodes": len(keep), "leaves": sum(nodes[n]["is_leaf"] for n in keep),
                      "inferred_share": round(sum(nodes[n]["source"] == "inferred" for n in keep) / len(keep), 3)}}

    conn = connect(autocommit=True)
    conn.execute("LOAD 'age'")
    conn.execute('SET search_path = ag_catalog, "$user", public')
    if conn.execute("SELECT 1 FROM ag_graph WHERE name=%s", (G,)).fetchone():
        conn.execute(f"SELECT drop_graph('{G}', true)")
    conn.execute(f"SELECT create_graph('{G}')")
    t0 = time.time()

    # Level 1-2: domains and courses (course facts come from the verified relational catalogue)
    cat = {r[0]: (r[1], r[2]) for r in conn.execute(
        "SELECT code, credits, status FROM public.courses WHERE code = ANY(%s)", (list(courses),)).fetchall()}
    for did, (name, cs) in DOMAINS.items():
        q(conn, f"CREATE (:Domain {{id:'{did}', name:'{name}', layer:'curated', status:'seed'}})")
    used_courses = {nodes[n]["course_id"] for n in keep} | set(COURSES)
    for cid in used_courses:
        credits, status = cat.get(cid, (None, "missing"))
        q(conn, f"CREATE (:Course {{id:'{cid}', name:'{esc(courses[cid]['course_name'])}', "
                f"credits:{float(credits) if credits is not None else 'null'}, layer:'academic', status:'{status}', "
                f"semester:{courses[cid].get('semester') or 'null'}}})")
    for did, (_, cs) in DOMAINS.items():
        for cid in cs:
            q(conn, f"MATCH (d:Domain {{id:'{did}'}}),(c:Course {{id:'{cid}'}}) "
                    f"CREATE (c)-[:IN_DOMAIN {{layer:'curated', status:'seed'}}]->(d)")

    # Level 3-4: topics (macro, any depth) and skills (micro = leaves) from the team graph
    for n in keep:
        label = "MicroSkill" if nodes[n]["is_leaf"] else "Topic"
        q(conn, f"CREATE (:{label} {{id:'{n}', name:'{esc(nodes[n]['name'])}', course:'{nodes[n]['course_id']}', "
                f"layer:'curated', status:'unreviewed', origin:'{nodes[n]['source']}'}})")
    edges_loaded = defaultdict(int)
    for a, b in part:
        if a in keep and (b in keep or b in used_courses):
            tgt = "Course" if b in used_courses and b not in keep else ""
            q(conn, f"MATCH (x {{id:'{a}'}}),(y{':' + tgt if tgt else ''} {{id:'{b}'}}) "
                    f"CREATE (x)-[:PART_OF {{layer:'curated', status:'unreviewed'}}]->(y)")
            edges_loaded["PART_OF"] += 1
    for a, b in req:
        if a in keep and b in keep:
            q(conn, f"MATCH (x {{id:'{a}'}}),(y {{id:'{b}'}}) "
                    f"CREATE (x)-[:REQUIRES {{layer:'curated', status:'unreviewed', enforce:false}}]->(y)")
            edges_loaded["REQUIRES"] += 1
    # cross-domain link: maths-flavoured skills also roll up to Mathematics (many-to-many demo)
    for n in keep:
        if nodes[n]["is_leaf"] and MATH_HINT.search(nodes[n]["name"]):
            q(conn, f"MATCH (s {{id:'{n}'}}),(d:Domain {{id:'dom_mathematics'}}) "
                    f"CREATE (s)-[:ALSO_IN_DOMAIN {{layer:'inferred', status:'proposed', method:'keyword'}}]->(d)")
            edges_loaded["ALSO_IN_DOMAIN"] += 1

    # Level 6: evidence. Each micro-skill -> best lecture chunk and best PYQ chunk of its own course (full-text)
    conn.execute("CREATE SCHEMA IF NOT EXISTS exp")
    conn.execute("DROP TABLE IF EXISTS exp.mlkg_evidence")
    conn.execute("""CREATE TABLE exp.mlkg_evidence (skill_id text, kind text, chunk_id bigint, title text,
                    page int, score real, method text, status text)""")
    ev_stats = defaultdict(int)
    leaves = [n for n in keep if nodes[n]["is_leaf"]]
    for n in leaves:
        name = nodes[n]["name"]
        for kind, types in (("SUPPORTED_BY", ["LECTURE_SLIDE", "NOTES", "TUTORIAL"]), ("TESTED_BY", ["PYQ", "QUESTION_BANK"])):
            row = conn.execute(
                """SELECT c.id, d.title, c.page, ts_rank_cd(c.tsv, qq) s
                   FROM public.chunks c JOIN public.documents d ON d.id=c.document_id,
                        plainto_tsquery('english', %s) qq
                   WHERE d.course_code=%s AND d.doc_type = ANY(%s) AND c.tsv @@ qq
                   ORDER BY s DESC LIMIT 1""", (name, nodes[n]["course_id"], types)).fetchone()
            if row:
                conn.execute("INSERT INTO exp.mlkg_evidence VALUES (%s,%s,%s,%s,%s,%s,'fts','proposed')",
                             (n, kind, row[0], row[1], row[2], row[3]))
                q(conn, f"MATCH (s {{id:'{n}'}}) CREATE (s)-[:{kind} {{layer:'inferred', status:'proposed', "
                        f"method:'fts', chunk_id:{row[0]}, page:{row[2]}}}]->(:Evidence {{chunk_id:{row[0]}, "
                        f"title:'{esc(row[1])}', page:{row[2]}}})")
                ev_stats[kind] += 1
    res["load"] = {"secs": round(time.time() - t0, 1), "edges": dict(edges_loaded),
                   "skills_with_lecture_evidence": f"{ev_stats['SUPPORTED_BY']}/{len(leaves)}",
                   "skills_with_pyq_evidence": f"{ev_stats['TESTED_BY']}/{len(leaves)}"}

    # Experiment A: the seven questions
    target = "master_theorem" if "master_theorem" in keep else leaves[0]
    probes = {
        "A1_courses_teaching_skill": f"MATCH (s {{id:'{target}'}})-[:PART_OF*1..8]->(c:Course) RETURN DISTINCT c.id",
        "A2_prereq_skills_transitive": f"MATCH (s {{id:'{target}'}})-[:REQUIRES*1..10]->(p) RETURN DISTINCT p.id",
        "A3_lecture_evidence_for_skill": f"MATCH (s {{id:'{target}'}})-[:SUPPORTED_BY]->(e) RETURN e.title + ' p.' + toString(e.page)",
        "A4_pyqs_testing_skill": f"MATCH (s {{id:'{target}'}})-[:TESTED_BY]->(e) RETURN e.title + ' p.' + toString(e.page)",
        "A5_shared_skills_CS1201_CS2101": "MATCH (a:Course {id:'CS1201'})<-[:PART_OF*1..8]-(s)-[:PART_OF*1..8]->(b:Course {id:'CS2101'}) RETURN DISTINCT s.id",
        "A6_domain_to_source_page": "MATCH (d:Domain {id:'dom_computing'})<-[:IN_DOMAIN]-(:Course)<-[:PART_OF*1..8]-(s:MicroSkill)-[:SUPPORTED_BY]->(e) RETURN s.id + ' -> ' + e.title + ' p.' + toString(e.page) LIMIT 3",
        "A7_skill_up_to_domains": f"MATCH (s {{id:'{target}'}})-[:PART_OF*1..8]->(:Course)-[:IN_DOMAIN]->(d) RETURN DISTINCT d.name",
    }
    res["target_skill"] = target
    res["experiment_A"] = {}
    for k, cy in probes.items():
        t = time.time()
        out = [str(r[0]).strip('"') for r in q(conn, cy)]
        res["experiment_A"][k] = {"ms": round((time.time() - t) * 1000, 1), "n": len(out), "sample": out[:6]}

    # Experiment C: verification-aware answer — split a skill's prerequisite chain by layer/status
    rows = q(conn, f"MATCH (s {{id:'{target}'}})-[r:REQUIRES]->(p) RETURN [p.id, r.layer, r.status, r.enforce]")
    course_row = q(conn, "MATCH (c:Course {id:'CS2101'}) RETURN [c.credits, c.status, c.layer]")
    res["experiment_C"] = {
        "authoritative_fact": {"CS2101_credits": str(course_row[0][0])},
        "suggested_prereqs_not_enforced": [str(r[0]) for r in rows][:6],
        "rule": "only layer=academic & status=verified answers authoritatively; curated/inferred are shown as suggestions",
    }

    # Experiment D: ordered learning sequence for the target via the REQUIRES DAG
    sub = nx.DiGraph([(b, a) for a, b in req if a in keep and b in keep])  # prereq -> dependent
    need = nx.ancestors(sub, target) | {target} if target in sub else {target}
    order = list(nx.topological_sort(sub.subgraph(need)))
    ev = {r[0]: (r[1], r[2]) for r in conn.execute(
        "SELECT skill_id, title, page FROM exp.mlkg_evidence WHERE kind='SUPPORTED_BY'").fetchall()}
    res["experiment_D"] = {
        "is_dag": nx.is_directed_acyclic_graph(sub),
        "steps": len(order),
        "steps_with_resource": sum(s in ev for s in order),
        "sequence": [{"skill": s, "resource": f"{ev[s][0]} p.{ev[s][1]}" if s in ev else None} for s in order][:15],
    }

    # integrity checks
    res["checks"] = {
        "requires_cycles": len(list(nx.simple_cycles(nx.DiGraph([(a, b) for a, b in req if a in keep and b in keep])))),
        "duplicate_names": sum(1 for v in __import__("collections").Counter(
            nodes[n]["name"].lower() for n in keep).values() if v > 1),
        "graph_vertices": int(str(q(conn, "MATCH (n) RETURN count(n)")[0][0])),
        "graph_edges": int(str(q(conn, "MATCH ()-[e]->() RETURN count(e)")[0][0])),
    }
    json.dump(res, open(out_path, "w", encoding="utf-8"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
