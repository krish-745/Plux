"""Build and check three unshipped original-only GATE practice forms."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re
from unittest.mock import patch

from bank.mocks import gate
from kg.gates.g1_shape import FIGURE, IMAGE, TABLE, check
from kg.release import OUT, judge, read
from scripts.check_deep_goal_mocks import gate_report
from .candidate import generate

ROOT = Path(__file__).resolve().parents[2]
INTEGER = re.compile(r"-?[0-9]+")
KEYPAD_NUMBER = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")

# These TCP questions omit the segment count their answer keys assume.
REVIEW_EXCLUSIONS = {"g_cs_core2_0040", "g_cs_core2_0046", "g_cs_core2_0047", "g_cs_core2_0048"}


def normalize(text):
    return " ".join(text.split()).casefold()


def output_path(path):
    resolved = path.resolve()
    if resolved.is_relative_to(ROOT) or any((parent / ".git").exists() for parent in resolved.parents):
        raise ValueError("Choose an output directory outside the repository.")
    if resolved.exists():
        raise ValueError("Choose a new output directory so existing files are preserved.")
    return resolved


def build_drafts():
    # Keep the reviewed draft pool fixed while rechecking its items against current release gates.
    draft_pool = json.loads((OUT / "bank_v34.json").read_text(encoding="utf-8"))["bands"]
    release = {row[0]["id"]: row for row in judge("cs")}
    questions = {q["id"]: q for q in read("cs", "kg_questions")}
    answers = {a["question_id"]: a for a in read("cs", "kg_answers")}
    disputes = set(read("cs", "keys_disputed", ROOT / "kg"))
    paper_sources = {r["question_id"] for r in read("cs", "kg_question_sources")}
    paper_texts = {normalize(q["question_text"]) for q in questions.values() if q.get("source") == "pyq"}

    def eligible(item):
        item_id = item["id"]
        if item_id not in draft_pool or item_id not in release or item_id in REVIEW_EXCLUSIONS:
            return False
        q, errors, code_key, agreed, tier = release[item_id]
        text = q["question_text"] + "\n" + questions.get(q.get("stem_id"), {}).get("question_text", "")
        return (
            tier == "machine-checked" and not errors and q["source"] == "generated" and (code_key or agreed)
            and item_id not in disputes and item_id not in paper_sources and q.get("stem_id") not in paper_sources
            and normalize(q["question_text"]) not in paper_texts
            and not (FIGURE.search(text) or IMAGE.search(text) or TABLE.search(text))
            and (item["format"] != "numeric" or bool(INTEGER.fullmatch(str(answers[item_id]["answer"]))))
        )

    technical = {bucket: [item for item in items if eligible(item)]
                 for bucket, items in gate._load_technical_pool().items()}
    ga = {bucket: [item for item in items if eligible(item)] for bucket, items in gate._load_ga_pool().items()}
    proposals = {row["id"]: row for row in generate()}
    for item_id, row in proposals.items():
        if item_id in release or check({**row, "kind": "question"}, row):
            raise ValueError(f"Draft item failed G1 or duplicates a release ID: {item_id}")
        marks = row["proposal_marks"]
        technical[("Digital Logic", marks)].append({
            "id": item_id, "section": "Digital Logic", "format": row["format"], "marks": marks, "negative": 0,
        })

    # Move one one-mark math slot to Compiler Design and retain all other quotas.
    quotas = [quota | {"Engineering Mathematics": (3, 5), "Compiler Design": (1, 0)}
              for quota in gate.FORM_QUOTAS]
    technical_needs = Counter()
    for quota in quotas:
        for section, pair in quota.items():
            for marks, count in enumerate(pair, 1):
                technical_needs[(section, marks)] += count
    ga_needs = {(family, marks): count * len(quotas) for family, pair in gate.GA_QUOTAS.items()
                for marks, count in enumerate(pair, 1)}
    for pool, needs in ((technical, technical_needs), (ga, ga_needs)):
        for bucket, required in needs.items():
            available = len(pool.get(bucket, []))
            if available < required:
                raise ValueError(f"Insufficient eligible items for {bucket}: {available}/{required}")

    with (
        patch.object(gate, "FORM_QUOTAS", quotas),
        patch.object(gate, "_load_technical_pool", return_value=technical),
        patch.object(gate, "_load_ga_pool", return_value=ga),
    ):
        forms = gate.build_forms()

    seen_ids, seen_text = set(), set()
    for form in forms:
        ga_items, tech_items = [section["items"] for section in form["sections"]]
        items = ga_items + tech_items
        report = gate_report(form, release, disputes)
        found_proposals = {item["id"] for item in tech_items if item["id"] in proposals}
        if (
            not report["format"]["pass"] or len(found_proposals) != 3
            or set(report["items"]["missing_from_cse_release"]) != found_proposals
            or sum(item["format"] == "msq" for item in tech_items) != 1
            or Counter(item["marks"] for item in ga_items) != {1: 5, 2: 5}
            or Counter(item["marks"] for item in tech_items) != {1: 25, 2: 30}
            or sum(item["section"] == "Compiler Design" for item in tech_items) != 1
        ):
            raise ValueError(f"Draft form did not match the checked blueprint: {form['name']}")

        for item in items:
            item_id = item["id"]
            if item_id in proposals:
                q, a = {**proposals[item_id], "kind": "question"}, proposals[item_id]
            else:
                q, a = questions[item_id], answers[item_id]
                if not eligible(item):
                    raise ValueError(f"Draft drew an ineligible release item: {item_id}")
            expected_penalty = Fraction(item["marks"], 3) if item["format"] == "mcq" else 0
            text = normalize(q["question_text"])
            if (
                item_id in seen_ids or text in seen_text or item["format"] != q["format"]
                or check(q, a, questions.get(q.get("stem_id")))
                or abs(item["negative"] - expected_penalty) > 0.00005
                or (item["format"] == "numeric" and not KEYPAD_NUMBER.fullmatch(str(a["answer"])))
            ):
                raise ValueError(f"Draft item failed shape, scoring, keypad or duplicate checks: {item_id}")
            seen_ids.add(item_id)
            seen_text.add(text)
        form["label"] = "unshipped original-only draft"
        form["gaps"] = []  # The builder's baked-in gap message describes the published baseline.
    if len(seen_ids) != 195 or not proposals.keys() <= seen_ids:
        raise ValueError("Drafts must include all nine proposals in 195 disjoint questions.")
    return forms


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="A new output directory outside this repository")
    args = parser.parse_args()
    try:
        destination = output_path(args.out)
        forms = build_drafts()
    except ValueError as error:
        parser.error(str(error))
    destination.mkdir(parents=True)
    for index, form in enumerate(forms, 1):
        path = destination / f"gate_form_{index}.json"
        path.write_text(json.dumps(form, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        print(f"{path}: {form['format_counts']}")
    item_bundle = {"status": "unshipped draft", "items": generate()}
    (destination / "draft_items.json").write_text(
        json.dumps(item_bundle, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8",
    )
    print("Verified 195 disjoint questions, including all nine draft items.")


if __name__ == "__main__":
    main()
