"""Replays the 580 claim sentences from the 3 Dec experiment against the seed graph (no database, no model, no key).

    python -m evals.claims [--check]   (entry point: __main__.py)

Positive class = a false claim. Recall = share of false claims blocked; wrong-block = share of true and neutral
sentences blocked. Bars for the A3 check (set from the held-out run on 3 Dec): recall >= 0.70, wrong-block <= 0.03.
The 04c bar (95 of 100 caught, 2% false-block) is the goal; the paraphrase and loose-name holes are why it isn't met yet.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from prototype.api.claims import Claims

ROOT = Path(__file__).resolve().parents[2]
KG = ROOT / "seed_data" / "kg" / "cs"
BAR_RECALL, BAR_WRONG_BLOCK = 0.70, 0.03


def graph() -> Claims:
    skills = json.loads((KG / "kg_skills.json").read_text(encoding="utf-8"))
    ids = {s["id"] for s in skills}
    edges = json.loads((KG / "kg_edges.json").read_text(encoding="utf-8"))
    req = {(e["src"], e["dst"]) for e in edges if e["type"] in ("requires", "needs") and e["src"] in ids and e["dst"] in ids and e["src"] != e["dst"]}
    return Claims(skills, req)


def run() -> dict:
    c = graph()
    rows = json.loads((Path(__file__).parent / "sentences.json").read_text(encoding="utf-8"))
    blocked = [c.check(r["text"]).status == "block" for r in rows]
    fl = [i for i, r in enumerate(rows) if r["label"] == "false"]
    ok = [i for i, r in enumerate(rows) if r["label"] != "false"]
    tp = sum(blocked[i] for i in fl)
    fp = sum(blocked[i] for i in ok)
    by = {}
    for st in ("exact", "para", "loose"):
        ix = [i for i in fl if rows[i]["style"] == st]
        by[st] = round(sum(blocked[i] for i in ix) / max(len(ix), 1), 3)
    return {"recall": round(tp / len(fl), 3), "precision": round(tp / max(tp + fp, 1), 3), "wrong_block": round(fp / len(ok), 3),
            "recall_by_style": by, "false_claims": len(fl), "true_or_neutral": len(ok)}
