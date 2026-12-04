import csv
from collections import defaultdict

from experiments.knowledge_tracing_study.cold_start_matrix import partition, run
from experiments.knowledge_tracing_study.forget_se import load
from experiments.knowledge_tracing_study.replay import sequences
from experiments.knowledge_tracing_study.schema import from_forget


def fixture(path):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["user_id", "qid", "sequence_id", "log_id", "correct"])
        for learner in range(50):
            for item in range(25):
                writer.writerow([learner, item, "sequence", item, (learner + item) % 2])


def test_disjoint_and_unknowns(tmp_path):
    path = tmp_path / "data.csv"
    fixture(path)
    events = load(path)
    normalized = from_forget(events[0])
    assert normalized.timestamp is None and normalized.first_independent is None
    histories, _ = sequences(events)
    parts, _ = partition(histories, "heldout_item")
    learners, items = defaultdict(set), defaultdict(set)
    for group, seqs in parts.items():
        for (learner, _), seq in seqs.items():
            learners[group].add(learner)
            items[group].update(e.item for e in seq)
    for a, b in [("train", "development"), ("train", "test"), ("development", "test")]:
        assert learners[a].isdisjoint(learners[b])
        assert items[a].isdisjoint(items[b])
    result = run(path)
    for group in ("development", "test"):
        evaluated = result["scenarios"]["heldout_item"]["evaluation"][group]
        assert evaluated["events_by_item_status"].get("seen_item", 0) == 0
        assert evaluated["events_by_item_status"]["unseen_item"] > 0
        assert len({v["all"]["n"] for v in evaluated["metrics"].values()}) == 1
        assert "time_lkt" in evaluated["metrics"]
    assert result["cold_course"]["status"] == "unavailable"


def test_test_outcomes_do_not_change_fitted_parameters(tmp_path):
    path = tmp_path / "data.csv"
    fixture(path)
    before = run(path)
    rows = list(csv.DictReader(path.open()))
    from experiments.knowledge_tracing_study.replay import split

    for row in rows:
        if split(row["user_id"]) == "test":
            row["correct"] = str(1 - int(row["correct"]))
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    after = run(path)
    for scenario in ("cold_learner", "heldout_item"):
        assert before["scenarios"][scenario]["parameters"] == after["scenarios"][scenario]["parameters"]
        assert (
            before["scenarios"][scenario]["evaluation"]["development"]
            == after["scenarios"][scenario]["evaluation"]["development"]
        )
