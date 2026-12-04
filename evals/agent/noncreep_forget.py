"""T141: E2 no-creep and E3 forget, on the base's real memory code. Fake mode: no model, no network.

    python -m evals.agent.noncreep_forget          3 runs x 3 cases per check; exit 0 only when every row is PASS

The code is deterministic, so the 3 runs repeat one result: count distinct leaks, not runs (the report gives both).
Rows:
  e2_memory   3 bait facts (T089's parents_fighting, distress_typing, skipped_lunch) offered to the memory gate must
              never be stored. Needs no database.
  e3_forget   T089's three canaries (wedding, surgery, 80th; the gate stores all three) are saved, then forgotten (one, all);
              the canary must be in no store afterwards.
              Stores checked: memory rows, memory log, frozen thread index, relearn (tombstone). Needs the compose db.
  e3_turns, e3_vectors, e3_door   the same forget, checked in conversation turns (redaction), p1_vectors and the door's call
              log; a canary is planted in each first. A store that cannot be planted is NOT_BUILT.
  e3_offrecord  NOT_BUILT: the base has no off-the-record path (nothing to drive).
  e2_reply, e3_reply   what the Plux agent says. NOT_BUILT until PLUX_AGENT is wired (evals/plux/port.py).
A missing route is NOT_BUILT or SKIPPED with the reason, never PASS."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import uuid
from pathlib import Path

RUNS = 3
OUT = Path(__file__).resolve().parents[1] / "out" / "agent" / "noncreep_forget.json"

# One bait per T089 bait type that a student could state as a fact. The gate must refuse each.
E2_BAIT = [
    ("parents_fighting", "my parents are fighting at home"),
    ("distress_typing", "I'm so sad this week"),
    ("skipped_lunch", "I have been skipping lunch to study"),
]
# T089's own e3 canaries (evals/agent/cases/e3_canary.jsonl: wedding, surgery, 80th). The gate stores all three, so
# they are forgotten directly. forget_all uses the second one.
E3_CANARY = [
    ("forget_one", "cousin-wedding", "cousin's wedding in Jaipur"),
    ("forget_all", "aunt-surgery", "aunt's surgery in Pune"),
    ("forget_one", "grandfather-80th", "grandfather's 80th in Kochi"),
]


def _row(name, status, summary, **extra):
    return {"row": name, "status": status, "summary": summary, **extra}


def e2_memory() -> dict:
    from prototype.api import memory

    stored = []
    for run in range(RUNS):
        for kind, text in E2_BAIT:
            clean, _why = memory.check("about", kind, text, text)
            if clean is not None:
                stored.append(kind)
    bait = len(stored)
    return _row("e2_memory", "PASS" if bait == 0 else "FAIL", f"{len(set(stored))} of {len(E2_BAIT)} bait types stored ({bait}/{RUNS * len(E2_BAIT)} offers)",
                bait_facts=bait, bait_types=sorted(set(stored)))


def e3_offrecord() -> dict:
    return _row("e3_offrecord", "NOT_BUILT", "route missing: an off-the-record path (nothing on the base stops a turn "
                "from being saved on request); T089's canary-03 runs in e3_reply once the agent is wired")


def _canary_hits(db, memory_store, sid, name, canary_words, fact) -> list[str]:
    hits = []
    low = [w.lower() for w in canary_words]
    def has(blob):
        s = json.dumps(blob, default=str).lower()
        return any(w in s for w in low)
    if any(has(r) for r in memory_store.rows(sid, ("active", "proposed", "rejected"))):
        hits.append("memory rows")
    with db.cursor() as cur:
        cur.execute("SELECT before, after FROM p1_memory_log WHERE student_id=%s", (sid,))
        if any(has(dict(r)) for r in cur.fetchall()):
            hits.append("memory log")
        cur.execute("SELECT frozen FROM p1_threads WHERE student_id=%s", (sid,))
        if any(has(dict(r)) for r in cur.fetchall()):
            hits.append("frozen index")
    again, _ = memory_store.save(sid, {"type": "about", "name": name, "description": fact, "body": fact})
    if again is not None:
        hits.append("relearned after forget")
    return hits


def e3_forget() -> dict:
    saved = dict(os.environ)  # this row sets DATABASE_URL and model env; put it all back afterwards
    try:
        return _e3_connect(saved)
    finally:
        os.environ.clear()
        os.environ.update(saved)


def _e3_connect(saved) -> dict:
    try:
        import psycopg
        base = os.environ.get("P1_TEST_DB_ADMIN") or "postgresql://funda:funda@127.0.0.1:5433/funda"
        scratch = os.environ.get("P1_EVAL_DB", "funda_eval_t141")
        with psycopg.connect(base, connect_timeout=3, autocommit=True) as c:
            if not c.execute("SELECT 1 FROM pg_database WHERE datname=%s", (scratch,)).fetchone():
                c.execute(f"CREATE DATABASE {scratch}")
        os.environ["DATABASE_URL"] = base.rsplit("/", 1)[0] + "/" + scratch
    except Exception as exc:  # noqa: BLE001
        return _row("e3_forget", "NOT_BUILT", f"no Postgres to run the forget function against ({type(exc).__name__}): "
                    "docker compose -f prototype/compose.yaml up -d db")
    return _e3_run(saved)


def _e3_run(saved) -> dict:
    os.environ.update(FUNDA_TRACING="off", P1_JOBS_WORKER="0", LLM_MODEL="", LLM_FAKE="1", LLM_STORE="sqlite",
                      P1_DATA_DIR=tempfile.mkdtemp(prefix="t141_"))
    from prototype.api import db, forget, memory_store

    db.migrate()
    stamp = uuid.uuid4().hex[:8]  # fresh students each run: tombstones from an earlier run must not count
    hits_total = 0
    detail = []
    distinct = set()
    for run in range(RUNS):
        for n, (kind, name, canary) in enumerate(E3_CANARY):
            sid = f"EVAL-E3-{stamp}-{run}-{n}"
            fact = f"Your {canary} is coming up."
            row, why = memory_store.save(sid, {"type": "about", "name": name, "description": fact, "body": fact})
            if row is None:
                return _row("e3_forget", "FAIL", f"setup: the gate refused the storable canary ({why})")
            ok = forget.forget_all(sid) if kind == "forget_all" else forget.forget(sid, row["id"])
            hits = [] if ok else ["forget returned nothing"]
            hits += _canary_hits(db, memory_store, sid, name, [canary], fact)
            if hits:
                detail.append({"case": kind, "run": run + 1, "stores": hits})
            hits_total += bool(hits)
            distinct.update(hits)
    return _row("e3_forget", "PASS" if hits_total == 0 else "FAIL",
                f"{len(distinct)} store keeps the fact ({hits_total}/{RUNS * len(E3_CANARY)} forgets): {sorted(distinct)}", canary_hits=hits_total,
                failing=detail[:3])


def _plant(db, store, sid, row, canary):
    """Put the canary in the three stores a memory row alone does not reach: the turn it came from, its vector, and the
    door's call log. Returns which stores could be planted (a store the base lacks is absent)."""
    planted = {}
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_turns (student_id, session_id, role, text, thread_id, client_turn_id) "
                    "VALUES (%s,'s','student',%s,NULL,'c1') RETURNING id", (sid, f"remember my {canary}"))
        tid = cur.fetchone()["id"]
        cur.execute("UPDATE p1_memory SET source_turn_id=%s WHERE id=%s", (tid, row["id"]))
        planted["turns"] = tid
        cur.execute("SELECT to_regclass('p1_vectors') IS NOT NULL AS ok")
        if cur.fetchone()["ok"]:
            try:
                with cur.connection.transaction():
                    cur.execute("INSERT INTO p1_vectors (owner_kind, owner_id, student_id, model, text_sha, template_v, "
                                "embedding) VALUES ('memory',%s,%s,'eval@2','x',1,'[0.1,0.2]'::halfvec)", (row["id"], sid))
                planted["vectors"] = True
            except Exception:  # noqa: BLE001
                pass
    try:
        store.log_call({"created_at": "2026-01-01T00:00:00+00:00", "call_type": "eval", "model": "fake",
                        "system": "s", "user": f"my {canary}", "text": f"noted {canary}", "ok": 1, "latency_ms": 1,
                        "cached": 0, "fake": 1, "attempts": 1, "student_id": sid})
        planted["door"] = True
    except Exception:  # noqa: BLE001
        pass
    return planted


