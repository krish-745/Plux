from collections import Counter
from decimal import Decimal

from bank.families.quick_v41_c16.gen import generate
from kg.gates.g1_shape import check as g1_check


def test_items_match_independent_check_and_g1_shape():
    items = generate()
    assert len(items) == 21
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        "x_java_collections": 3,
        "x_java_generics": 3,
        "x_jvm_and_gc": 3,
        "x_key_papers_lora": 3,
        "x_latency_vs_accuracy": 3,
        "x_lazy_loading": 3,
        "x_linux_and_shell_processes": 3,
    }
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not g1_check({**item, "kind": "question", "source": "generated"}, item)
        receipt_value = str(int(Decimal(item["answer"])))
        assert item["key_receipt"]["value"] == receipt_value
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"]
        assert "rounded to " not in item["question_text"]
        expected_tolerance = Decimal(0)
        step = Decimal(1)
        assert Decimal(str(item["tolerance"])) == expected_tolerance
        key = Decimal(item["answer"])
        assert (key / step) == (key / step).to_integral_value()
        assert abs((key + step) - key) > expected_tolerance
        assert abs((key - step) - key) > expected_tolerance


def test_linux_descriptor_duplication_uses_lowest_available_fd():
    item = next(item for item in generate()
                if item["tests"][0]["skill"] == "x_linux_and_shell_processes"
                and "'dup:2'" in item["question_text"])
    assert item["answer"] == "3"
    assert "[3, 4, 5]" in item["solution"]
