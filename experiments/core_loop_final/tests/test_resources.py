"""Recommendation logic for learning resources: pure, built from SkillState objects directly."""

from datetime import datetime, timedelta

from experiments.core_loop_final.config import DEFAULT
from experiments.core_loop_final.core import SkillState
from experiments.core_loop_final.resources import (
    EXPERT_SKIP,
    LAPSE,
    LOCKED,
    NONE,
    ON_REQUEST,
    PRIMER,
    SCAFFOLD,
    STUCK,
    Resource,
    ResourceEvent,
    recommend,
    select_trigger,
)

NOW = datetime(2026, 12, 5, 10, 0)
CFG = DEFAULT
LEARNER = "l1"
SKILL = "fractions"


def res(rid, role="note", source="institute", weight=0.5, minutes=5.0, skill=SKILL):
    return Resource(resource_id=rid, skill_id=skill, title=rid, url=None, source=source, role=role,
                    weight=weight, minutes=minutes)


def ev(rid, action, days_ago=0, skill=SKILL):
    return ResourceEvent(event_id=f"{rid}-{action}-{days_ago}", learner_id=LEARNER, skill_id=skill,
                         resource_id=rid, trigger="x", action=action, at=NOW - timedelta(days=days_ago))


def state(**kw):
    kw.setdefault("learner_id", LEARNER)
    kw.setdefault("skill_id", SKILL)
    return SkillState(**kw)


SCAFFOLD_RECENT = [(False, 0.30), (True, 0.35), (False, 0.30)]  # 2 of the last 3 first tries missed


def test_locked_during_proof_checks_even_on_request():
    by_skill = {SKILL: [res("n1")]}
    for pending in ("confirm", "review_confirm"):
        st = state(status="practising", pending=pending, seen={"a": 1}, recent=SCAFFOLD_RECENT)
        assert select_trigger(st, CFG) == LOCKED
        assert select_trigger(st, CFG, on_request=True) == LOCKED
        assert recommend(st, by_skill, [], NOW, CFG, on_request=True) == []


def test_proven_is_quiet_unless_asked():
    st = state(status="proven", seen={"a": 1})
    by_skill = {SKILL: [res("n1")]}
    assert select_trigger(st, CFG) == EXPERT_SKIP
    assert recommend(st, by_skill, [], NOW, CFG) == []
    assert select_trigger(st, CFG, on_request=True) == ON_REQUEST
    recs = recommend(st, by_skill, [], NOW, CFG, on_request=True)
    assert [r.resource.resource_id for r in recs] == ["n1"]
    assert recs[0].reason == "Material for this skill, institute notes first (5 min)."


def test_one_miss_gets_nothing():
    st = state(status="practising", seen={"a": 1, "b": 1, "c": 1},
               recent=[(True, 0.3), (False, 0.35), (True, 0.4)])
    assert select_trigger(st, CFG) == NONE
    assert recommend(st, {SKILL: [res("n1")]}, [], NOW, CFG) == []


def test_two_of_three_missed_gives_scaffold_with_institute_note_first():
    st = state(status="practising", seen={"a": 1, "b": 1, "c": 1}, recent=SCAFFOLD_RECENT)
    assert select_trigger(st, CFG) == SCAFFOLD
    by_skill = {SKILL: [res("v1", role="video", source="external", weight=1.0, minutes=4.0),
                        res("n1", role="note", source="institute", weight=0.5, minutes=5.0)]}
    recs = recommend(st, by_skill, [], NOW, CFG)
    assert recs[0].resource.resource_id == "n1"
    assert recs[0].trigger == SCAFFOLD
    assert recs[0].for_skill == SKILL
    assert recs[0].rank == 1
    assert "missed 2 of your last 3" in recs[0].reason


def test_stuck_with_weak_prerequisite_sends_learner_there():
    st = state(status="practising", stuck=True, seen={"a": 1, "b": 1}, recent=SCAFFOLD_RECENT)
    prereq_state = state(skill_id="whole_numbers", status="practising")  # score 0 < 0.60
    by_skill = {SKILL: [res("own1")], "whole_numbers": [res("pre1", skill="whole_numbers")]}
    recs = recommend(st, by_skill, [], NOW, CFG, prerequisites=[("whole_numbers", prereq_state)])
    assert recs[0].resource.resource_id == "pre1"
    assert recs[0].for_skill == "whole_numbers"
    assert recs[0].trigger == STUCK
    assert "builds on whole_numbers" in recs[0].reason


def test_stuck_with_no_prerequisite_state_is_weak():
    st = state(status="practising", stuck=True, seen={"a": 1})
    by_skill = {SKILL: [res("own1")], "whole_numbers": [res("pre1", skill="whole_numbers")]}
    recs = recommend(st, by_skill, [], NOW, CFG, prerequisites=[("whole_numbers", None)])
    assert recs[0].for_skill == "whole_numbers"


