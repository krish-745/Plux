"""Spike: real CSE graph in AGE + recursive CTE + halfvec HNSW. Usage: spike.py <database_url> <graph.json>
Leaves graph 'spike' and tables _spike_* in place (restart check reads them); drop with --drop."""
import json, random, sys, time
from collections import defaultdict

import psycopg

url, gpath = sys.argv[1], sys.argv[2]
c = psycopg.connect(url, autocommit=True)
if "--drop" in sys.argv:
    c.execute("LOAD 'age'; SET search_path=ag_catalog,public;")
    if c.execute("SELECT 1 FROM ag_graph WHERE name='spike'").fetchone():
        c.execute("SELECT drop_graph('spike', true)")
    c.execute("DROP TABLE IF EXISTS _spike_edges, _spike_vec")
    sys.exit()
if "--count" in sys.argv:  # restart check
    c.execute("LOAD 'age'; SET search_path=ag_catalog,public;")
    print(c.execute("SELECT * FROM cypher('spike', $$ MATCH ()-[e]->() RETURN count(e) $$) AS (n agtype)").fetchone()[0],
          c.execute("SELECT count(*) FROM public._spike_vec").fetchone()[0])
    sys.exit()

g = json.load(open(gpath, encoding="utf-8"))
res = {}
c.execute("CREATE EXTENSION IF NOT EXISTS age; CREATE EXTENSION IF NOT EXISTS vector;")
c.execute("LOAD 'age'; SET search_path=ag_catalog,public; SET statement_timeout='60s';")
res["versions"] = dict(c.execute("SELECT extname, extversion FROM pg_extension WHERE extname IN ('age','vector')").fetchall())
if c.execute("SELECT 1 FROM ag_graph WHERE name='spike'").fetchone():
    c.execute("SELECT drop_graph('spike', true)")
c.execute("SELECT create_graph('spike')")

# --- 1. load
label = {n["id"]: ("Skill" if n.get("is_leaf") else "Topic") if "is_leaf" in n else n["type"].capitalize() for n in g["nodes"]}
for e in g["edges"]:  # part_of may point at a course id that is not a node
    for k in ("from", "to"):
        label.setdefault(e[k], "Course")
t = time.perf_counter()
by = defaultdict(list)
for i, l in label.items():
    by[l].append(i)
for l, ids in by.items():
    for k in range(0, len(ids), 300):
        creates = ", ".join(f"(:{l} {{id: '{i}'}})" for i in ids[k:k + 300])
        c.execute(f"SELECT * FROM cypher('spike', $$ CREATE {creates} $$) AS (a agtype)")
    c.execute(f'CREATE INDEX ON spike."{l}" USING gin (properties)')
for e in g["edges"]:
    w = f" {{w: {e['w']}}}" if "w" in e else ""
    c.execute(f"SELECT * FROM cypher('spike', $$ MATCH (a:{label[e['from']]} {{id: '{e['from']}'}}), "
              f"(b:{label[e['to']]} {{id: '{e['to']}'}}) CREATE (a)-[:{e['type']}{w}]->(b) $$) AS (a agtype)")
res["load_s"] = round(time.perf_counter() - t, 1)
nv = c.execute("SELECT * FROM cypher('spike', $$ MATCH (n) RETURN count(n) $$) AS (n agtype)").fetchone()[0]
ne = c.execute("SELECT * FROM cypher('spike', $$ MATCH ()-[e]->() RETURN count(e) $$) AS (n agtype)").fetchone()[0]
res["counts_ok"] = (int(str(nv)), int(str(ne))) == (len(label), len(g["edges"]))
res["counts"] = f"{nv} vertices, {ne} edges (json: {len(label)}, {len(g['edges'])})"

# ground truth
req = defaultdict(set)
for e in g["edges"]:
    if e["type"] == "requires":
        req[e["from"]].add(e["to"])
def closure(s):
    seen, st = set(), [s]
    while st:
        for p in req[st.pop()]:
            if p not in seen:
                seen.add(p); st.append(p)
    return seen
