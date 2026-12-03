"""Switch-on test for memory search (memory-architecture-v2 §9), offline: word match against meaning match.

No provider call. Meaning match uses small open embedding models run locally (fastembed, ONNX on CPU), so it never
touches the OpenRouter key. The production model (text-embedding-3-large@768) is stronger than these, so the vector
side here is a lower bound, and the floors found here do not transfer: they are re-measured on the real model before
any default changes.

What runs is the app's own code where it matters: the word query (memory.fts_query), Postgres ts_rank_cd on the same
'simple' tsvector as p1_memory.fts, the memory text template (vectors.memory_text) and the fusion (vectors.fuse). Only
the database rows are a temporary table, so no app data is touched.

    pip install fastembed psycopg[binary]
    DATABASE_URL=postgresql://... python -m evals.memory_switch [--models a,b] [--out evals/out/memory_switch.json]

--door (PLAN B-2d.1b) embeds through the app's model door instead: the production model from EMBEDDING_MODEL and
EMBEDDING_DIMENSIONS, the same redaction and call log as a turn, about 120 texts per run (under a cent on
text-embedding-3-large@768). With LLM_FAKE=1 it runs on the fake embedder, which checks the wiring, not the numbers.

Every model also gets a held-out score: the floor is picked on half the messages and scored on the other half (and the
other way round), so the reported recall is not tuned on the messages it is scored on.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import psycopg

from evals.memory_switch.cases import DUPS, PERSONAS, PROBES
from prototype.api import memory as mem
from prototype.api.vectors import fuse

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "out" / "memory_switch.json"
MODELS = ["BAAI/bge-base-en-v1.5", "nomic-ai/nomic-embed-text-v1.5",
          "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"]
PREFIX = {  # (query, document) prefixes each model was trained with
    "BAAI/bge-base-en-v1.5": ("Represent this sentence for searching relevant passages: ", ""),
    "nomic-ai/nomic-embed-text-v1.5": ("search_query: ", "search_document: "),
    "intfloat/multilingual-e5-large": ("query: ", "passage: "),
}
K = mem.MAX_BODIES  # the prompt takes at most 3 bodies (memory.py)
FLOORS = [round(0.10 + 0.05 * i, 2) for i in range(15)]  # 0.10 .. 0.80
SHIPPED_DUP_COS = 0.65  # MEMORY_DUP_COS in prototype/compose.yaml: large@768 measured 0.65 (B-2d.1c)
DUP_COS = sorted({SHIPPED_DUP_COS, *(round(0.70 + 0.02 * i, 2) for i in range(15))})  # 0.65, then 0.70 .. 0.98 (B-2d.2f)
TARGETS = ("paraphrase", "hinglish")  # the switch-on rule (§9) is scored on these two, unchanged
TARGETS_ALL = TARGETS + ("hindi",)  # reported next to it: the same, plus fully-Hindi messages (B-2d.2e)


def is_devanagari(msg: str) -> bool:
    """True when the message is written in Devanagari (the word query keeps ASCII only, so words cannot match it)."""
    return any("ऀ" <= c <= "ॿ" for c in msg)


def memory_text(m: tuple) -> str:  # vectors.memory_text, on a case tuple
    _, typ, _, desc, body = m
    return f"{typ}: {desc}\n{body}"


# ---------------- word match, in Postgres, as the app runs it ----------------

def word_ranks(conn, config: str) -> dict[tuple[str, int], dict[str, float]]:
    """{(persona, probe index): {memory id: ts_rank_cd}} for rows the query matches, like memory_store.bodies."""
    conn.execute("CREATE TEMP TABLE IF NOT EXISTS ms_mem (pid text, id text, fts tsvector)")
    conn.execute("TRUNCATE ms_mem")
    for pid, ms in PERSONAS.items():
        for m in ms:
            conn.execute(f"INSERT INTO ms_mem VALUES (%s, %s, to_tsvector('{config}', %s))",
                         (pid, m[0], f"{m[2]} {m[3]} {m[4]}"))
    out: dict = {}
    for i, (pid, _, msg, _) in enumerate(PROBES):
        q = mem.fts_query(msg)
        if not q:
            out[(pid, i)] = {}
            continue
        rows = conn.execute(f"SELECT id, ts_rank_cd(fts, to_tsquery('{config}', %s)) FROM ms_mem WHERE pid=%s AND "
                            f"fts @@ to_tsquery('{config}', %s)", (q, pid, q)).fetchall()
        out[(pid, i)] = {r[0]: float(r[1]) for r in rows}
    return out


# ---------------- meaning match, local model ----------------

def embedder(name: str):
    from fastembed import TextEmbedding

    model = TextEmbedding(name)
    qp, dp = PREFIX.get(name, ("", ""))

    def emb(texts: list[str], query: bool) -> np.ndarray:
        p = qp if query else dp
        v = np.array(list(model.embed([p + t for t in texts])), dtype=np.float32)
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
    return emb


def door_embedder():
    """The app's own embedding path (modeldoor.door.embed), batched. Returns (embed function, model key)."""
    from prototype.api.llm import get_llm

    llm = get_llm()
    if llm is None:
        raise RuntimeError("no model door: set LLM_MODEL and EMBEDDING_MODEL, or LLM_FAKE=1")
    key = {"k": None}

    def emb(texts: list[str], query: bool) -> np.ndarray:
        out: list[list[float]] = []
        for i in range(0, len(texts), 64):
            r = llm.door.embed(texts[i:i + 64], "embed_query" if query else "embed_rows", None, 60.0)
            if r is None:
                raise RuntimeError("the model door returned no embedding (no model, the cap, a timeout or an error)")
            out += r.vectors
            key["k"] = r.model_key
        v = np.array(out, dtype=np.float32)
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
    emb([PROBES[0][2]], True)  # fail fast, and learn the model key
    return emb, key["k"]


