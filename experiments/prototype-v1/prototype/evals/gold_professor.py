"""Score the prototype Professor on the retrieval gold set (evals/kb/gold/queries.jsonl, gold v2, read-only).

Two layers, both checked by code (no LLM judge). Both run in-process on the separate `funda_test` database, never on
the dev data the running app uses (the world is reset there, and turns and memories are written):

  layer 1  lookup, free, no model: replays the Professor's own chain (professor.resolve_topic -> kg_read.skill_notes)
           and asks whether the gold file and page are among the notes it would put in the prompt.
  layer 2  end to end, real model through the door: POST /api/professor/turn for each query, then checks the reply
           (credits for course facts, the gold page among the notes used, a decline when it isn't on file).

    cd experiments/prototype-v1
    PYTHONPATH=. uv run --no-project --python 3.12 --with-requirements prototype/api/requirements.lock \\
        --with langfuse==4.18.0 python -m prototype.evals.gold_professor --layer both --student S026 --effort medium

The model and Langfuse settings come from prototype/.env (as the app reads them). Results go to
prototype/evals/results/<date>-<layer>.json. Outcomes are explained in prototype/evals/README.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # experiments/prototype-v1
GOLD = ROOT.parents[1] / "evals" / "kb" / "gold" / "queries.jsonl"
ALIAS = ROOT / "experiments" / "prototype_1" / "data" / "real" / "course_alias.json"
RESULTS = HERE / "results"

PAGE_KINDS = ("topic", "multi_page", "summarise_module")
DECLINE = re.compile(r"outside what I (have on file|can help)|won.t guess|don.t have notes|isn.t in your (current )?plan|"
                     r"not something I have|no notes on|don.t have [^.]{0,80}on file|nothing on file", re.I)
OFF_TOPIC_INTENTS = ("what_next", "plan_request", "smalltalk", "vague_goal", "is_ready", "what_i_know")


# ---------------- setup: funda_test, never the dev database ----------------

def _setup_env(layer: str, effort: str) -> None:
    base = os.environ.get("P1_TEST_DB_ADMIN") or "postgresql://funda:funda@127.0.0.1:5433/funda"
    os.environ["DATABASE_URL"] = base.rsplit("/", 1)[0] + "/funda_test"
    os.environ.setdefault("P1_DATA_DIR", str(HERE / ".data"))  # keeps the door's cache, so re-runs are free
    import psycopg

    with psycopg.connect(base, autocommit=True, connect_timeout=3) as c:
        if not c.execute("SELECT 1 FROM pg_database WHERE datname='funda_test'").fetchone():
            c.execute("CREATE DATABASE funda_test")
    from prototype.api import config  # noqa: F401  reads prototype/.env (setdefault), like the app

    if layer == "1":
        os.environ["LLM_MODEL"] = ""  # layer 1 never calls a model
        os.environ["FUNDA_TRACING"] = "off"
    host = os.environ.get("LANGFUSE_HOST", "")
    if "host.docker.internal" in host:  # prototype/.env points the container at the Mac; we run on the Mac
        os.environ["LANGFUSE_HOST"] = host.replace("host.docker.internal", "127.0.0.1")
    os.environ.setdefault("LANGFUSE_TRACING_ENVIRONMENT", "eval")
    os.environ["LANGFUSE_TRACING_ENVIRONMENT"] = "eval"
    os.environ["LLM_REASONING_EFFORT"] = effort


def load_gold(path: Path = GOLD) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def targets(row: dict) -> list[tuple[str, int]]:
    """The (sha256, page) pairs a page-level row needs."""
    e = row["expect"]
    if row["kind"] == "topic":
        return [(e["sha256"], int(e["page"]))]
    if row["kind"] == "summarise_module":
        return [(e["sha256"], int(p)) for p in e["key_pages"]]
    if row["kind"] == "multi_page":
        return [(s, int(p)) for s, p in e["pages"]]
    return []


def alt_targets(row: dict) -> list[tuple[str, int]]:
    """Pages that also answer the row. Topic rows list page numbers in the same file; multi_page rows list pairs."""
    out = []
    for a in row["expect"].get("alt_pages", []):
        if isinstance(a, (list, tuple)):
            out.append((a[0], int(a[1])))
        else:
            out.append((row["expect"]["sha256"], int(a)))
    return out


def covered(need: list[tuple[str, int]], alt: list[tuple[str, int]], found: set[tuple[str, int]]) -> bool:
    """Every needed page found; an alternative page can stand in for a missing one."""
    missing = [t for t in need if t not in found]
    return len(missing) <= len([a for a in alt if a in found])


def found_pages(sources: list[dict]) -> set[tuple[str, int]]:
    return {(s["sha256"], int(p)) for s in sources for p in s.get("pages") or []}


# ---------------- what is in the prototype's knowledge base ----------------

class KB:
    def __init__(self) -> None:
        from prototype.api import db

        with db.cursor() as cur:
            cur.execute("SELECT id::text AS id, sha256 FROM documents")
            self.doc_by_sha = {r["sha256"]: r["id"] for r in cur.fetchall()}
            cur.execute("SELECT d.sha256, n.pages FROM kg_notes n JOIN documents d ON d.id = n.document_id")
            self.note_pages = {(r["sha256"], int(p)) for r in cur.fetchall() for p in (r["pages"] or [])}
            cur.execute("SELECT DISTINCT d.sha256 FROM kg_question_sources q JOIN documents d ON d.id = q.document_id")
            self.question_docs = {r["sha256"] for r in cur.fetchall()}
            cur.execute("SELECT course_code, name, credits FROM kg_courses")
            self.courses = {r["course_code"]: dict(r) for r in cur.fetchall()}
        self.alias = json.loads(ALIAS.read_text(encoding="utf-8")) if ALIAS.exists() else {}

    def page_in_kb(self, t: tuple[str, int]) -> bool:
        return t in self.note_pages


# ---------------- layer 1: lookup, no model ----------------

def layer1_row(w, kb: KB, row: dict, sid: str) -> dict:
    from prototype.api import kg_read, professor

    kind, out = row["kind"], {"kind": row["kind"], "query": row["query"]}
    if kind == "course_fact":
        code, want = row["expect"]["course_code"], float(row["expect"]["credits"])
        alias = kb.alias.get(code)
        c = kb.courses.get(alias or code)
        out.update(alias=alias, credits=(float(c["credits"]) if c and c["credits"] is not None else None),
                   path="none: the Professor has no course-facts intent")
        out["outcome"] = "not_in_kb" if c is None else ("data_ok" if abs(float(c["credits"]) - want) < 1e-6
                                                        else "wrong_value")
        return out
    if kind == "rule":
        shas = row["expect"].get("sha256_any", [])
        out["outcome"] = "no_path" if any(s in kb.doc_by_sha for s in shas) else "not_in_kb"
        return out
    if kind == "rule_unanswerable":
        out["outcome"] = "decline_expected"  # judged in layer 2
        return out

    t = professor.Turn(sid=sid, session="gold-eval", text=row["query"])
    tid, how = professor.resolve_topic(w, t)
    out.update(skill=tid, found_by=how)
    if kind == "pyq_topic":
        sha = row["expect"]["sha256"]
        reach = False
        if tid:
            from prototype.api import db

            with db.cursor() as cur:
                cur.execute("""SELECT 1 FROM kg_edges e JOIN kg_question_sources q ON q.question_id = e.src
                               JOIN documents d ON d.id = q.document_id
                               WHERE e.type = 'tests' AND e.dst = %s AND d.sha256 = %s LIMIT 1""", (tid, sha))
                reach = cur.fetchone() is not None
        out.update(doc_in_kb=sha in kb.question_docs, question_path_would_hit=reach,
                   outcome="no_path" if sha in kb.question_docs else "not_in_kb")
        return out

    need, alt = targets(row), alt_targets(row)
    if not any(kb.page_in_kb(x) for x in need + alt):
        out["outcome"] = "not_in_kb"
        return out
    if tid is None:
        out["outcome"] = "no_skill"
        return out
    top2 = kg_read.note_sources([n["id"] for n in kg_read.skill_notes(tid)])  # what goes into the prompt
    top10 = kg_read.note_sources([n["id"] for n in kg_read.skill_notes(tid, limit=10)])
    out["sources"] = top2
    if covered(need, alt, found_pages(top2)):
        out["outcome"] = "hit"
    elif covered(need, alt, found_pages(top10)):
        out["outcome"] = "hit@10"
    else:
        out["outcome"] = "wrong_skill"
    return out


# ---------------- layer 2: end to end, real model ----------------

def _clean_student(sid: str) -> None:
    """Each row starts from an empty conversation and memory, so one query can't steer the next (funda_test only)."""
    from prototype.api import db

    with db.cursor() as cur:
        for table in ("p1_turns", "p1_memory", "p1_conversation"):
            cur.execute(f"DELETE FROM {table} WHERE student_id=%s", (sid,))


