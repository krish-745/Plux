"""Does find_nodes put the right node, at the right level, on top? Free run: no model, no vectors.

Truth comes from the graph itself, so no labels are needed (and the queries are only as hard as our own names):
  L3:    a skill's name                    -> that skill
  L2:    a topic's name                    -> that topic
  L1:    a course's or area's name          -> that course or area
  L2kid: the names of two of a topic's skills -> that topic (a topic asked for through what it holds)
Each set is a fixed sample (ordered by md5 of the id). For each ranking variant it prints hit@1 and hit@3 per set,
and how often the top result is at the expected level. The variant with the best mean hit@3 that keeps L3 hit@1
within one point of the best is the one to set as NODE_RANK in kb/src/kb/retrieve.py; `noprefix` runs that variant with no L2 names
on the L3 rows (tech-1's open question: does the prefix help?).

Run: PYTHONPATH=. python -m evals.sources.levels_eval [--graph cs] [--n 100]
"""

from __future__ import annotations

import argparse

from prototype.api import db, retrieve

VARIANTS = {  # rank expression; Postgres weights are {D, C, B, A}
    "cd": "ts_rank_cd(r.v, q.q)",
    "rank": "ts_rank(r.v, q.q)",
    "rank_lowC": "ts_rank('{0.01, 0.05, 0.4, 1.0}', r.v, q.q)",
    "cd_lowC": "ts_rank_cd('{0.01, 0.05, 0.4, 1.0}', r.v, q.q)",
    # name fit: the share of the row's own name the query covers (normalisation 2 divides by the name's length)
    "rank_fit": "ts_rank(r.v, q.q) + ts_rank(r.nv, q.q, 2)",
    "rank_fit2": "ts_rank(r.v, q.q) + 2 * ts_rank(r.nv, q.q, 2)",
}


def _rows(sql, *args):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return [dict(r) for r in cur.fetchall()]


def sets(graph: str, n: int) -> dict[str, list[tuple[str, str, int]]]:
    """{set: [(query, truth id, truth level)]}, a fixed sample of this graph's own nodes."""
    l3 = _rows("""SELECT k.id, k.name FROM kg_skills k JOIN kg_nodes n ON n.id = k.id AND n.kind = 'skill'
                   WHERE n.graph = %s ORDER BY md5(k.id) LIMIT %s""", graph, n)
    l2 = _rows("""SELECT DISTINCT t.id, t.name, md5(t.id) FROM kg_topics t
                  JOIN kg_nodes n ON n.id = t.id AND n.kind = 'topic'
                  JOIN kg_edges e ON e.src = t.id AND e.type = 'part_of' JOIN kg_nodes p ON p.id = e.dst
                  AND p.kind IN ('course', 'area') WHERE n.graph = %s ORDER BY md5(t.id) LIMIT %s""", graph, n)
    l1 = _rows("""SELECT n.id, coalesce(c.name, t.name) AS name FROM kg_nodes n LEFT JOIN kg_courses c ON c.id = n.id
                  LEFT JOIN kg_topics t ON t.id = n.id WHERE n.kind IN ('course', 'area') AND n.graph = %s
                  AND EXISTS (SELECT 1 FROM kg_edges e JOIN kg_nodes t2 ON t2.id = e.src AND t2.kind = 'topic'
                              WHERE e.dst = n.id AND e.type = 'part_of')
                  ORDER BY md5(n.id) LIMIT %s""", graph, n)
    kids = _rows("""SELECT e.dst AS id, (array_agg(k.name ORDER BY md5(k.id)))[1:2] AS names FROM kg_edges e
                    JOIN kg_skills k ON k.id = e.src
                    JOIN kg_nodes n ON n.id = e.dst AND n.kind = 'topic' AND n.graph = %s
                    WHERE e.type = 'part_of' AND e.dst IN (SELECT t.id FROM kg_topics t JOIN kg_edges p ON p.src = t.id
                      AND p.type = 'part_of' JOIN kg_nodes pn ON pn.id = p.dst AND pn.kind IN ('course', 'area'))
                    GROUP BY e.dst HAVING count(*) >= 3 ORDER BY md5(e.dst) LIMIT %s""", graph, n)
    return {"L3": [(r["name"], r["id"], 3) for r in l3], "L2": [(r["name"], r["id"], 2) for r in l2],
            "L1": [(r["name"], r["id"], 1) for r in l1], "L2kid": [(" ".join(r["names"]), r["id"], 2) for r in kids]}


