"""Vectors for kind B retrieval (kg-retrieval-plan step 6; kb/migrations/013_vectors.sql).

- Every model call goes through LiteLLM, configured only by env vars: EMBEDDING_MODEL (e.g.
  openrouter/openai/text-embedding-3-large), optional EMBEDDING_DIMENSIONS (cuts the vector, e.g. 1024), and the
  provider key LLM_API_KEY / LLM_API_BASE. No model names in code.
- The vectors are made at build time and written to kg/seed/vectors.<model>.gz as 2-byte numbers, apart from the graph
  seed, so a graph edit doesn't rewrite megabytes of vectors. At runtime only the student's question is embedded.
- ensure() runs at start-up: it loads the vectors seed for the current model if there is one, then embeds whatever is
  still missing or stale (its row text changed), in batches committed one at a time, keyed by (model, item, text hash),
  so a crash or restart carries on where it stopped. Kind A never waits on it; hybrid search uses word match alone until
  the vectors are there.

Usage: uv run --project kb python -m kb.vectors [--export]   embed what's missing for EMBEDDING_MODEL, then (--export)
write the vectors seed.
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import logging
import os
import re
import struct
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

log = logging.getLogger("kb.vectors")
SEED_DIR = Path(__file__).resolve().parents[3] / "kg" / "seed"
MAX_CHARS = 24_000  # about 6k tokens: under text-embedding-3's 8k input (the longest note is about 11k characters)
Embed = Callable[[list[str]], list[list[float]]]


def model_key(model: str | None = None, dims: int | None = None) -> str:
    """The name stored in kg_vectors.model: the model and its size, e.g. openrouter/openai/text-embedding-3-large@1024."""
    model = model if model is not None else os.environ.get("EMBEDDING_MODEL", "")
    dims = dims if dims is not None else int(os.environ.get("EMBEDDING_DIMENSIONS") or 0)
    return f"{model}@{dims}" if model and dims else model


def litellm_embed(model: str | None = None, dims: int | None = None, timeout: float | None = None) -> Embed:
    """An Embed that calls EMBEDDING_MODEL through LiteLLM with the LLM_* provider settings. `timeout` (seconds) is for
    the waiting path; build-time batches leave it unset."""
    model = model if model is not None else os.environ.get("EMBEDDING_MODEL", "")
    dims = dims if dims is not None else int(os.environ.get("EMBEDDING_DIMENSIONS") or 0)
    if not model:
        raise RuntimeError("EMBEDDING_MODEL is not set")
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no fetch of the price list (PS section 5)

    def embed(texts: list[str]) -> list[list[float]]:
        import litellm
        kw = {"model": model, "input": texts}
        if dims:
            kw["dimensions"] = dims
        if timeout:
            kw["timeout"] = timeout
        if os.environ.get("LLM_API_KEY"):
            kw["api_key"] = os.environ["LLM_API_KEY"]
        if os.environ.get("LLM_API_BASE"):
            kw["api_base"] = os.environ["LLM_API_BASE"]
        resp = litellm.embedding(**kw)
        embed.tokens += int(getattr(getattr(resp, "usage", None), "prompt_tokens", 0) or 0)
        return [d["embedding"] for d in resp.data]

    embed.tokens = 0
    return embed


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def to_halfvec(v) -> str:
    return "[" + ",".join(f"{x:.6g}" for x in v) + "]"


def missing(conn, model: str) -> list[tuple[str, str, str]]:
    """(item_id, text_sha, text) for every searchable item with no vector for `model`, or a stale one."""
    rows = conn.execute("""SELECT r.item_id, r.row_text, v.text_sha FROM kg_search_rows r
                           LEFT JOIN kg_vectors v ON v.item_id = r.item_id AND v.model = %s
                           ORDER BY r.item_id""", (model,)).fetchall()
    out = []
    for item, text, have in rows:
        text = (text or "")[:MAX_CHARS]
        if text.strip() and have != sha(text):
            out.append((item, sha(text), text))
    return out


def embed_missing(conn, model: str, embed: Embed, batch: int = 64, stop: Callable[[], bool] | None = None) -> int:
    """Embed every missing or stale item, `batch` texts per call, committing after each batch. Returns items embedded."""
    todo = missing(conn, model)
    done = 0
    for i in range(0, len(todo), batch):
        if stop and stop():
            break
        part = todo[i:i + batch]
        vecs = embed([t for _, _, t in part])
        with conn.cursor() as cur:
            cur.executemany("""INSERT INTO kg_vectors (model, item_id, text_sha, embedding) VALUES (%s, %s, %s, %s::halfvec)
                               ON CONFLICT (model, item_id) DO UPDATE SET text_sha = EXCLUDED.text_sha,
                               embedding = EXCLUDED.embedding""",
                            [(model, item, s, to_halfvec(v)) for (item, s, _), v in zip(part, vecs, strict=True)])
        conn.commit()
        done += len(part)
        log.info("embedded %d of %d (%s, %s tokens so far)", done, len(todo), model, getattr(embed, "tokens", "?"))
    return done


# --- the vectors seed: gzip of lines "item_id \t text_sha \t base64 of float16s", after a "# model" header ---

def seed_path(model: str) -> Path:
    return SEED_DIR / f"vectors.{re.sub(r'[^A-Za-z0-9.@-]+', '_', model)}.gz"


def export(conn, model: str, path: Path | None = None) -> int:
    path = path or seed_path(model)
    rows = conn.execute("SELECT item_id, text_sha, embedding::text FROM kg_vectors WHERE model = %s ORDER BY item_id",
                        (model,)).fetchall()
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as out:
        out.write(f"# {model}\n".encode())
        for item, s, emb in rows:
            v = [float(x) for x in emb.strip("[]").split(",")]
            out.write(f"{item}\t{s}\t{base64.b64encode(struct.pack(f'<{len(v)}e', *v)).decode()}\n".encode())
    return len(rows)


def load(conn, model: str, path: Path | None = None) -> int:
    """Load the vectors seed for `model` (only items still in the graph). Returns rows loaded; 0 if there is no file."""
    path = path or seed_path(model)
    if not path.exists():
        return 0
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        if f.readline().strip() != f"# {model}":
            raise ValueError(f"{path} is not for {model}")
        for line in f:
            item, s, b = line.rstrip("\n").split("\t")
            raw = base64.b64decode(b)
            rows.append((model, item, s, to_halfvec(struct.unpack(f"<{len(raw) // 2}e", raw))))
    with conn.cursor() as cur:
        cur.execute("CREATE TEMP TABLE _vec (model text, item_id text, text_sha text, embedding text) ON COMMIT DROP")
        with cur.copy("COPY _vec FROM STDIN") as cp:
            for r in rows:
                cp.write_row(r)
        cur.execute("""INSERT INTO kg_vectors SELECT v.model, v.item_id, v.text_sha, v.embedding::halfvec FROM _vec v
                       JOIN kg_nodes n ON n.id = v.item_id ON CONFLICT (model, item_id) DO NOTHING""")
        n = cur.rowcount
    conn.commit()
    return n


# --- note parts (kb/migrations/014): the same rules, keyed by (note_id, ord); seed lines "note_id#ord \t sha \t b64" ---

def missing_parts(conn, model: str) -> list[tuple[str, int, str, str]]:
    """(note_id, ord, text_sha, text) for every note part with no vector for `model`, or a stale one."""
    rows = conn.execute("""SELECT p.note_id, p.ord, p.part_text, v.text_sha FROM kg_note_parts p
                           LEFT JOIN kg_part_vectors v ON v.note_id = p.note_id AND v.ord = p.ord AND v.model = %s
                           ORDER BY p.note_id, p.ord""", (model,)).fetchall()
    out = []
    for note, ord_, text, have in rows:
        text = (text or "")[:MAX_CHARS]
        if text.strip() and have != sha(text):
            out.append((note, ord_, sha(text), text))
    return out


def embed_missing_parts(conn, model: str, embed: Embed, batch: int = 64, stop: Callable[[], bool] | None = None) -> int:
    todo = missing_parts(conn, model)
    done = 0
    for i in range(0, len(todo), batch):
        if stop and stop():
            break
        part = todo[i:i + batch]
        vecs = embed([t for *_, t in part])
        with conn.cursor() as cur:
            cur.executemany("""INSERT INTO kg_part_vectors (model, note_id, ord, text_sha, embedding)
                               VALUES (%s, %s, %s, %s, %s::halfvec)
                               ON CONFLICT (model, note_id, ord) DO UPDATE SET text_sha = EXCLUDED.text_sha,
                               embedding = EXCLUDED.embedding""",
                            [(model, n, o, s, to_halfvec(v)) for (n, o, s, _), v in zip(part, vecs, strict=True)])
        conn.commit()
        done += len(part)
        log.info("embedded %d of %d note parts (%s)", done, len(todo), model)
    return done


def part_seed_path(model: str) -> Path:
    return SEED_DIR / f"part_vectors.{re.sub(r'[^A-Za-z0-9.@-]+', '_', model)}.gz"


def export_parts(conn, model: str, path: Path | None = None) -> int:
    path = path or part_seed_path(model)
    rows = conn.execute("SELECT note_id, ord, text_sha, embedding::text FROM kg_part_vectors WHERE model = %s "
                        "ORDER BY note_id, ord", (model,)).fetchall()
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as out:
        out.write(f"# {model}\n".encode())
        for note, ord_, s, emb in rows:
            v = [float(x) for x in emb.strip("[]").split(",")]
            out.write(f"{note}#{ord_}\t{s}\t{base64.b64encode(struct.pack(f'<{len(v)}e', *v)).decode()}\n".encode())
    return len(rows)


def load_parts(conn, model: str, path: Path | None = None) -> int:
    """Load the part vectors seed for `model` (only parts still in the graph). Returns rows loaded; 0 with no file."""
    path = path or part_seed_path(model)
    if not path.exists():
        return 0
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        if f.readline().strip() != f"# {model}":
            raise ValueError(f"{path} is not for {model}")
        for line in f:
            key, s, b = line.rstrip("\n").split("\t")
            note, ord_ = key.rsplit("#", 1)
            raw = base64.b64decode(b)
            rows.append((model, note, int(ord_), s, to_halfvec(struct.unpack(f"<{len(raw) // 2}e", raw))))
    with conn.cursor() as cur:
        cur.execute("CREATE TEMP TABLE _pvec (model text, note_id text, ord int, text_sha text, embedding text) "
                    "ON COMMIT DROP")
        with cur.copy("COPY _pvec FROM STDIN") as cp:
            for r in rows:
                cp.write_row(r)
        cur.execute("""INSERT INTO kg_part_vectors SELECT v.model, v.note_id, v.ord, v.text_sha, v.embedding::halfvec
                       FROM _pvec v JOIN kg_note_parts p ON p.note_id = v.note_id AND p.ord = v.ord
                       ON CONFLICT (model, note_id, ord) DO NOTHING""")
        n = cur.rowcount
    conn.commit()
    return n


def ensure(conn, embed: Embed | None = None, model: str | None = None, stop: Callable[[], bool] | None = None) -> dict:
    """Start-up: load the vectors seeds (items, then note parts) for the current model when their table has none for
    it, then embed what's missing. A judge running the model we tested never embeds anything here: the seeds already
    hold its vectors."""
    model = model or model_key()
    if not model:
        return {"model": None, "loaded": 0, "embedded": 0}
    embed = embed or litellm_embed()
    have = conn.execute("SELECT EXISTS (SELECT 1 FROM kg_vectors WHERE model = %s)", (model,)).fetchone()[0]
    loaded = 0 if have else load(conn, model)
    embedded = embed_missing(conn, model, embed, stop=stop)
    have = conn.execute("SELECT EXISTS (SELECT 1 FROM kg_part_vectors WHERE model = %s)", (model,)).fetchone()[0]
    parts_loaded = 0 if have else load_parts(conn, model)
    parts_embedded = embed_missing_parts(conn, model, embed, stop=stop)
    return {"model": model, "loaded": loaded, "embedded": embedded, "parts_loaded": parts_loaded,
            "parts_embedded": parts_embedded}


def query_timeout() -> float:
    """Seconds a student's question may wait for its embedding (EMBED_TIMEOUT_MS, default 1200, as memory); past it, word match."""
    return max(50, int(os.environ.get("EMBED_TIMEOUT_MS") or 1200)) / 1000.0


@lru_cache(maxsize=512)
def _query_vector(model: str, text: str) -> str | None:
    return to_halfvec(litellm_embed(timeout=query_timeout())([text])[0])


_query_embed: Embed | None = None  # tests set a fake


def query_vector(text: str) -> tuple[str, str] | None:
    """(model, vector) for a student's question, or None when there is no embedding model or the call fails. The
    caller checks that kg_vectors holds this model before using it."""
    model = model_key()
    if not model or not text.strip():
        return None
    if _query_embed is not None:
        return model, to_halfvec(_query_embed([text])[0])
    try:
        return model, _query_vector(model, text)
    except Exception:  # noqa: BLE001  the provider is down or over its cap: word match carries on alone
        log.warning("query embedding failed; word match only", exc_info=True)
        return None


if __name__ == "__main__":
    import sys

    from kb.db import connect, migrate
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with connect() as c:
        migrate(c)
        print(ensure(c))
        if "--export" in sys.argv:
            print("exported", export(c, model_key()), "->", seed_path(model_key()))
            print("exported", export_parts(c, model_key()), "parts ->", part_seed_path(model_key()))
