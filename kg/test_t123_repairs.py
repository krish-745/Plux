"""T123: the 31 machine-receipted repairs are in the seed (or review file) and nothing else moved."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATES = ROOT / "kg" / "gates"
SEED = ROOT / "seed_data" / "kg"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


REPAIRS = load(GATES / "pyq_repairs_t123.json")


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
    found = {}
    for path in (ROOT / "kg").glob("*/*/questions/*.json"):
        data = load(path)
        for q in data if isinstance(data, list) else data.get("questions", data.get("items", [])):
            if isinstance(q, dict) and q.get("id") in changed:
                found[q["id"]] = q["format"]
    assert found == changed


def test_needs_person_rows_unchanged():
    for name, queue in (("t123_key_only.json", "key"), ("t123_missing_context.json", "context")):
        for item_id, r in load(GATES / name)["items"].items():
            if r["status"] != "needs_person":
                continue
            assert item_id not in REPAIRS
            if queue == "key":
                question = rows(r["graph"], "kg_questions", "id")[item_id]
                answer = rows(r["graph"], "kg_answers", "question_id").get(item_id, {})
                assert {"format": question["format"], "answer": answer.get("answer"),
                        "options": answer.get("options")} == r["before"], item_id
            else:
                assert item_id not in load(GATES / "pyq_context_review.json"), item_id
