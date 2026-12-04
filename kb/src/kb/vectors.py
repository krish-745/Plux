"""Vectors for kind B retrieval (kg-retrieval-plan step 6; kb/migrations/013_vectors.sql).

- Every model call goes through LiteLLM, configured only by env vars: EMBEDDING_MODEL (e.g.
  openrouter/openai/text-embedding-3-large), optional EMBEDDING_DIMENSIONS (cuts the vector, e.g. 1024), and the
  provider key LLM_API_KEY / LLM_API_BASE. No model names in code.
- The vectors are made at build time and written as plain JSON to seed_data/vectors/<model>/ (note parts to
  seed_data/part_vectors/<model>/), apart from the graph
  seed, so a graph edit doesn't rewrite megabytes of vectors. At runtime only the student's question is embedded.
- ensure_background() runs ensure() in a thread at start-up; search is word-only until it finishes.
- ensure() runs at start-up: it loads the vectors seed for the current model if there is one, then embeds whatever is
  still missing or stale (its row text changed), in batches committed one at a time, keyed by (model, item, text hash),
  so a crash or restart carries on where it stopped. Kind A never waits on it; hybrid search uses word match alone until
  the vectors are there.

Usage: uv run --project kb python -m kb.vectors [--export]   embed what's missing for EMBEDDING_MODEL, then (--export)
write the vectors seed.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

log = logging.getLogger("kb.vectors")
SEED_DIR = Path(__file__).resolve().parents[3] / "seed_data" / "vectors"
PART_SEED_DIR = SEED_DIR.parent / "part_vectors"
MAX_CHARS = 24_000  # about 6k tokens: under text-embedding-3's 8k input (the longest note is about 11k characters)
DEFAULT_DIMS = 768  # E10, docs/backend/DECISIONS.md
Embed = Callable[[list[str]], list[list[float]]]
building: set[str] = set()  # model keys ensure_background hasn't finished: no vector search on them yet


def model_key(model: str | None = None, dims: int | None = None) -> str:
    """The name stored in kg_vectors.model: the model without its provider route, and its size, e.g.
    text-embedding-3-large@768 for openrouter/openai/text-embedding-3-large or openai/text-embedding-3-large. The same
    model gives the same vectors by any route, so a judge on OpenAI directly finds the seed we made through OpenRouter
    (4.1 197f18a)."""
    model = model if model is not None else os.environ.get("EMBEDDING_MODEL", "")
    dims = dims if dims is not None else int(os.environ.get("EMBEDDING_DIMENSIONS") or (DEFAULT_DIMS if model else 0))
    model = model.rsplit("/", 1)[-1]
    return f"{model}@{dims}" if model and dims else model


def litellm_embed(model: str | None = None, dims: int | None = None, timeout: float | None = None) -> Embed:
    """An Embed that calls EMBEDDING_MODEL through LiteLLM with the LLM_* provider settings. `timeout` (seconds) is for
    the waiting path, which never retries; build-time batches leave it unset."""
    model = model if model is not None else os.environ.get("EMBEDDING_MODEL", "")
    dims = dims if dims is not None else int(os.environ.get("EMBEDDING_DIMENSIONS") or (DEFAULT_DIMS if model else 0))
    if not model:
        raise RuntimeError("EMBEDDING_MODEL is not set")
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no fetch of the price list (PS section 5)

    def embed(texts: list[str]) -> list[list[float]]:
        import litellm
        kw = {"model": model, "input": texts}
        if dims:
            kw["dimensions"] = dims
        if timeout:
            kw.update(timeout=timeout, max_retries=0)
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


# --- the vectors seed, plain JSON (PS section 6; from 4.1 197f18a): seed_data/vectors/<model>/meta.json names the model
# and how it was made; part-NNN.json files hold rows {"item_id", "text_sha", "embedding": [numbers]}, PART rows a file.
# Numbers are written to 5 significant digits, enough to give back the same 2-byte halfvec on load.
PART = 4000


def _write_json_seed(path: Path, model: str, rows: list[dict], dims: int) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for old in path.glob("part-*.json"):  # a smaller export leaves no stale part behind
        old.unlink()
    for n, i in enumerate(range(0, len(rows), PART)):
        lines = [json.dumps({k: v for k, v in r.items() if k != "embedding"})[:-1] + ',"embedding":['
                 + ",".join(f"{float(x):.5g}" for x in r["embedding"]) + "]}" for r in rows[i:i + PART]]
        (path / f"part-{n:03d}.json").write_bytes(("[\n" + ",\n".join(lines) + "\n]\n").encode("utf-8"))
    meta = {"model": model, "dimensions": dims, "rows": len(rows),
            "made_by": "uv run --project kb python -m kb.vectors --export (kb/src/kb/vectors.py), EMBEDDING_MODEL and"
                       " EMBEDDING_DIMENSIONS set, through LiteLLM"}
    (path / "meta.json").write_bytes((json.dumps(meta, indent=1) + "\n").encode("utf-8"))


def _read_json_seed(path: Path, model: str) -> list[dict] | None:
    if not (path / "meta.json").exists():
        return None
    if json.loads((path / "meta.json").read_text(encoding="utf-8"))["model"] != model:
        raise ValueError(f"{path} is not for {model}")
    return [r for p in sorted(path.glob("part-*.json")) for r in json.loads(p.read_text(encoding="utf-8"))]


def _vec(text: str) -> list[float]:
    return [float(x) for x in text.strip("[]").split(",")]


def seed_path(model: str) -> Path:
    return SEED_DIR / re.sub(r"[^A-Za-z0-9.@-]+", "_", model)


def export(conn, model: str, path: Path | None = None) -> int:
    rows = conn.execute("SELECT item_id, text_sha, embedding::text FROM kg_vectors WHERE model = %s ORDER BY item_id",
                        (model,)).fetchall()
    out = [{"item_id": i, "text_sha": s, "embedding": _vec(e)} for i, s, e in rows]
    _write_json_seed(path or seed_path(model), model, out, len(out[0]["embedding"]) if out else 0)
    return len(out)


def load(conn, model: str, path: Path | None = None) -> int:
    """Load the vectors seed for `model` (only items still in the graph). Returns rows loaded; 0 if there is none."""
    seed = _read_json_seed(path or seed_path(model), model)
    if seed is None:
        return 0
    rows = [(model, r["item_id"], r["text_sha"], to_halfvec(r["embedding"])) for r in seed]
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


# --- note parts (kb/migrations/014): the same rules, keyed by (note_id, ord); JSON seed rows {note_id, ord, text_sha, embedding} ---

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
    return PART_SEED_DIR / re.sub(r"[^A-Za-z0-9.@-]+", "_", model)


def export_parts(conn, model: str, path: Path | None = None) -> int:
    rows = conn.execute("SELECT note_id, ord, text_sha, embedding::text FROM kg_part_vectors WHERE model = %s "
                        "ORDER BY note_id, ord", (model,)).fetchall()
    out = [{"note_id": n, "ord": o, "text_sha": s, "embedding": _vec(e)} for n, o, s, e in rows]
    _write_json_seed(path or part_seed_path(model), model, out, len(out[0]["embedding"]) if out else 0)
    return len(out)


def load_parts(conn, model: str, path: Path | None = None) -> int:
    """Load the part vectors seed for `model` (only parts still in the graph). Returns rows loaded; 0 with no seed."""
    seed = _read_json_seed(path or part_seed_path(model), model)
    if seed is None:
        return 0
    rows = [(model, r["note_id"], int(r["ord"]), r["text_sha"], to_halfvec(r["embedding"])) for r in seed]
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
    # Part vectors ship at 768 in seed_data/part_vectors/text-embedding-3-large@768/. Without a loaded seed, embedding
    # ~2.3k parts on every fresh database would spend money unasked: it runs only with EMBED_PARTS_ON_START=1 or when a part seed was loaded.
    parts_embedded = (embed_missing_parts(conn, model, embed, stop=stop)
                      if parts_loaded or os.environ.get("EMBED_PARTS_ON_START") == "1" else 0)
    return {"model": model, "loaded": loaded, "embedded": embedded, "parts_loaded": parts_loaded,
            "parts_embedded": parts_embedded}


def embed_timeout_ms() -> int:
    """F3 (docs/backend/DECISIONS.md) sets the same embedding budget for graph search and memory."""
    try:
        return max(50, int(os.environ.get("EMBED_TIMEOUT_MS", "")))
    except ValueError:
        return 2500


def query_timeout() -> float:
    """Seconds a student's question may wait for its embedding before falling back to word match."""
    return embed_timeout_ms() / 1000.0


