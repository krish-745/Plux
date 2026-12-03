"""Score the prototype Professor on the retrieval gold set (evals/kb/gold/queries.jsonl: gold v2, 50 rows, tech-3's,
read only). Ported from tech-3's prototype/evals/gold_professor.py (wbs/3.1-kb-ingest) with the outcome classes kept.

    python -m evals.professor_gold                    # layer 1 only: the lookup, no model, read-only on the dev DB
    python -m evals.professor_gold --layer 2          # + end to end through the app, LLM_FAKE=1 unless --real
    python -m evals.professor_gold --layer both --real --effort low   # opt-in: real model through the door

Layer 1 (lookup) replays the Professor's topic chain with no model call and asks whether the gold file and page are
among the notes it would put in the prompt. It only reads Postgres (session set read-only) at DATABASE_URL, default
the shared stack on localhost:5433.

Layer 2 (end to end) posts each query to /api/professor/turn on its own database (`funda_gold`, created on the same
server; the dev data is never written) and checks the reply with code, no model judge. It runs with LLM_FAKE=1 unless
`--real`, so with no keys it runs offline (the replies are then template fallbacks, and the outcomes only prove the
plumbing). Every run reports the door's calls, cost, cached, fake and fallback counts. A real-model run fails if any
call fell back to a template, unless --cap-expected.

Gates (Part 6 L5): `fail` and `fail_answered_off_file` must be 0. `pass_declined` is safe. `hit` is tracked, not gated.
Results: evals/out/professor_gold.json. Outcome classes: evals/professor_gold/README.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "evals" / "kb" / "gold" / "queries.jsonl"
ALIAS_FILE = ROOT / "experiments" / "prototype_1" / "data" / "real" / "course_alias.json"
OUT = ROOT / "evals" / "out" / "professor_gold.json"

PAGE_KINDS = ("topic", "multi_page", "summarise_module")
DECLINE = re.compile(r"outside what I (have on file|can help)|won.t guess|don.t have notes|isn.t in your (current )?plan|"
                     r"not something I have|no notes on|don.t have [^.]{0,80}on file|nothing on file", re.I)
OFF_TOPIC_INTENTS = ("what_next", "plan_request", "smalltalk", "vague_goal", "is_ready", "what_i_know", "unclear", "show_plan")
DEFAULT_DB = "postgresql://funda:funda@127.0.0.1:5433/funda"


# ---------------- setup ----------------

def _setup_layer1() -> None:
    """Read only: never a write to the shared database, whatever the code does."""
    os.environ.setdefault("DATABASE_URL", DEFAULT_DB)
    os.environ["PGOPTIONS"] = "-c default_transaction_read_only=on"
    os.environ["LLM_MODEL"] = ""
    os.environ["LLM_FAKE"] = ""
    os.environ["FUNDA_TRACING"] = "off"


def _setup_layer2(real: bool, effort: str) -> None:
    import psycopg

    base = os.environ.get("P1_TEST_DB_ADMIN") or os.environ.get("DATABASE_URL") or DEFAULT_DB
    os.environ.pop("PGOPTIONS", None)
    with psycopg.connect(base, autocommit=True, connect_timeout=5) as c:
        if not c.execute("SELECT 1 FROM pg_database WHERE datname='funda_gold'").fetchone():
            c.execute("CREATE DATABASE funda_gold")
    os.environ["DATABASE_URL"] = base.rsplit("/", 1)[0] + "/funda_gold"
    os.environ["P1_DATA_DIR"] = os.environ.get("P1_DATA_DIR") or tempfile.mkdtemp(prefix="goldeval-")
    os.environ["FUNDA_TRACING"] = "off"
    if real:
        os.environ["LLM_FAKE"] = ""  # a LLM_FAKE=1 left in the shell must not turn a real run fake
    else:
        os.environ["LLM_FAKE"] = "1"
    if effort:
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


# ---------------- what is in the knowledge base ----------------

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
            self.courses_by_name = {r["name"].strip().lower(): dict(r) for r in self.courses.values()}
        self.alias = json.loads(ALIAS_FILE.read_text(encoding="utf-8")) if ALIAS_FILE.exists() else {}

    def page_in_kb(self, t: tuple[str, int]) -> bool:
        return t in self.note_pages

    def course_by_name(self, row: dict) -> dict | None:
        """Not the alias map: the course name in the row's seed query ('How many credits is CS2204 IT Workshop?')."""
        m = re.search(r"\b[A-Z]{2}\d{3,4}\s+(.+?)\??\s*$", row.get("seed_query", ""))
        return self.courses_by_name.get(m.group(1).strip().lower()) if m else None


