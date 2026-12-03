"""Seeded G-EDGE and G-TAG reviewer sheets and fail-closed tallies."""

import csv
import math
import random
from collections import Counter, defaultdict


SEED = 123
REVIEW_FIELDS = ("label", "label_b", "note")
EDGE_FIELDS = ("release_sha", "programme", "from_skill", "to_skill")
TAG_FIELDS = ("release_sha", "programme", "graph", "question_id", "tags", "stratum")


def edge_sample(graphs, commit, seed=SEED):
    rows = []
    for programme, graph in sorted(graphs.items()):
        direct = sorted({(edge["from"], edge["to"]) for edge in graph["edges"] if edge["type"] == "requires"})
        for src, dst in random.Random(f"{seed}:edge:{programme}").sample(direct, min(50, len(direct))):
            rows.append(dict(release_sha=commit, programme=programme, from_skill=src, to_skill=dst))
    return rows


def tag_sample(graphs, bank, quarantined, commit, seed=SEED):
    programmes = defaultdict(set)
    for programme, graph in graphs.items():
        for course in graph["courses"]:
            programmes[course["course_id"]].add(programme)
    candidates = defaultdict(lambda: defaultdict(list))
    for graph, tables in sorted(bank.items()):
        skills = {row["id"]: row.get("course_id") for row in tables["kg_skills"]}
        documents = {row["sha256"]: row.get("course_code") for row in tables["documents"]}
        courses = defaultdict(set)
        for row in tables["kg_question_sources"]:
            courses[row["question_id"]].add(documents.get(row["sha256"]))
        tags = defaultdict(set)
        for row in tables["kg_edges"]:
            if row["type"] == "tests":
                tags[row["src"]].add((row["dst"], row["w"]))
        for question in sorted(tables["kg_questions"], key=lambda row: row["id"]):
            item = question["id"]
            if question["kind"] != "question" or question["source"] not in {"pyq", "derived"}:
                continue
            if item in quarantined or not tags[item]:
                continue
            stratum = "multi" if len(tags[item]) > 1 else "single"
            item_courses = courses[item] or {skills.get(skill) for skill, _ in tags[item]}
            eligible = set().union(*(programmes[course] for course in item_courses))
            for programme in sorted(eligible):
                candidates[stratum][programme].append(dict(
                    release_sha=commit, programme=programme, graph=graph, question_id=item,
                    tags=" / ".join(f"{skill} ({weight})" for skill, weight in sorted(tags[item])),
                    stratum=stratum,
                ))
    sampled = []
    selected = set()
    for stratum in ("multi", "single"):
        limit = len(sampled) + 10
        pools = sorted(candidates[stratum].items())
        rng = random.Random(f"{seed}:tag:{stratum}")
        rng.shuffle(pools)
        for _, pool in pools:
            rng.shuffle(pool)
        while pools and len(sampled) < limit:
            for _, pool in pools:
                while pool and pool[-1]["question_id"] in selected:
                    pool.pop()
                if pool:
                    row = pool.pop()
                    selected.add(row["question_id"])
                    sampled.append(row)
                    if len(sampled) == limit:
                        break
            pools = [(programme, pool) for programme, pool in pools if pool]
    return sampled


def read_or_create_sheet(path, rows, fields):
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as stream:
            existing = list(csv.DictReader(stream))
        expected = {tuple(row[field] for field in fields) for row in rows}
        actual = {tuple(row.get(field) for field in fields) for row in existing}
        if actual != expected or len(existing) != len(rows):
            raise ValueError(f"{path.name} differs from the pinned sample; use a fresh output directory")
        return existing
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, (*fields, *REVIEW_FIELDS), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


def wilson(positive, total):
    if not total:
        return None
    share = positive / total
    z = 1.959963984540054
    scale = 1 + z * z / total
    middle = (share + z * z / (2 * total)) / scale
    margin = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total)) / scale
    return [round(max(0, middle - margin), 6), round(min(1, middle + margin), 6)]


def tally(rows, target, bar):
    labels = [((row.get("label") or "").strip().lower(), (row.get("label_b") or "").strip().lower())
              for row in rows]
    for first, second in labels:
        if {first, second} - {"y", "n", "", "unsure"}:
            raise ValueError("Review labels must be y, n, unsure, or blank")
    yes = sum(first == "y" for first, _ in labels)
    assessed = sum(first in {"y", "n"} for first, _ in labels)
    pairs = Counter((first, second) for first, second in labels if {first, second} <= {"y", "n"})
    paired = sum(pairs.values())
    kappa = None
    if paired:
        agree = pairs["y", "y"] + pairs["n", "n"]
        expected = sum(sum(pairs[label, b] for b in ("y", "n")) * sum(pairs[a, label] for a in ("y", "n"))
                       for label in ("y", "n"))
        if expected != paired * paired:
            kappa = round((agree * paired - expected) / (paired * paired - expected), 6)
    status = "BLOCKED" if assessed != target else "PASS" if yes >= bar else "FAIL"
    detail = "sample frame below target" if len(rows) < target else "awaiting human labels" if status == "BLOCKED" else "human sample assessed"
    return dict(status=status, detail=detail, target=target, sampled=len(rows), bar=bar, assessed=assessed,
                sensible=yes, wilson95=wilson(yes, assessed), paired=paired, kappa=kappa,
                abstentions=sum(first == "unsure" for first, _ in labels),
                second_abstentions=sum(second == "unsure" for _, second in labels),
                confusion={f"{a}/{b}": pairs[a, b] for a in ("y", "n") for b in ("y", "n")})
