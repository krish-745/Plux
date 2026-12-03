"""Audit the 50 checked KB queries against the shipped seed and optionally replay the covered rows."""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

from evals.kb_gold import GOLD
from evals.retrieval_port.run import ROOT

SEED = ROOT / "seed_data" / "kg"


def audit(gold: Path = GOLD, seed: Path = SEED) -> tuple[list[dict], list[dict]]:
    """Return source-line coverage for every row and bake-off inputs for rows with checked truth."""
    notes_by_sha = defaultdict(list)
    courses = set()
    question_sources = set()
    for folder in sorted(seed.iterdir()):
        if not (folder / "kg_notes.json").is_file():
            continue

        def table(name):
            return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))

        covers = defaultdict(set)
        for edge in table("kg_edges"):
            if edge["type"] == "covers":
                covers[edge["src"]].add(edge["dst"])
        for note in table("kg_notes"):
            notes_by_sha[note["sha256"]].append((folder.name, note, covers[note["id"]]))
        courses.update(r["course_code"] for r in table("kg_courses"))
        question_sources.update(r["sha256"] for r in table("kg_question_sources"))

    coverage, replay = [], []
    for line, raw in enumerate(gold.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        e, kind = row["expect"], row["kind"]
        result = {"line": line, "kind": kind}
        coverage.append(result)
        if kind == "course_fact":
            result["status"] = "course_fact_scorer" if e["course_code"] in courses else "course_alias_required"
        elif kind == "pyq_topic":
            result["status"] = "pyq_page_mapping_required" if e["sha256"] in question_sources else "pyq_source_absent"
        elif kind in {"rule", "rule_unanswerable", "summarise_module"}:
            result["status"] = f"{kind}_scorer_required"
        elif kind in {"topic", "multi_page"}:
            targets = ([(e["sha256"], {e["page"], *e.get("alt_pages", [])})] if kind == "topic" else
                       [(sha, {page}) for sha, page in e["pages"]])
            groups = [[(graph, note, skills) for graph, note, skills in notes_by_sha[sha]
                       if skills and pages.intersection(note["pages"] or [])] for sha, pages in targets]
            covered = sum(bool(group) for group in groups)
            result["covered_targets"] = covered
            result["targets"] = len(targets)
            if not targets or covered != len(targets):
                result["status"] = "partial_page_coverage" if covered else "no_covered_page"
                continue
            matches = [match for group in groups for match in group]
            graphs = {graph for graph, _, _ in matches}
            if row.get("review") != "checked" or len(graphs) != 1:
                result["status"] = "review_required"
                continue
            graph = next(iter(graphs))
            result.update(status="ready", graph=graph)
            replay.append({"id": str(line), "graph": graph, "query": row["query"],
                           "items": sorted({note["id"] for _, note, _ in matches}),
                           "skills": sorted({skill for _, _, skills in matches for skill in skills}),
                           "pages": sorted(targets[0][1]) if kind == "topic" else []})
        else:
            raise ValueError(f"line {line}: unknown gold kind")
    return coverage, replay


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="score the ready rows against the seeded database")
    args = parser.parse_args()
    coverage, ready = audit()
    report = {"rows": coverage, "total": len(coverage), "coverage": dict(Counter(r["status"] for r in coverage))}
    if args.replay and ready:
        from evals.retrieval_port.check_gold import _anonymity, _real_code, private_terms

        if os.environ.get("LLM_FAKE") == "1":
            os.environ["EMBEDDING_MODEL"] = ""
        from kb import db, retrieve, vectors
        from kb.eval import embed_bakeoff

        model = vectors.model_key()
        if model:
            terms, code = private_terms(), _real_code()
            if any(_anonymity(row["query"], terms, code) for row in ready):
                parser.error("ready rows need an anonymity review before live replay")
            if model != "text-embedding-3-large@768":
                parser.error("live replay requires text-embedding-3-large at 768 dimensions")
        with db.connect(autocommit=True) as conn:
            db.use(conn)
            try:
                if model and any(retrieve.question_vector(row["query"]) is None for row in ready):
                    parser.error("missing 768-dimensional query vectors")
                report["replay"] = {"model": model or "words only", "scored": len(ready),
                                    **embed_bakeoff.score(ready, embed_bakeoff.descendants(conn), k=30)}
            finally:
                db.use(None)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
