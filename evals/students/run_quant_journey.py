"""Run the registered journey against Quant and its frozen cohort profiles in Postgres.

Run with P1_TEST_DB_ADMIN pointing at a dedicated test server. No remote model is used.
"""

import os
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
GOAL = "GOAL_QUANT"


def frozen_quant_profiles():
    paths = (HERE / "cohort150").glob("*/*.yaml")
    for path in sorted(paths):
        if path.parent.name not in {"profiles", "named"}:
            continue
        row = yaml.safe_load(path.read_text(encoding="utf-8"))
        goal = row.get("goal") or {}
        if goal.get("journey") == "quant" and goal.get("supported"):
            yield path.stem


def main():
    from evals.conversation_db import setup
    from evals.journey import run

    cards = yaml.safe_load((HERE / "cards_deep_goals.yaml").read_text(encoding="utf-8"))["cards"]
    quant_cards = {key for key, spec in cards.items() if spec["journeys"].get("quant")}
    assert "q_mental_arithmetic" in quant_cards and "q_market_making" in quant_cards
    students = tuple(frozen_quant_profiles())
    assert students
    os.environ["P1_STUDENTS"] = ",".join(students)
    os.environ["FUNDA_STUDIO"] = "1"
    os.environ["PLUX_LANES_L"] = "1"
    with setup() as client:
        for sid in students:
            root = f"/api/students/{sid}"
            week = client.get(f"{root}/plan/week").raise_for_status().json()
            first = [row["modality"] for row in week["assessment_formats"] if row["priority"] == "first"]
            assert first == ["M21", "M3", "M20", "M5"], sid
            sprint = client.get(f"{root}/arena/mental-maths").raise_for_status().json()
            assert sprint["status"] == "ready" and sprint["sections"][0]["questions"] == 80, sid
            tasks = client.get(f"{root}/studio/tasks").raise_for_status().json()["tasks"]
            assert {"M20", "M22"} <= {task.get("modality") for task in tasks}, sid
    print(f"Quant cohort plan and formats: PASS ({len(students)} profiles, {len(quant_cards)} frozen cards)")
    run.PERSONAS[GOAL] = (run.CSE, 3, 7.0, 8.0)
    return run.main(["--goals", GOAL])


if __name__ == "__main__":
    raise SystemExit(main())
