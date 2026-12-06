"""The embedding size sweep (kg-retrieval-plan step 5) and the kind B numbers (step 6), on the gold set.

    uv run --project kb python -m kb.eval.embed_bakeoff            real run: needs EMBEDDING_MODEL (the -large model) and
                                                                   LLM_API_KEY in the environment (or prototype/.env)
    uv run --project kb python -m kb.eval.embed_bakeoff --fake     offline dry run with a word-hash embedder

What it does, once:
1. Loads the seed into a scratch database (kb_eval on the DATABASE_URL server; dropped and made again each run).
2. Embeds every searchable row (kb.vectors, through LiteLLM) with the -large model at 3072, and the gold questions too.
   The vectors are cached in work/bakeoff/, so a rerun or a crash costs nothing more.
3. Makes 1536, 1024, 768, 512 and 256 by keeping the first N numbers and re-normalising (no API call), and embeds the
   -small model at 1536 (and cut to 768) as the comparison rows.
4. Scores every size, plus word match alone, with RRF k = 10, 30 and 60: recall@5 and MRR for the right skill and the
   right note (or resource), recall at each kept-skill count 1..20, and the page hit rate (question-match).
Prints the table and writes work/bakeoff/results.json. The pick: the smallest size whose skill and note recall@5 are
within about 2 points of 3072 (one gold row is about 2 points); a default stays unless beaten by more than one row.

Gold rows: tech-3's evals/kb/gold/queries.jsonl, read only, by fts_settle's rule (topic and multi_page rows; truth is the
notes on the named page and the skills they cover; a row with no such note is not_in_kb and left out), plus
kb/src/kb/eval/retrieval_gold_extra.jsonl (draft rows, unreviewed).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from pathlib import Path

import psycopg

from kb import db, retrieve, vectors
from kb.db import migrate

REPO = Path(__file__).resolve().parents[4]
WORK = REPO / "work" / "bakeoff"
TECH3 = REPO / "evals" / "kb" / "gold" / "queries.jsonl"
EXTRA = Path(__file__).with_name("retrieval_gold_extra.jsonl")
SIZES = (3072, 1536, 1024, 768, 512, 256)  # 768: the endterm guidelines fix text-embedding-3 at 768
KS = (10, 30, 60)


def _env_from_dotenv():
    """Read prototype/.env for keys not already set (the same file the app reads)."""
    p = REPO / "prototype" / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip())


def fake_embed(texts, dims=3072):
    out = []
    for t in texts:
        v = [0.0] * dims
        for w in retrieve._WORD.findall(t.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % dims] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        out.append([x / n for x in v])
    return out


def cut(v, n):
    v = v[:n]
    s = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / s for x in v]


# ---------------- the gold set ----------------

def gold(conn) -> tuple[list[dict], list[dict]]:
    """(rows to score, rows left out as not_in_kb). Each row: id, graph, query, skills, items (notes or resources), pages."""
    rows, out = [], []
    for line in TECH3.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        # One rule with evals/sources/fts_settle.py (tech-1): only `topic` rows (page + alt_pages) and `multi_page` rows
        # (first page) name a page; the truth is the notes of that document on those pages and the skills they cover.
        # Other kinds (pyq_topic, summarise_module, course facts, rules) name no page a note can be checked against.
        e = r["expect"]
        if r["kind"] == "topic":
            sha, want = e["sha256"], sorted({e["page"], *e.get("alt_pages", [])})
        elif r["kind"] == "multi_page":
            sha, first = e["pages"][0]
            want = [first]
        else:
            continue
        notes = [n for (n,) in conn.execute("""SELECT k.id FROM kg_notes k JOIN documents d ON d.id = k.document_id
                                               WHERE d.sha256 = %s AND k.pages && %s::int[] ORDER BY k.id""",
                                            (sha, want)).fetchall()]
        pages = want if notes else []
        skills = [s for (s,) in conn.execute("""SELECT DISTINCT dst FROM kg_edges WHERE src = ANY(%s)
                                                AND type = 'covers' ORDER BY dst""", (notes,)).fetchall()]
        row = {"id": f"t3_{len(rows) + len(out):02d}", "graph": "cs", "query": r["query"], "skills": skills,
               "items": notes, "pages": pages, "from": "tech-3", "kind": r["kind"]}
        (rows if skills else out).append(row)
    for line in EXTRA.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        rows.append({"id": r["id"], "graph": r["graph"], "query": r["query"], "skills": r["skills"],
                     "items": r.get("notes", []) + r.get("resources", []), "pages": r.get("pages", []),
                     "from": "extra", "kind": "topic"})
    return rows, out


# ---------------- scoring ----------------

def descendants(conn) -> dict[str, set[str]]:
    """topic -> every skill under it, so a topic hit counts for the skills it stands for."""
    down: dict[str, set[str]] = {}
    for parent, child in conn.execute("""SELECT e.dst, e.src FROM kg_edges e JOIN kg_nodes n ON n.id = e.src
                                         WHERE e.type = 'part_of' AND n.kind IN ('skill', 'topic', 'area')""").fetchall():
        down.setdefault(parent, set()).add(child)

    def walk(t, seen):
        for c in down.get(t, ()):
            if c not in seen:
                seen.add(c)
                walk(c, seen)
        return seen
    return {t: walk(t, set()) for t in down}


def score(rows, under, k, keep_max=20) -> dict:
    skill_rank, item_rank, page_hit, page_n, recall_at = [], [], 0, 0, {n: 0 for n in range(1, keep_max + 1)}
    for r in rows:
        want = set(r["skills"])
        hits = retrieve.find_nodes(r["graph"], r["query"], keep_max, k=k)
        rank = next((i for i, h in enumerate(hits, 1) if h["id"] in want or want & under.get(h["id"], set())), None)
        skill_rank.append(rank)
        for n in recall_at:
            recall_at[n] += rank is not None and rank <= n
        if r["items"]:
            ps = retrieve.passages(r["graph"], r["query"], k=10, rrf_k=k)
            rank = next((i for i, p in enumerate(ps, 1) if p["id"] in r["items"]), None)
            item_rank.append(rank)
            if r["pages"] and rank is not None:
                page_n += 1
                page_hit += bool(set(ps[rank - 1].get("pages") or []) & set(r["pages"]))

    def rec(ranks, n):
        return round(100 * sum(1 for x in ranks if x is not None and x <= n) / max(len(ranks), 1), 1)

    def mrr(ranks):
        return round(sum(1 / x for x in ranks if x) / max(len(ranks), 1), 3)
    return {"skill_r5": rec(skill_rank, 5), "skill_mrr": mrr(skill_rank), "item_r5": rec(item_rank, 5),
            "item_mrr": mrr(item_rank), "page_hit": round(100 * page_hit / max(page_n, 1), 1), "page_n": page_n,
            "skill_recall_at": {n: round(100 * v / len(rows), 1) for n, v in recall_at.items()},
            "skill_ranks": skill_rank, "item_ranks": item_rank}


# ---------------- the run ----------------

def main(argv):
    fake = "--fake" in argv
    _env_from_dotenv()
    large = "fake-large" if fake else os.environ.get("EMBEDDING_MODEL", "")
    if not large:
        print("EMBEDDING_MODEL is not set (e.g. openrouter/openai/text-embedding-3-large)", file=sys.stderr)
        return 2
    small = large.replace("-large", "-small") if "-large" in large else None
    WORK.mkdir(parents=True, exist_ok=True)
    admin = db.get_settings().database_url
    with psycopg.connect(admin, autocommit=True) as a:
        a.execute("DROP DATABASE IF EXISTS kb_eval WITH (FORCE)")
        a.execute("CREATE DATABASE kb_eval")
    sys.path.insert(0, str(REPO / "kg"))
    from load_pg import SEED, load_seed
    conn = psycopg.connect(admin.replace("dbname=kb", "dbname=kb_eval"))
    migrate(conn)
    load_seed(conn, SEED)
    rows, left_out = gold(conn)
    print(f"gold: {len(rows)} rows scored ({sum(r['from'] == 'tech-3' for r in rows)} tech-3, "
          f"{sum(r['from'] == 'extra' for r in rows)} extra), {len(left_out)} tech-3 rows not_in_kb")

    def embed_corpus(model, dims):
        key = vectors.model_key(model, dims)
        cache = WORK / vectors.seed_path(key).name
        if cache.exists():
            vectors.load(conn, key, cache)
        todo = vectors.missing(conn, key)
        print(f"{key}: {len(todo)} rows to embed (about {sum(len(t) for _, _, t in todo) // 4:,} tokens)")
        emb = (lambda t: fake_embed(t, dims)) if fake else vectors.litellm_embed(model, dims)
        vectors.embed_missing(conn, key, emb, batch=64)
        vectors.export(conn, key, cache)
        return key

    def embed_queries(model, dims):
        cache = WORK / f"queries.{vectors.seed_path(vectors.model_key(model, dims)).stem}.json"
        have = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
        todo = [r["query"] for r in rows if r["query"] not in have]
        if todo:
            vecs = fake_embed(todo, dims) if fake else vectors.litellm_embed(model, dims)(todo)
            have.update(zip(todo, vecs, strict=True))
            cache.write_text(json.dumps(have), encoding="utf-8")
        return have

    big = embed_corpus(large, 3072)
    qbig = embed_queries(large, 3072)
    for n in SIZES[1:]:
        conn.execute("""INSERT INTO kg_vectors SELECT %s, item_id, text_sha, l2_normalize(subvector(embedding, 1, %s))
                        FROM kg_vectors WHERE model = %s ON CONFLICT DO NOTHING""", (vectors.model_key(large, n), n, big))
    conn.commit()
    # the 2026-11-17 open question: skill rows with the parent topic in front ("<L2> · <L3> · aliases") or bare
    bare = vectors.model_key(f"{large}~bare", 3072)  # the key find_nodes looks up for model "<large>~bare" at 3072
    bare_cache = WORK / vectors.seed_path(bare).name
    if bare_cache.exists():
        vectors.load(conn, bare, bare_cache)
    if not conn.execute("SELECT EXISTS (SELECT 1 FROM kg_vectors WHERE model = %s)", (bare,)).fetchone()[0]:
        skills = conn.execute("""SELECT s.id, concat_ws(' · ', s.name, nullif(array_to_string(s.aliases, ', '), ''))
                                 FROM kg_skills s ORDER BY s.id""").fetchall()
        print(f"{bare}: {len(skills)} bare skill rows to embed")
        emb = (lambda t: fake_embed(t, 3072)) if fake else vectors.litellm_embed(large, 3072)
        for i in range(0, len(skills), 64):
            part = skills[i:i + 64]
            with conn.cursor() as cur:
                cur.executemany("INSERT INTO kg_vectors VALUES (%s, %s, %s, %s::halfvec)",
                                [(bare, sid, vectors.sha(t), vectors.to_halfvec(v))
                                 for (sid, t), v in zip(part, emb([t for _, t in part]), strict=True)])
        conn.execute("""INSERT INTO kg_vectors SELECT %s, v.item_id, v.text_sha, v.embedding FROM kg_vectors v
                        JOIN kg_nodes n ON n.id = v.item_id AND n.kind <> 'skill' WHERE v.model = %s""", (bare, big))
        conn.commit()
        vectors.export(conn, bare, bare_cache)
    configs = [("words only", None, None, None)] + [(f"large@{n}", large, n, qbig) for n in SIZES] + \
        [("bare L3@3072", f"{large}~bare", 3072, qbig)]
    if small:
        sm = embed_corpus(small, 1536)
        conn.execute("""INSERT INTO kg_vectors SELECT %s, item_id, text_sha, l2_normalize(subvector(embedding, 1, 768))
                        FROM kg_vectors WHERE model = %s ON CONFLICT DO NOTHING""", (vectors.model_key(small, 768), sm))
        qsmall = embed_queries(small, 1536)
        configs += [("small@1536", small, 1536, qsmall), ("small@768", small, 768, qsmall)]

    conn.commit()
    conn.autocommit = True
    db.use(conn)
    under = descendants(conn)
    results = {}
    for name, model, dims, qcache in configs:
        if model:
            os.environ["EMBEDDING_MODEL"], os.environ["EMBEDDING_DIMENSIONS"] = model, str(dims)
            vectors._query_embed = lambda texts, q=qcache, n=dims: [cut(q[t], n) for t in texts]
        else:
            os.environ.pop("EMBEDDING_MODEL", None)
            vectors._query_embed = None
        for k in KS:
            results[f"{name} k={k}"] = score(rows, under, k)
            s = results[f"{name} k={k}"]
            print(f"{name:12} k={k:<3} skill r@5 {s['skill_r5']:5}  mrr {s['skill_mrr']:.3f}   "
                  f"item r@5 {s['item_r5']:5}  mrr {s['item_mrr']:.3f}   page hit {s['page_hit']:5} (of {s['page_n']})")
    out = WORK / ("results.fake.json" if fake else "results.json")
    out.write_text(json.dumps({"rows": rows, "not_in_kb": left_out, "results": results}, indent=1), encoding="utf-8")
    print("recall at kept-skill count (k=60, large@3072):",
          results.get("large@3072 k=60", {}).get("skill_recall_at"))
    print(f"wrote {out}")
    db.use(None)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
