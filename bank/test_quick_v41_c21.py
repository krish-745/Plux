import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_v41_c21.gen import CASES, FAMILY, generate
from kg.gates.g1_shape import check as g1


OUT = Path(__file__).resolve().parent / "out" / f"{FAMILY}.jsonl"


def test_items_have_independent_computations_and_production_g1_passes():
    items = generate()
    assert len(items) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == {skill: 3 for skill in CASES}
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item), (item["id"], check_item(item))
        assert not g1({**item, "kind": "question", "source": "generated"}, item), item["id"]


def test_written_output_matches_generation_and_requested_precision_tolerance():
    rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
    translation = next(item for item in rows if item["tests"][0]["skill"] == "x_nlp_tasks_translation")
    iou = next(item for item in rows if item["tests"][0]["skill"] == "x_object_detection_yolo_faster_r_cnn")
    traces = next(item for item in rows if item["tests"][0]["skill"] == "x_observability_tracing")
    assert "percentage" in translation["question_text"].lower()
    assert translation["answer"] not in translation["question_text"]
    assert Decimal(translation["answer"]) == Decimal(75)
    assert "percentage" in iou["question_text"].lower()
    assert "what is the number of traces" in traces["question_text"].lower()
    for item in rows:
        key = Decimal(item["answer"])
        tolerance = Decimal(str(item["tolerance"]))
        places = len(item["answer"].partition(".")[2]) if "." in item["answer"] else 0
        step = Decimal(1).scaleb(-places)
        assert tolerance == (step / 2 if places else Decimal(0)), item["id"]
        assert abs((key - step) - key) > tolerance, item["id"]
        assert abs((key + step) - key) > tolerance, item["id"]
