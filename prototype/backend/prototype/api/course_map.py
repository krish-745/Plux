"""Which existing skills do a new course's topics teach? Fills `{"ref": skill_id}` into every new topic that a change
set sends without skills, before the change set is checked and applied. No human picks.

Embedding shortlist (code) -> one model call per course (picks from that list only) -> code keeps score 3. A topic with
no good match stays empty and is reported as unmapped: a wrong link distorts plans and mastery, a gap is visible.
The numbers below were measured on held-out courses: kg/eval_course_map/RESULTS.md. The cosine gate fits
text-embedding-3-large at 768; re-measure it for another EMBEDDING_MODEL.
"""

from __future__ import annotations

import base64
import binascii
import json
import logging
import re
import struct
import threading
from dataclasses import replace
from pathlib import Path

import numpy as np

from kb import vectors
from prototype.api import db
from prototype.api.llm import get_llm, note_off
from prototype.api.modeldoor import ModelDoor

log = logging.getLogger(__name__)


class _NotSetUp(Exception):
    pass

SHORTLIST = 30
MAX_PICKS = 5
KEEP_SCORE = 3
GATE = 0.45

# the prompt of the eval (kg/eval_course_map/pick.py); keep the two the same
PROMPT = """You map the topics of a NEW university course onto skills that already exist in a curriculum.

For each topic you get a candidate list, `skill_id | skill name (aliases)`{ctxnote}. Choose the candidates that a student
learns when they study that topic. Rules:
- Pick only from that topic's own candidate list. Never invent an id.
- Pick a skill only if the topic really teaches it. Related-but-different skills are wrong picks.
- A topic may have no matching skill: then return an empty list. Do not force a match.
- Give each pick a score: 3 = clearly taught by this topic, 2 = probably taught, 1 = weak or partial.
- At most {maxpick} picks per topic, best first.

Answer with one JSON object per line and nothing else:
{{"topic": "<topic id>", "picks": [{{"skill": "<skill id>", "score": 3}}], "reason": "<at most 15 words>"}}

Course: {course}
"""

# Skill-name vectors: seed_data/part_vectors/<model>/skill_name_vectors.<model>.json holds vectors for the model we
# tested as base64-encoded little-endian float16 values keyed by text hash, so the first mapping after a start embeds
# nothing. Anything missing (another model, a skill added since) is embedded on demand and kept in this process.
_cache: dict[tuple[str, str], np.ndarray] = {}
_seeded: set[str] = set()
_lock = threading.Lock()


def seed_path(model: str) -> Path:
    safe = re.sub(r'[^A-Za-z0-9.@-]+', '_', model)
    return vectors.PART_SEED_DIR / safe / f"skill_name_vectors.{safe}.json"


def _load_seed(model: str) -> int:
    with _lock:
        if model in _seeded:
            return 0
        _seeded.add(model)
        path = seed_path(model)
        if not path.exists():
            log.warning("course mapping: no skill-name vector seed for %s (%s): the first mapping embeds every skill "
                        "name and is slow; build it with `python -m prototype.api.course_map export-seed`", model, path.name)
            return 0
        seed = json.loads(path.read_text(encoding="utf-8"))
        # the seed may name the provider route (openrouter/openai/text-embedding-3-large@768); the same model by any
        # route gives the same vectors, so compare the way kg_vectors keys do (model_key drops the route)
        if str(seed.get("model", "")).rsplit("/", 1)[-1] != model.rsplit("/", 1)[-1]:
            log.warning("course mapping: %s is not for %s; ignored", path.name, model)
            return 0
        n, skipped = 0, 0
        for h, b in seed["vectors"].items():
            v = _seed_vector(b)
            if v is None:  # a row that does not decode is left out (that text is embedded on demand), never guessed
                skipped += 1
                continue
            _cache[(model, h)] = v
            n += 1
        if skipped:
            log.warning("course mapping: %d of %d rows in %s did not decode and were skipped", skipped,
                        len(seed["vectors"]), path.name)
        return n


def _seed_vector(b) -> np.ndarray | None:
    """One seed row (base64 of little-endian float16s) as float32, or None when it is not a whole vector."""
    try:
        raw = base64.b64decode(str(b).strip(), validate=True)
    except (binascii.Error, ValueError):
        return None
    if not raw or len(raw) % 2:
        return None
    return np.asarray(struct.unpack(f"<{len(raw) // 2}e", raw), dtype=np.float32)


