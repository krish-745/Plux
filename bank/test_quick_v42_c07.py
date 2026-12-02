from collections import Counter
from itertools import combinations

from bank.common import check_item
from bank.families.quick_v42_c07.gen import CASES, FAMILY, generate


def independent(skill, data):
    if skill == "closest_pair_of_points":
        points = data[0]
        best = None
        for i in range(len(points)):
            for j in range(i + 1, len(points)):
                dx = points[i][0] - points[j][0]
                dy = points[i][1] - points[j][1]
                distance = dx * dx + dy * dy
                best = distance if best is None else min(best, distance)
        return best
    if skill == "collision_free_protocols":
        n, target = data[0]
        poll_messages = sum(1 for station in range(n) if station <= target)
        token_handoffs = sum(1 for _ in range(target))
        bitmap_transmissions = sum(1 for _ in range(n))
        return poll_messages + token_handoffs + bitmap_transmissions
    if skill == "colouring_applications":
        intervals = data[0]
        return max(sum(start <= point < end for start, end in intervals)
                   for point in range(min(start for start, _ in intervals),
                                      max(end for _, end in intervals)))
    (bits,) = data[0]
    return ((1 << bits) * ((1 << bits) - 1)) // 2


def test_items_match_independent_checks_and_strict_integer_tolerance():
    items = generate()
    assert len(items) == 12
    assert len({item["question_text"] for item in items}) == len(items)
    assert all(not check_item(item) for item in items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert counts == {skill: 3 for skill in CASES}

    data_by_skill = {skill: rows for skill, rows in CASES.items()}
    for item in items:
        skill = item["tests"][0]["skill"]
        index = int(item["id"][-2:]) - 1
        expected = independent(skill, data_by_skill[skill][index])
        key = int(item["answer"])
        assert key == expected
        assert item["key_receipt"]["value"] == str(expected)
        assert item["format"] == "numeric" and item["tolerance"] == 0
        assert abs((key - 1) - key) > item["tolerance"]
        assert abs((key + 1) - key) > item["tolerance"]
