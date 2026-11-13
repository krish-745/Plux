"""AGE timing on the 30 deepest skills and HNSW top-10 recall at ef_search 40/100/200. Needs spike.py loaded first. Usage: recall.py <url>... (run from the repo root)"""
import json, sys, time, psycopg
from collections import defaultdict
g = json.load(open("kg/cs/cse/out/graph.json", encoding="utf-8"))
req = defaultdict(set)
for e in g["edges"]:
    if e["type"] == "requires": req[e["from"]].add(e["to"])
def clo(s):
    seen, st = set(), [s]
    while st:
        for p in req[st.pop()]:
            if p not in seen: seen.add(p); st.append(p)
    return seen
skills = sorted(req, key=lambda s: -len(clo(s)))[:30]
for url in sys.argv[1:]:
    c = psycopg.connect(url, autocommit=True)
    c.execute("LOAD 'age'; SET search_path=ag_catalog,public;")
    runs = []
    for _ in range(3):
        t = time.perf_counter()
        for s in skills:
            c.execute(f"SELECT * FROM cypher('spike', $$ MATCH (:Skill {{id: '{s}'}})-[:requires*]->(p) RETURN DISTINCT p.id $$) AS (p agtype)").fetchall()
        runs.append(round((time.perf_counter() - t) * 1000 / len(skills), 1))
    v = "[" + ",".join("0.01" for _ in range(384)) + "]"
    rec = []
    for ef in (40, 100, 200):
        c.execute(f"SET hnsw.ef_search={ef}")
        h = 0
        for k in range(50):
            q = c.execute("SELECT e::text FROM public._spike_vec WHERE id=%s", (k * 97,)).fetchone()[0]
            sql = "SELECT id FROM public._spike_vec ORDER BY e <=> %s::halfvec LIMIT 10"
            c.execute("SET enable_indexscan=off"); ex = {r[0] for r in c.execute(sql, (q,))}
            c.execute("SET enable_indexscan=on"); ap = {r[0] for r in c.execute(sql, (q,))}
            h += len(ex & ap)
        rec.append(f"ef{ef}={h/500:.2f}")
    print(url.rsplit(":", 1)[1].split("/")[0], "AGE ms/query (30 deepest, 3 runs):", runs, "| recall@10:", " ".join(rec))