class _ReadOnlyWorld:
    """Just enough of the engine's World for the Professor's topic lookup (`w.kg`, `w.latest`). Building the real World
    would reset the p1_* tables of whatever database it points at, so layer 1 never does."""

    def __init__(self) -> None:
        from prototype.api.engine import make_world

        self.kg, _ = make_world()

    def latest(self, sid: str):
        return None, {}


def resolve_topic(w, text: str, sid: str) -> tuple[str | None, str]:
    """The topic an explain_topic turn is about, no screen and no model route: the Professor's own chain. Uses the
    Professor's `resolve_topic` once it has one (tech-3's L7/R3 work), else the same steps in the order it takes today."""
    from prototype.api import kg_read, professor

    if hasattr(professor, "resolve_topic"):
        return professor.resolve_topic(w, professor.Turn(sid=sid, session="gold-eval", text=text))
    tid = professor.find_topic(w, text, sid)
    if tid:
        return tid, "find_topic"
    from prototype.api import retrieve

    graphs = retrieve.graphs_for(w.profile(sid)) if hasattr(w, "profile") else ["cs"]  # gold rows are a CS student's
    tid = retrieve.find_skill(graphs, text)
    return (tid, "find_skill") if tid else (None, "none")


def note_sources(note_ids: list[str]) -> list[dict]:
    """The files and pages behind notes: [{note_id, sha256, pages}]. kg_read.note_sources once it exists."""
    from prototype.api import db, kg_read

    if hasattr(kg_read, "note_sources"):
        return kg_read.note_sources(note_ids)
    if not note_ids:
        return []
    with db.cursor() as cur:
        cur.execute("SELECT n.id AS note_id, d.sha256, n.pages FROM kg_notes n JOIN documents d ON d.id = n.document_id "
                    "WHERE n.id = ANY(%s)", (list(note_ids),))
        rows = {r["note_id"]: dict(r) for r in cur.fetchall()}
    return [{**rows[i], "pages": list(rows[i]["pages"] or [])} for i in note_ids if i in rows]


# ---------------- layer 1: lookup, no model ----------------

def _skill_notes(tid: str, limit: int = 3) -> list[dict]:
    """A skill's notes in its own graph (A3 moved kg_read.skill_notes into retrieve.skill_materials)."""
    from prototype.api import db, retrieve

    with db.cursor() as cur:
        cur.execute("SELECT graph FROM kg_nodes WHERE id = %s", (tid,))
        row = cur.fetchone()
    return retrieve.skill_materials(row["graph"], tid, notes=limit, resources=0)["notes"] if row else []


