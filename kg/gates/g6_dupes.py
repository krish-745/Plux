"""G6 Not a duplicate (PRD v2 04f §4): cosine on the 768-dimension vectors against the unit's bank, plus token Jaccard.

uv run --project kb python kg/gates/g6_dupes.py   (EMBEDDING_MODEL, EMBEDDING_DIMENSIONS and LLM_* set, as for the seed vectors)

A question's text is its stem (if any) and its question; one paper's sub-parts are never compared with each other. Vectors are cached in work/g6/vectors.json (gitignored), keyed by
the text's sha, so a rerun embeds only new or changed text. Two questions are compared when they test a common unit
in the same graph. A pair fails when cosine >= the threshold or Jaccard >= 0.8.

The threshold was re-tuned at 768 by reading sampled bank pairs per cosine band (COSINE below). g6_planted.json holds
10 reworded copies written by hand from bank questions; G6_REPORT.md gives their recall, how the bank's same-unit pairs
spread, and the pairs that fail.
"""
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SEED = ROOT / "seed_data" / "kg"
CACHE = ROOT / "work" / "g6" / "vectors.json"
JACCARD = 0.8
PRD_COSINE = 0.92
COSINE = 0.95  # re-tuned at 768 (G6_REPORT.md): 9 of 10 sampled pairs at 0.95 to 0.98 are duplicates, 3 of 10 at 0.92 to 0.95
MAX_CHARS = 6000  # the embedding model takes at most 8192 tokens; a longer item's opening decides its duplicates


