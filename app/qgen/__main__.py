"""qgen from the command line. The model is LLM_MODEL (from the environment, as everywhere); nothing here sets it.

  python -m app.qgen pack   --skill S                      # show the context pack code builds for a skill
  python -m app.qgen bank   --skill S [--band medium] [--type mcq_single] [--n 3] [--max-calls 2]
  python -m app.qgen counts                               # pool size by status
  python -m app.qgen audit  [--n 30]                      # the weekly audit sample of accepted items
  python -m app.qgen scan-derived                         # code checks over the KB's earlier derived MCQs

--dsn defaults to the local funda-p13 stack (postgresql://funda:funda@localhost:5433/funda).
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import sys

from app.qgen import checks, context, pipeline
from app.qgen.config import BANDS, DEFAULT, TYPES
from app.qgen.pool import Pool

DSN = os.environ.get("DATABASE_URL") or "postgresql://funda:funda@localhost:5433/funda"


def _conn(dsn: str):
    import psycopg
    from psycopg.rows import dict_row

    return psycopg.connect(dsn, row_factory=dict_row)


def _pyq_texts(cur, skill: str) -> list[str]:
    cur.execute("""SELECT q.question_text FROM kg_skill_material m JOIN kg_questions q ON q.id = m.item
                   WHERE m.skill = %s AND m.type = 'tests' AND q.source = 'pyq'
                     AND coalesce(q.question_text, '') <> ''""", (skill,))
    return [r["question_text"] for r in cur.fetchall()]


def cmd_pack(a) -> int:
    with _conn(a.dsn) as conn, conn.cursor() as cur:
        p = context.from_kb(cur, a.skill)
    print(json.dumps({"skill": p.skill, "name": p.skill_name, "digest": p.digest(), "flagged": p.flagged(),
                      "chunks": [{"id": c.id, "locator": c.locator, "chars": len(c.text), "head": c.text[:160]}
                                 for c in p.chunks], "exemplars": len(p.exemplars)}, indent=1))
    return 0


def cmd_bank(a) -> int:
    from app.qgen.model import DoorModel

    with _conn(a.dsn) as conn:
        with conn.cursor() as cur:
            pk = context.from_kb(cur, a.skill)
            pyq = _pyq_texts(cur, a.skill)
        if len(pk.chunks) == 0:
            print(f"no chunks for {a.skill}: nothing to ground items in")
            return 1
        pool = Pool(conn, DEFAULT)
        out = pipeline.run_batch(DoorModel(), pk, lane="bank", band=a.band, type_=a.type, want=a.n,
                                 pool_texts=pool.texts(a.skill), pyq_texts=pyq, max_calls=a.max_calls)
        for c in out:
            pool.add(c)
    for c in out:
        u = c.usage
        print(f"{c.status:9} {c.stage:9} {','.join(c.reasons)[:40]:40} calls={u.get('calls')} "
              f"out={u.get('output_tokens')} reason={u.get('reasoning_tokens')} ${u.get('cost_usd')} {c.ms} ms"
              f"  {(c.item or {}).get('stem', '')[:70]!r}")
    print(f"accepted {sum(c.status == 'verified' for c in out)} of {len(out)}")
    return 0


def cmd_counts(a) -> int:
    with _conn(a.dsn) as conn:
        print(Pool(conn).counts())
    return 0


def cmd_audit(a) -> int:
    with _conn(a.dsn) as conn:
        for r in Pool(conn).audit_sample(a.n):
            it = r["item"]
            print(f"\n[{r['id']}] {r['skill']} {r['band']} {r['type']}\n{checks.render(it, with_key=True)[0]}")
    return 0


def cmd_scan(a) -> int:
    """Code checks over earlier derived MCQs. Spans and misconceptions aren't stored for them, so only the key,
    option and leak checks run. Prints counts and a few ids per reason to read by hand."""
    c, ex, n = collections.Counter(), collections.defaultdict(list), 0
    with _conn(a.dsn) as conn:
        rows = conn.execute("""SELECT q.id, q.question_text t, a.options o, a.answer k FROM kg_questions q
                               JOIN kg_answers a ON a.question_id = q.id
                               WHERE q.source = 'derived' AND q.format = 'mcq' AND a.options IS NOT NULL""").fetchall()
    keys = collections.Counter()
    for r in rows:
        k = "ABCDEFGH".find((r["k"] or "").strip()[:1].upper())
        if not 0 <= k < len(r["o"]):
            c["unparsable_key"] += 1
            continue
        n += 1
        keys["ABCDEFGH"[k]] += 1
        it = {"type": "mcq_single", "stem": r["t"], "key": {}, "solution_steps": ["-"],
              "options": [{"text": t, "is_key": i == k, "misconception": "-"} for i, t in enumerate(r["o"])]}
        for f in (checks.check_key, checks.check_options, checks.check_leak):
            for reason in f(it):
                c[reason] += 1
                ex[reason].append(r["id"])
    print(json.dumps({"items": n, "key_letter": dict(sorted(keys.items())), "reasons": dict(c),
                      "examples": {k: v[:5] for k, v in ex.items()}}, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m app.qgen")
    ap.add_argument("--dsn", default=DSN)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack")
    p.add_argument("--skill", required=True)
    p = sub.add_parser("bank")
    p.add_argument("--skill", required=True)
    p.add_argument("--band", default="medium", choices=BANDS)
    p.add_argument("--type", default="mcq_single", choices=TYPES)
    p.add_argument("--n", type=int, default=3)
    p.add_argument("--max-calls", type=int, default=2)
    sub.add_parser("counts")
    p = sub.add_parser("audit")
    p.add_argument("--n", type=int, default=30)
    sub.add_parser("scan-derived")
    a = ap.parse_args(argv)
    return {"pack": cmd_pack, "bank": cmd_bank, "counts": cmd_counts, "audit": cmd_audit,
            "scan-derived": cmd_scan}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
