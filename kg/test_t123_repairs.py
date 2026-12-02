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
    # 9 of the 23 proposed normalizations also change the format; they wait for the kg/cs source JSON (follow-up).
    assert kinds.count("key_normalization") == 14 and kinds.count("context_review") == 8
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


def test_deferred_format_changes_are_untouched():
    deferred = [(i, r) for i, r in load(GATES / "t123_key_only.json")["items"].items()
                if r["status"] == "proposed_normalization" and i not in REPAIRS]
    assert len(deferred) == 9
    for item_id, r in deferred:
        assert rows(r["graph"], "kg_questions", "id")[item_id]["format"] == r["before"]["format"]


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