def ensure_background(connect: Callable, embed: Embed | None = None, model: str | None = None) -> threading.Thread:
    """ensure() in a daemon thread on its own connection (`connect()` makes it). Until it finishes, search for this
    model is word-only; if it fails it stays word-only and the next start carries on where it stopped."""
    model = model or model_key()
    building.add(model)

    def run():
        try:
            with connect() as conn:
                log.info("vectors ready: %s", ensure(conn, embed, model))
            building.discard(model)
        except Exception:  # noqa: BLE001  no key, an outage: word match carries on alone
            log.warning("embedding the missing rows failed; word match only", exc_info=True)

    thread = threading.Thread(target=run, name="kb-vectors", daemon=True)
    thread.start()
    return thread


@lru_cache(maxsize=10_000)  # in process, per question text (04d section 3); a failed call isn't kept
def _query_vector(model: str, text: str) -> str:
    return to_halfvec((door_embed or litellm_embed(timeout=query_timeout()))([text])[0])


# 6.4 (audit 1 Dec, P1): the app sets this to its model door, so a question's embedding is logged, capped, redacted
# and counted like every other model call. It must raise on failure (the waiting path above then answers by words).
# Unset (kb's own tools, tests), kb calls LiteLLM itself as before.
door_embed: Embed | None = None


_query_embed: Embed | None = None  # tests set a fake
_query_slots = threading.BoundedSemaphore(8)


def query_vector(text: str) -> tuple[str, str] | None:
    """(model, vector) for a student's question, or None when there is no embedding model or the call fails. The
    caller checks that kg_vectors holds this model before using it."""
    model = model_key()
    if not model or not text.strip():
        return None
    if _query_embed is not None:
        return model, to_halfvec(_query_embed([text])[0])
    if not _query_slots.acquire(blocking=False):
        return None
    done = threading.Event()
    result = []

    def embed_query():
        try:
            result.append(_query_vector(model, text))
        except Exception:  # noqa: BLE001  the provider is down or over its cap
            log.warning("query embedding failed; word match only")
        finally:
            _query_slots.release()
            done.set()

    # shortcut: at most eight abandoned calls can remain in flight; upgrade when provider cancellation is reliable.
    threading.Thread(target=embed_query, name="kb-query-embedding", daemon=True).start()
    return (model, result[0]) if done.wait(query_timeout()) and result else None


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
