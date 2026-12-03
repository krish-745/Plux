"""Sprint 4: orchestrator end to end, including the strong-vs-weak quiz comparison."""

import pytest

from experiments.prototype_1_3 import macro, triggers
from experiments.prototype_1_3.demo import ev, fresh, scenario
from experiments.prototype_1_3.narrate import check, narrate
from experiments.prototype_1_3.orchestrator import diff


def week_micro(b, sid="riya"):
    return [(x["micro"], x["reason"]) for x in b.store.latest_plan(sid)[1]["week"]["blocks"]]


@pytest.mark.parametrize("method", ["ra4kt", "baseline"])
def test_strong_vs_weak_quiz_cold_start(method):
    strong, s_out = scenario(method, "riya", 92, [])
    weak, w_out = scenario(method, "riya", 35, [])
    assert triggers.T2 in w_out["triggers"] and w_out["changed"]
    assert triggers.T2 not in s_out["triggers"]
    assert week_micro(strong) != week_micro(weak)
    reasons = [r for _, r in week_micro(weak)]
    assert reasons[0] == "REMEDIATE:micro_recursion"
    d = w_out["delta"]
    assert d.trigger_code == triggers.T2 and "micro_recursion" in d.kt_changes
    assert d.inserted_micro_bundles and "micro_trees" not in [m for m, _ in week_micro(weak)]


def test_strong_vs_weak_quiz_after_practice():
    strong, s_out = scenario("ra4kt", "riya", 92, [88, 88])
    weak, w_out = scenario("ra4kt", "riya", 35, [88, 88])
    assert s_out["triggers"] == [triggers.T1]
    # proving Recursion opens what was waiting behind it; on the weak branch it stays shut
    assert ("micro_trees", "GOAL_PATH") in week_micro(strong) and "micro_trees" in s_out["delta"].released
    assert ("micro_trees", "GOAL_PATH") not in week_micro(weak)
    # finding for T010 A1/A6: one weak quiz after good practice does not trigger with the notes' constants
    assert w_out["triggers"] == ["NO_TRIGGER"] and not w_out["changed"]
    assert week_micro(strong) != week_micro(weak)


def test_every_saved_plan_verifies_and_versions_increase():
    b, _ = scenario("ra4kt", "riya", 35, [])
    b.reject_course("riya", "MA204")
    b.request_placement("riya", [macro.Request("CS201", 5), macro.Request("MA204", 5)])
    b.change_goal("riya", "GOAL_DATA_ANALYTICS")
    b.admin_edit_score("riya", 1, 90)
    hist = b.store.plan_history("riya")
    assert [h["version"] for h in hist] == list(range(1, len(hist) + 1))
    assert [h["trigger"] for h in hist][0] == "INIT"
    assert {h["trigger"] for h in hist} >= {triggers.T2, triggers.T5, triggers.T6, triggers.T7}


def test_t5_impossible_request_is_explained():
    b = fresh("ra4kt")
    b.initial_plan("riya")
    p = b.store.profile("riya")
    p.registered_courses = []  # this test is about the mutex; the registration lock has its own test
    b.store.update_profile(p)
    before = b.store.plan_history("riya")
    out = b.request_placement("riya", [macro.Request("CS201", 5), macro.Request("MA204", 5)])
    assert out["error"] == "blocked"
    assert "MUTEX_CS201_MA204" in out["detail"]["blocked_by"]
    assert b.store.plan_history("riya") == before


def test_t6_goal_switch_keeps_skill_states():
    b, _ = scenario("ra4kt", "riya", 35, [])
    before = b.store.states("riya")
    out = b.change_goal("riya", "GOAL_DATA_ANALYTICS")
    assert b.store.states("riya") == before
    assert out["delta"].added_courses  # the new goal brings new courses