# ---------------- ranking and scoring ----------------

def pick(fts: dict[str, float], cos: dict[str, float], method: str, floor: float) -> list[str]:
    """The ids that would reach the prompt (top K), by method. fuse() wants int ids; map through an index."""
    if method.startswith("words"):
        ranked = sorted(fts, key=lambda i: (-fts[i], i))
    elif method == "vectors":
        ranked = sorted((i for i in cos if cos[i] >= floor), key=lambda i: (-cos[i], i))
    else:  # hybrid: the app's own fusion
        ids = sorted(set(fts) | set(cos))
        ix = {m: n for n, m in enumerate(ids)}
        ranked = [ids[n] for n in fuse({ix[m]: s for m, s in fts.items()}, {ix[m]: c for m, c in cos.items()}, floor)]
    return ranked[:K]


def score(picks: dict[int, list[str]], only: set[int] | None = None) -> dict:
    """Per category: recall@3 of the gold rows, share of pulled rows that are noise, rows pulled for off-topic.
    `only` limits the score to those probe indices (the held-out halves)."""
    by: dict[str, dict[str, list[float]]] = {}
    for i, (_, cat, _, gold) in enumerate(PROBES):
        if only is not None and i not in only:
            continue
        got = picks[i]
        cats = [cat]
        if cat == "hindi":  # Q6 caveat: report Devanagari and romanised probes apart, next to the pooled hindi row
            cats.append("hindi_devanagari" if is_devanagari(PROBES[i][2]) else "hindi_romanised")
        for c in cats:
            d = by.setdefault(c, {"recall": [], "noise": [], "pulled": [], "top1": []})
            if gold:
                d["recall"].append(len(set(got) & set(gold)) / len(gold))
                d["top1"].append(float(bool(got) and got[0] in gold))
            d["noise"].append(len([g for g in got if g not in gold]) / K)
            d["pulled"].append(len(got))
    return {c: {k: round(statistics.mean(v), 3) for k, v in d.items() if v} for c, d in by.items()}


def hindi_probe_rows(picks: dict[int, list[str]]) -> list[dict]:
    """Per-probe result for the hindi category: script, gold, what was pulled, hit. Hindi gets no gate floor
    (PLAN B-2d.2e): it is reported here, on its own, and the switch-on rule stays paraphrase + Hinglish."""
    rows = []
    for i, (pid, cat, msg, gold) in enumerate(PROBES):
        if cat != "hindi":
            continue
        got = picks[i]
        rows.append({"probe": i, "persona": pid, "script": "devanagari" if is_devanagari(msg) else "romanised",
                     "message": msg, "gold": gold, "got": got, "hit": bool(set(got) & set(gold))})
    return rows


