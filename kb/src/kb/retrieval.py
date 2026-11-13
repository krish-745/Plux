"""Chunking, embedding and hybrid search (full-text + dense, fused with reciprocal rank fusion)."""
import re

import psycopg

EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # D002; to be served behind LiteLLM (open TL item)
CODE_RE = re.compile(r"\b([A-Z]{2}X\d{2}|[A-Z]{2}\s?-?\d{3,4})\b")  # aliases (CSX07): the database holds no real codes
_model = None


def _embedder():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(EMBED_MODEL)
    return _model


def split(text: str, target: int = 1500, hard: int = 2400) -> list[str]:
    """Split a page on blank lines into ~target-char chunks; never exceed hard."""
    parts, cur = [], ""
    for para in re.split(r"\n\s*\n", text):
        if len(cur) + len(para) > target and cur:
            parts.append(cur)
            cur = ""
        cur = (cur + "\n\n" + para).strip()
        while len(cur) > hard:
            parts.append(cur[:hard])
            cur = cur[hard:]
    if cur.strip():
        parts.append(cur)
    return parts


def build_chunks(conn: psycopg.Connection, doc_ids: list) -> int:
    rows = conn.execute(
        "SELECT document_id, page, text FROM document_pages WHERE document_id = ANY(%s)", (doc_ids,)).fetchall()
    batch = [(d, p, i, c) for d, p, t in rows for i, c in enumerate(split(t))]
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO chunks (document_id,page,chunk_idx,text) VALUES (%s,%s,%s,%s) "
                        "ON CONFLICT DO NOTHING", batch)
    conn.commit()
    return len(batch)


def embed_missing(conn: psycopg.Connection, batch: int = 256) -> int:
    n = 0
    while True:
        rows = conn.execute("SELECT id, text FROM chunks WHERE embedding IS NULL LIMIT %s", (batch,)).fetchall()
        if not rows:
            return n
        vecs = list(_embedder().embed([t[:2000] for _, t in rows], batch_size=64))
        with conn.cursor() as cur:
            cur.executemany("UPDATE chunks SET embedding=%s::vector, embed_model=%s WHERE id=%s",
                            [(str(list(map(float, v))), EMBED_MODEL, i) for (i, _), v in zip(rows, vecs)])
        conn.commit()
        n += len(rows)


def _filters(course: str | None, doc_type: str | None):
    sql, args = "", []
    if course:
        sql += " AND d.course_code = %s"
        args.append(course)
    if doc_type:
        sql += " AND d.doc_type = %s"
        args.append(doc_type)
    return sql, args


def sparse(conn, query: str, k: int = 50, course=None, doc_type=None):
    f, a = _filters(course, doc_type)
    return conn.execute(
        f"""SELECT c.id FROM chunks c JOIN documents d ON d.id=c.document_id,
               websearch_to_tsquery('english', %s) q
            WHERE c.tsv @@ q {f} ORDER BY ts_rank_cd(c.tsv, q) DESC LIMIT %s""",
        [query, *a, k]).fetchall()


def sparse_or(conn, query: str, k: int = 50, course=None, doc_type=None):
    """OR-of-terms fallback so long natural-language queries still match."""
    terms = [t for t in re.findall(r"[A-Za-z0-9]+", query.lower()) if len(t) > 2]
    if not terms:
        return []
    f, a = _filters(course, doc_type)
    return conn.execute(
        f"""SELECT c.id FROM chunks c JOIN documents d ON d.id=c.document_id,
               to_tsquery('english', %s) q
            WHERE c.tsv @@ q {f} ORDER BY ts_rank_cd(c.tsv, q) DESC LIMIT %s""",
        [" | ".join(terms), *a, k]).fetchall()


def dense(conn, query: str, k: int = 50, course=None, doc_type=None):
    v = str(list(map(float, next(iter(_embedder().embed([query]))))))
    f, a = _filters(course, doc_type)
    return conn.execute(
        f"""SELECT c.id FROM chunks c JOIN documents d ON d.id=c.document_id
            WHERE c.embedding IS NOT NULL {f} ORDER BY c.embedding <=> %s::vector LIMIT %s""",
        [*a, v, k]).fetchall()


def rrf(*lists, k: int = 60) -> list[int]:
    score: dict[int, float] = {}
    for lst in lists:
        for rank, (cid,) in enumerate(lst):
            score[cid] = score.get(cid, 0) + 1 / (k + rank + 1)
    return sorted(score, key=score.get, reverse=True)


def search_content(conn, query: str, k: int = 10, mode: str = "hybrid", course=None, doc_type=None) -> list[dict]:
    """Returns chunks with citations: document title, course, page."""
    m = CODE_RE.search(query)
    if course is None and m and conn.execute("SELECT 1 FROM documents WHERE course_code=%s LIMIT 1",
                                             (m.group(1).replace(" ", "").replace("-", ""),)).fetchone():
        course = m.group(1).replace(" ", "").replace("-", "")  # course-code fast path
    if mode == "sparse":
        ids = [r[0] for r in (sparse(conn, query, 50, course, doc_type) or sparse_or(conn, query, 50, course, doc_type))]
    elif mode == "dense":
        ids = [r[0] for r in dense(conn, query, 50, course, doc_type)]
    else:
        ids = rrf(sparse(conn, query, 50, course, doc_type) or sparse_or(conn, query, 50, course, doc_type),
                  dense(conn, query, 50, course, doc_type))
    ids = ids[:k]
    if not ids:
        return []
    rows = conn.execute(
        """SELECT c.id, d.sha256, d.title, d.course_code, d.doc_type, c.page, left(c.text, 300)
           FROM chunks c JOIN documents d ON d.id=c.document_id WHERE c.id = ANY(%s)""", (ids,)).fetchall()
    by = {r[0]: r for r in rows}
    return [dict(zip(["chunk_id", "sha256", "title", "course", "doc_type", "page", "snippet"], by[i])) for i in ids]