def test_stuck_with_proven_prerequisite_uses_own_resources():
    st = state(status="practising", stuck=True, seen={"a": 1})
    proven_pre = state(skill_id="whole_numbers", status="proven")
    by_skill = {SKILL: [res("own1")], "whole_numbers": [res("pre1", skill="whole_numbers")]}
    recs = recommend(st, by_skill, [], NOW, CFG, prerequisites=[("whole_numbers", proven_pre)])
    assert [r.resource.resource_id for r in recs] == ["own1"]
    assert recs[0].for_skill == SKILL


def test_dismissed_resource_never_returns_and_next_rotates_in():
    st = state(status="new")
    by_skill = {SKILL: [res("n1", weight=0.9), res("n2", weight=0.5), res("n3", weight=0.2)]}
    first = recommend(st, by_skill, [], NOW, CFG)
    assert [r.resource.resource_id for r in first] == ["n1", "n2"]
    events = [ev("n1", "dismissed", days_ago=30)]
    second = recommend(st, by_skill, events, NOW, CFG)
    assert [r.resource.resource_id for r in second] == ["n2", "n3"]


def test_recently_completed_goes_behind_others():
    st = state(status="new")
    by_skill = {SKILL: [res("n1", weight=0.9), res("n2", weight=0.5)]}
    events = [ev("n1", "completed", days_ago=2)]
    recs = recommend(st, by_skill, events, NOW, CFG)
    assert [r.resource.resource_id for r in recs] == ["n2", "n1"]


def test_long_video_dropped_when_short_note_exists_but_kept_when_alone():
    st = state(status="new")
    long_video = res("v1", role="video", source="external", minutes=35.0)
    short_note = res("n1", role="note", minutes=5.0)
    recs = recommend(st, {SKILL: [long_video, short_note]}, [], NOW, CFG)
    assert [r.resource.resource_id for r in recs] == ["n1"]

    alone = recommend(st, {SKILL: [long_video]}, [], NOW, CFG)
    assert [r.resource.resource_id for r in alone] == ["v1"]
    assert alone[0].reason.endswith("(35 min).")


def test_diversity_brings_a_different_role_into_second_place():
    st = state(status="practising", seen={"a": 1}, recent=SCAFFOLD_RECENT)
    by_skill = {SKILL: [res("n1", weight=0.9), res("n2", weight=0.8), res("v1", role="video", source="external")]}
    recs = recommend(st, by_skill, [], NOW, CFG)
    assert [r.resource.resource_id for r in recs] == ["n1", "v1"]
    assert [r.rank for r in recs] == [1, 2]


def test_recommend_is_deterministic():
    st = state(status="practising", seen={"a": 1}, recent=SCAFFOLD_RECENT)
    by_skill = {SKILL: [res("n1", weight=0.5), res("n2", weight=0.5), res("v1", role="video", source="external"),
                        res("t1", role="teach", source="external", minutes=None)]}
    events = [ev("n2", "shown", days_ago=1), ev("n2", "shown", days_ago=2), ev("n2", "shown", days_ago=3)]
    first = [r.to_dict() for r in recommend(st, by_skill, events, NOW, CFG)]
    second = [r.to_dict() for r in recommend(st, by_skill, events, NOW, CFG)]
    assert first == second
    assert first and first[0]["rank"] == 1


def test_lapse_trigger_then_expires_after_window():
    st = state(status="practising", lapses=1, episode_attempts=1, seen={"a": 1}, recent=[(True, 0.4)])
    assert select_trigger(st, CFG) == LAPSE
    recs = recommend(st, {SKILL: [res("n1")]}, [], NOW, CFG)
    assert recs[0].trigger == LAPSE
    later = state(status="practising", lapses=1, episode_attempts=3, seen={"a": 1}, recent=[(True, 0.4)])
    assert select_trigger(later, CFG) == NONE


def test_primer_on_a_new_skill():
    st = state(status="new")
    assert select_trigger(st, CFG) == PRIMER
    recs = recommend(st, {SKILL: [res("n1", minutes=4.0)]}, [], NOW, CFG)
    assert recs[0].trigger == PRIMER
    assert recs[0].reason == "Optional: a short read before your first question on this skill (4 min)."


def test_to_dict_flattens_resource_fields():
    st = state(status="new")
    rec = recommend(st, {SKILL: [res("n1")]}, [], NOW, CFG)[0]
    d = rec.to_dict()
    assert d["resource_id"] == "n1"
    assert d["for_skill"] == SKILL
    assert d["trigger"] == PRIMER
    assert d["rank"] == 1
    assert d["url"] is None
