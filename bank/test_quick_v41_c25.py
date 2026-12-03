from collections import Counter
from decimal import Decimal

from bank.families.quick_v41_c25.gen import generate
from kg.gates.g1_shape import check as g1


def test_c25_numeric_checks_and_g1():
    items = generate()
    assert len(items) == 18
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert counts == {
        "x_query_optimization": 3,
        "x_rag_chatbot": 3,
        "x_rag_embeddings": 3,
        "x_react_native": 3,
        "x_react_next_js_routing": 3,
        "x_react_query": 3,
    }

    for item in items:
        assert not g1({**item, "kind": "question", "source": "generated"}, item)
        places_text = item["question_text"].rsplit("rounded to ", 1)
        places = int(places_text[1].split(" places.", 1)[0]) if len(places_text) == 2 else 0
        step = Decimal(1).scaleb(-places)
        key = Decimal(item["answer"])
        expected_tolerance = Decimal(0) if places == 0 else step / 2
        assert Decimal(str(item["tolerance"])) == expected_tolerance
        assert abs((key - step) - key) > expected_tolerance
        assert abs((key + step) - key) > expected_tolerance