def sha(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def tokens(t):
    return set(re.findall(r"[a-z0-9]+", t.lower()))


def jaccard(a, b):
    a, b = tokens(a), tokens(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def bank():
    """{id: (graph, text)} for every question, and {graph: {unit: [ids]}}."""
    texts, units = {}, defaultdict(lambda: defaultdict(list))
    for gdir in sorted(p for p in SEED.iterdir() if p.is_dir()):
        qs = json.loads((gdir / "kg_questions.json").read_text(encoding="utf-8"))
        stems = {q["id"]: q["question_text"] for q in qs if q["kind"] == "stem"}
        for q in qs:
            if q["kind"] == "question":  # with its stem: "identify the members in tension" depends on whose figure
                s = stems.get(q.get("stem_id"))
                text = f"{s}\n{q['question_text']}" if s else q["question_text"]
                texts[q["id"]] = (gdir.name, text.strip()[:MAX_CHARS])
        for e in json.loads((gdir / "kg_edges.json").read_text(encoding="utf-8")):
            if e["type"] == "tests" and e["src"] in texts:
                units[gdir.name][e["dst"]].append(e["src"])
    return texts, units


def group(qid):
    """Items that are never each other's duplicates: one paper's questions (q_<course>_<paper>_<hash>_...) and one
    generated family's variants (g_<family>_NNNN), which 04f §8 caps at 3 per unit instead."""
    if qid.startswith("q_"):
        return "_".join(qid.split("_")[:4])
    if qid.startswith("g_"):
        return qid.rsplit("_", 1)[0].removesuffix("_sprint")  # the sprint reuses mental_maths templates
    return qid


def vectors(strings):
    """{sha: unit vector} for the given texts, embedding the ones the cache lacks."""
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    todo = sorted({sha(t): t for t in strings if sha(t) not in cache}.items())
    if todo:
        sys.path.insert(0, str(ROOT / "kb" / "src"))
        from kb.vectors import litellm_embed
        embed = litellm_embed()
        for i in range(0, len(todo), 64):
            chunk = todo[i:i + 64]
            try:
                got = embed([t for _, t in chunk])
            except Exception:  # one text over the model's token limit fails the batch: retry one by one, cut short
                got = []
                for _, t in chunk:
                    try:
                        got += embed([t])
                    except Exception:
                        got += embed([t[:2000]])
            for (h, _), v in zip(chunk, got):
                cache[h] = v
            print(f"embedded {min(i + 64, len(todo))}/{len(todo)}", file=sys.stderr)
            if i % 640 == 0 or i + 64 >= len(todo):  # keep progress if a later call fails
                CACHE.parent.mkdir(parents=True, exist_ok=True)
                CACHE.write_text(json.dumps(cache), encoding="utf-8")
    out = {}
    for t in strings:
        v = np.asarray(cache[sha(t)], dtype=np.float32)
        out[sha(t)] = v / np.linalg.norm(v)
    return out


def run():
    texts, units = bank()
    planted = json.loads((HERE / "g6_planted.json").read_text(encoding="utf-8"))
    vec = vectors([t for _, t in texts.values()] + [p["text"] for p in planted])
    v = lambda qid: vec[sha(texts[qid][1])]  # noqa: E731
    pc = [float(vec[sha(p["text"])] @ v(p["of"])) for p in planted]
    pj = [jaccard(p["text"], texts[p["of"]][1]) for p in planted]
    thr = COSINE
    sims, fails, seen = [], [], set()
    for g, by_unit in sorted(units.items()):
        for unit, ids in sorted(by_unit.items()):
            ids = sorted(set(ids))
            if len(ids) < 2:
                continue
            m = np.stack([v(i) for i in ids])
            c = m @ m.T
            for a in range(len(ids)):
                for b in range(a + 1, len(ids)):
                    pair = (ids[a], ids[b])
                    if pair in seen or group(pair[0]) == group(pair[1]):
                        continue
                    seen.add(pair)
                    cos = float(c[a, b])
                    sims.append(cos)
                    ta, tb = texts[pair[0]][1], texts[pair[1]][1]
                    jac = jaccard(ta, tb) if cos >= 0.8 else 0.0
                    if cos >= thr or jac >= JACCARD:
                        fails.append((g, unit, pair, round(cos, 4), round(jac, 3)))
    sims = np.asarray(sims)
    return {"threshold": thr, "planted": list(zip([p["of"] for p in planted], pc, pj)), "pairs": len(sims),
            "spread": {q: float(np.quantile(sims, q)) for q in (0.5, 0.9, 0.99, 0.999)},
            "at": {t: int((sims >= t).sum()) for t in (0.85, 0.88, 0.9, PRD_COSINE, 0.95, 0.98)},
            "fails": sorted(fails, key=lambda f: -f[3]), "texts": texts}


def report(r):
    caught = sum(c >= r["threshold"] for _, c, _ in r["planted"])
    fq = {f[2] for f in r["fails"]}
    qs = {q for p in fq for q in p}
    out = ["# G6 report: not a duplicate", "",
           f"Threshold re-tuned at 768: cosine >= **{r['threshold']:.2f}** or token Jaccard >= {JACCARD} fails a pair "
           f"(the PRD's starting value was {PRD_COSINE}). Same-paper sub-parts and one family's variants are not compared.", "",
           "**How it was tuned.** 10 sampled failing pairs per band, read by hand (2026-12-01): 0.88 to 0.92, 2 duplicates;",
           "0.92 to 0.95, 3; 0.95 to 0.98, 9 (the same past-paper question in two years or two uploads). Below 0.95 most",
           "pairs are siblings with other numbers or cases (first vs third angle projection, Brayton cycle (i) vs (ii)).", "",
           f"**Reworded copies are not caught.** Planted rewordings caught: {caught} of {len(r['planted'])}. Their cosines",
           "(0.74 to 0.95) overlap the distinct same-unit pairs (p99 0.85), so no cosine threshold at 768 separates them:",
           "catching all 10 needs 0.73, which fails thousands of distinct pairs. The PRD fixture (G6 10 of 10) holds only for",
           "near-copies. Reworded copies need a judge call on pairs from 0.85 to 0.95 (like G5), not built yet.", "",
           "| Planted paraphrase of | Cosine | Jaccard |", "| --- | --- | --- |"]
    out += [f"| `{q}` | {c:.4f} | {j:.3f} |" for q, c, j in r["planted"]]
    out += ["", f"Same-unit pairs in the bank: {r['pairs']}. Cosine quantiles: " +
            ", ".join(f"p{q * 100:g} {x:.3f}" for q, x in r["spread"].items()) + ".", "",
            "| Cosine at or above | Pairs |", "| --- | --- |"] + [f"| {t} | {n} |" for t, n in r["at"].items()]
    out += ["", f"## Failing pairs: {len(fq)} pairs over {len(qs)} questions", "",
            "Most are the same past-paper question set in more than one year or a generated variant of one template; a "
            "release keeps one of each pair (the older id) and retires the other from the fixed set.", ""]
    for g, unit, (a, b), c, j in r["fails"][:60]:
        out.append(f"- {g} `{unit}`: `{a}` and `{b}` (cosine {c}, Jaccard {j})")
    if len(r["fails"]) > 60:
        out.append(f"- and {len(r['fails']) - 60} more in g6_fails.json")
    (HERE / "G6_REPORT.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    (HERE / "g6_fails.json").write_text(json.dumps([{"graph": g, "unit": u, "a": a, "b": b, "cosine": c, "jaccard": j}
                                                    for g, u, (a, b), c, j in r["fails"]], indent=1) + "\n",
                                        encoding="utf-8", newline="\n")
    print("\n".join(out[:4]))
    print(f"failing pairs {len(fq)}")


if __name__ == "__main__":
    report(run())
