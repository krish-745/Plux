import csv
import io
import zipfile

from experiments.knowledge_tracing_study.assist_score_memory import run


def test_repeat_score_benchmark_includes_partial_without_fabricating_correctness(tmp_path):
    stream = io.StringIO(newline="")
    fields = ["user_id", "original", "problem_type", "problem_id", "problem_log_id", "correct", "start_time"]
    writer = csv.DictWriter(stream, fields)
    writer.writeheader()
    for learner in range(50):
        for day in range(1, 4):
            writer.writerow(
                {
                    "user_id": str(learner),
                    "original": "1",
                    "problem_type": "algebra",
                    "problem_id": "q",
                    "problem_log_id": f"{learner}-{day}",
                    "correct": "0.5" if (learner + day) % 2 else "1",
                    "start_time": f"2012-01-0{day} 12:00:00",
                }
            )
    path = tmp_path / "data.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("observations.csv", stream.getvalue())
    report = run(path, modulus=1)
    assert report["training_repeated_item_events"] > 0
    assert report["test_repeated_item_events"] > 0
    assert 0 < report["test_score_one_rate"] < 1
    assert "not independent recall failures" in report["limitations"][0]
