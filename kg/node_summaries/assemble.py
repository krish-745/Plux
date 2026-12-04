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
rows, nulls, unknown, seen = {}, [], [], set()
for sh in sorted(glob.glob(os.path.join(summaries, "S*.jsonl"))):
    name = os.path.basename(sh)
    with open(os.path.join(shards, name), encoding="utf-8") as f:
        inputs = [json.loads(line) for line in f if line.strip()]
    with open(sh, encoding="utf-8") as f:
        proposals = [json.loads(line) for line in f if line.strip()]
    if len(inputs) != len(proposals):
        raise SystemExit(f"{name}: expected {len(inputs)} rows, found {len(proposals)}")
    for i, (source, r) in enumerate(zip(inputs, proposals), 1):
        where = f"{name}:{i}"
        if set(r) != {"id", "graph", "summary", "from_note_ids"}:
            raise SystemExit(f"{where}: unexpected summary fields")
        if (r["id"], r["graph"]) != (source["id"], source["graph"]):
            raise SystemExit(f"{where}: ID or graph does not match its input shard")
        if r["id"] in seen:
            raise SystemExit(f"{where}: duplicate ID {r['id']}")
        seen.add(r["id"])
        if not isinstance(r["from_note_ids"], list) or not set(r["from_note_ids"]) <= set(source.get("note_ids", [])):
            raise SystemExit(f"{where}: invalid source note IDs")
        summary = r["summary"]
        if summary is None:
            nulls.append(r["id"])
            continue
        if not isinstance(summary, str) or not 12 <= len(summary.split()) <= 28:
            raise SystemExit(f"{where}: expected a summary of 12 to 28 words")
        if r["id"] not in graph_of:
            unknown.append(r["id"])
            continue
        rows[r["id"]] = {"id": r["id"], "graph": graph_of[r["id"]], "summary": summary,
                         "from_note_ids": r["from_note_ids"]}
if not seen:
    raise SystemExit("no summary shards to assemble")
with open(out, "w", encoding="utf-8", newline="\n") as f:
    for i in sorted(rows):
        f.write(json.dumps(rows[i], ensure_ascii=False) + "\n")
print(f"written {len(rows)}, null {len(nulls)}, not in seed {len(unknown)}")