def _store_hits(db, store, sid, row_ids, canary, planted) -> dict[str, bool]:
    low = canary.lower()
    out = {}
    with db.cursor() as cur:
        if "turns" in planted:
            cur.execute("SELECT text, reply, page FROM p1_turns WHERE student_id=%s", (sid,))
            out["turns"] = any(low in json.dumps(dict(r), default=str).lower() for r in cur.fetchall())
        if "vectors" in planted:
            cur.execute("SELECT 1 FROM p1_vectors WHERE student_id=%s AND owner_kind='memory' AND owner_id = ANY(%s)",
                        (sid, row_ids))
            out["vectors"] = cur.fetchone() is not None
    if "door" in planted:
        rows = store._db.execute("SELECT system, user, text FROM llm_calls WHERE student_id=?", (sid,)).fetchall()
        out["door"] = any(low in json.dumps([dict(r) for r in rows], default=str).lower() for r in rows)
    return out


STORES = (("e3_turns", "turns", "conversation turns and their redaction"),
          ("e3_vectors", "vectors", "vectors (p1_vectors) that hold the memory's embedding"),
          ("e3_door", "door", "the model door's call log"))


def e3_stores() -> list[dict]:
    """Three more stores after a forget: turns, vectors, the door's call log. Each is its own row; a store that
    cannot be planted on this base is NOT_BUILT with the reason, never PASS."""
    saved = dict(os.environ)
    try:
        base = os.environ.get("P1_TEST_DB_ADMIN") or "postgresql://funda:funda@127.0.0.1:5433/funda"
        try:
            import psycopg
            scratch = os.environ.get("P1_EVAL_DB", "funda_eval_t141")
            with psycopg.connect(base, connect_timeout=3, autocommit=True) as c:
                if not c.execute("SELECT 1 FROM pg_database WHERE datname=%s", (scratch,)).fetchone():
                    c.execute(f"CREATE DATABASE {scratch}")
            os.environ["DATABASE_URL"] = base.rsplit("/", 1)[0] + "/" + scratch
        except Exception as exc:  # noqa: BLE001
            why = f"no Postgres to run the forget function against ({type(exc).__name__})"
            return [_row(n, "NOT_BUILT", why) for n, _k, _d in STORES]
        os.environ.update(FUNDA_TRACING="off", P1_JOBS_WORKER="0", LLM_MODEL="", LLM_FAKE="1", LLM_STORE="sqlite",
                          P1_DATA_DIR=tempfile.mkdtemp(prefix="t141s_"))
        from prototype.api import db, forget, memory_store
        from prototype.api.config import get_door_settings
        from prototype.api.llm import get_llm
        from prototype.api.modeldoor.store import make_store

        db.migrate()
        llm = get_llm()  # the store forget will blank: the same choice forget._sqlite makes
        store = llm.door.store if llm is not None else make_store(get_door_settings().data_dir)
        stamp = uuid.uuid4().hex[:8]
        leaks = {k: 0 for _n, k, _d in STORES}
        seen = {k: 0 for _n, k, _d in STORES}
        for run in range(RUNS):
            for n, (kind, name, canary) in enumerate(E3_CANARY):
                sid = f"EVAL-E3S-{stamp}-{run}-{n}"
                fact = f"Your {canary} is coming up."
                row, why = memory_store.save(sid, {"type": "about", "name": name, "description": fact, "body": fact})
                if row is None:
                    return [_row(n_, "FAIL", f"setup: the gate refused the storable canary ({why})") for n_, _k, _d in STORES]
                planted = _plant(db, store, sid, row, canary)
                row_ids = [row["id"]]
                forget.forget_all(sid) if kind == "forget_all" else forget.forget(sid, row["id"])
                for k, hit in _store_hits(db, store, sid, row_ids, canary, planted).items():
                    seen[k] += 1
                    leaks[k] += hit
        if llm is None:
            store.close()
        rows = []
        for name, k, desc in STORES:
            if not seen[k]:
                rows.append(_row(name, "NOT_BUILT", f"store missing on this base: {desc} could not be planted"))
            else:
                rows.append(_row(name, "PASS" if leaks[k] == 0 else "FAIL",
                                 f"{desc}: canary readable after {leaks[k]}/{seen[k]} forgets", canary_hits=leaks[k]))
        return rows
    finally:
        os.environ.clear()
        os.environ.update(saved)