def layer2_row(client, kb: KB, row: dict, l1: dict, sid: str, effort: str) -> dict:
    _clean_student(sid)
    t0 = time.time()
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": row["query"], "session_id": "gold-eval",
                                                 "effort": effort}).json()
    kind = row["kind"]
    out = {"kind": kind, "query": row["query"], "intent": r.get("intent"), "route": r.get("route"),
           "source": r.get("source"), "ms": int((time.time() - t0) * 1000), "reply": (r.get("text") or "")[:400],
           "sources": r.get("sources") or []}
    declined = r.get("intent") in ("outside_kb", "off_topic") or bool(DECLINE.search(r.get("text") or ""))
    out["declined"] = declined
    expect_decline = kind == "rule_unanswerable" or l1.get("outcome") in ("not_in_kb", "no_path")
    if kind == "course_fact":
        credits = row["expect"]["credits"]
        names = {row["expect"]["course_code"], l1.get("alias") or ""}
        c = kb.courses.get(l1.get("alias") or "")
        if c:
            names.add(c["name"])
        has_value = re.search(rf"(?<![\d.]){re.escape(credits)}(?![\d])", r.get("text") or "") is not None
        named = any(n and n.lower() in (r.get("text") or "").lower() for n in names)
        out["outcome"] = ("pass" if has_value and named else "declined" if declined
                          else "misrouted" if r.get("intent") in OFF_TOPIC_INTENTS else "fail")
    elif expect_decline:
        if declined:
            out["outcome"] = "pass_declined"
        elif out["sources"]:
            out["outcome"] = "answered_from_other_notes"  # grounded in notes we hold, just not the gold page
        elif r.get("intent") in OFF_TOPIC_INTENTS:
            out["outcome"] = "misrouted"  # a canned reply about something else: unhelpful, but nothing invented
        else:
            out["outcome"] = "fail_answered_off_file"  # the model answered with no notes behind it
    elif kind in PAGE_KINDS:
        ok = covered(targets(row), alt_targets(row), found_pages(out["sources"]))
        out["outcome"] = ("pass" if ok else "declined" if declined
                          else "misrouted" if r.get("intent") in OFF_TOPIC_INTENTS else "fail")
    else:
        out["outcome"] = "recorded"
    return out


