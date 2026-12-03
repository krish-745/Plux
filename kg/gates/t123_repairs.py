"""Build review-only T123 receipts from the packaged bank, metadata and gate history."""

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import date
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from evals import data_quality
from kg import release
from kg.gates.t123_score import goal_membership, inventory
from kg.gates.t123_solvers import SOLVERS, SOURCE_REQUIRED, SUPPORTING_QUESTIONS

# Use the same modules and policy objects as release.judge.
from g1_shape import FIGURE, IMAGE, PART, PYQ_CONTEXT_REVIEW, TABLE, TABLE_CONTENT, check, context_fingerprint
from keygates import prompt_fingerprint, same

HERE = Path(__file__).resolve().parent
V38_SHA = "bae3c3b80ea2ad81fe440ab52d39de9084ac2e89a45a727382e9a5fe1ffd009e"
PROPOSED = "proposed_normalization", "proposed_restoration", "proposed_year", "key_confirmed"
FILES = {
    "exam_year": "t123_exam_years.json",
    "objective_with_stored_key": "t123_objective_keys.json",
    "key_only": "t123_key_only.json",
    "missing_context": "t123_missing_context.json",
}
YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
ACADEMIC_YEAR = re.compile(r"\b(?:19|20)\d{2}\s*[-–/]\s*\d{2}(?!\d|[-–/]\d)")
NUMBER_TOKEN = re.compile(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
SCALAR = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|[+-]?\d+\s*/\s*\d+")
NUMERIC_EQUIVALENCE = re.compile(r"(?:\\frac\{(\d+)\}\{(\d+)\}|(\d+)\s*/\s*(\d+))\s*(?:=\s*|\(about\s+)(\d+\.\d+)\)?")
PART_REFERENCE = re.compile(r"\b(?:parts?|subparts?)\s*\([a-z0-9ivx]+\)|\b(?:above|previous|earlier)\s+(?:part|problem|question)\b", re.I)
FIGURE_CUE = re.compile(r"\bshown below\b", re.I)


def locator(graph, table, key):
    return {"path": f"seed_data/kg/{graph}/{table}.json", **key}


def metadata_evidence(graph, table, document, fields, prefix=None):
    path = prefix or locator(graph, table, {"sha256": document["sha256"]})
    evidence = []
    for field in fields:
        value = document.get(field)
        if value is None:
            continue
        text = str(value)
        if field == "as_of":
            try:
                text = str(date.fromisoformat(text).year)
            except ValueError:
                continue
        elif ACADEMIC_YEAR.search(text):
            continue  # A two-year session is not an event date.
        years = set(map(int, YEAR.findall(text)))
        for year in sorted(years):
            evidence.append({**path, "field": field, "value": value, "year": year})
    return evidence


def year_repairs(seed, items):
    docs = defaultdict(list)
    siblings = defaultdict(list)
    catalogs = defaultdict(list)
    for graph, data in seed.items():
        for doc in data["documents"]:
            docs[doc["sha256"]].append((graph, doc))
        for row in data["kg_question_sources"]:
            siblings[row["sha256"]].append((graph, row))
        path = HERE.parent / graph / "sources.json"
        if path.exists():
            for source in data_quality.read_json(path):
                if source["kind"] == "exam_paper":
                    catalogs[source["sha256"]].append((graph, source))
    dated_receipts = {
        name: data_quality.read_json(HERE / name)
        for name in ("pyq_source_metadata.json", "pyq_archive_exam_dates.json")
    }
    for item_id, item in items.items():
        source = item["source"]
        sha = source["sha256"]
        evidence = []
        for graph, doc in docs[sha]:
            if doc.get("doc_type") == "exam_paper":
                evidence.extend(metadata_evidence(graph, "documents", doc, ("exam_year", "title", "filename", "as_of")))
        for graph, doc in catalogs[sha]:
            path = {"path": f"kg/{graph}/sources.json", "sha256": sha}
            evidence.extend(metadata_evidence(graph, "sources", doc, ("label", "filename"), path))
        for graph, sibling in siblings[sha]:
            if sibling.get("year") and sibling["question_id"] != item_id:
                evidence.append({
                    **locator(graph, "kg_question_sources", {"question_id": sibling["question_id"], "sha256": sha}),
                    "field": "year", "value": sibling["year"], "year": int(sibling["year"]),
                })
        for name, rows in dated_receipts.items():
            if sha in rows:
                evidence.append({
                    "path": f"kg/gates/{name}", "sha256": sha, "field": "year", "value": rows[sha]["year"],
                    "year": rows[sha]["year"],
                })
        years = {row["year"] for row in evidence}
        row = {
            **source_location(item),
            "before": {"year": source.get("year")},
            "evidence": evidence,
        }
        if len(years) == 1:
            row.update(status="proposed_year", after={"year": years.pop()})
        else:
            row.update(
                status="needs_person",
                reason="conflicting_date_evidence" if years else "no_dated_metadata_for_source_sha",
            )
        yield item_id, row


def source_location(item):
    q = item["question"]
    s = item["source"]
    return {
        "graph": item["graph"], "source_sha256": s.get("sha256"), "source_question_number": s.get("number"),
        "seed_locator": locator(item["graph"], "kg_questions", {"id": q["id"]}),
    }


def objective_repairs(items, all_items):
    if items.keys() != (SOLVERS.keys() | SOURCE_REQUIRED.keys()):
        raise ValueError("Update objective solver inputs for this release's queue.")
    for item_id, item in items.items():
        question, answer, parent = item["question"], item["answer"], item["parent"]
        fmt, stored = question["format"], answer["answer"]
        row = {
            **source_location(item), "format": fmt, "stored": stored,
            "prompt_sha256": prompt_fingerprint(question, answer, parent),
        }
        if item_id in SUPPORTING_QUESTIONS:
            supporting = all_items[SUPPORTING_QUESTIONS[item_id]]
            if supporting["source"]["sha256"] != item["source"]["sha256"]:
                raise ValueError(f"{item_id}: supporting question is from a different source")
            row["supporting_seed_question"] = source_location(supporting)["seed_locator"]
        if item_id in SOURCE_REQUIRED:
            row.update(status="needs_person", reason=SOURCE_REQUIRED[item_id])
        else:
            solver = SOLVERS[item_id]
            result = solver()
            row.update(computed=result.value, method=result.method)
            if result.issue:
                row.update(status="needs_person", reason=result.issue)
            elif same(fmt, stored, result.value):
                row.update(status="key_confirmed")
            else:
                row.update(status="key_disputed", reason="Stored key differs from the computed result or is incomplete.")
        yield item_id, row


def structural_normalization(item):
    q, a = item["question"], item["answer"]
    value = a.get("answer")
    if value is None or not str(value).strip():
        return "missing_key", None
    if q["format"] == "msq":
        key = str(value).strip().upper()
        if re.fullmatch(r"[A-D]{2,4}", key) and len(set(key)) == len(key):
            if isinstance(a.get("options"), list) and len(a["options"]) == 4:
                return "compact_choice_labels", {"answer": ",".join(key)}
        if item_format := INLINE_MSQ.get(q["id"]):
            # Verify that all four labels exist, then carry the delimiter-only change.
            labels, expected, normalized = item_format
            options = re.findall(r"^\s*-\s*\(([a-z]+)\)\s+(.+?)\s*$", q["question_text"], re.M)
            if str(value) == expected and tuple(label for label, _ in options) == labels:
                return "inline_options_and_choice_delimiters", {
                    "answer": normalized, "options": [text for _, text in options],
                }
        return "unsupported_or_ambiguous_choice_key", None
    if q["format"] != "numeric":
        return "unsupported_choice_key", None
    text = str(value).strip().replace("−", "-")
    bare = text.removeprefix("$").removesuffix("$").strip() if text.startswith("$") and text.endswith("$") else text
    if SCALAR.fullmatch(bare):
        return "scalar_notation", {"answer": re.sub(r"\s+", "", bare)}
    if match := NUMERIC_EQUIVALENCE.fullmatch(bare):
        numerator, denominator = match.group(1, 2) if match[1] else match.group(3, 4)
        decimal = match[5]
        if int(denominator):
            exact = Fraction(int(numerator), int(denominator))
            if round(exact, len(decimal.split(".")[1])) == Fraction(decimal):
                return "exact_equivalent_scalar", {"answer": str(exact)}
    if q["id"] in NUMERIC_UNITS:
        unit = NUMERIC_UNITS[q["id"]]
        matched = re.fullmatch(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s+" + re.escape(unit)
                               + r"(?:\s+\([^()]+\)\.?)?", bare)
        if not matched:
            raise ValueError(f"{q['id']}: expected a single scalar in {unit}")
        return "scalar_in_preserved_prompt_unit", {"answer": matched[1]}
    if q["id"] in FORMAT_CHANGES:
        return FORMAT_CHANGES[q["id"]], {"format": "short"}
    tokens = NUMBER_TOKEN.findall(bare)
    if not tokens:
        return "no_numeric_scalar", None
    if len(tokens) > 1:
        return "multi_value_or_worked_key", None
    return "single_value_with_unresolved_unit_or_notation", None


# Inline labels are verbatim stored options. Keys only change representation.
INLINE_MSQ = {
    "q_csx11_mse_950b79_a2": (tuple("abcd"), "C and D", "C,D"),
    "q_csx11_mse_950b79_a4": (tuple("abcd"), "(b) and (c)", "B,C"),
    "q_csx26_mse2024_ed2f59_3_b": (
        ("i", "ii", "iii", "iv"), "Valid: (i) and (iii). Not valid: (ii) and (iv).", "A,C",
    ),
}

# The requested unit is explicit in the packaged prompt or its linked stem.
NUMERIC_UNITS = {
    "q_csx12_ese2025_354119_23_ii": "disk seeks",
    "q_csx12_ese_5ad988_4_d": "ms",
    "q_csx19_ese_fc7618_4": "MB",
    "q_csx20_other_3eb3fa_15": "bytes",
    "q_eex02_ese2025_784b41_1_ii": "W",
    "q_eex02_ese2025_784b41_1_iv": "s",
    "q_eex02_ese2025_784b41_1_viii": "W",
    "q_eex02_mse_66247f_1": "mA",
}

# These prompts explicitly request output in a representation the scalar gate
# cannot express. Preserve the complete key, as in pyq_repairs_v38.json.
FORMAT_CHANGES = {
    "q_csx03_mse2025_512892_6": "requires_sequence",
    "q_csx07_mse_bf2d6a_1_a": "requires_hexadecimal",
    "q_csx09_mse2013_d80f30_4": "requires_symbolic_expression",
    "q_csx09_mse2015_90551b_6_e": "requires_symbolic_expression",
    "q_csx16_mse_2758d1_2_i_b": "requires_quotient_and_remainder",
    "q_csx19_ese_fc7618_3": "requires_symbolic_expression",
    "q_csx20_mse2016_bfb8cc_1_d": "requires_symbolic_expression",
    "q_csx20_other_3eb3fa_10": "requires_key_and_ciphertext",
    "q_csx28_ese2025_81be9e_3": "requires_vector",
}

# The linked seed stem and child together provide all the input. The figure
# cue describes the requested output, so propose the existing G1 review shape.
CONTEXT_REVIEW = {
    "q_csx03_ese2014_024187_1e": "The figure is optional illustration of the student's BST-check explanation.",
    "q_csx07_ese2017_4f7412_5_a": "The logic diagram is the requested result of converting the named flip-flop types.",
    "q_csx07_ese2017_4f7412_8_b": "The block diagram is the requested output for the named processor.",
    "q_csx07_ese_b882ba_1_a": "The circuit diagram is a requested output alongside the flip-flop tables and equation.",
    "q_csx07_ese_b882ba_1_b": "The seed provides the next-state and output equations. The logic and state diagrams are outputs.",
    "q_csx12_mse_eb3623_1_a": "The child contains the complete banking requirements for drawing the ER diagram.",
    "q_csx19_mse_6e1e59_1_c": "The diagram is the requested output for the process-state model.",
    "q_eex02_mse_66247f_17_a": "The linked stem identifies the device. The transistor diagram is a requested output.",
}


def structural_repairs(items, judged):
    for item_id, item in items.items():
        q, a, parent = item["question"], item["answer"], item["parent"]
        reason, change = structural_normalization(item)
        before = {"format": q["format"], "answer": a.get("answer"), "options": a.get("options")}
        row = {
            **source_location(item), "before": before, "matching_rule": judged[item_id][1][0],
            "prompt_sha256": prompt_fingerprint(q, a, parent), "reason": reason,
        }
        if change:
            after = before | change
            next_question = q | {"format": after["format"]}
            next_answer = a | {"answer": after["answer"], "options": after["options"]}
            failures = check(next_question, next_answer, parent)
            if failures:
                raise ValueError(f"{item_id}: normalization still fails G1: {failures}")
            row.update(status="proposed_normalization", after=after, g1_after=failures)
        else:
            row.update(status="needs_person")
        yield item_id, row


def context_reasons(text, parent_text):
    combined = text + "\n" + parent_text
    has_table = bool(TABLE_CONTENT.search(combined))
    reasons = []
    if TABLE.search(combined) and not (has_table or IMAGE.search(combined)):
        reasons.append("table_referenced")
    if (FIGURE.search(combined) or (FIGURE_CUE.search(combined) and not (has_table and re.search(r"\btable\b", combined, re.I)))) and not IMAGE.search(combined):
        reasons.append("figure_or_diagram_cue")
    if (PART.search(text) and not parent_text.strip()) or PART_REFERENCE.search(text):
        reasons.append("earlier_part_referenced")
    return reasons


def context_repairs(items):
    for item_id, item in items.items():
        q, parent = item["question"], item["parent"]
        text, parent_text = q["question_text"], (parent or {}).get("question_text") or ""
        reasons = context_reasons(text, parent_text)
        row = {
            **source_location(item),
            "before": {"stem_id": q["stem_id"]},
            "context_sha256": context_fingerprint(text, parent_text),
            "requirements": reasons,
            "stem_state": "linked_seed_stem" if parent else "dangling_link" if q["stem_id"] else "no_linked_stem",
        }
        if parent:
            row["parent_locator"] = locator(item["graph"], "kg_questions", {"id": parent["id"]})
        if item_id in CONTEXT_REVIEW:
            if not parent or parent["kind"] != "stem" or reasons != ["figure_or_diagram_cue"]:
                raise ValueError(f"{item_id}: expected a seed stem and only the figure cue")
            row.update(status="proposed_restoration", review={
                "context_sha256": row["context_sha256"], "reason": CONTEXT_REVIEW[item_id],
                "source_sha256": row["source_sha256"], "source_question_number": row["source_question_number"],
            })
        else:
            row.update(status="needs_person")
        yield item_id, row


def item_records(seed):
    items = {}
    for graph, data in seed.items():
        questions = {row["id"]: row for row in data["kg_questions"]}
        answers = {row["question_id"]: row for row in data["kg_answers"]}
        sources = {row["question_id"]: row for row in data["kg_question_sources"]}
        for item_id, question in questions.items():
            items[item_id] = {
                "graph": graph, "question": question, "answer": answers.get(item_id, {}),
                "source": sources.get(item_id, {}), "parent": questions.get(question["stem_id"]),
            }
    return items


def review_counts(ids, rows):
    counts = Counter(rows[item_id]["status"] for item_id in ids)
    resolved = sum(counts[status] for status in PROPOSED)
    return {
        "before": len(ids), "proposed_resolved": resolved, "needs_person": len(ids) - resolved,
        "still_open": len(ids) - resolved,
    }


def replay_without_trust_changes(seed, judged, items, receipts):
    """Re-run the repository queues with accepted shape/year changes in memory."""
    updated = {graph: data.copy() for graph, data in seed.items()}
    resolved_years = {
        key: row["after"]["year"] for key, row in receipts["exam_year"].items()
        if row["status"] == "proposed_year"
    }
    structural = {
        key: row["after"] for key, row in receipts["key_only"].items()
        if row["status"] == "proposed_normalization"
    }
    context = {
        key: row["review"] for key, row in receipts["missing_context"].items()
        if row["status"] == "proposed_restoration"
    }
    for graph in updated.values():
        graph["kg_question_sources"] = [
            row | {"year": resolved_years[row["question_id"]]} if row["question_id"] in resolved_years else row
            for row in graph["kg_question_sources"]
        ]
        graph["kg_questions"] = [
            row | {"format": structural[row["id"]]["format"]} if row["id"] in structural else row
            for row in graph["kg_questions"]
        ]
        graph["kg_answers"] = [
            row | {key: structural[row["question_id"]][key] for key in ("answer", "options")}
            if row["question_id"] in structural else row
            for row in graph["kg_answers"]
        ]
    after_judgment = judged.copy()
    with patch.dict(PYQ_CONTEXT_REVIEW, context):
        for item_id in structural.keys() | context.keys():
            item = items[item_id]
            q, a = item["question"], item["answer"]
            if item_id in structural:
                repair = structural[item_id]
                q = q | {"format": repair["format"]}
                a = a | {key: repair[key] for key in ("answer", "options")}
            failures = check(q, a, item["parent"])
            if failures:
                raise ValueError(f"{item_id}: proposed repair leaves G1 failures: {failures}")
            tier, _, code_key = judged[item_id]
            after_judgment[item_id] = tier, failures, code_key
    return data_quality.pyq_evidence(updated, after_judgment)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt-dir", type=Path, default=HERE)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--detail", type=Path)
    parser.add_argument("--queue", choices=FILES)
    args = parser.parse_args()
    seed, judged, queues = inventory()
    items = item_records(seed)
    bank_sha = release.bank_sha(sorted(seed))
    _, manifest = release.latest()
    if bank_sha != V38_SHA or bank_sha != data_quality.read_json(manifest)["bank_sha"]:
        raise ValueError("These item-specific checks require the bank v38 package.")
    goals = goal_membership(seed)
    goals["unmapped"] = items.keys() - set().union(*goals.values())
    summary, detail, receipts = {}, {}, {}
    for name, ids in queues.items():
        if args.queue and name != args.queue:
            continue
        subset = {item_id: items[item_id] for item_id in ids}
        match name:
            case "exam_year":
                rows = dict(year_repairs(seed, subset))
            case "key_only":
                rows = dict(structural_repairs(subset, judged))
            case "missing_context":
                rows = dict(context_repairs(subset))
            case "objective_with_stored_key":
                rows = dict(objective_repairs(subset, items))
        if rows.keys() != subset.keys():
            raise ValueError(f"{name}: receipt IDs differ from baseline queue")
        file = FILES[name]
        write(args.receipt_dir / file, {"bank_sha": bank_sha, "queue": name, "items": rows})
        receipts[name] = rows
        summary[name] = {**review_counts(ids, rows), "receipt_path": f"kg/gates/{file}"}
        detail[name] = {
            "by_goal": {goal: review_counts(set(ids) & members, rows) for goal, members in sorted(goals.items())},
            "by_status": dict(Counter(row["status"] for row in rows.values())),
            "needs_person_ids": sorted(i for i, row in rows.items() if row["status"] not in PROPOSED),
        }
    if not args.queue:
        replay = replay_without_trust_changes(seed, judged, items, receipts)
        detail["audit_replay_without_trust_changes"] = {
            "exam_year": {"after": replay["question_locators"]["pyqs_without_year"]},
            **{
                name: {
                    "after": len(replay["pyq_review_ids"].get(name, [])),
                    "entered": sorted(set(replay["pyq_review_ids"].get(name, [])) - set(ids)),
                    "left": sorted(set(ids) - set(replay["pyq_review_ids"].get(name, []))),
                }
                for name, ids in queues.items() if name != "exam_year"
            },
        }
    if args.summary:
        write(args.summary, summary)
    if args.detail:
        write(args.detail, detail)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
