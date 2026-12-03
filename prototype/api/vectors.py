"""Memory version 2, embeddings (memory-architecture-v2.md). Off unless MEMORY_RETRIEVAL=hybrid and an embedding model
(EMBEDDING_MODEL, or the fake model under LLM_FAKE) is set: until the switch-on rule (§9) passes, full text ships.

- Rows (memories, session notes) are embedded in background jobs, never while the student waits.
- The only new call on the waiting path is one embedding of the student's message, with EMBED_TIMEOUT_MS and a
  full-text fallback; the same vector is handed to the KB's passages() when the model key matches.
- One table, `p1_vectors`, `halfvec` with no fixed size. Every vector query filters on `model`: rows of another size
  would make `<=>` fail ("different halfvec dimensions").
- Similarity nominates duplicates; words confirm them (memory_store.save).
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import logging
import threading
from collections import OrderedDict

from prototype.api import db, jobs
from prototype.api.config import get_door_settings, get_memory_settings

log = logging.getLogger("funda.vectors")

TEMPLATE_V = 1
RRF_K = 60
BATCH = 64

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS p1_vectors (
  owner_kind  text   NOT NULL,           -- memory | note
  owner_id    bigint NOT NULL,           -- p1_memory.id or p1_session_notes.id
  student_id  text   NOT NULL,
  model       text   NOT NULL,           -- "<EMBEDDING_MODEL>@<N>"
  text_sha    text   NOT NULL,
  template_v  int    NOT NULL,
  embedding   halfvec NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (owner_kind, owner_id, model)
);
CREATE INDEX IF NOT EXISTS p1_vectors_student ON p1_vectors (student_id, owner_kind, model);
"""
TABLES = ("p1_vectors",)

_ready: bool | None = None


def migrate(conn) -> bool:
    """Create the extension and the table. A database that refuses (read only, no pgvector) means vectors are off."""
    global _ready
    try:
        with conn.transaction():
            conn.execute(SCHEMA)
        _ready = True
    except Exception as e:  # noqa: BLE001
        log.warning("vectors off: %s", type(e).__name__)
        _ready = False
    return bool(_ready)


def available() -> bool:
    global _ready
    if _ready is None:
        try:
            with db.cursor() as cur:
                cur.execute("SELECT to_regclass('p1_vectors') IS NOT NULL AS ok")
                _ready = bool(cur.fetchone()["ok"])
        except Exception:  # noqa: BLE001
            _ready = False
    return bool(_ready)


def enabled() -> bool:
    ms = get_memory_settings()
    if ms.retrieval != "hybrid":
        return False
    if not (ms.embedding_model or get_door_settings().llm_fake):
        return False
    return available()


def _note_off(call_type: str) -> None:
    """T156 (E7): hybrid search was asked for (MEMORY_RETRIEVAL=hybrid) but there is no embedding model, no door or no
    pgvector, so word match stands in: counted. With MEMORY_RETRIEVAL=fts word match is the pick, not a fallback."""
    if get_memory_settings().retrieval == "hybrid":
        from prototype.api import degraded

        degraded.note("embedding", f"off:{call_type}")


def sim_floor() -> float:
    return get_memory_settings().sim_floor


def _door():
    from prototype.api.llm import get_llm

    llm = get_llm()
    return llm.door if llm else None


def model_key() -> str | None:
    if get_door_settings().llm_fake:
        return "fake@256"
    ms = get_memory_settings()
    if not ms.embedding_model:
        return None
    # 6.4 (1 Dec, R3): the same name kb stores in kg_vectors.model, the model without its provider route
    # (text-embedding-3-large@768 by OpenRouter or OpenAI alike), so the turn's message vector is reused for note
    # search and both sides look up the same similarity floors. A different model still gets a different name.
    return f"{ms.embedding_model.rsplit('/', 1)[-1]}@{ms.embedding_dim}"


def _lit(v: list[float]) -> str:
    return "[" + ",".join(f"{x:.6f}" for x in v) + "]"