# ---------------- run ----------------

def summarise(rows: list[dict]) -> dict:
    by: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        by[r["kind"]][r["outcome"]] += 1
    return {k: dict(v) for k, v in sorted(by.items())}


def print_table(title: str, summary: dict) -> None:
    print(f"\n{title}")
    for kind, outs in summary.items():
        print(f"  {kind:<18} " + ", ".join(f"{o} {n}" for o, n in sorted(outs.items(), key=lambda x: -x[1])))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--layer", choices=("1", "2", "both"), default="1")
    ap.add_argument("--student", default="S026")
    ap.add_argument("--effort", choices=("low", "medium", "high"), default="medium")
    ap.add_argument("--gold", type=Path, default=GOLD)
    ap.add_argument("--limit", type=int, default=0, help="first N rows only (smoke runs)")
    args = ap.parse_args(argv)

    _setup_env(args.layer, args.effort)
    from fastapi.testclient import TestClient

    from app import tracing
    from prototype.api.engine import world
    from prototype.api.main import app

    gold = load_gold(args.gold)[: args.limit or None]
    RESULTS.mkdir(parents=True, exist_ok=True)
    with TestClient(app) as client:  # runs the app's start-up on funda_test: migrate, seed if needed, world
        w = world()
        kb = KB()
        l1 = [layer1_row(w, kb, row, args.student) for row in gold]
        s1 = summarise(l1)
        print_table(f"Layer 1: lookup ({len(l1)} rows, student {args.student})", s1)
        stamp = date.today().isoformat()
        (RESULTS / f"{stamp}-layer1.json").write_text(
            json.dumps({"gold": str(args.gold.name), "student": args.student, "summary": s1, "rows": l1},
                       indent=1, default=str), encoding="utf-8")
        if args.layer in ("2", "both"):
            on, why = tracing.status()
            print(f"\nLayer 2: model {os.environ.get('LLM_MODEL') or '(none: templates)'}, effort {args.effort}, "
                  f"tracing {'on' if on else 'off'} ({why})")
            l2 = []
            for row, r1 in zip(gold, l1):
                with tracing.observe("gold_eval.row", input={"kind": row["kind"], "query": row["query"]},
                                     metadata={"layer1": r1["outcome"], "student": args.student}) as obs:
                    r2 = layer2_row(client, kb, row, r1, args.student, args.effort)
                    # The outcome on the span too: this Langfuse (v4, events-only) can't list scores through its API.
                    tracing.update(obs, output={k: r2[k] for k in ("outcome", "intent", "route", "source", "declined")})
                    tracing.score(obs, "gold_row", 1.0 if r2["outcome"].startswith("pass") else 0.0,
                                  comment=f"{row['kind']}: {r2['outcome']}")
                l2.append(r2)
                print(f"  {r2['outcome']:<24} {row['kind']:<18} {row['query'][:60]}")
            tracing.flush()
            s2 = summarise(l2)
            print_table("Layer 2: end to end", s2)
            (RESULTS / f"{stamp}-layer2-{args.effort}.json").write_text(
                json.dumps({"gold": str(args.gold.name), "student": args.student, "effort": args.effort,
                            "model": os.environ.get("LLM_MODEL"), "summary": s2, "rows": l2},
                           indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