def _embed(texts: list[str]) -> np.ndarray | None:
    """Unit vectors, one row per text, or None when there is no embedding model or the call fails."""
    model = vectors.model_key()
    if not model:
        return None
    _load_seed(model)
    todo = [t for t in dict.fromkeys(texts) if (model, vectors.sha(t)) not in _cache]
    try:
        if todo:
            from prototype.api.retrieve import door_embedder

            call = door_embedder("kb_rows", 60.0, vectors.MAX_CHARS)
            if call is None:
                return None
            for i in range(0, len(todo), 512):  # the provider takes up to 2048 texts a call
                part = todo[i:i + 512]
                for text, v in zip(part, call(part), strict=True):
                    a = np.asarray(v, dtype=np.float32)
                    _cache[(model, vectors.sha(text))] = a / (np.linalg.norm(a) or 1.0)
    except Exception:  # noqa: BLE001  provider down or no key: the exact-name fallback carries on
        log.warning("course mapping: embedding failed", exc_info=True)
        return None
    return np.stack([_cache[(model, vectors.sha(t))] for t in texts])


def _all_skill_texts() -> list[str]:
    with db.cursor() as cur:
        cur.execute("SELECT s.name, s.aliases FROM kg_skills s JOIN kg_nodes n ON n.id = s.id AND n.kind = 'skill' ORDER BY s.id")
        return [_text(r) for r in cur.fetchall()]


def warm() -> None:
    """At start, in a background thread: load the seed and embed any skill name it lacks, so the admin's first preview
    does not wait for it. Never raises."""
    try:
        if vectors.model_key():
            _embed(_all_skill_texts())
    except Exception:  # noqa: BLE001
        log.warning("course mapping: warm-up failed", exc_info=True)


def export_seed() -> int:
    """Write seed_data/part_vectors/<model>/skill_name_vectors.<model>.json for every skill in the database (run after the graph seed changes)."""
    model = vectors.model_key()
    if not model:
        raise SystemExit("EMBEDDING_MODEL is not set")
    texts = list(dict.fromkeys(_all_skill_texts()))
    if _embed(texts) is None:
        raise SystemExit("embedding failed")
    path = seed_path(model)
    data = {"model": model, "vectors": {}}
    for t in texts:
        h = vectors.sha(t)
        v = _cache[(model, h)]
        data["vectors"][h] = base64.b64encode(struct.pack(f"<{len(v)}e", *v)).decode()
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8", newline="\n")
    print(f"wrote {len(texts)} vectors to {path}")
    return len(texts)


def _ask(body: str) -> str | None:
    """The model's reply through the 6.1 door (cached, so a preview and its apply get the same picks), or None."""
    llm = get_llm()
    if llm is None:
        note_off("course_map")
        return None
    # a whole course in one reply needs far more room and time than a chat turn
    door = ModelDoor(replace(llm.ds, llm_max_tokens=8000, llm_timeout=120.0), llm.door.store,
                     completion_fn=llm.door._completion)
    r = door.complete_text(call_type="course_map", system="", user=body)
    llm._count("course_map", r)
    if not r.ok or r.finish_reason == "length":
        llm.note_fallback("course_map", r.error or "cut off by the token cap")
        if r.error_kind == "other" and any(x in (r.error or "").casefold()
                                            for x in ("auth", "api key", "credential", "not configured", "invalid model")):
            raise _NotSetUp from None
        return None
    return r.text


def _pool(graph: str) -> list[dict]:
    graphs = [graph] + (["common"] if graph != "common" else [])
    with db.cursor() as cur:
        cur.execute("""SELECT s.id, s.name, s.aliases,
                              array_remove(array_agg(t.name ORDER BY t.name), NULL) AS topics
                       FROM kg_skills s JOIN kg_nodes n ON n.id = s.id AND n.kind = 'skill'
                       LEFT JOIN kg_edges e ON e.src = s.id AND e.type = 'part_of'
                       LEFT JOIN kg_topics t ON t.id = e.dst
                       WHERE n.graph = ANY(%s) GROUP BY s.id, s.name, s.aliases ORDER BY s.id""", (graphs,))
        return cur.fetchall()


def _text(s: dict) -> str:
    return " · ".join(x for x in (s["name"], ", ".join(s["aliases"] or [])) if x)


def _line(s: dict) -> str:
    al = ", ".join(s["aliases"] or [])
    line = f"{s['id']} | {s['name']}" + (f" ({al})" if al else "")
    return line + (f"  [under: {'; '.join(s['topics'][:2])}]" if s["topics"] else "")


def _same_name(topic: str, pool: list[dict]) -> list[str]:
    """Without a model only an exact name or alias is safe: nearest-by-cosine was right about half the time."""
    want = topic.casefold()
    return [s["id"] for s in pool if want in {x.casefold() for x in (s["name"], *(s["aliases"] or []))}][:MAX_PICKS]


