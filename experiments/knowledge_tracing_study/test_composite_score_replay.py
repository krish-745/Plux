import csv
import io
import zipfile

from experiments.knowledge_tracing_study.composite_score_replay import load_sample, run


def test_partial_scores_are_counted_as_composite_failures_without_filtering(tmp_path):
    stream = io.StringIO(newline="")
    fields = [
        "user_id",
        "problem_id",
        "skill_id",
        "problem_log_id",
        "correct",
        "start_time",
        "original",
        "problem_type",
        "attempt_count",
        "hint_count",
    ]
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    for learner in range(80):
        for day in range(1, 4):
            writer.writerow(
                {
                    "user_id": str(learner),
                    "problem_id": str(day),
                    "skill_id": "s",
                    "problem_log_id": f"{learner}-{day}",
                    "correct": ("0", ".5", "1")[day - 1],
                    "start_time": f"2012-01-0{day} 12:00:00",
                    "original": "1",
                    "problem_type": "algebra",
                    "attempt_count": "4",
                    "hint_count": "3",
                }
            )
    path = tmp_path / "data.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("observations.csv", stream.getvalue())
    histories, counts = load_sample(path, 1)
    assert counts["sampled_rows"] == 240
    assert all([y for _, y in seq] == [0, 0, 1] for seq in histories.values())
    report = run(path, 1)
    assert report["evaluation"]["test_learners"] > 0
    assert len({v["n"] for v in report["evaluation"]["metrics"].values()}) == 1
