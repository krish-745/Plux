import csv

from experiments.knowledge_tracing_study.real_prediction_matrix import run


def test_factorial_predictions_share_observation_count(tmp_path):
    source = tmp_path / "quiz.csv"
    with source.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["user_id", "qid", "sequence_id", "log_id", "correct"])
        for learner in range(40):
            for item in range(4):
                writer.writerow([learner, item, 1, item, (learner + item) % 2])
    result = run(source)
    assert len(result["results"]) == 48
    assert len({row["n"] for row in result["results"]}) == 1
    assert {row["predictor"] for row in result["results"]} >= {"pfa", "bkt_fitted", "grid_irt"}