def test_t7_admin_rule_and_course_take_effect_next_call():
    b = fresh("ra4kt")
    b.initial_plan("riya")
    out = b.admin_change_rule("max_credits_per_sem", 0, ["riya"])["riya"]
    plan = b.store.latest_plan("riya")[1]
    assert all(not cs for s, cs in plan["semesters"].items() if int(s) != 3)
    assert out["changed"]
    b.admin_add_course(
        dict(
            code="CS210",
            title="Practical Databases",
            credits=3,
            semester_offered="Both",
            course_type="Core",
            teaches={"micro_sql_basics": 1.0, "micro_sql_joins": 1.0},
        ),
        ["riya"],
    )
    b.admin_change_rule("max_credits_per_sem", 8, ["riya"])
    placed = {c for cs in b.store.latest_plan("riya")[1]["semesters"].values() for c in cs}
    assert "CS210" in placed


def test_same_events_same_history():
    runs = []
    for _ in range(2):
        b, _ = scenario("ra4kt", "riya", 35, [70])
        b.reject_course("riya", "MA204")
        runs.append(b.store.dump())
    assert runs[0] == runs[1]


def test_no_change_means_no_new_version():
    b = fresh("ra4kt")
    b.initial_plan("riya")
    b.process_event(ev("riya", "micro_recursion", 35, 1))
    out = b.process_event(ev("riya", "micro_recursion", 35, 2))
    assert not out["changed"] and out["delta"] is None


class _LLM:
    def __init__(self, text=None, exc=None):
        self.text, self.exc = text, exc

    def complete_text(self, *, system, user):
        if self.exc:
            raise self.exc
        return self.text


def _delta():
    return diff({}, {"semesters": {"3": ["CS201"]}}, 0, 1, "INIT", "first plan", {}, [])


def test_narrator_falls_back_on_timeout_and_on_invented_codes():
    d = _delta()
    assert narrate(d, _LLM(exc=TimeoutError()))["source"] == "template"
    bad = narrate(d, _LLM(text="Take CS999 and micro_magic."))
    assert bad["source"] == "template" and bad["rejected"] == ["CS999", "micro_magic"]
    good = narrate(d, _LLM(text="Your first plan adds CS201 in semester 3."))
    assert good["source"] == "llm"
    assert check("CS201", {"x": "CS201"}) == []


@pytest.mark.parametrize("first,edited", [(92, 35), (35, 92)])
def test_admin_edit_matches_submitting_the_edited_score(first, edited):
    # T7 must follow the same T2 rule as a live event
    live = fresh("ra4kt")
    live.initial_plan("riya")
    live.process_event(ev("riya", "micro_recursion", edited, 1))
    b = fresh("ra4kt")
    b.initial_plan("riya")
    b.process_event(ev("riya", "micro_recursion", first, 1))
    b.admin_edit_score("riya", 1, edited)
    assert week_micro(b) == week_micro(live)
    assert b.store.states("riya") == live.store.states("riya")


def test_reset_undoes_catalogue_and_rule_edits():
    from experiments.prototype_1_3.graph import mock_seed

    b = fresh("ra4kt")
    first = b.initial_plan("riya")
    b.admin_add_course(
        dict(
            code="CS210",
            title="Practical Databases",
            credits=3,
            semester_offered="Both",
            course_type="Core",
            teaches={"micro_sql_basics": 1.0},
        ),
        ["riya"],
    )
    b.admin_change_rule("max_credits_per_sem", 0, ["riya"])
    b.reset_all(mock_seed()[1])
    assert "CS210" not in b.kg.courses and b.rules == macro.DEFAULT_RULES
    again = b.initial_plan("riya")
    other = fresh("ra4kt")
    other.initial_plan("riya")
    assert b.store.latest_plan("riya")[1] == other.store.latest_plan("riya")[1] and again["version"] == 1
    assert first["delta"] == again["delta"]


def test_finding_gate_opens_after_a_failed_quiz():
    # finding 2: after two 88% exercises, a 35% quiz leaves N=3 and P(L) >= 0.85, so routine_unlocked is True
    b, _ = scenario("ra4kt", "riya", 35, [88, 88])
    s = b.store.state("riya", "micro_recursion")
    assert s.assessments_taken == 3 and s.p_mastery >= 0.85 and s.routine_unlocked
    assert not s.proficiency_demonstrated  # lcb_25 still holds the stricter gate
