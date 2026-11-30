"""Phase 4 eval: build a slice index, then score sparse / dense / hybrid on the seeded gold queries."""
import json
import statistics
import sys
import time
from pathlib import Path

from kb import retrieval
from kb.db import connect, migrate


def main(gold_path: Path, out_path: Path):
    gold = [json.loads(l) for l in gold_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    conn = connect()
    migrate(conn)
    # slice: every CS document, curricula, rules, plus every document a gold query expects
    want = {r["expect"]["sha256"] for r in gold if "sha256" in r["expect"]}
    want |= {s for r in gold for s in r["expect"].get("sha256_any", [])}
    ids = [r[0] for r in conn.execute(
        """SELECT id FROM documents WHERE (course_code LIKE 'CS%%' OR bucket IN ('curriculum','rules')
               OR sha256 = ANY(%s)) AND COALESCE(doc_type,'') <> 'BOOK'""", (list(want),)).fetchall()]
    t = time.time()
    n_chunks = retrieval.build_chunks(conn, ids)
    t_chunk = time.time() - t
    t = time.time()
    n_emb = retrieval.embed_missing(conn)
    t_emb = time.time() - t
    total = conn.execute("SELECT count(*), count(DISTINCT document_id), count(DISTINCT (document_id,page)) "
                         "FROM chunks").fetchone()

    res = {"slice": {"documents": total[1], "pages": total[2], "chunks": total[0],
                     "chunk_secs": round(t_chunk, 1), "embedded_now": n_emb, "embed_secs": round(t_emb, 1)}}
    page_qs = [r for r in gold if r["kind"] in ("topic", "pyq_topic")]
    rule_qs = [r for r in gold if r["kind"] == "rule"]
    for mode in ("sparse", "dense", "hybrid"):
        hits, rr, lat, rule_hit = {1: 0, 5: 0, 10: 0}, 0.0, [], 0
        for r in page_qs:
            t = time.time()
            out = retrieval.search_content(conn, r["query"], k=10, mode=mode)
            lat.append((time.time() - t) * 1000)
            tgt = (r["expect"]["sha256"], r["expect"]["page"])
            ranks = [i for i, o in enumerate(out, 1) if (o["sha256"], o["page"]) == tgt]
            if ranks:
                rr += 1 / ranks[0]
                for k in hits:
                    hits[k] += ranks[0] <= k
        for r in rule_qs:
            out = retrieval.search_content(conn, r["query"], k=5, mode=mode)
            rule_hit += any(o["sha256"] in r["expect"]["sha256_any"] for o in out)
        n = len(page_qs)
        res[mode] = {**{f"recall@{k}": round(v / n, 3) for k, v in hits.items()}, "mrr": round(rr / n, 3),
                     "rules_doc_in_top5": f"{rule_hit}/{len(rule_qs)}",
                     "latency_ms_p50": round(statistics.median(lat), 1),
                     "latency_ms_p95": round(sorted(lat)[int(0.95 * (len(lat) - 1))], 1)}

    # deterministic course facts: answered by SQL, checked against the catalogue
    facts = [r for r in gold if r["kind"] == "course_fact"]
    ok = 0
    for r in facts:
        row = conn.execute("SELECT credits FROM courses WHERE code=%s AND curriculum_version='current'",
                           (r["expect"]["course_code"],)).fetchone()
        ok += bool(row) and abs(float(row[0]) - float(r["expect"]["credits"])) < 1e-6
    res["course_facts_sql"] = f"{ok}/{len(facts)}"
    out_path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
