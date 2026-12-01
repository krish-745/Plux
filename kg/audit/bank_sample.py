"""Draw the R-047 reviewer sample from the exact packaged bank."""

import argparse
import csv
import json
import os
from collections import Counter, defaultdict
from math import ceil
from pathlib import Path
from random import Random

from kg import release
from kg.audit.sample import allocate

IDENTITY = ("bank_sha", "graph", "department", "format", "source", "question_id", "trust")
LABELS = ("wrong_key", "ambiguous", "missing_context")
FIELDS = (*IDENTITY, *LABELS, "reviewer", "notes")
VERDICTS = ("yes", "no", "unsure", "")
LIVE_TRUST = {"machine-checked", "person-checked", "calibrated"}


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


def counts(rows):
    result = {}
    for label in LABELS:
        votes = Counter(row[label] for row in rows)
        assessed = votes["yes"] + votes["no"]
        result[label] = {
            "yes": votes["yes"], "no": votes["no"], "unsure": votes["unsure"], "unlabelled": votes[""],
            "rate": votes["yes"] / assessed if assessed else None,
        }
    return result


def score(population, expected, submitted):
    sample = {row["question_id"]: row for row in expected}
    if not sample:
        raise ValueError("There are no questions in the release sample")
    if len(submitted) != len(sample) or {row["question_id"] for row in submitted} != sample.keys():
        raise ValueError("Reviewed rows do not match the exact release sample")
    groups = defaultdict(list)
    for row in submitted:
        pinned = sample[row["question_id"]]
        if any(row[field] != pinned[field] for field in IDENTITY):
            raise ValueError(f"{row['question_id']}: sample identity fields changed")
        if any(row[label] not in VERDICTS for label in LABELS):
            raise ValueError(f"{row['question_id']}: use yes, no, unsure or blank for each verdict")
        if any(row[label] for label in LABELS) and not row["reviewer"].strip():
            raise ValueError(f"{row['question_id']}: a verdict requires a reviewer ID")
        groups[row["department"], row["format"]].append(row)

    totals = counts(submitted)
    live = [row for row in submitted if row["trust"] in LIVE_TRUST]
    live_keys = counts(live)["wrong_key"]
    complete = all(not (vote["unsure"] or vote["unlabelled"]) for vote in totals.values())
    wrong = live_keys["yes"]
    status = "incomplete"
    if live and 100 * wrong > 3 * len(live):
        status = "fail"
    elif live and complete:
        status = "pass"
    return {
        "bank_sha": expected[0]["bank_sha"],
        "population": population, "sample": len(submitted), "status": status,
        "totals": totals, "live_sample": len(live), "live_wrong_key": live_keys,
        "strata": [
            {"department": department, "format": fmt, "sample": len(rows), **counts(rows)}
            for (department, fmt), rows in sorted(groups.items())
        ],
    }


def read_reviews(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Review columns do not match the release sample")
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError("Review sheet contains a malformed row")
    return rows


def review_packets(rows):
    """Resolve the exact prompts, keys and source locators for local reviewers."""
    by_graph = defaultdict(list)
    for row in rows:
        by_graph[row["graph"]].append(row)
    for graph, sample in sorted(by_graph.items()):
        questions = {row["id"]: row for row in release.read(graph, "kg_questions")}
        answers = {row["question_id"]: row for row in release.read(graph, "kg_answers")}
        locators = {row["question_id"]: row for row in release.read(graph, "kg_question_sources")}
        for row in sample:
            question_id = row["question_id"]
            question = questions[question_id]
            answer = answers.get(question_id, {})
            locator = locators.get(question_id, {})
            yield {
                **{field: row[field] for field in IDENTITY},
                "question": question["question_text"],
                "stem": questions.get(question["stem_id"], {}).get("question_text"),
                "options": answer.get("options"), "answer": answer.get("answer"),
                "solution": answer.get("solution"),
                "locator": {key: locator[key] for key in ("sha256", "exam", "year", "number") if key in locator},
            }



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reviews", type=Path, help="score this completed or in-progress sample")
    mode.add_argument("--review-packet", action="store_true", help="export questions and keys for local reviewers")
    args = parser.parse_args()
    population, rows = draw()
    if args.reviews:
        try:
            result = score(population, rows, read_reviews(args.reviews))
        except ValueError as error:
            parser.error(str(error))
        with args.out.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
        print(f"R-047 {result['status']} on {len(rows):,} sampled questions.")
        return int(result["status"] != "pass")

    if args.review_packet:
        packets = list(review_packets(rows))
        fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            for packet in packets:
                stream.write(json.dumps(packet, ensure_ascii=False) + "\n")
        print(f"Exported {len(packets):,} question packets for local review.")
        return 0

    with args.out.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Drew {len(rows):,} of {population:,} questions. Reviewer fields are blank.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