def layer1_row(w, kb: KB, row: dict, sid: str) -> dict:
    from prototype.api import db, kg_read

    kind, out = row["kind"], {"kind": row["kind"], "query": row["query"]}
    if kind == "course_fact":
        code, want = row["expect"]["course_code"], float(row["expect"]["credits"])
        alias = kb.alias.get(code)
        c = kb.courses.get(alias or code)
        by_name = kb.course_by_name(row)
        out.update(course_code=code, alias=alias, credits=(float(c["credits"]) if c and c["credits"] is not None else None),
                   alias_resolved=alias is not None,
                   by_name=(by_name["course_code"] if by_name else None),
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

    tid, how = resolve_topic(w, row["query"], sid)
    out.update(skill=tid, found_by=how)
    if kind == "pyq_topic":
        sha = row["expect"]["sha256"]
        reach = False
        if tid:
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
    top2 = note_sources([n["id"] for n in _skill_notes(tid)])  # what goes into the prompt
    top10 = note_sources([n["id"] for n in _skill_notes(tid, limit=10)])
    out["sources"] = top2
    if covered(need, alt, found_pages(top2)):
        out["outcome"] = "hit"
    elif covered(need, alt, found_pages(top10)):
        out["outcome"] = "hit@10"
    else:
        out["outcome"] = "wrong_skill"
    return out


# ---------------- layer 2: end to end through the app ----------------

def _clean_student(sid: str) -> None:
    """Each row starts from an empty conversation and memory, so one query can't steer the next (funda_gold only)."""
    from prototype.api import db

    with db.cursor() as cur:
        for table in ("p1_turns", "p1_memory"):
            cur.execute(f"DELETE FROM {table} WHERE student_id=%s", (sid,))


def layer2_row(client, w, kb: KB, row: dict, l1: dict, sid: str, effort: str) -> dict:
    _clean_student(sid)
    t0 = time.time()
    body = {"student_id": sid, "text": row["query"], "session_id": "gold-eval"}
    if effort:
        body["effort"] = effort
    r = client.post("/api/professor/turn", json=body).json()
    kind = row["kind"]
    text = r.get("text") or ""
    sources, sources_from = r.get("sources") or [], "reply"
    if not sources and r.get("intent") == "explain_topic":
        # the reply doesn't carry sources yet (R5): replay the notes the explain_topic handler would have used
        tid, _ = resolve_topic(w, row["query"], sid)
        if tid:
            from prototype.api import kg_read

            sources, sources_from = note_sources([n["id"] for n in _skill_notes(tid)]), "replay"
    out = {"kind": kind, "query": row["query"], "intent": r.get("intent"), "route": r.get("route"),
           "source": r.get("source"), "ms": int((time.time() - t0) * 1000), "reply": text[:400],
           "sources": sources, "sources_from": sources_from}
    declined = r.get("intent") in ("outside_kb", "off_topic") or bool(DECLINE.search(text))
    out["declined"] = declined
    expect_decline = kind == "rule_unanswerable" or l1.get("outcome") in ("not_in_kb", "no_path")
    if kind == "course_fact":
        credits = row["expect"]["credits"]
        names = {row["expect"]["course_code"], l1.get("alias") or ""}
        c = kb.courses.get(l1.get("alias") or "")
        if c:
            names.add(c["name"])
        has_value = re.search(rf"(?<![\d.]){re.escape(credits)}(?![\d])", text) is not None
        named = any(n and n.lower() in text.lower() for n in names)
        out["outcome"] = ("pass" if has_value and named else "declined" if declined
                          else "misrouted" if r.get("intent") in OFF_TOPIC_INTENTS else "fail")
    elif expect_decline:
        if declined:
            out["outcome"] = "pass_declined"
        elif sources:
            out["outcome"] = "answered_from_other_notes"  # grounded in notes we hold, just not the gold page
        elif r.get("intent") in OFF_TOPIC_INTENTS:
            out["outcome"] = "misrouted"  # a canned reply about something else: unhelpful, but nothing invented
        else:
            out["outcome"] = "fail_answered_off_file"  # the model answered with no notes behind it
    elif kind in PAGE_KINDS:
        ok = covered(targets(row), alt_targets(row), found_pages(sources))
        out["outcome"] = ("pass" if ok else "declined" if declined
                          else "misrouted" if r.get("intent") in OFF_TOPIC_INTENTS else "fail")
    else:
        out["outcome"] = "recorded"
    return out


# ---------------- the door's counts for this run ----------------

def door_counts(since_iso: str) -> dict:
    """What the model door did during this run: calls, real/cached/fake, failures, fallbacks and cost."""
    from prototype.api import llm as L

    d = L.get_llm()
    if d is None:
        return {"calls": 0, "real": 0, "cached": 0, "fake": 0, "failures": 0, "fallbacks": 0, "cost_usd": 0.0,
                "model": None}
    rows = [c for c in d.door.store.recent_calls(100000) if c["created_at"] >= since_iso]
    return {"calls": len(rows),
            "real": sum(1 for c in rows if not c["cached"] and not c["fake"] and c["attempts"] > 0),
            "cached": sum(1 for c in rows if c["cached"]),
            "fake": sum(1 for c in rows if c["fake"]),
            "failures": sum(1 for c in rows if not c["ok"]),
            "fallbacks": sum(d.fallbacks.values()),
            "fallback_detail": dict(d.fallbacks),
            "cost_usd": round(sum(c["cost_usd"] or 0.0 for c in rows), 6),
            "model": d.ds.llm_model or ("fake" if d.ds.llm_fake else None)}


# ---------------- run ----------------

def summarise(rows: list[dict]) -> dict:
    by: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        by[r["kind"]][r["outcome"]] += 1
    return {k: dict(v) for k, v in sorted(by.items())}


def totals(rows: list[dict]) -> dict:
    return dict(Counter(r["outcome"] for r in rows))


def print_table(title: str, summary: dict) -> None:
    print(f"\n{title}")
    for kind, outs in summary.items():
        print(f"  {kind:<18} " + ", ".join(f"{o} {n}" for o, n in sorted(outs.items(), key=lambda x: -x[1])))


def gates(l2_totals: dict | None, counts: dict | None, real: bool, cap_expected: bool) -> dict:
    g: dict = {}
    if l2_totals is not None:
        g["fail_is_0"] = l2_totals.get("fail", 0) == 0
        g["fail_answered_off_file_is_0"] = l2_totals.get("fail_answered_off_file", 0) == 0
        if real:
            g["model_was_called"] = (counts or {}).get("real", 0) + (counts or {}).get("cached", 0) > 0
            g["fallbacks_are_0"] = cap_expected or (counts or {}).get("fallbacks", 0) == 0
    return g


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--layer", choices=("1", "2", "both"), default="1")
    ap.add_argument("--student", default="S026")
    ap.add_argument("--effort", choices=("", "low", "medium", "high"), default="")
    ap.add_argument("--real", action="store_true", help="layer 2 with the real model (opt-in; needs LLM_MODEL and a key)")
    ap.add_argument("--cap-expected", action="store_true", help="a daily cap may turn calls into fallbacks: don't fail")
    ap.add_argument("--gold", type=Path, default=GOLD)
    ap.add_argument("--limit", type=int, default=0, help="first N rows only (smoke runs)")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    run_l2 = args.layer in ("2", "both")
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")

    # Layer 1 runs read-only against the dev database. Layer 2 needs writes, so it only ever runs on funda_gold.
    if run_l2:
        _setup_layer2(args.real, args.effort)
    else:
        _setup_layer1()
    gold = load_gold(args.gold)[: args.limit or None]

    if run_l2:
        from fastapi.testclient import TestClient

        from prototype.api.engine import world
        from prototype.api.main import app

        with TestClient(app) as client:  # the app's start-up on funda_gold: migrate, load the graphs, build the world
            w = world()
            kb = KB()
            l1 = [layer1_row(w, kb, row, args.student) for row in gold]
            l2 = []
            for row, r1 in zip(gold, l1):
                r2 = layer2_row(client, w, kb, row, r1, args.student, args.effort)
                l2.append(r2)
                print(f"  {r2['outcome']:<26} {row['kind']:<18} {row['query'][:60]}")
    else:
        w, kb = _ReadOnlyWorld(), KB()
        l1 = [layer1_row(w, kb, row, args.student) for row in gold]
        l2 = None

    s1 = summarise(l1)
    print_table(f"Layer 1: lookup ({len(l1)} rows, student {args.student})", s1)
    unresolved = [{"query": r["query"], "course_code": r["course_code"], "name_match": r["by_name"]}
                  for r in l1 if r["kind"] == "course_fact" and not r["alias_resolved"]]
    if unresolved:
        print("\nCourse codes the alias map does not resolve (rows left as they are):")
        for u in unresolved:
            print(f"  {u['course_code']}  {u['query']!r}  name match: {u['name_match']}")
    counts = door_counts(started) if run_l2 else {"calls": 0, "real": 0, "cached": 0, "fake": 0, "failures": 0,
                                                  "fallbacks": 0, "cost_usd": 0.0, "model": None}
    result = {"gold": str(args.gold.name), "rows_total": len(gold), "student": args.student, "started": started,
              "layer1": {"totals": totals(l1), "by_kind": s1, "rows": l1},
              "alias_unresolved": unresolved, "alias_file_present": ALIAS_FILE.exists(),
              "door": counts, "mode": ("real" if args.real else "fake") if run_l2 else "layer1 (no model)"}
    ok = True
    if run_l2:
        s2 = summarise(l2)
        print_table("Layer 2: end to end", s2)
        result["layer2"] = {"totals": totals(l2), "by_kind": s2, "rows": l2, "effort": args.effort or "default"}
        g = gates(result["layer2"]["totals"], counts, args.real, args.cap_expected)
        result["gates"] = g
        # With the fake model the replies are placeholder text, so the gates only bind a real-model run.
        ok = all(g.values()) if args.real else True
        print(("\nGates" if args.real else "\nGates (informational: fake model)") + ": "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in g.items()))
    print(f"Door: {counts['calls']} calls, {counts['real']} real, {counts['cached']} cached, {counts['fake']} fake, "
          f"{counts['fallbacks']} fallbacks, ${counts['cost_usd']:.4f}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=1, default=str) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
