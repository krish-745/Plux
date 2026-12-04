import csv
import io
import zipfile
from datetime import datetime, timedelta

import numpy as np

from . import temporal_real_followup as t


def event(day, end, ident, item, skill, outcome):
    origin = datetime(2020, 1, 1)
    return (origin + timedelta(days=day), origin + timedelta(days=end), ident, item, skill, outcome)


def test_no_current_or_unfinished_outcome_and_windows():
    rows = [
        event(0, 0.1, "a", "i", "s", 1),
        event(0.2, 2, "b", "i", "s", 0),
        event(1, 1.1, "c", "i", "s", 1),
        event(3, 3.1, "d", "i", "s", 0),
    ]
    examples = t.examples({"u": rows})
    assert len(examples) == 3
    assert examples[1][1][1:4] == [np.log1p(1), 0, 1]
    assert examples[1][3][:2] == [np.log1p(1), 0]
    np.testing.assert_allclose(examples[2][1][1:4], [np.log1p(2), np.log1p(1), 1])
    changed = rows[:2] + [event(1, 1.1, "c", "i", "s", 0)] + rows[3:]
    other = t.examples({"u": changed})
    assert examples[1][1:4] == other[1][1:4]
    assert examples[2][1:4] != other[2][1:4]


def test_equal_end_is_not_visible_and_skill_isolated():
    rows = [event(0, 1, "a", "i", "s", 1), event(1, 1.5, "b", "i", "s", 0), event(2, 2.1, "c", "i", "other", 1)]
    result = t.examples({"u": rows})
    assert len(result) == 1
    assert result[0][3] == [0] * 8
    assert result[0][1][1:4] == [np.log1p(1), np.log1p(1), 0]


def test_stream_keeps_partial_and_does_not_filter_hints(tmp_path):
    columns = [
        "user_id",
        "problem_id",
        "skill_id",
        "problem_log_id",
        "original",
        "problem_type",
        "start_time",
        "end_time",
        "correct",
        "hint_count",
        "attempt_count",
    ]
    content = io.StringIO(newline="")
    writer = csv.DictWriter(content, fieldnames=columns)
    writer.writeheader()
    for i, score in enumerate(["0.5", "1"]):
        writer.writerow(
            dict(
                user_id="u",
                problem_id="i",
                skill_id="s",
                problem_log_id=str(i),
                original="1",
                problem_type="algebra",
                start_time=f"2020-01-0{i + 1} 00:00:00",
                end_time=f"2020-01-0{i + 1} 00:01:00",
                correct=score,
                hint_count="4",
                attempt_count="5",
            )
        )
    path = tmp_path / "test.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("x.csv", content.getvalue())
    records, counts = t.load_sample(path, 1)
    rows = t.examples(records)
    assert counts["sampled_rows"] == 2
    assert len(rows) == 1 and rows[0][1][2] == np.log1p(1) and rows[0][4] == 1


def test_selection_and_paired_bootstrap_are_deterministic():
    records = {}
    for i in range(100):
        records[str(i)] = [event(0, 0.1, "a", "i", "s", i % 2), event(2, 2.1, "b", "i", "s", (i // 2) % 2)]
    rows = t.examples(records)
    a = t.evaluate(rows, draws=10)
    b = t.evaluate(rows, draws=10)
    assert a == b
    assert len({m["n"] for m in a["test_metrics"].values()}) == 1
    assert all(v["penalty"] in t.PENALTIES for v in a["selection"].values())
    assert (
        a["bootstrap"]["intervals"]["multiscale"]["paired_difference_95"][0]
        <= a["bootstrap"]["intervals"]["multiscale"]["paired_difference_95"][1]
    )
