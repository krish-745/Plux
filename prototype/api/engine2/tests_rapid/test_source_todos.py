"""T219 source coverage gates for note-free goal skills."""

from types import SimpleNamespace

import pytest

from prototype.api import explain, source_material
from prototype.api.engine2 import fit_band


@pytest.mark.parametrize("goal,skill", [
    ("GOAL_FOUNDER", "fnd_tam_sam_som"),
    ("GOAL_DESIGNER", "des_research_planning"),
    ("GOAL_QUANT", "conditional_probability_bayes"),
])
def test_fit_band_offers_two_sourced_actions_without_notes(monkeypatch, goal, skill):
    common = dict(rank=0.5, graph="cs", status="ship", title="Fixture", url="https://example.org/source")
    resources = [
        dict(common, id="reading", role="teach", source_id="reading", minutes=12),
        dict(common, id="exercises", role="practice", source_id="exercises", doc_type="pset",
             solution_url="https://example.org/solution", solution_title="Solutions", solution_licence="CC-BY-4.0",
             minutes=15),
        dict(common, id="no-solution", role="practice", source_id="no-solution", doc_type="pset",
             solution_url=None, rank=1),
    ]
    monkeypatch.setattr(source_material, "_skill_resources", lambda: {skill: resources})
    passage = dict(source_id="reading", graph="cs", status="ship", pages=[3, 4, 5], section="Chapter 2")
    monkeypatch.setattr(source_material, "_release_rows", lambda: ({skill: [passage]}, {}))
    monkeypatch.setattr(explain, "topic_name", lambda _: "Test skill")
    monkeypatch.setattr(explain, "goal_name", lambda _: "Test goal")
    graph = SimpleNamespace(
        goals={goal: SimpleNamespace(weights={}, targets={})},
        ext_goal_targets={goal: {skill: 1}},
        resources_for=lambda _: [],
        courses={},
    )
    profile = SimpleNamespace(goal_id=goal, programme="cse", weekly_hours_available=6,
                              preferred_modalities=["reading"])
    world = SimpleNamespace(kg=graph)
    result = fit_band.for_student(world, profile)
    assert [(s["kind"], s["source_id"], s["minutes"]) for s in result["outside_steps"]] == [
        ("learn", "reading", 12), ("practise", "exercises", 15),
    ]
    assert result["outside_steps"][0]["page_range"] == [3, 5]
    assert result["outside_steps"][0]["section"] == "Chapter 2"
    assert result["outside_steps"][1]["solution_url"] == "https://example.org/solution"
    assert result["outside_steps"][1]["solution_licence"] == "CC-BY-4.0"


def test_source_selection_prefers_first_modality_and_checks_timestamps(monkeypatch):
    skill = "conditional_probability_bayes"
    common = dict(rank=0.5, graph="cs", status="link", title="Fixture", url="https://example.org/source")
    resources = [
        dict(common, id="text", role="teach", source_id="text"),
        dict(common, id="video", role="video", source_id="video", segment={"start_s": 12, "end_s": 132}),
    ]
    monkeypatch.setattr(source_material, "_skill_resources", lambda: {skill: resources})
    video, = source_material.outside_steps(skill, ["short_video", "reading"])
    assert video["source_id"] == "video" and video["minutes"] == 2 and video["segment"] == {
        "start_s": 12, "end_s": 132,
    }
    text, = source_material.outside_steps(skill, ["reading", "short_video"])
    assert text["source_id"] == "text" and text["segment"] is None


def test_deep_goal_default_share():
    """Run with -s for the paired baseline/candidate receipt on the pinned resources."""
    by_goal = {}
    for goal, config in source_material.goal_sets().items():
        skills = dict.fromkeys(config["skill_ids"], 1.0)
        # Hold notes and courses empty in both arms to isolate what the resource links contribute.
        before = fit_band.compute({}, {}, skills, lambda _: 0)
        after = fit_band.compute({}, {}, skills, lambda _: 0, actions_for=source_material.outside_steps)
        by_goal[goal] = {
            "before_default_steps": sum(step["default"] for step in before["outside_steps"]),
            "before_steps": len(before["outside_steps"]),
            "after_default_steps": sum(step.get("default", False) for step in after["outside_steps"]),
            "after_steps": len(after["outside_steps"]),
            "sourced_learn": sum(step.get("kind") == "learn" for step in after["outside_steps"]),
            "sourced_practice": sum(step.get("kind") == "practise" for step in after["outside_steps"]),
        }
    print(by_goal)
    assert sum(row["after_default_steps"] for row in by_goal.values()) < sum(
        row["before_default_steps"] for row in by_goal.values()
    )
    assert by_goal["GOAL_QUANT"]["sourced_practice"]