def sha(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


# ---------------- input templates, version 1 ----------------

def memory_text(r: dict) -> str:
    return f"{r['type']}: {r['description']}\n{r['body']}"


def note_text(r: dict) -> str:
    return f"{r.get('surface_key') or 'dock'}: {r['note']}"


# ---------------- ranking ----------------

def fuse(fts: dict[int, float], cos: dict[int, float], floor: float, k: int = RRF_K) -> list[int]:
    """Reciprocal rank fusion of the full-text and cosine lists. Eligible: full-text rank above zero, or cosine at
    or above the floor. A row missing from one list gets nothing from it."""
    f_list = [i for i in sorted(fts, key=lambda i: (-fts[i], i)) if fts[i] > 0]
    c_list = [i for i in sorted(cos, key=lambda i: (-cos[i], i)) if cos[i] >= floor]
    score: dict[int, float] = {}
    for rank, i in enumerate(f_list, 1):
        score[i] = score.get(i, 0.0) + 1.0 / (k + rank)
    for rank, i in enumerate(c_list, 1):
        score[i] = score.get(i, 0.0) + 1.0 / (k + rank)
    return sorted(score, key=lambda i: (-score[i], i))


def cosines(sid: str, owner_kind: str, qvec: list[float]) -> dict[int, float]:
    key = model_key()
    if not key or not qvec:
        return {}
    with db.cursor() as cur:
        cur.execute("SELECT owner_id, 1 - (embedding <=> %s::halfvec) AS cos FROM p1_vectors "
                    "WHERE student_id=%s AND owner_kind=%s AND model=%s", (_lit(qvec), sid, owner_kind, key))
        return {int(r["owner_id"]): float(r["cos"]) for r in cur.fetchall()}


# ---------------- the message vector (the waiting path) ----------------

_cache: OrderedDict = OrderedDict()
_cache_lock = threading.Lock()
_pool = concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="p1-embed")
CACHE_SIZE = 256


def message_vector(sid: str, text: str) -> tuple[list[float] | None, str]:
    """The student's message, embedded with a timeout. Returns (vector or None, retrieval mode). Never persisted."""
    if not enabled():
        _note_off("embed_query")
        return None, "fts_off"
    key = (model_key(), sid, sha(text))
    with _cache_lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key], "hybrid"
    door = _door()
    if door is None:
        _note_off("embed_query")
        return None, "fts_off"
    ms = get_memory_settings()
    fut = _pool.submit(door.embed, [text], "embed_query", sid, ms.embed_timeout_ms / 1000.0)
    try:
        res = fut.result(timeout=ms.embed_timeout_ms / 1000.0)
    except concurrent.futures.TimeoutError:
        from prototype.api import degraded

        degraded.note("embedding", "timeout:embed_query")  # T156: word match answers this turn; counted
        return None, "fts_timeout"
    if res is None:
        return None, "fts_timeout"
    v = res.vectors[0]
    with _cache_lock:
        _cache[key] = v
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    return v, "hybrid"


def start_message_vector(sid: str, text: str) -> concurrent.futures.Future | None:
    """Start the embedding at turn start, in parallel with route() (v2 §6.1 step 1)."""
    if not enabled() or len((text or "").split()) < 3:
        return None
    return _pool.submit(message_vector, sid, text)


def forget_cache(sid: str) -> None:
    with _cache_lock:
        for k in [k for k in _cache if k[1] == sid]:
            del _cache[k]


# ---------------- duplicates (gate step 5) ----------------

def nominate(sid: str, clean: dict, live: list[dict]) -> dict | None:
    """The live row of the same type most similar to the candidate, if at or above MEMORY_DUP_COS."""
    if not live:
        return None
    door = _door() if enabled() else None
    if door is None:
        _note_off("embed_query")  # no duplicate check by meaning; the gate's word checks still run
        return None
    res = door.embed([memory_text(clean)], "embed_query", sid, get_memory_settings().embed_timeout_ms / 1000.0)
    if res is None:
        return None
    cos = cosines(sid, "memory", res.vectors[0])
    same = [r for r in live if r["type"] == clean["type"] and cos.get(r["id"], -1) >= get_memory_settings().dup_cos]
    return max(same, key=lambda r: cos[r["id"]], default=None)


