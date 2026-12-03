"""T123: seed changes match the original and follow-up repair receipts."""
import json
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATES = ROOT / "kg" / "gates"
SEED = ROOT / "seed_data" / "kg"


@cache
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


REPAIRS = load(GATES / "pyq_repairs_t123.json")
FOLLOW_UP = {
    (receipt["check"], receipt["id"]): receipt
    for line in (ROOT / "bank" / "receipts" / "t123_repairs.jsonl").read_text(encoding="utf-8").splitlines()
    if (receipt := json.loads(line))["before"] != receipt["after"]
}


@cache
def rows(graph, table, key):
    return {r[key]: r for r in load(SEED / graph / f"{table}.json")}


def test_counts_and_receipts():
    kinds = [r["kind"] for r in REPAIRS.values()]
    assert kinds.count("key_normalization") == 23 and kinds.count("context_review") == 8
    for item_id, r in REPAIRS.items():
        receipt = load(ROOT / r["receipt_file"])["items"][item_id]
        assert receipt["status"] == r["receipt_status"] and receipt["status"].startswith("proposed_")


def test_normalizations_carry_their_after_value():
    for item_id, r in REPAIRS.items():
        if r["kind"] != "key_normalization":
            continue
        question = rows(r["graph"], "kg_questions", "id")[item_id]
        answer = rows(r["graph"], "kg_answers", "question_id")[item_id]
        after = r["after"]
        assert (question["format"], answer["answer"], answer["options"]) == (
            after["format"], after["answer"], after["options"]), item_id


def test_restorations_are_in_the_context_review():
    review = load(GATES / "pyq_context_review.json")
    for item_id, r in REPAIRS.items():
        if r["kind"] == "context_review":
            entry = load(GATES / "t123_missing_context.json")["items"][item_id]["review"]
            assert review[item_id] == entry and entry["context_sha256"] == r["context_sha256"]


def test_format_changes_reach_the_source_json():
    changed = {i: r["after"]["format"] for i, r in REPAIRS.items()
               if r["kind"] == "key_normalization" and r["after"]["format"] != r["before"]["format"]}
    assert len(changed) == 9
    changed.update({i: r["after"]["format"] for (_, i), r in FOLLOW_UP.items()
                    if r["method"] == "preserve_structured_answer"})
    found = {}
    for path in (ROOT / "kg").glob("*/*/questions/*.json"):
        data = load(path)
        for q in data if isinstance(data, list) else data.get("questions", data.get("items", [])):
            if isinstance(q, dict) and q.get("id") in changed:
                found[q["id"]] = q["format"]
    assert found == changed


def test_needs_person_rows_unchanged():
    context_review = load(GATES / "pyq_context_review.json")
    for queue in ("key_only", "missing_context"):
        name = f"t123_{queue}.json"
        for item_id, r in load(GATES / name)["items"].items():
            if r["status"] != "needs_person":
                continue
            assert item_id not in REPAIRS
            follow_up = FOLLOW_UP.get((queue, item_id))
            if queue == "key_only":
                question = rows(r["graph"], "kg_questions", "id")[item_id]
                answer = rows(r["graph"], "kg_answers", "question_id").get(item_id, {})
                expected = r["before"]
                if follow_up:
                    assert follow_up["before"] == {field: expected[field] for field in ("format", "answer")}
                    expected = expected | follow_up["after"]
                assert {"format": question["format"], "answer": answer.get("answer"),
                        "options": answer.get("options")} == expected, item_id
            elif follow_up:
                receipt = follow_up["evidence"]
                assert follow_up["method"] == "self_contained_prompt"
                assert r["context_sha256"] == receipt["context_sha256"]
                assert context_review[item_id] == {
                    field: receipt[field]
                    for field in ("context_sha256", "source_sha256", "source_question_number", "reason")
                }
            else:
                assert item_id not in context_review, item_id


def test_follow_up_year_and_objective_receipts_match_the_release():
    quarantine = load(GATES / "g3_serving_quarantine.json")["ids"]
    for (queue, item_id), receipt in FOLLOW_UP.items():
        if queue == "exam_year":
            graph = receipt["evidence"]["graph"]
            source = rows(graph, "kg_question_sources", "question_id")[item_id]
            assert source["year"] is None and receipt["after"] == {"year": None, "year_status": "unknown"}
        elif queue == "objective_answer_format":
            graph = receipt["evidence"]["graph"]
            question = rows(graph, "kg_questions", "id")[item_id]
            answer = rows(graph, "kg_answers", "question_id")[item_id]
            assert {"format": question["format"], "answer": answer["answer"]} == receipt["after"]
        elif queue == "objective_with_stored_key":
            assert receipt["method"] == "retired_disputed_key"
            assert receipt["after"]["held"] and item_id in quarantine
            graph = receipt["evidence"]["graph"]
            answer = rows(graph, "kg_answers", "question_id")[item_id]
            assert answer["answer"] == receipt["before"]["answer"] == receipt["after"]["answer"]
