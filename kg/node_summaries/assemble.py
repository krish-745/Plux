"""Assemble proposed node summaries into one id-keyed file.

usage: python assemble.py <shards_dir> <summaries_dir> <seed_kg_dir> <out.jsonl>

Each shard row says which graph a skill was written for. Postgres owns the real graph of a node, so the graph is
taken from <seed_kg_dir>/*/kg_nodes.json (the shipping seed) and rows are written as-is otherwise. A null summary is
dropped: migration 022 stores text only, and a node with no row shows no summary. Never derive text here.
"""
import glob
import json
import os
import sys

shards, summaries, seed, out = sys.argv[1:5]
graph_of = {}
for p in glob.glob(os.path.join(seed, "*", "kg_nodes.json")):
    for n in json.load(open(p, encoding="utf-8")):
        graph_of[n["id"]] = n["graph"]
rows, nulls, unknown = {}, [], []
for sh in sorted(glob.glob(os.path.join(summaries, "S*.jsonl"))):
    for line in open(sh, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if r["summary"] is None:
            nulls.append(r["id"])
        elif r["id"] not in graph_of:
            unknown.append(r["id"])
        elif r["id"] in rows:
            raise SystemExit(f"duplicate id {r['id']}")
        else:
            rows[r["id"]] = {"id": r["id"], "graph": graph_of[r["id"]], "summary": r["summary"],
                             "from_note_ids": r["from_note_ids"]}
with open(out, "w", encoding="utf-8", newline="\n") as f:
    for i in sorted(rows):
        f.write(json.dumps(rows[i], ensure_ascii=False) + "\n")
print(f"written {len(rows)}, null {len(nulls)}, not in seed {len(unknown)}")
