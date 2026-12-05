"""Measure teaching-link coverage and prepare a local, blinded judge sample."""

import argparse
from collections import Counter, defaultdict, deque
import hashlib
import json
from pathlib import Path

from kg import release

PROVENANCES = ("internal", "external_by_skill", "external_by_search")


def jsonl(path):
    if path.exists():
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    return []


def json_rows(path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def best_teach(rows):
    best = {}
    for row in sorted((row for row in rows if row["role"] == "teach" and row["review_state"] in {"auto", "approved"}),
                      key=lambda row: (PROVENANCES.index(row["provenance"]), -row["confidence"], row["source_id"])):
        best.setdefault(row["item_id"], row)
    return best


def evaluate(items, rows):
    primary = best_teach(rows)
    coverage = defaultdict(Counter)
    missing = []
    for item_id, graph, source in sorted(items):
        counts = coverage[graph, source]
        counts["items"] += 1
        row = primary.get(item_id)
        counts[row["provenance"] if row else "exception"] += 1
        if row is None:
            missing.append({"item_id": item_id, "graph": graph, "item_source": source})
    measured = []
    for (graph, source), counts in sorted(coverage.items()):
        total = counts["items"]
        linked = total - counts["exception"]
        measured.append({"graph": graph, "item_source": source, "items": total, "linked": linked,
                         "share": linked / total, **{key: counts[key] for key in (*PROVENANCES, "exception")}})
    return measured, missing


def sample(items, rows, size=50):
    """Round-robin across graph/source/provenance strata and sample each by stable hash."""
    primary = best_teach(rows)
    strata = defaultdict(list)
    for item_id, graph, source in items:
        if row := primary.get(item_id):
            strata[graph, source, row["provenance"]].append(row)
    order_key = lambda row: hashlib.sha256(("t216.v1:" + row["item_id"]).encode()).digest()
    queues = deque(deque(sorted(rows, key=order_key)) for _, rows in sorted(strata.items()))
    picked = []
    while queues and len(picked) < size:
        queue = queues.popleft()
        row = queue.popleft()
        picked.append({key: row[key] for key in ("item_id", "item_source", "graph", "source_id", "source_kind",
                                                "provenance", "skill_ids", "passage_id", "page")})
        if queue:
            queues.append(queue)
    return picked


def score(picked, labels, minimum):
    """Labels are local JSONL with item_id, source_id and a boolean teaches."""
    expected = {(row["item_id"], row["source_id"]) for row in picked}
    judged = {}
    for row in labels:
        key = row["item_id"], row["source_id"]
        if key not in expected or key in judged or not isinstance(row.get("teaches"), bool):
            raise ValueError("unexpected, duplicate or nonboolean judge label")
        judged[key] = row["teaches"]
    agreed = sum(judged.values())
    share = agreed / len(judged) if judged else None
    return {"agreed": agreed, "judged": len(judged), "expected": len(expected), "share": share,
            "pass": bool(expected and judged.keys() == expected and share >= minimum)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, default=release.SEED)
    parser.add_argument("--coverage-out", type=Path)
    parser.add_argument("--exceptions-out", type=Path)
    parser.add_argument("--spot", type=Path, default=Path(__file__).with_name("teaching_links_spot.jsonl"))
    parser.add_argument("--baseline", action="store_true", help="measure explicit derived-from-note links only")
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--minimum", type=float)
    args = parser.parse_args()
    if args.labels:
        if args.minimum is None or not 0 <= args.minimum <= 1:
            parser.error("--labels requires the agreed --minimum between 0 and 1")
        result = score(jsonl(args.spot), jsonl(args.labels), args.minimum)
        print(json.dumps(result))
        return 0 if result["pass"] else 1

    from kg.teaching_links import Corpus

    corpus = Corpus(args.seed)
    items = list(corpus.served_items())
    rows = (corpus.direct_baseline() if args.baseline else
            [row for graph in corpus.graphs for row in json_rows(args.seed / graph / "teaching_sources.json")])
    coverage, missing = evaluate(items, rows)
    if args.coverage_out:
        write_jsonl(args.coverage_out, coverage)
    if args.exceptions_out:
        write_jsonl(args.exceptions_out, (dict(row, reason="no_eligible_teaching_source") for row in missing))
    write_jsonl(args.spot, sample(items, rows))
    print(json.dumps({"items": len(items), "exceptions": len(missing), "strata": len(coverage)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