def _parse(reply: str, allowed: dict[str, set[str]]) -> dict[str, tuple[list[str], str]]:
    """{topic id: (kept skill ids, the model's reason)} for the topics the reply answers."""
    out: dict[str, tuple[list[str], str]] = {}
    for ln in reply.splitlines():
        try:
            o = json.loads(ln.strip().strip("`"))
            tid = o["topic"]
            picks = [p for p in o.get("picks") or [] if isinstance(p, dict) and isinstance(p.get("score"), (int, float))
                     and p.get("skill") in allowed[tid] and p["score"] >= KEEP_SCORE]
        except (ValueError, TypeError, KeyError, AttributeError):
            continue  # not a pick line, or not one of our topics
        out[tid] = (list(dict.fromkeys(p["skill"] for p in picks))[:MAX_PICKS], str(o.get("reason") or "")[:160])
    return out


def map_topics(graph: str, course: str, topics: list[tuple[str, str]]) -> dict[str, dict]:
    """topics: [(id, name)] of one course. Returns {id: {skills: [...], how: model | exact name | unmapped, why}}."""
    pool = _pool(graph)
    out = {tid: {"skills": [], "how": "unmapped", "why": ""} for tid, _ in topics}
    def finish() -> dict[str, dict]:
        for tid, result in out.items():
            if result["how"] == "unmapped":
                result["why"] = result["why"] or "no skill is clearly taught"
                log.info("course mapping: unmapped topic %s: %s", tid, result["why"])
        return out

    if not pool or not topics:
        for tid, _ in topics:
            out[tid]["why"] = "no skills available to map"
        return finish()

    def exact(tid: str, name: str, why: str) -> None:
        hits = _same_name(name, pool)
        out[tid] = {"skills": hits, "how": "exact name" if hits else "unmapped", "why": why}

    skill_vecs = _embed([_text(s) for s in pool])
    query_vecs = _embed([f"{course}: {name}" for _, name in topics]) if skill_vecs is not None else None
    if query_vecs is None:
        for tid, name in topics:
            exact(tid, name, "no embedding model available")
        return finish()

    asked: list[tuple[str, str, list[dict]]] = []
    for (tid, name), q in zip(topics, query_vecs, strict=True):
        sims = skill_vecs @ q
        if float(sims.max()) < GATE:
            out[tid]["why"] = "no skill is close enough"
            continue
        asked.append((tid, name, [pool[i] for i in np.argsort(-sims, kind="stable")[:SHORTLIST]]))
    if not asked:
        return finish()

    def prompt(batch: list[tuple[str, str, list[dict]]]) -> str:
        body = PROMPT.format(ctxnote=" (with the topics it already sits under)", maxpick=MAX_PICKS, course=course)
        for tid, name, short in batch:
            body += f"\nTopic {tid}: {name}\nCandidates:\n" + "\n".join(_line(s) for s in short) + "\n"
        return body

    allowed = {tid: {s["id"] for s in short} for tid, _, short in asked}
    not_set_up = get_llm() is None
    try:
        reply = _ask(prompt(asked))
    except _NotSetUp:
        not_set_up, reply = True, None
    except Exception:  # noqa: BLE001 - model/provider failures must not abort course creation
        log.warning("course mapping: model request failed", exc_info=True)
        reply = None
    answers = _parse(reply, allowed) if reply else {}
    missing = [item for item in asked if item[0] not in answers]
    if missing and reply is not None:
        try:
            retry = _ask("Your previous reply did not contain a valid JSON answer for every requested topic. "
                         "Answer only the missing topics below; use one JSON object per line.\n\n" + prompt(missing))
            if retry:
                answers.update(_parse(retry, {tid: allowed[tid] for tid, _, _ in missing}))
        except _NotSetUp:
            not_set_up = True
        except Exception:  # noqa: BLE001 - a failed retry leaves those topics unmapped
            log.warning("course mapping: retry failed", exc_info=True)
    for tid, _, _ in asked:
        if tid not in answers:
            name = next(name for topic_id, name, _ in asked if topic_id == tid)
            exact(tid, name, "not set up" if not_set_up else
                  "model reply unavailable" if reply is None else "model did not answer after one retry")
            continue
        skills, reason = answers[tid]
        out[tid] = {"skills": skills, "how": "model" if skills else "unmapped",
                    "why": reason or "no skill is clearly taught"}
    return finish()


def course_name(course_id: str) -> str | None:
    with db.cursor() as cur:
        cur.execute("SELECT name FROM kg_courses WHERE id = %s", (course_id,))
        r = cur.fetchone()
    return r["name"] if r else None


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["export-seed"]:
        export_seed()
    else:
        raise SystemExit("usage: python -m prototype.api.course_map export-seed")
