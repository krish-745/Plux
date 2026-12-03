"""KB gold sets as Langfuse runs (T018, D015).

  python -m evals.kb_runs upload               # 39 scorable retrieval queries -> dataset kb-retrieval-gold
  python -m evals.kb_runs run sparse hybrid    # one dataset run per mode; needs stream 3's KB DB (kb on PYTHONPATH)
  python -m evals.kb_runs ocr <ocr_bench.json> # word F1 per gold page, keyed by page hash

Only queries, file hashes and page numbers go to Langfuse: never page text or images. With tracing off
every command prints what it would send and exits 0, so it never breaks `python -m evals`.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from evals import kb_gold, tracing

DATASET = "kb-retrieval-gold"
SEARCH_KINDS = {"topic", "pyq_topic", "rule"}
K = 5


def load(path: Path = kb_gold.GOLD) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def item_id(row: dict) -> str:
    """Stable across re-uploads, so a run on v2 and a later run line up item by item."""
    return "kbq-" + hashlib.sha256(f"{row['kind']}|{row['query']}".encode()).hexdigest()[:16]


def items(rows: list[dict]) -> list[dict]:
    """The scorable rows (kb_gold.SCORED) as dataset items. Hashes and page numbers only."""
    return [{"id": item_id(r), "input": {"query": r["query"], "kind": r["kind"]}, "expected_output": r["expect"],
             "metadata": {"review": r.get("review"), "courses": r.get("courses")}}
            for r in rows if r["kind"] in kb_gold.SCORED]


def _targets(expect: dict) -> set[tuple[str, int]]:
    t = {(expect["sha256"], int(expect["page"]))} if "sha256" in expect and "page" in expect else set()
    return t | {(s, int(p)) for s, p in expect.get("alt_pages", [])}


def recall_at_5(kind: str, expect: dict, output) -> float | None:
    """1.0 when a gold page (topic, pyq_topic) or gold document (rule) is in the top 5. course_fact: exact credits."""
    if kind == "course_fact":
        return float(str(output) == str(expect["credits"])) if output is not None else 0.0
    if kind not in SEARCH_KINDS or output is None:
        return None
    top = [(s, int(p)) for s, p in output[:K]]
    if kind == "rule":
        return float(any(s in expect["sha256_any"] for s, _ in top))
    return float(bool(_targets(expect) & set(top)))


def upload(lf, rows: list[dict]) -> int:
    its = items(rows)
    lf.create_dataset(name=DATASET, description="KB retrieval gold queries, scorable kinds (evals/kb/gold, T018)",
                      metadata={"source": "evals/kb/gold/queries.jsonl", "rows": len(its)})
    for it in its:
        lf.create_dataset_item(dataset_name=DATASET, **it)
    return len(its)


def run_mode(lf, mode: str, search, fact, *, run_name: str | None = None):
    """One dataset run. search(query, mode, k) -> [(sha256, page), ...]; fact(course_code) -> credits."""
    from langfuse import Evaluation

    def task(*, item, **_):
        q, kind = item.input["query"], item.input["kind"]
        if kind == "course_fact":
            return fact(item.expected_output["course_code"])
        with tracing.step("search", as_type="retriever", input={"query": q, "mode": mode, "k": 10}) as obs:
            out = [[s, int(p)] for s, p in search(q, mode, 10)]
            tracing.end(obs, output=out)
        return out

    def recall(*, input, output, expected_output, **_):
        v = recall_at_5(input["kind"], expected_output, output)
        return [] if v is None else Evaluation(name="recall_at_5", value=v, data_type="NUMERIC")

    def mean(*, item_results, **_):
        vals = [e.value for r in item_results for e in r.evaluations if e.name == "recall_at_5"]
        return Evaluation(name="recall_at_5_mean", value=round(sum(vals) / len(vals), 3) if vals else 0.0)

    return lf.get_dataset(DATASET).run_experiment(
        name=f"retrieval-{mode}", run_name=run_name, task=task, evaluators=[recall], run_evaluators=[mean],
        max_concurrency=4, metadata={"mode": mode, "k": K})


def ocr_scores(lf, bench: dict) -> int:
    """bench: {"engine": str, "rows": ocr_bench.score() rows} or the bare rows list ({id, stratum, word_f1, cer}).
    Each page's word F1 is one score on one trace, keyed by its gold id (gold_pages.py: file hash + page)."""
    rows = _ocr_rows(bench)
    engine = bench.get("engine", "") if isinstance(bench, dict) else ""
    n = 0
    with tracing.run("kb-ocr-gold", tags=["kb", "ocr"], metadata={"engine": engine}) as root:
        for p in rows:
            with tracing.step(f"page.{p['id']}", as_type="evaluator",
                              input={"page": p["id"], "stratum": p.get("stratum")}) as obs:
                tracing.score(obs, "word_f1", p.get("word_f1"))
                tracing.score(obs, "cer", p.get("cer"))
                n += obs is not None
        tracing.end(root, output={"pages": len(rows)})
    return n


def _ocr_rows(bench) -> list[dict]:
    rows = bench if isinstance(bench, list) else bench.get("rows", [])
    return [{k: r.get(k) for k in ("id", "stratum", "word_f1", "cer")} for r in rows]  # never text


def _kb_search():
    from kb import retrieval  # stream 3's code, on wbs/3.1-kb-ingest
    from kb.db import connect

    conn = connect()
    search = lambda q, mode, k: [(o["sha256"], o["page"]) for o in retrieval.search_content(conn, q, k=k, mode=mode)]
    fact = lambda code: (conn.execute("SELECT credits FROM courses WHERE code=%s AND curriculum_version='current'",
                                      (code,)).fetchone() or [None])[0]
    return search, fact


def main(argv: list[str]) -> int:
    cmd, args = (argv[0] if argv else "help"), argv[1:]
    if cmd not in ("upload", "run", "ocr"):
        print(__doc__)
        return 0
    lf = tracing.client()
    if cmd == "ocr":
        bench = json.loads(Path(args[0]).read_text(encoding="utf-8"))
        if lf is None:
            print(f"tracing off ({tracing.status()[1]}): would score {len(_ocr_rows(bench))} pages")
            return 0
        print(f"scored {ocr_scores(lf, bench)} pages")
    elif not kb_gold.GOLD.exists():
        print(f"SKIP  {kb_gold.GOLD} not on this branch yet (lands with wbs/3.1-kb-ingest)")
        return 0
    elif lf is None:
        print(f"tracing off ({tracing.status()[1]}): would send {len(items(load()))} items to {DATASET}")
        return 0
    elif cmd == "upload":
        print(f"uploaded {upload(lf, load())} items to {DATASET}")
    else:
        search, fact = _kb_search()
        for mode in args or ["sparse", "hybrid"]:
            res = run_mode(lf, mode, search, fact)
            print(mode, [(e.name, e.value) for e in res.run_evaluations], res.dataset_run_url or "")
    tracing.finish()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