# ---------------- background: embed rows, backfill ----------------

def missing(sid: str, key: str) -> list[tuple[str, int, str]]:
    with db.cursor() as cur:
        cur.execute("SELECT m.id, m.type, m.description, m.body FROM p1_memory m WHERE m.student_id=%s "
                    "AND m.name IS NOT NULL AND NOT EXISTS (SELECT 1 FROM p1_vectors v WHERE v.owner_kind='memory' "
                    "AND v.owner_id=m.id AND v.model=%s AND v.template_v=%s)", (sid, key, TEMPLATE_V))
        out = [("memory", r["id"], memory_text(r)) for r in cur.fetchall()]
        cur.execute("SELECT n.id, n.surface_key, n.note FROM p1_session_notes n WHERE n.student_id=%s AND NOT EXISTS "
                    "(SELECT 1 FROM p1_vectors v WHERE v.owner_kind='note' AND v.owner_id=n.id AND v.model=%s "
                    "AND v.template_v=%s)", (sid, key, TEMPLATE_V))
        out += [("note", r["id"], note_text(r)) for r in cur.fetchall()]
    return out


def embed_rows(sid: str) -> int:
    """Embed every row of the student that lacks a vector for the current model and template. Resumable."""
    key = model_key()
    door = _door()
    if not enabled() or not key or door is None:
        _note_off("embed_rows")
        return 0
    todo = missing(sid, key)
    n = 0
    for i in range(0, len(todo), BATCH):
        part = todo[i: i + BATCH]
        res = door.embed([t for _, _, t in part], "embed_rows", sid)
        if res is None:
            raise RuntimeError("embedding unavailable")  # the job retries later
        with db.cursor() as cur:
            for (kind, oid, text), v in zip(part, res.vectors):
                cur.execute("INSERT INTO p1_vectors (owner_kind, owner_id, student_id, model, text_sha, template_v, "
                            "embedding) VALUES (%s,%s,%s,%s,%s,%s,%s::halfvec) ON CONFLICT (owner_kind, owner_id, model) "
                            "DO UPDATE SET text_sha=EXCLUDED.text_sha, template_v=EXCLUDED.template_v, "
                            "embedding=EXCLUDED.embedding", (kind, oid, sid, res.model_key, sha(text), TEMPLATE_V,
                                                             _lit(v)))
                n += 1
    return n


def backfill() -> int:
    """At start (and after a model change): one embed_rows job per student with rows lacking a vector."""
    key = model_key()
    if not enabled() or not key:
        _note_off("embed_backfill")
        return 0
    with db.cursor() as cur:
        cur.execute("SELECT DISTINCT student_id FROM p1_memory WHERE name IS NOT NULL UNION "
                    "SELECT DISTINCT student_id FROM p1_session_notes")
        sids = [r["student_id"] for r in cur.fetchall()]
    n = 0
    for sid in sids:
        if missing(sid, key):
            n += jobs.enqueue("embed_rows", sid)
    return n


def drop_other_models(sid: str) -> None:
    key = model_key()
    if key:
        with db.cursor() as cur:
            cur.execute("DELETE FROM p1_vectors WHERE student_id=%s AND model<>%s", (sid, key))


def forget(cur, sid: str, memory_ids: list[int] | None = None) -> None:
    """Forget reaches vectors: the rows' vectors (or all of the student's), and the message cache."""
    if not available():
        return
    if memory_ids is None:
        cur.execute("DELETE FROM p1_vectors WHERE student_id=%s", (sid,))
    else:
        cur.execute("DELETE FROM p1_vectors WHERE owner_kind='memory' AND owner_id = ANY(%s)", (memory_ids,))
    forget_cache(sid)


@jobs.handler("embed_rows")
def _job_embed(key: str, payload: dict) -> None:
    embed_rows(key)
    drop_other_models(key)


@jobs.handler("embed_backfill")
def _job_backfill(key: str, payload: dict) -> None:
    backfill()