random.seed(7)
cands = sorted(s for s in req if label[s] == "Skill")
sample = sorted(cands, key=lambda s: -len(closure(s)))[:10] + random.sample(cands, 20)  # 10 deepest + 20 random
res["max_closure"] = len(closure(sample[0]))

# --- 2. AGE multi-hop
t, ok = time.perf_counter(), 0
for s in sample:
    rows = c.execute(f"SELECT * FROM cypher('spike', $$ MATCH (:Skill {{id: '{s}'}})-[:requires*]->(p) "
                     f"RETURN DISTINCT p.id $$) AS (p agtype)").fetchall()
    ok += {json.loads(str(r[0])) for r in rows} == closure(s)
res["age_prereq"] = f"{ok}/{len(sample)} correct, {round((time.perf_counter() - t) * 1000 / len(sample), 1)} ms/query"

# --- 3. recursive CTE fallback (D004 option D)
c.execute("DROP TABLE IF EXISTS public._spike_edges")
c.execute("CREATE TABLE public._spike_edges (src text, dst text, type text, w real)")
with c.cursor().copy("COPY public._spike_edges FROM STDIN") as cp:
    for e in g["edges"]:
        cp.write_row((e["from"], e["to"], e["type"], e.get("w")))
c.execute("CREATE INDEX ON public._spike_edges (src, type)")
t, ok = time.perf_counter(), 0
for s in sample:
    rows = c.execute("""WITH RECURSIVE p(id) AS (SELECT dst FROM public._spike_edges WHERE src=%s AND type='requires'
                        UNION SELECT e.dst FROM public._spike_edges e JOIN p ON e.src=p.id AND e.type='requires')
                        SELECT id FROM p""", (s,)).fetchall()
    ok += {r[0] for r in rows} == closure(s)
res["cte_prereq"] = f"{ok}/{len(sample)} correct, {round((time.perf_counter() - t) * 1000 / len(sample), 1)} ms/query"

# --- 4. one-hop lookups
inv = defaultdict(lambda: defaultdict(set))
for e in g["edges"]:
    inv[e["type"]][e["to"]].add(e["from"])
ok = n = 0
for typ, lab in (("tests", "Question"), ("covers", "Note")):
    for s in random.sample(sorted(inv[typ]), 15):
        rows = c.execute(f"SELECT * FROM cypher('spike', $$ MATCH (x:{lab})-[:{typ}]->(:Skill {{id: '{s}'}}) "
                         f"RETURN x.id $$) AS (x agtype)").fetchall()
        ok += {json.loads(str(r[0])) for r in rows} == inv[typ][s]; n += 1
res["one_hop"] = f"{ok}/{n} correct"

# --- 5. halfvec + HNSW
c.execute("DROP TABLE IF EXISTS public._spike_vec")
c.execute("CREATE TABLE public._spike_vec (id int, e halfvec(384))")
rnd = random.Random(1)
vecs = [[rnd.gauss(0, 1) for _ in range(384)] for _ in range(5000)]
with c.cursor().copy("COPY public._spike_vec FROM STDIN") as cp:
    for i, v in enumerate(vecs):
        cp.write_row((i, "[" + ",".join(f"{x:.4f}" for x in v) + "]"))
t = time.perf_counter()
c.execute("CREATE INDEX ON public._spike_vec USING hnsw (e halfvec_cosine_ops)")
res["hnsw_build_s"] = round(time.perf_counter() - t, 1)
q = "SELECT id FROM public._spike_vec ORDER BY e <=> %s::halfvec LIMIT 10"
hits = 0
for k in range(50):
    v = "[" + ",".join(f"{x:.4f}" for x in vecs[k * 97]) + "]"
    c.execute("SET enable_indexscan=off"); exact = {r[0] for r in c.execute(q, (v,))}
    c.execute("SET enable_indexscan=on"); approx = {r[0] for r in c.execute(q, (v,))}
    hits += len(exact & approx)
res["hnsw_recall@10"] = round(hits / 500, 3)
res["table_mb"] = c.execute("SELECT pg_total_relation_size('public._spike_vec')/1e6").fetchone()[0]

for k, v in res.items():
    print(f"{k}: {v}")