def hindi_line(label: str, s: dict) -> str:
    """The hindi category as its own report line, split by script."""
    def r(c):
        return s.get(c, {}).get("recall", "n/a")
    return (f"{label}: hindi recall {r('hindi')} (romanised {r('hindi_romanised')}, devanagari {r('hindi_devanagari')}), "
            f"no gate floor, reported separately")


def target_recall(s: dict, targets: tuple = TARGETS) -> float:
    return round(statistics.mean(s[c]["recall"] for c in targets if c in s), 3)


def with_all(s: dict) -> dict:
    """The score dict as the report shows it: the rule's target recall, and the one that adds the hindi row."""
    return {"by_category": s, "target_recall": target_recall(s), "target_recall_all": target_recall(s, TARGETS_ALL)}


def dup_sweep(emb) -> list[dict]:
    """Cosine between a candidate and the live row it may restate; precision and recall of nominating at each cut."""
    by_id = {m[0]: m for ms in PERSONAS.values() for m in ms}
    live = emb([memory_text(by_id[mid]) for _, mid, _, _ in DUPS], query=False)
    cand = emb([f"{t}: {d}\n{b}" for _, _, (t, d, b), _ in DUPS], query=False)
    cos = (live * cand).sum(axis=1)
    truth = [d for *_, d in DUPS]
    out = []
    for cut in DUP_COS:
        tp = sum(c >= cut and t for c, t in zip(cos, truth))
        fp = sum(c >= cut and not t for c, t in zip(cos, truth))
        fn = sum(c < cut and t for c, t in zip(cos, truth))
        out.append({"dup_cos": cut, "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                    "recall": round(tp / (tp + fn), 3) if tp + fn else None})
    return out, [round(float(c), 3) for c in cos]


def _ok(s: dict, base: dict) -> bool:
    """The switch-on rule's quality parts (memory-architecture-v2 §9): +0.15 on reworded and Hinglish together, and
    no drop on messages that share words. Latency and the safety rows are checked elsewhere (evals.memory)."""
    return (s["target_recall"] - base["target_recall"] >= 0.15
            and s["by_category"]["words"]["recall"] >= base["by_category"]["words"]["recall"])


def _choose(rows: list[tuple[float, dict]], base: dict) -> tuple[float, dict, bool]:
    """Among floors that pass, the least off-topic noise, then the best target recall."""
    passing = [r for r in rows if _ok(r[1], base)]
    f, s = min(passing or rows, key=lambda r: (r[1]["by_category"]["offtopic"]["pulled"], -r[1]["target_recall"]))
    return f, s, bool(passing)


def heldout(picks_by_floor: dict[float, dict[int, list[str]]], base_picks: dict[int, list[str]]) -> dict:
    """Two folds (even and odd probes): the floor is chosen on one half and scored on the other; the two scored halves
    are then pooled. Recall here is not tuned on the messages it is scored on."""
    halves = [{i for i in range(len(PROBES)) if i % 2 == f} for f in (0, 1)]
    pooled: dict[int, list[str]] = {}
    floors = []
    for train, test in ((halves[0], halves[1]), (halves[1], halves[0])):
        tb = score(base_picks, train)
        tb = {"by_category": tb, "target_recall": target_recall(tb)}
        rows = []
        for fl, pk in picks_by_floor.items():
            s = score(pk, train)
            rows.append((fl, {"by_category": s, "target_recall": target_recall(s)}))
        fl, _, _ = _choose(rows, tb)
        floors.append(fl)
        pooled.update({i: picks_by_floor[fl][i] for i in test})
    s = score(pooled)
    return {"floors": floors, **with_all(s)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--door", action="store_true", help="embed through the app's model door (the production model)")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    conn = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)
    words = {cfg: word_ranks(conn, cfg) for cfg in ("simple", "english")}
    res: dict = {"probes": len(PROBES), "personas": len(PERSONAS), "k": K, "methods": {}, "models": {}}
    word_picks = {}
    for cfg, ranks in words.items():
        name = "words" if cfg == "simple" else "words_english"  # 'simple' was today's; 'english' adds stemming
        word_picks[name] = {i: pick(ranks[(p, i)], {}, "words", 0) for i, (p, *_) in enumerate(PROBES)}
        s = score(word_picks[name])
        res["methods"][name] = with_all(s)
    base = res["methods"]["words"]
    names = ["door"] if a.door else [m for m in a.models.split(",") if m]
    for name in names:
        try:
            if name == "door":
                emb, key = door_embedder()
                name = f"door:{key}"
            else:
                emb = embedder(name)
        except Exception as e:  # noqa: BLE001
            res["models"][name] = {"error": f"{type(e).__name__}: {e}"}
            print(f"skip {name}: {e}")
            continue
        mvec = {m[0]: v for ms in PERSONAS.values() for m, v in zip(ms, emb([memory_text(m) for m in ms], False))}
        t0 = time.perf_counter()
        qvec = emb([msg for _, _, msg, _ in PROBES], True)
        per_q_ms = (time.perf_counter() - t0) * 1000 / len(PROBES)
        cos = {i: {m[0]: float(mvec[m[0]] @ qvec[i]) for m in PERSONAS[p]} for i, (p, *_) in enumerate(PROBES)}
        sweep = []
        picks_by: dict[str, dict[float, dict[int, list[str]]]] = {}
        for floor in FLOORS:
            row = {"floor": floor}
            for meth, wr in (("vectors", None), ("hybrid", words["simple"]), ("hybrid_english", words["english"])):
                picks = {i: pick((wr or {}).get((p, i), {}), cos[i], meth.split("_")[0], floor)
                         for i, (p, *_) in enumerate(PROBES)}
                picks_by.setdefault(meth, {})[floor] = picks
                s = score(picks)
                row[meth] = with_all(s)
            sweep.append(row)

        best = {}
        for meth in ("vectors", "hybrid", "hybrid_english"):
            fl, s, passed = _choose([(r["floor"], r[meth]) for r in sweep], base)
            best[meth] = {"floor": fl, "passes_rule": passed, **s,
                          "heldout": heldout(picks_by[meth], word_picks["words"]),
                          "hindi_probes": hindi_probe_rows(picks_by[meth][fl])}
        dups, dup_cos = dup_sweep(emb)
        res["models"][name] = {"query_embed_ms": round(per_q_ms, 1), "best": best, "sweep": sweep,
                               "dups": dups, "dup_cosines": dup_cos}
        print(f"{name}: " + ", ".join(f"{m} floor {b['floor']} target {b['target_recall']} "
                                      f"(held-out {b['heldout']['target_recall']}) "
                                      f"with hindi {b['target_recall_all']} (held-out {b['heldout']['target_recall_all']}) "
                                      f"words {b['by_category']['words']['recall']} "
                                      f"offtopic pulled {b['by_category']['offtopic']['pulled']} "
                                      f"pass {b['passes_rule']}" for m, b in best.items()))
        for m, b in best.items():
            print(hindi_line(f"{name} {m}", b["by_category"]))
            print(f"{name} {m}: hindi held-out recall {b['heldout']['by_category'].get('hindi', {}).get('recall', 'n/a')}")
            for h in b["hindi_probes"]:
                print(f"  {m} probe {h['probe']} {h['script']} {'hit' if h['hit'] else 'MISS'} gold {h['gold']} got {h['got']}")
        print(f"{name}: duplicate cut {SHIPPED_DUP_COS} (the deployed one) is in the sweep: "
              + json.dumps([d for d in dups if d["dup_cos"] == SHIPPED_DUP_COS]))
        print(f"{name}: dup cosines (8 dup, then 8 not) {dup_cos}")
    for m, s in res["methods"].items():
        print(hindi_line(m, s["by_category"]))
        print(f"{m}: target {s['target_recall']} with hindi {s['target_recall_all']} " + json.dumps(s["by_category"]))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
