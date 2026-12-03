"""L7: settle the two open full-text settings with the free layer-1 run (no model, no vectors).

Settings: text config `english` vs `simple`; query style `all` words required vs `any` word (ranked by how many match).
Truth: the gold file's `topic` rows (and the first page of `multi_page` rows) name a document and a page. A query
hits when one of the top-k skills is covered by a note whose document and page match. Tie rule (Part 3 R7): the simpler
setting stays unless the other wins by more than one row. The simpler ones are `simple` and `all`... in that order of
"simple": config `simple` is simpler than `english`; `all` is simpler than `any`.

Run: PYTHONPATH=. python -m evals.sources.fts_settle [--gold path] [--k 5]
The gold file is tech-3's, read only. If `evals/kb/gold/queries.jsonl` isn't in the tree, it is read from commit 3aa801c1.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from prototype.api import db, retrieve

ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "evals" / "kb" / "gold" / "queries.jsonl"


def load_gold(path: Path | None) -> list[dict]:
    if path and path.exists():
        text = path.read_text(encoding="utf-8")
    elif GOLD.exists():
        text = GOLD.read_text(encoding="utf-8")
    else:
        text = subprocess.run(["git", "show", "3aa801c1:evals/kb/gold/queries.jsonl"], cwd=ROOT, capture_output=True,
                              text=True, check=True, encoding="utf-8").stdout
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def targets(rows: list[dict]) -> list[tuple[str, str, set[int]]]:
    out = []
    for r in rows:
        e = r["expect"]
        if r["kind"] == "topic":
            out.append((r["query"], e["sha256"], {e["page"], *e.get("alt_pages", [])}))
        elif r["kind"] == "multi_page":
            sha, page = e["pages"][0]
            out.append((r["query"], sha, {page}))
    return out


def truth_skills(sha: str, pages: set[int]) -> set[str]:
    with db.cursor() as cur:
        cur.execute(
            """SELECT DISTINCT e.dst FROM documents d JOIN kg_notes n ON n.document_id = d.id
               JOIN kg_edges e ON e.src = n.id AND e.type = 'covers'
               WHERE d.sha256 = %s AND n.pages && %s::int[]""",
            (sha, list(pages)),
        )
        return {r["dst"] for r in cur.fetchall()}


def synthetic(n: int = 120) -> list[tuple[str, str, set[str]]]:
    """The gold file reaches few documents after 4.1 (see `run`), so a second set is made from the graph itself: for an
    even sample of skills with aliases, three phrasings of one alias, each expecting that skill. (style, query, {skill})."""
    with db.cursor() as cur:
        cur.execute("SELECT id, aliases FROM kg_skills WHERE cardinality(aliases) > 0 ORDER BY id")
        rows = cur.fetchall()
    step = max(len(rows) // n, 1)
    out = []
    for r in rows[::step][:n]:
        a = r["aliases"][0].lower()
        words = a.split()
        swapped = " ".join(w[:-1] if w.endswith("s") and len(w) > 4 else (w + "s" if len(w) > 3 else w) for w in words)
        out += [("alias", a, {r["id"]}), ("noisy", f"how do i do {a} in my exam", {r["id"]}), ("word-forms", swapped, {r["id"]})]
    return out


def run(gold: Path | None = None, k: int = 5) -> dict:
    tg = [(q, truth_skills(sha, pg)) for q, sha, pg in targets(load_gold(gold))]
    reachable = [("gold", q, t) for q, t in tg if t]
    syn = synthetic()
    res: dict[str, dict] = {}
    for config in ("simple", "english"):
        for mode in ("all", "any"):
            by: dict[str, int] = {}
            for style, q, t in reachable + syn:
                got = {r["id"] for r in retrieve.find_skills(["cs", "me", "founder", "design"], q, k, config, mode)}
                by[style] = by.get(style, 0) + bool(got & t)
            by["total"] = sum(by.values())
            res[f"{config}/{mode}"] = by
    totals = {c: v["total"] for c, v in res.items()}
    return {"gold_queries": len(tg), "gold_reachable": len(reachable), "synthetic": len(syn), "k": k,
            "hits": res, "chosen": choose(totals)}


def choose(h: dict[str, int]) -> dict:
    """Config first, then mode, each by the tie rule: the simpler stays unless the other wins by more than one row."""
    def best(simple: str, other: str, key) -> str:
        return other if key(other) - key(simple) > 1 else simple

    cfg = best("simple", "english", lambda c: max(h[f"{c}/all"], h[f"{c}/any"]))
    mode = best("all", "any", lambda m: h[f"{cfg}/{m}"])
    return {"config": cfg, "mode": mode}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", type=Path)
    ap.add_argument("--k", type=int, default=5)
    a = ap.parse_args()
    print(json.dumps(run(a.gold, a.k), indent=2))
