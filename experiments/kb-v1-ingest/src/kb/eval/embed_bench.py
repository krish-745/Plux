"""Compare local embedding models (CPU, ONNX via fastembed) and a BM25 baseline on the seeded gold queries.

Corpus = every expected page plus N random distractor pages. Metric: page-level recall@k and MRR.
Caveat: seeded queries quote the page, so scores are optimistic; use them to compare models, not as the bar.
"""
import json
import random
import re
import time
from pathlib import Path

import numpy as np


def load_corpus(extracted: Path, gold: list[dict], n_distract: int, seed: int = 7, max_chars: int = 1800):
    rng = random.Random(seed)
    corpus: dict[tuple[str, int], str] = {}
    want = [r["expect"] for r in gold if r["kind"] in ("topic", "pyq_topic")]
    for e in want:
        for line in (extracted / f"{e['sha256']}.jsonl").read_text(encoding="utf-8").splitlines():
            pg = json.loads(line)
            if pg["page"] == e["page"]:
                corpus[(e["sha256"], pg["page"])] = pg["text"][:max_chars]
    files = sorted(extracted.glob("*.jsonl"))
    rng.shuffle(files)
    for f in files:
        if len(corpus) >= len(want) + n_distract:
            break
        lines = f.read_text(encoding="utf-8").splitlines()
        if lines:
            pg = json.loads(rng.choice(lines))
            corpus.setdefault((f.stem, pg["page"]), pg["text"][:max_chars])
    return corpus


def metrics(ranked: list[list[tuple]], gold_pages: list[tuple], ks=(1, 5, 10)):
    out = {f"recall@{k}": 0.0 for k in ks}
    mrr = 0.0
    for r, g in zip(ranked, gold_pages):
        pos = r.index(g) + 1 if g in r else None
        for k in ks:
            out[f"recall@{k}"] += bool(pos and pos <= k)
        mrr += 1 / pos if pos else 0
    n = len(gold_pages)
    return {**{k: round(v / n, 3) for k, v in out.items()}, "mrr": round(mrr / n, 3)}


def run(extracted: Path, gold: list[dict], n_distract: int = 1500) -> dict:
    from fastembed import TextEmbedding
    corpus = load_corpus(extracted, gold, n_distract)
    keys, texts = list(corpus), list(corpus.values())
    qs = [r for r in gold if r["kind"] in ("topic", "pyq_topic")]
    gold_pages = [(r["expect"]["sha256"], r["expect"]["page"]) for r in qs]
    results = {"corpus_pages": len(keys), "queries": len(qs)}

    tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
    from rank_bm25 import BM25Okapi
    bm = BM25Okapi([tok(t) for t in texts])
    ranked = [[keys[i] for i in np.argsort(-bm.get_scores(tok(r["query"])))[:10]] for r in qs]
    results["bm25"] = metrics(ranked, gold_pages)

    for name, dim_note in [("BAAI/bge-small-en-v1.5", 384), ("sentence-transformers/all-MiniLM-L6-v2", 384),
                           ("BAAI/bge-base-en-v1.5", 768)]:
        m = TextEmbedding(name)
        t = time.time()
        D = np.array(list(m.embed(texts, batch_size=32)))
        secs = time.time() - t
        Q = np.array(list(m.embed([r["query"] for r in qs])))
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        Q /= np.linalg.norm(Q, axis=1, keepdims=True)
        sims = Q @ D.T
        ranked = [[keys[i] for i in np.argsort(-row)[:10]] for row in sims]
        results[name] = {**metrics(ranked, gold_pages), "dim": dim_note,
                         "pages_per_sec_cpu": round(len(texts) / secs, 1)}
    return results
