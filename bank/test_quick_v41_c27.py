import re
from collections import Counter
from decimal import Decimal

from bank.common import check_item
from bank.families.quick_v41_c27 import gen
from kg.gates.g1_shape import check as g1


def test_generated_items_match_independent_checks_and_production_g1():
    items = gen.generate()
    cases = {case[0]: case for builder in gen.BUILDERS for case in builder()}
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert counts == {
        "x_segmentation_u_net_mask_r_cnn": 3,
        "x_sentence_embeddings": 3,
        "x_sequence_diagrams": 3,
        "x_service_discovery": 3,
    }
    for item in items:
        case = cases[item["question_text"]]
        exact_result, checked = Decimal(str(case[2])), Decimal(str(case[3]))
        assert exact_result == checked
        key = Decimal(item["answer"])
        places_match = re.search(r"rounded to (\d+) places\.", item["question_text"])
        places = int(places_match.group(1)) if places_match else 0
        step = Decimal(1).scaleb(-places)
        assert abs(key - checked) <= Decimal(str(item["tolerance"]))
        assert Decimal(str(item["tolerance"])) == (step / 2 if places else Decimal(0))
        for neighbor in (key - step, key + step):
            assert abs(neighbor - key) > Decimal(str(item["tolerance"]))
        assert not check_item(item)
        assert not g1({**item, "kind": "question", "source": "generated"}, item)
