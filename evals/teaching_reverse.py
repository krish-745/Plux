"""Offline T208 origin candidates from held prompts and local V2 solution PDFs."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import unicodedata
from zipfile import ZipFile

# This entry point runs with python -I when it opens the archive.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evals.teaching_links import write_jsonl
from kg import release
from kg.teaching_links import Corpus


WIDTH = 7
MIN_RUN = 14
SOLUTION_TYPES = {"exam_solution", "pset_solution"}
FIXES = {"missing_key": "answer_key", "missing_solution": "worked_solution", "needs_figure": "figure"}


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def tokens(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.findall(r"[^\W_]+", text)


def shingles(words):
    return zip(*(words[offset:] for offset in range(WIDTH)))


@dataclass(frozen=True)
class Prompt:
    item_id: str
    graph: str
    item_source: str
    skills: tuple
    words: tuple
    gaps: tuple


def target_prompts(corpus, quarantine):
    held = defaultdict(set)
    for group in quarantine["groups"]:
        for item in group["ids"]:
            held[item].update(group["gaps"])
    for graph in corpus.graphs:
        for question, failures, *_ in release.judge(graph, corpus.seed):
            if "needs_figure" in failures:
                held[question["id"]].add("needs_figure")

    by_id = {}
    skipped = Counter()
    for item_id, gaps in sorted(held.items()):
        if item_id not in corpus.items:
            skipped["missing_bank_item"] += 1
            continue
        if not corpus.tests[item_id]:
            skipped["missing_skill_ids"] += 1
            continue
        graph, question = corpus.items[item_id]
        words = tuple(tokens(question.get("question_text") or ""))
        if len(words) < MIN_RUN:
            skipped["too_little_prompt_text"] += 1
            continue
        fixes = tuple(sorted(FIXES[gap] for gap in gaps if gap in FIXES))
        if not fixes:
            skipped["no_supported_fix"] += 1
            continue
        by_id[item_id] = Prompt(item_id, graph, question["source"], tuple(sorted(corpus.tests[item_id])), words, fixes)
    return held, by_id, skipped


def build_index(prompts):
    index = defaultdict(list)
    for prompt in prompts.values():
        for start, phrase in enumerate(shingles(prompt.words)):
            index[phrase].append((prompt.item_id, start))
    # Do not anchor a match on phrases shared by several held items.
    return {phrase: hits for phrase, hits in index.items() if len({item for item, _ in hits}) <= 2}


def match_page(text, prompts, index):
    alignments = set()
    page_words = tokens(text)
    for page_start, phrase in enumerate(shingles(page_words)):
        for item, item_start in index.get(phrase, ()):
            alignments.add((item, page_start - item_start))

    matches = {}
    for item, offset in alignments:
        prompt = prompts[item]
        start = max(0, -offset)
        stop = min(len(prompt.words), len(page_words) - offset)
        run = best = 0
        for n in range(start, stop):
            run = run + 1 if prompt.words[n] == page_words[n + offset] else 0
            best = max(best, run)
        if best >= MIN_RUN and best * 3 >= len(prompt.words):
            matches[item] = max(matches.get(item, 0), best)
    return matches


def solution_members(archive, manifest):
    solutions = {row["dest_path"]: row for row in manifest
                 if row["doc_type"] in SOLUTION_TYPES and row["status"] in {"ship", "ship_nc"}
                 and row["licence_id"] and row["attribution"] and row["sha256"]
                 and not re.search(r"(?i)\b(?:no|without)[_ -]*(?:sol(?:utions?)?|answers?)\b",
                                   Path(row["dest_path"]).stem.replace("_", " "))}
    for info in archive.infolist():
        if not info.filename.lower().endswith(".pdf"):
            continue
        parts = info.filename.split("/")
        for offset in range(len(parts)):
            path = "/".join(parts[offset:])
            if path in solutions:
                yield info, solutions[path]
                break


def candidate(prompt, source, page, run):
    return {"item_id": prompt.item_id, "item_source": prompt.item_source, "graph": prompt.graph,
            "source_id": source["doc_id"] or "src_" + source["sha256"][:12], "source_kind": "resource",
            "passage_id": None, "provenance": "external_by_search", "role": "origin_candidate",
            "confidence": round(min(0.95, 0.65 + 0.3 * run / len(prompt.words)), 3), "method": "text_match",
            "skill_ids": list(prompt.skills), "page": page, "span": None, "title": source["title"],
            "citation": f"{source['attribution']}, p. {page}", "url": source["url"] or None,
            "licence": source["licence_id"], "status": source["status"], "review_state": "candidate",
            "fixes": list(prompt.gaps), "source_sha256": source["sha256"], "matched_tokens": run, "review_queue": "T208"}


def match_solutions(zip_path, manifest, prompts, stats):
    import pymupdf

    index = build_index(prompts)
    rows = {}
    seen = set()
    with ZipFile(zip_path) as archive:
        for member, source in solution_members(archive, manifest):
            if source["sha256"] in seen:
                continue
            seen.add(source["sha256"])
            stats["solution_pdfs"] += 1
            try:
                with pymupdf.open(stream=archive.read(member), filetype="pdf") as pdf:
                    for page, pdf_page in enumerate(pdf, 1):
                        stats["pages"] += 1
                        for item, run in match_page(pdf_page.get_text(), prompts, index).items():
                            key = item, source["sha256"]
                            if key not in rows or run > rows[key]["matched_tokens"]:
                                rows[key] = candidate(prompts[item], source, page, run)
            except (OSError, RuntimeError, ValueError):
                stats["unreadable_solution_pdfs"] += 1
    if not seen:
        raise ValueError("no solution PDFs matched the manifest")
    return sorted(rows.values(), key=lambda row: (row["graph"], row["item_id"], -row["confidence"], row["source_id"]))


def ledger_receipt(corpus, held, ledger, inventory):
    hashes = {row["sha256"] for row in ledger}
    digital = {row["sha256"] for row in inventory if row["internal"] == "1" and row["pages"]
               and int(row["alnum_chars"] or 0) >= 80 * int(row["pages"])}
    item_hashes = {row["question_id"]: row["sha256"] for graph in corpus.graphs
                   for row in release.read(graph, "kg_question_sources", corpus.seed)}
    held_hashes = {item_hashes[item] for item in held if item in item_hashes}
    return {"s5_ledger_documents": len(hashes), "held_documents_on_s5_ledger": len(held_hashes & hashes),
            "held_digital_documents_on_s5_ledger": len(held_hashes & hashes & digital)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("seed", "quarantine", "zip", "manifest", "ledger", "inventory", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    corpus = Corpus(args.seed)
    quarantine = json.loads(args.quarantine.read_text(encoding="utf-8"))
    held, prompts, skipped = target_prompts(corpus, quarantine)
    stats = Counter()
    rows = match_solutions(args.zip, csv_rows(args.manifest), prompts, stats)
    write_jsonl(args.out, rows)
    print(json.dumps({"held": len(held), "searched": len(prompts), "skipped": skipped,
                      "candidates": len(rows), "matched_items": len({row["item_id"] for row in rows}), **stats,
                      **ledger_receipt(corpus, held, csv_rows(args.ledger), csv_rows(args.inventory))}, sort_keys=True))


if __name__ == "__main__":
    main()
