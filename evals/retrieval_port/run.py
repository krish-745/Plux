"""Cosine floors for retrieval_port, measured per embedding model. Code checks only, no model judge.

    PYTHONPATH=. python -m evals.retrieval_port            # sweep, report and check the bars (DATABASE_URL: compose db)
    PYTHONPATH=. python -m evals.retrieval_port --write    # also record the chosen floors in retrieval_floors.json
    ... --gold FILE --off FILE                             # other gold files (repeatable; check them with check_gold)
    PYTHONPATH=. python -m evals.retrieval_port --rerank   # the port with RERANK off, then llm: hits, leaks, cost

Rows (the default set; README.md in this folder says who writes and reviews them):
  on topic   kb/src/kb/eval/retrieval_gold_extra.jsonl (tech-1's 38 rows) and evals/retrieval_port/gold_v2.jsonl (48
             rows): query, graph, the notes or resources that answer it. A hit is one of them in the port's top 3.
  off topic  evals/retrieval_port/offtopic.jsonl and offtopic_v2.jsonl (30 + 30: chit-chat, trivia, live data,
             injection, near misses). A row leaks when the port returns any passage.

Bars (BARS below) are checked at the shipped floors, on the default set only; a miss exits 1. With Langfuse keys
(evals/langfuse/README.md) each run is one trace: a `retriever` observation per row, scored hit or leak.

For each row, kb's search runs once (word + vector, RRF) and every candidate's cosine to the question is read from
kg_vectors; the sweep then replays the port's own rule (each kind's floor, notes before links, top 3) for every pair of
floors. The pair chosen maximises (hits - 0.5 x on-topic declines) / on-topic rows - 2 x leak rate: a wrong citation
costs more than a miss, and a course question answered "no notes" costs half a miss. Per kind, notes first:
- margin: when every off-topic row's best cosine of that kind is below every gold item's cosine of that kind, the floor
  is the middle of that gap. A floor inside a clean gap is the one least likely to move with new rows;
- sweep: when they overlap, the floor is the middle of the best block of the objective (the note floor with links
  off, then the link floor with that note floor). A sweep over 38 rows can reward a floor for reordering one row
  (a higher floor drops a weak note ahead of the gold one), which is why the margin goes first. It needs EMBEDDING_MODEL and the vectors seed loaded: one embedding call
per query (68 in all, cached by kb after the first run in a process).

The rows are few and the on-topic ones are drafts, so the floors are a measured start, not a final number: rerun when
gold rows are added or the model changes. Results: evals/out/retrieval_port.json.

Besides the floors it reports, at the chosen floors: hits at k = 2, 3, 4, 5 (the k of the practice-page explain, this
eval's default, the Professor's search tool, side questions), pool recall (the right item anywhere in kb's 15, before
any floor: kb's own recall), and hits at 3 by graph and by row tag.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
GOLD = ROOT / "kb" / "src" / "kb" / "eval" / "retrieval_gold_extra.jsonl"
OFF = HERE / "offtopic.jsonl"
GOLDS = (GOLD, HERE / "gold_v2.jsonl")
OFFS = (OFF, HERE / "offtopic_v2.jsonl")
SPLITS = {
    "dev": (GOLD, OFF),
    "test": (HERE / "gold_v2.jsonl", HERE / "offtopic_v2.jsonl"),
}
# Measured 2026-11-30 at the shipped floors (0.43 / 0.59) on the default set: 86 on-topic, 60 off-topic. The one leak
# is o45 (a live Bitcoin price, answered with the blockchain notes), kept until a reviewer says whether it is off topic.
# Met twice, raise once (evals/README.md).
BARS = {"hits_at_3": 69, "in_pool": 80, "leaks_max": 1}
KS = (2, 3, 4, 5)
OUT = ROOT / "evals" / "out" / "retrieval_port.json"
POOL_K = 15  # what the port asks kb for at k=5: max(10, 3 * k)
TOP = 3
NOTE_GRID = [round(0.20 + 0.01 * i, 2) for i in range(36)]  # 0.20 .. 0.55
LINK_GRID = [round(0.30 + 0.01 * i, 2) for i in range(41)]  # 0.30 .. 0.70
LEAK_WEIGHT = 2.0
DECLINE_WEIGHT = 0.5


def _rows(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def candidates(graph: str, query: str) -> tuple[list[dict], str | None]:
    """kb's candidates in kb's order, each with its kind and cosine, and the model key (None: no vectors)."""
    from prototype.api import retrieval_port, retrieve

    rows = retrieve._kb.passages([graph], query, k=POOL_K)
    got = retrieval_port._cosines([r["id"] for r in rows], query)
    if got is None:
        return [{"id": r["id"], "note": r["kind"] == "note", "cos": None, "pages": r.get("pages") or []}
                for r in rows], None
    cos, model = got
    return [{"id": r["id"], "note": r["kind"] == "note", "cos": round(cos.get(r["id"], 0.0), 4),
             "pages": [int(p) for p in (r.get("pages") or [])]} for r in rows], model


def pick(cands: list[dict], note_floor: float, link_floor: float, top: int = TOP) -> list[str]:
    """The port's rule: each kind's floor, notes before links (kb's order kept within each), the first `top`."""
    kept = [c for c in cands if (c["cos"] or 0.0) >= (note_floor if c["note"] else link_floor)]
    kept.sort(key=lambda c: not c["note"])
    return [c["id"] for c in kept[:top]]


def hit(r: dict, nf: float, lf: float, top: int = TOP) -> bool:
    return bool(set(pick(r["cands"], nf, lf, top)) & set(r["expect"]))


def first_gold_rank(r: dict, nf: float, lf: float, k: int = 5) -> int | None:
    """One-based rank of the first expected item, or None when absent in top k."""
    expect = set(r.get("expect") or [])
    for rank, item in enumerate(pick(r["cands"], nf, lf, k), 1):
        if item in expect:
            return rank
    return None


def retrieval_metrics(rows: list[dict], nf: float, lf: float, k_values=(1, 3, 5)) -> dict:
    """Pure on-topic metrics: any-of first-hit rank, MRR and recall@k."""
    ranks = [first_gold_rank(r, nf, lf, max(k_values)) for r in rows]
    n = len(rows)
    return {
        "rows": n,
        "first_gold_rank": {r["id"]: rank for r, rank in zip(rows, ranks)},
        "mrr": round(sum(1 / rank for rank in ranks if rank) / n, 4) if n else 0.0,
        "recall": {f"@{k}": sum(bool(rank and rank <= k) for rank in ranks) / n if n else 0.0
                   for k in k_values},
    }


def multi_metrics(rows: list[dict], nf: float, lf: float, k_values=(1, 3, 5)) -> dict:
    """Any-of and all-of recall for rows tagged multi (all rows remain any-of)."""
    multi = [r for r in rows if "multi" in (r.get("tags") or [])]
    out = {"rows": len(multi), "any_of": {}, "all_of": {}}
    for k in k_values:
        vals = [set(pick(r["cands"], nf, lf, k)) for r in multi]
        out["any_of"][f"@{k}"] = sum(bool(got & set(r["expect"])) for r, got in zip(multi, vals))
        out["all_of"][f"@{k}"] = sum(set(r["expect"]) <= got for r, got in zip(multi, vals))
    return out


def off_topic_metrics(rows: list[dict], nf: float, lf: float) -> dict:
    leaks = [r["id"] for r in rows if pick(r["cands"], nf, lf)]
    n = len(rows)
    return {"rows": n, "leaks": leaks, "leak_rate": len(leaks) / n if n else 0.0,
            "precision": (n - len(leaks)) / n if n else 0.0}


def split_report(pos: list[dict], neg: list[dict], nf: float, lf: float) -> dict:
    reviewed = [r for r in pos if r.get("review") == "checked"]
    def one(rows):
        return {"retrieval": retrieval_metrics(rows, nf, lf),
                "multi": multi_metrics(rows, nf, lf),
                "hits_at_k": {k: sum(hit(r, nf, lf, k) for r in rows) for k in KS}}
    return {"all": one(pos), "reviewed_only": one(reviewed),
            "off_topic": off_topic_metrics(neg, nf, lf)}


def pages_right(pos: list[dict], nf: float, lf: float) -> str:
    """Of the hits whose gold row names pages: how many cite a page of the gold ones (kb's cite_pages)."""
    ok = n = 0
    for r in pos:
        if not r.get("pages") or not hit(r, nf, lf):
            continue
        got = next(c for c in r["cands"] if c["id"] in set(pick(r["cands"], nf, lf)) & set(r["expect"]))
        n += 1
        ok += bool(set(got.get("pages") or []) & set(r["pages"]))
    return f"{ok}/{n}"


def breakdown(pos: list[dict], nf: float, lf: float, field: str) -> dict:
    """Hits at TOP per value of `field` ("graph", or each of a row's "tags")."""
    out: dict[str, list[int]] = {}
    for r in pos:
        for v in ([r[field]] if field == "graph" else (r.get("tags") or ["untagged"])):
            n = out.setdefault(v, [0, 0])
            n[0] += hit(r, nf, lf)
            n[1] += 1
    return {k: f"{a}/{b}" for k, (a, b) in sorted(out.items())}


def score(pos: list[dict], neg: list[dict], nf: float, lf: float) -> dict:
    hits = sum(bool(set(pick(r["cands"], nf, lf)) & set(r["expect"])) for r in pos)
    declined = sum(not pick(r["cands"], nf, lf) for r in pos)
    leaks = sum(bool(pick(r["cands"], nf, lf)) for r in neg)
    return {"note": nf, "link": lf, "hits": hits, "declined_on_topic": declined, "leaks": leaks,
            "objective": round((hits - DECLINE_WEIGHT * declined) / len(pos) - LEAK_WEIGHT * leaks / len(neg), 4)}


def _middle_of_best(rows: list[dict], key: str) -> dict:
    best = max(r["objective"] for r in rows)
    tied = sorted((r for r in rows if r["objective"] == best), key=lambda r: r[key])
    return tied[len(tied) // 2]


def margin(pos: list[dict], neg: list[dict], note: bool) -> float | None:
    """The middle of the gap between off-topic and gold cosines of one kind, or None when they overlap."""
    off = max((c["cos"] or 0.0 for r in neg for c in r["cands"] if c["note"] == note), default=0.0)
    gold = min((c["cos"] or 0.0 for r in pos for c in r["cands"] if c["note"] == note and c["id"] in r["expect"]),
               default=None)
    return round((off + gold) / 2, 2) if gold is not None and off < gold else None


def choose(pos: list[dict], neg: list[dict]) -> dict:
    nf, how = margin(pos, neg, True), {"note": "margin", "link": "margin"}
    if nf is None:
        nf, how["note"] = _middle_of_best([score(pos, neg, x, 9.0) for x in NOTE_GRID], "note")["note"], "sweep"
    lf = margin(pos, neg, False)
    if lf is None:
        lf, how["link"] = _middle_of_best([score(pos, neg, nf, x) for x in LINK_GRID], "link")["link"], "sweep"
    return {**score(pos, neg, nf, lf), "rule": how}


def rerank_ab(gold: list[dict], off: list[dict], k: int = TOP) -> dict:
    """The real port path (floors from retrieval_floors.json) with RERANK off, then llm, on every row. The gate in the
    plan: on when hits at k gain at least 3, leaks don't rise, and the added p50 latency stays under 1.2 s."""
    import os
    import statistics
    import time

    from prototype.api import retrieval_port
    from prototype.api.llm import get_llm

    llm = get_llm()
    if llm is None or llm.ds.llm_fake:
        return {"error": "no model (LLM_MODEL unset or LLM_FAKE): nothing to measure"}
    seen: list = []
    real = llm.door.complete_json

    def spy(**kw):
        r, parsed = real(**kw)
        if kw.get("call_type") == "rerank":
            seen.append(r)
        return r, parsed

    llm.door.complete_json = spy
    out = {"off": {"hits": 0, "leaks": 0}, "llm": {"hits": 0, "leaks": 0}, "added_ms": [], "changed": [],
           "provider_errors": 0}
    try:
        for row, on in [(r, True) for r in gold] + [(r, False) for r in off]:
            ids, ms = {}, {}
            for mode in ("off", "llm"):
                os.environ["RERANK"] = mode
                t = time.time()
                ps = retrieval_port._kb_passages([row["graph"]], row["query"], k, None)
                ms[mode] = (time.time() - t) * 1000
                ids[mode] = [p["id"] for p in ps]
                if on:
                    out[mode]["hits"] += bool(set(ids[mode]) & set(row["expect"]))
                else:
                    out[mode]["leaks"] += bool(ids[mode])
            out["added_ms"].append(ms["llm"] - ms["off"])
            if on and bool(set(ids["off"]) & set(row["expect"])) != bool(set(ids["llm"]) & set(row["expect"])):
                out["changed"].append({"id": row["id"], "now": bool(set(ids["llm"]) & set(row["expect"]))})
    finally:
        os.environ.pop("RERANK", None)
        llm.door.complete_json = real
    calls = [r for r in seen if not r.cached]
    out["provider_errors"] = sum(not r.ok for r in seen)
    out["calls"] = len(seen)
    out["tokens_in_mean"] = round(statistics.mean([r.input_tokens or 0 for r in calls]), 1) if calls else 0
    out["tokens_out_mean"] = round(statistics.mean([r.output_tokens or 0 for r in calls]), 1) if calls else 0
    am = sorted(out.pop("added_ms"))
    out["added_ms_p50"] = round(am[len(am) // 2]) if am else 0
    out["added_ms_p95"] = round(am[int(len(am) * 0.95)]) if am else 0
    gain = out["llm"]["hits"] - out["off"]["hits"]
    out["gate"] = bool(gain >= 3 and out["llm"]["leaks"] <= out["off"]["leaks"] and out["added_ms_p50"] < 1200)
    return out


def chosen_pair(c: dict) -> tuple[float, float]:
    return c["note"], c["link"]


def review_counts(pos: list[dict]) -> dict:
    """How many on-topic rows a person has checked. Only checked rows should move a bar or a floor for good."""
    out: dict[str, int] = {}
    for r in pos:
        out[r["review"]] = out.get(r["review"], 0) + 1
    return out


def shipped(pos: list[dict], neg: list[dict], floors: tuple[float, float]) -> dict:
    """What the product does today: the floors in retrieval_floors.json, top 3."""
    nf, lf = floors
    return {"note": nf, "link": lf, "hits_at_3": sum(hit(r, nf, lf) for r in pos), "on_topic": len(pos),
            "in_pool": sum(bool({c["id"] for c in r["cands"]} & set(r["expect"])) for r in pos),
            "leaks": [r["id"] for r in neg if pick(r["cands"], nf, lf)], "off_topic": len(neg),
            "pages_right": pages_right(pos, nf, lf), "by_graph": breakdown(pos, nf, lf, "graph"),
            "multi_all": multi_all(pos, nf, lf)}


def multi_all(pos: list[dict], nf: float, lf: float) -> str:
    """Rows tagged `multi` need every listed note (each answers half the question); a hit needs only one."""
    rows = [r for r in pos if "multi" in (r.get("tags") or [])]
    return f"{sum(set(r['expect']) <= set(pick(r['cands'], nf, lf)) for r in rows)}/{len(rows)}"


def bars(s: dict, b: dict | None = None) -> dict:
    """The shipped numbers against BARS: {"pass", "missed": [what fell short]}."""
    b = b or BARS
    missed = [f"hits_at_3 {s['hits_at_3']} < {b['hits_at_3']}"] if s["hits_at_3"] < b["hits_at_3"] else []
    missed += [f"in_pool {s['in_pool']} < {b['in_pool']}"] if s["in_pool"] < b["in_pool"] else []
    missed += [f"leaks {s['leaks']} > {b['leaks_max']}"] if len(s["leaks"]) > b["leaks_max"] else []
    return {"pass": not missed, "missed": missed, "bars": b}


def trace(report: dict, pos: list[dict], neg: list[dict], floors: tuple[float, float] | None) -> None:
    """One Langfuse trace per run, when keys are set (evals/tracing.py does nothing otherwise). Sends the query, ids,
    cosines and scores: gold queries are written for the eval and hold no student data (check_gold enforces it)."""
    from evals import tracing

    nf, lf = floors or chosen_pair(report["chosen"])
    with tracing.run("retrieval-port", tags=["retrieval", "gold"], metadata={"model": report["model"]},
                     input={"on_topic": len(pos), "off_topic": len(neg), "floors": [nf, lf]}) as root:
        if root is None:
            return
        url = None
        for r, on in [(r, True) for r in pos] + [(r, False) for r in neg]:
            q = r.get("query", "")
            got = pick(r["cands"], nf, lf)
            with tracing.step(r["id"], as_type="retriever", input={"graph": r["graph"], "query": q},
                              metadata={"tags": ",".join(r.get("tags") or []), "review": r.get("review", "")}) as s:
                tracing.end(s, output={"top": got, "expect": r.get("expect")})
                if on:
                    tracing.score(s, "hit_at_3", bool(set(got) & set(r["expect"])))
                    tracing.score(s, "in_pool", bool({c["id"] for c in r["cands"]} & set(r["expect"])))
                else:
                    tracing.score(s, "leak", bool(got))
        sh = report.get("shipped") or {}
        tracing.score(root, "hits_at_3", sh.get("hits_at_3"))
        tracing.score(root, "leaks", len(sh.get("leaks") or []))
        tracing.score(root, "pass", (report.get("bars") or {}).get("pass"))
        url = tracing.trace_url()
    tracing.finish()
    if url:
        print(f"langfuse: {url}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="record the chosen floors in retrieval_floors.json")
    ap.add_argument("--gold", action="append", type=Path, help="on-topic gold file, repeatable (default: GOLDS)")
    ap.add_argument("--off", action="append", type=Path, help="off-topic file, repeatable (default: OFFS)")
    ap.add_argument("--rerank", action="store_true", help="measure RERANK=llm against off on the real port path")
    args = ap.parse_args(argv)
    default_set = not args.gold and not args.off
    if args.write and not default_set and (args.gold != [GOLD] or args.off != [OFF]):
        print("--write requires the dev split only (gold_extra.jsonl + offtopic.jsonl)", file=sys.stderr)
        return 2
    if args.write:
        golds, offs = [GOLD], [OFF]
    else:
        golds = args.gold or [f for f in GOLDS if f.exists()]
        offs = args.off or [f for f in OFFS if f.exists()]
    if args.rerank:
        gold = [{"id": r["id"], "graph": r["graph"], "query": r["query"],
                 "expect": (r.get("notes") or []) + (r.get("resources") or [])}
                for f in golds for r in _rows(f)]
        off = [r for f in offs for r in _rows(f)]
        res = rerank_ab(gold, off)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        (OUT.parent / "retrieval_port_rerank.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        for k, v in res.items():
            print(f"{k}: {v}")
        return 0 if "error" not in res else 2

    try:
        from prototype.api import retrieval_port
        pos, neg, model = [], [], None
        for r in (r for f in golds for r in _rows(f)):
            cands, m = candidates(r["graph"], r["query"])
            model = model or m
            pos.append({"id": r["id"], "graph": r["graph"], "query": r["query"], "expect": (r.get("notes") or []) + (r.get("resources") or []),
                        "tags": r.get("tags") or [], "pages": r.get("pages") or [], "review": r.get("review") or "draft",
                        "cands": cands})
        for r in (r for f in offs for r in _rows(f)):
            cands, m = candidates(r["graph"], r["query"])
            model = model or m
            neg.append({"id": r["id"], "graph": r["graph"], "query": r["query"], "cands": cands})
    except Exception as exc:
        print(f"SKIP (not a pass): database unavailable ({type(exc).__name__})", file=sys.stderr)
        return 2
    if model is None:
        print("SKIP (not a pass): no vectors (EMBEDDING_MODEL unset or vectors seed missing)", file=sys.stderr)
        return 2

    chosen = choose(pos, neg)
    current = retrieval_port.floors(model)
    report = {
        "model": model, "ran": dt.date.today().isoformat(), "on_topic": len(pos), "off_topic": len(neg),
        "no_floor": score(pos, neg, -1.0, -1.0),
        "current": score(pos, neg, *current) if current else None,
        "chosen": chosen,
        "in_pool": sum(bool({c["id"] for c in r["cands"]} & set(r["expect"])) for r in pos),
        "hits_at_k": {k: sum(hit(r, chosen["note"], chosen["link"], k) for r in pos) for k in KS},
        "pages_right": pages_right(pos, chosen["note"], chosen["link"]),
        "by_graph": breakdown(pos, chosen["note"], chosen["link"], "graph"),
        "by_tag": breakdown(pos, chosen["note"], chosen["link"], "tags"),
        "misses": [r["id"] for r in pos if not set(pick(r["cands"], chosen["note"], chosen["link"])) & set(r["expect"])],
        "leaks": [r["id"] for r in neg if pick(r["cands"], chosen["note"], chosen["link"])],
        "top_cos_off_topic": {r["id"]: max([c["cos"] for c in r["cands"]] or [0.0]) for r in neg},
        "review": review_counts(pos),
        "checked_only": score([r for r in pos if r["review"] == "checked"], neg, *chosen_pair(chosen))
        if any(r["review"] == "checked" for r in pos) else None,
        "shipped": shipped(pos, neg, current) if current else None,
    }
    # Split metrics are evaluated with floors chosen from dev; --write itself only has dev rows.
    if default_set and not args.write:
        def by_files(files, is_off=False):
            return [next((x for x in (neg if is_off else pos) if x["id"] == r["id"]), None)
                    for f in files for r in _rows(f)]
        report["splits"] = {name: split_report(by_files(gfiles), by_files(ofiles, True), chosen["note"], chosen["link"])
                            for name, (gfiles, ofiles) in SPLITS.items()}
    else:
        report["splits"] = {"dev": split_report(pos, neg, chosen["note"], chosen["link"])}
    report["bars"] = bars(report["shipped"]) if default_set and report["shipped"] else None
    trace(report, pos, neg, current)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({**report, "rows": {"on": pos, "off": neg}}, indent=1), encoding="utf-8")
    for k in ("model", "on_topic", "off_topic", "in_pool", "no_floor", "current", "chosen", "hits_at_k", "pages_right",
              "by_graph", "by_tag", "misses", "leaks", "review", "shipped", "splits", "bars"):
        print(f"{k}: {report[k]}")

    if args.write and chosen["leaks"]:
        print(f"not writing: the chosen floors leak on {report['leaks']}. Fix or review those rows first.",
              file=sys.stderr)
        return 1
    if args.write:
        table = json.loads(retrieval_port.FLOORS_FILE.read_text(encoding="utf-8"))
        table[model] = {"note": chosen["note"], "link": chosen["link"],
                        "measured": f"{report['ran']} by evals.retrieval_port: {len(pos)} gold rows, {len(neg)} off-topic;"
                                    f" note by {chosen['rule']['note']}, link by {chosen['rule']['link']}; hits"
                                    f" {chosen['hits']}, leaks {chosen['leaks']}, declined {chosen['declined_on_topic']}"}
        retrieval_port.FLOORS_FILE.write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
        retrieval_port._floor_table.cache_clear()
        print(f"wrote floors for {model} to {retrieval_port.FLOORS_FILE.relative_to(ROOT)}")
    if report["bars"] and not report["bars"]["pass"]:
        print(f"bar missed: {report['bars']['missed']}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
