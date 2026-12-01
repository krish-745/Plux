"""Draw the R-047 reviewer sample from the exact packaged bank."""

import argparse
import csv
import json
from collections import defaultdict
from math import ceil
from pathlib import Path
from random import Random

from kg import release
from kg.audit.sample import allocate

FIELDS = ("bank_sha", "graph", "department", "format", "source", "question_id", "trust",
          "wrong_key", "ambiguous", "missing_context", "reviewer", "notes")


def draw():
    version, manifest_path = release.latest()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    graphs = sorted(p.name for p in release.SEED.iterdir() if p.is_dir())
    bank_sha = release.bank_sha(graphs)
    if bank_sha != manifest["bank_sha"]:
        raise ValueError("Packaged bank differs from its release manifest")

    groups = defaultdict(list)
    for graph in graphs:
        documents = {row["sha256"]: row for row in release.read(graph, "documents")}
        sources = {
            row["question_id"]: documents.get(row["sha256"], {})
            for row in release.read(graph, "kg_question_sources")
        }
        for item, _, _, _, trust in release.judge(graph):
            department = sources.get(item["id"], {}).get("department") or graph
            key = (department, item["format"])
            groups[key].append({
                "bank_sha": bank_sha, "graph": graph, "department": department, "format": item["format"],
                "source": item["source"], "question_id": item["id"], "trust": trust,
            })

    population = sum(map(len, groups.values()))
    counts = allocate(groups, target=ceil(population / 10))
    rng = Random(version)
    rows = [row for key in sorted(groups) for row in rng.sample(groups[key], counts[key])]
    return population, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    population, rows = draw()
    with args.out.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Drew {len(rows):,} of {population:,} questions. Reviewer fields are blank.")


if __name__ == "__main__":
    main()
