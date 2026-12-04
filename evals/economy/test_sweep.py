import json

from evals.economy.sweep import GRID, SEEDS, sweep_receipt


def test_sweep_receipt_is_deterministic_and_covers_each_cell():
    report = sweep_receipt((7,))
    assert json.dumps(report, sort_keys=True) == json.dumps(sweep_receipt((7,)), sort_keys=True)
    assert len(SEEDS) == 30
    assert report["runs"] == len(report["cells"]) == 27
    for axis, values in GRID.items():
        assert {cell["inputs"][axis] for cell in report["cells"]} == set(values)
    for name, criterion in report["criteria"].items():
        assert criterion["runs"] == 27
        assert criterion["passes"] == sum(cell["passes"][name] for cell in report["cells"])
    assert all(stats["n"] == 27 for stats in report["weekly_points"].values())
    assert report["weekly_points"]["light"]["prd_about"] == 200