def run(graph: str, qs: dict, rank: str, prefix: bool = True) -> dict[str, tuple[float, float, float]]:
    sql = retrieve._kb._NODE_WORDS.format(cfg=retrieve.FTS_CONFIG, rank=rank,
                                          c="ctx" if prefix else "CASE WHEN level = 3 THEN NULL ELSE ctx END")
    out = {}
    with db.cursor() as cur:
        for name, items in qs.items():
            h1 = h3 = lvl = 0
            for text, truth, level in items:
                q = retrieve._tsquery(text, retrieve.FTS_MODE)
                cur.execute(sql, {"g": list(retrieve.visible(graph)), "q": q, "k": 3})
                got = cur.fetchall()
                ids = [r["id"] for r in got]
                h1 += ids[:1] == [truth]
                h3 += truth in ids
                lvl += bool(got) and got[0]["level"] == level
            k = max(1, len(items))
            out[name] = (h1 / k, h3 / k, lvl / k)
    return out


GOLD_GRAPHS = ["cs", "me", "founder", "design"]


def _l2_of(skills: set[str]) -> set[str]:
    """The topics directly under a course or area that hold these skills."""
    with db.cursor() as cur:
        cur.execute("""SELECT DISTINCT e.dst FROM kg_edges e JOIN kg_edges p ON p.src = e.dst AND p.type = 'part_of'
                       JOIN kg_nodes pn ON pn.id = p.dst AND pn.kind IN ('course', 'area')
                       WHERE e.src = ANY(%s) AND e.type = 'part_of'""", (list(skills),))
        return {r["dst"] for r in cur.fetchall()}


def gold(k: int = 5) -> dict[str, dict[str, int]]:
    """fts_settle's queries (the reachable gold rows, plus alias, noisy and word-form phrasings): is the right skill in
    find_skills' top k, in find_nodes' top k skills, and is its topic in find_nodes' top k at any level?"""
    from evals.sources import fts_settle as F

    rows = [("gold", q, t) for q, sha, pg in F.targets(F.load_gold(None)) if (t := F.truth_skills(sha, pg))]
    rows += F.synthetic()
    out: dict[str, dict[str, int]] = {}
    for style, q, truth in rows:
        o = out.setdefault(style, {"n": 0, "find_skills": 0, "find_nodes_skills": 0, "topic_any_level": 0})
        o["n"] += 1
        o["find_skills"] += bool({r["id"] for r in retrieve.find_skills(GOLD_GRAPHS, q, k)} & truth)
        nodes = retrieve.find_nodes(GOLD_GRAPHS, q, 50)
        o["find_nodes_skills"] += bool({r["id"] for r in [n for n in nodes if n["level"] == 3][:k]} & truth)
        o["topic_any_level"] += bool({r["id"] for r in nodes[:k]} & _l2_of(truth))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--graph", default="cs")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--gold", action="store_true", help="also run fts_settle's gold and phrased queries (top 5)")
    a = ap.parse_args()
    if a.gold:
        for style, o in gold().items():
            n = o.pop("n")
            print(f"{style:<11} n={n:<4}" + "".join(f"  {key} {v / n:.0%}" for key, v in o.items()))
        return
    qs = sets(a.graph, a.n)
    print(f"graph {a.graph}: " + ", ".join(f"{k} {len(v)}" for k, v in qs.items()))
    print(f"{'variant':<18}" + "".join(f"{k + ' h1/h3/lvl':>22}" for k in qs))
    results = {}
    for name, rank in VARIANTS.items():
        results[name] = run(a.graph, qs, rank)
    best = max(results, key=lambda v: sum(h3 for _, h3, _ in results[v].values()))
    results[f"{best}+noprefix"] = run(a.graph, qs, VARIANTS[best], prefix=False)
    for name, r in results.items():
        print(f"{name:<18}" + "".join(f"{h1:>8.0%}{h3:>7.0%}{lv:>7.0%}" for h1, h3, lv in r.values()))
    print(f"best mean hit@3: {best}")


if __name__ == "__main__":
    main()
