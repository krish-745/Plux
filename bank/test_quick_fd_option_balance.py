import json
from collections import Counter
from pathlib import Path


def test_quick_fd_answer_lengths_and_positions():
    options_by_item = []
    positions = Counter()
    for path in sorted(Path(__file__).with_name("out").glob("quick_fd_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item["format"] == "mcq":
                answer = item["answer"]
                options_by_item.append((item["options"], "ABCD".index(answer)))
                positions[answer] += 1

    total = len(options_by_item)
    assert total > 0
    assert set(positions) == set("ABCD")
    assert max(positions.values()) / total <= 0.40
    for length in (len, lambda text: len(text.split())):
        longest = shortest = 0
        for options, key in options_by_item:
            lengths = [length(option) for option in options]
            longest += lengths[key] == max(lengths)
            shortest += lengths[key] == min(lengths)
        # Ties still make the option eligible for the length-based shortcut.
        assert 0.15 <= longest / total <= 0.40
        assert 0 < shortest / total <= 0.40
