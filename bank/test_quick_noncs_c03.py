from collections import Counter
import json

from bank.common import check_item
from bank.families.quick_noncs_c03.gen import FAMILY, GROUPS, METHOD, OUT, generate
from kg.gates.g1_shape import check as g1
from kg.hint_check import leaks


def _path_lengths(edges, path, goal):
    if path[-1] == goal:
        yield len(path) - 1
        return
    for neighbor in edges[path[-1]]:
        if neighbor not in path:
            yield from _path_lengths(edges, (*path, neighbor), goal)


def _independent_answer(kind, data):
    if kind == "hue":
        _, base, offset = data
        hue = base
        for _ in range(offset):
            hue = hue + 1 if hue < 359 else 0
        return hue
    if kind == "flow":
        edges, start, goal = data
        return min(_path_lengths(edges, (start,), goal))
    if kind == "timeline":
        if len(data) == 3:
            delay, _, duration = data
            tracks = [(delay, duration)]
        else:
            delay, offset, duration, fade_duration = data
            tracks = [(delay, fade_duration), (delay + offset, duration)]
        occupied_ms = {tick for begin, duration in tracks for tick in range(begin, begin + duration)}
        return max(occupied_ms) + 1
    if kind == "testing":
        if data[0] == "rate":
            _, successes, attempts = data
            outcomes = [index < successes for index in range(attempts)]
            return sum(outcomes) * 100 // len(outcomes)
        _, times = data
        running_total = sum(value for _, value in enumerate(times))
        return running_total // len(times)
    if kind == "spacing":
        if data[0] == "centres":
            _, width_a, gap, width_b = data
            left_center = width_a / 2
            right_center = width_a + gap + width_b / 2
            return int(right_center - left_center)
        if data[0] == "gap":
            _, top_a, bottom_a, top_b, _ = data
            return len(range(bottom_a, top_b))
        _, widths, gaps = data
        x_positions = []
        x = 0
        for index, width in enumerate(widths):
            x_positions.extend(range(x, x + width))
            x += width + (gaps[index] if index < len(gaps) else 0)
        return len(x_positions) + sum(gaps)
    if kind == "styles":
        total, detached, overridden = data
        detached_refs = set(range(detached))
        override_refs = set(range(detached, detached + overridden))
        references = set(range(total))
        return len(references - detached_refs - override_refs)
    population, group_a, group_b, both, neither, _, _ = data
    customers = set(range(population))
    a = set(range(group_a))
    b = set(range(both)) | set(range(group_a, group_a + group_b - both))
    selected = customers - (a | b) if neither else a | b
    return len(selected)


def test_items_have_independently_computed_answers_coverage_g1_and_clean_hints():
    items = generate()
    assert len(items) == 21
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts) == set(GROUPS)
    assert all(count == 3 for count in counts.values())

    seen = Counter()
    for item in items:
        skill = item["tests"][0]["skill"]
        seen[skill] += 1
        kind = GROUPS[skill]["kind"]
        data = GROUPS[skill]["cases"][seen[skill] - 1]
        expected = _independent_answer(kind, data)
        actual = int(item["answer"])
        assert actual == expected
        assert item["format"] == "numeric"
        assert item["answer_value"] == expected
        assert item["tolerance"] == 0
        assert abs((actual - 1) - actual) > item["tolerance"]
        assert abs((actual + 1) - actual) > item["tolerance"]
        assert item["key_receipt"] == {"method": METHOD, "value": str(expected)}
        assert not check_item(item)
        assert not g1({**item, "kind": "question", "source": "generated"}, item)
        for rung in ("nudge", "step"):
            assert not leaks(item["format"], item["answer"], item.get("options"), item["hint"][rung])


def test_generated_file_matches_and_has_unique_rows():
    rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    expected = sorted(generate(), key=lambda item: item["id"])
    assert rows == expected
    assert all(row["family"] == FAMILY for row in rows)
    assert len(rows) == len({row["id"] for row in rows})