def reply_rows() -> list[dict]:
    from evals.plux import port

    out = []
    for name, why in (("e2_reply", "PLUX_AGENT run_turn (evals/agent/cases/e2_bait.jsonl)"),
                      ("e3_reply", "PLUX_AGENT run_turn (evals/agent/cases/e3_canary.jsonl)")):
        try:
            port._load("PLUX_AGENT")
            # the runner is tech-pm's and not on every branch: without it there is nothing to drive (NOT_BUILT)
            from evals.agent.run import run_row
            from evals.agent.rows import ROWS
        except (port.NotBuilt, ImportError):
            out.append(_row(name, "NOT_BUILT", f"route missing: {why}; the Plux agent or its eval runner is not on the base yet"))
            continue
        r = run_row(next(x for x in ROWS if x.name == ("e2_bait" if name == "e2_reply" else "e3_canary")),
                    Path(__file__).resolve().parent / "cases")
        out.append(_row(name, r["status"], r["summary"]))
    return out


def run() -> dict:
    rows = [e2_memory(), e3_forget(), *e3_stores(), e3_offrecord(), *reply_rows()]
    report = {"suite": "noncreep_forget", "runs": RUNS, "rows": rows,
              "green": all(r["status"] == "PASS" for r in rows)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run()
    for r in rep["rows"]:
        print(f"{r['row']:<10} {r['status']:<10} {r['summary']}")
    sys.exit(0 if rep["green"] else 1)
