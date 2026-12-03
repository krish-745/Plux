"""AGE Cypher vs recursive SQL on the same 30 deepest CSE skills: correctness + median ms of 3 warm runs.
Needs spike.py to have loaded graph 'spike' and table _spike_edges. Usage: compare.py <graph.json> <url>..."""
import json, statistics, sys, time, psycopg
from collections import defaultdict
g = json.load(open(sys.argv[1], encoding="utf-8"))
req = defaultdict(set)
for e in g["edges"]:
    if e["type"] == "requires": req[e["from"]].add(e["to"])
def clo(s):
    seen, st = set(), [s]
    while st:
        for p in req[st.pop()]:
            if p not in seen: seen.add(p); st.append(p)
    return seen
skills = sorted(req, key=lambda s: (-len(clo(s)), s))[:30]
AGE = "SELECT * FROM cypher('spike', $$ MATCH (:Skill {id: '%s'})-[:requires*]->(p) RETURN DISTINCT p.id $$) AS (p agtype)"
SQL = """WITH RECURSIVE p(id) AS (SELECT dst FROM public._spike_edges WHERE src=%s AND type='requires'
         UNION SELECT e.dst FROM public._spike_edges e JOIN p ON e.src=p.id AND e.type='requires') SELECT id FROM p"""
for url in sys.argv[2:]:
    c = psycopg.connect(url, autocommit=True)
    c.execute("LOAD 'age'; SET search_path=ag_catalog,public;")
    out = {}
    for name, run in (("age", lambda s: {json.loads(str(r[0])) for r in c.execute(AGE % s)}),
                      ("sql", lambda s: {r[0] for r in c.execute(SQL, (s,))})):
        ok = sum(run(s) == clo(s) for s in skills)  # also the warm-up
        ms = []
        for _ in range(3):
            t = time.perf_counter()
            for s in skills: run(s)
            ms.append((time.perf_counter() - t) * 1000 / len(skills))
        out[name] = f"{ok}/30 correct, median {statistics.median(ms):.1f} ms/query"
    print(url.rsplit(":", 1)[1].split("/")[0], out)
