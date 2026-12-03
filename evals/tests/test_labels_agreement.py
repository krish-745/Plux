"""Deterministic agreement and fail-closed registry behavior."""
import json

import pytest

from evals.labels.agreement import SEED, _synthetic_rows, main, run, score_rows
from evals.labels.schema import CORE, encode, validate_rating
from evals.suites import SUITES


def test_draft_self_test_numbers_and_exact_agreement(capsys):
    assert main(["--self-test"]) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["self_test"] == "PASS"
    assert receipt["cohen"]["kappa"] == 0.672131
    assert receipt["fleiss"]["kappa"] == 0.648992
    assert receipt["cohen"]["exact_matches"] == 47
    assert receipt["fleiss"]["exact_matches"] == 39
    assert receipt["cohen"]["exact_agreement_pct"] == 78.3333
    assert receipt["fleiss"]["exact_agreement_pct"] == 65.0
    assert receipt["cohen"]["pilot"] is True
    assert receipt["cohen"]["status"] == receipt["fleiss"]["status"] == "SCORED"


@pytest.mark.parametrize("fault", ["small_batch", "one_role", "missing_row", "empty_label",
                                  "unequal_three_rater_roster", "missing_whole_assigned_rater"])
def test_empty_or_incomplete_measurement_is_insufficient(fault):
    rows = _synthetic_rows(SEED, 49 if fault == "small_batch" else 60, 1 if fault == "one_role" else 3)
    batch = {**{key: rows[0][key] for key in CORE}, "shuffle_seed": SEED, "pilot": True,
             "rater_handles": ["tech-1", "tech-2", "tech-3"],
             "item_ids": sorted({row["item_id"] for row in rows})}
    if fault == "missing_row":
        rows.pop(0)
    elif fault == "empty_label":
        rows[0]["label"] = ""
    elif fault == "unequal_three_rater_roster":
        rows[0]["rater_handle"] = "product-lead"
    elif fault == "missing_whole_assigned_rater":
        rows = [row for row in rows if row["rater_handle"] != "tech-3"]
    result = score_rows(rows, batches=[batch] if fault == "missing_whole_assigned_rater" else None)
    assert result["status"] == "INSUFFICIENT"
    assert result["by_batch_and_type"][0]["kappa"] is None


@pytest.mark.parametrize("bad_handle", ["Fictional Reviewer", "reviewer@example.invalid", "24CS019"])
def test_rater_must_be_a_role_and_never_a_personal_identifier(bad_handle):
    row = _synthetic_rows(SEED, 1, 2)[0]
    row["rater_handle"] = bad_handle
    with pytest.raises(ValueError, match="recognized role"):
        validate_rating(row)


def test_duplicate_rating_does_not_create_agreement():
    rows = _synthetic_rows(SEED, 60, 2)
    with pytest.raises(ValueError, match="duplicate"):
        score_rows([*rows, rows[0]])


def test_registry_without_ratings_and_cli_empty_file(tmp_path, capsys):
    assert SUITES["label_agreement"]()["status"] == "INSUFFICIENT"
    assert run(root=tmp_path)["status"] == "INSUFFICIENT"
    empty = tmp_path / "ratings.jsonl"
    empty.write_text("")
    assert main(["--input", str(empty)]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "INSUFFICIENT"


def test_registry_measures_assigned_tune_only_and_checks_inventory(tmp_path):
    tune = tmp_path / "tune"
    tune.mkdir()
    sealed = tmp_path / "sealed"
    sealed.mkdir()
    (sealed / "held-out.ratings.jsonl").write_text("synthetic marker outside tune")
    held = tmp_path / "held-out"
    held.mkdir()
    (held / "items.jsonl").write_text("")
    rows = _synthetic_rows(SEED, 60, 2)
    core = {key: rows[0][key] for key in CORE}
    items = [{**core, "item_id": item_id, "shuffle_seed": SEED, "pilot": True,
              "blinded_content": {"prompt": f"Synthetic prompt {n}", "reply": "Sample reply."}}
             for n, item_id in enumerate(sorted({row["item_id"] for row in rows}))]
    batch = {**core, "shuffle_seed": SEED, "pilot": True, "rater_handles": ["tech-1", "tech-2"],
             "item_ids": [row["item_id"] for row in items]}

    def write(name, entries):
        (tune / f"{name}.jsonl").write_text("".join(encode(row) + "\n" for row in entries))

    write("ratings", rows)
    write("batches", [batch])
    write("items", items)
    result = run(root=tmp_path)
    assert result["status"] == "SCORED"
    aggregate, = result["detail"]["per_set"]
    assert (aggregate["set_id"], aggregate["split"], aggregate["batches"], aggregate["status"]) == (
        "T145", "tune", 1, "SCORED",
    )
    assert aggregate["kappa"] == 0.672131
    assert aggregate["exact_matches"] == 47
    assert result["detail"]["per_type"][0]["kappa"] == 0.672131
    (held / "items.jsonl").write_text(encode({**items[0], "split": "held-out"}) + "\n")
    assert run(root=tmp_path)["status"] == "INSUFFICIENT"
    (held / "items.jsonl").write_text("")
    write("ratings", rows[1:])
    assert run(root=tmp_path)["status"] == "INSUFFICIENT"
    write("items", items[:-1])
    assert run(root=tmp_path)["status"] == "INSUFFICIENT"
