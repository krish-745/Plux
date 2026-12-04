"""Sprint 5: the three gaps closed after the first build: the coverage boundary, T3 holds, T4 options."""

import copy

import pytest

from experiments.prototype_1_3 import coverage as cov_mod
from experiments.prototype_1_3.demo import ev, fresh
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.rules import DEFAULT_RULES
from experiments.prototype_1_3.schemas import Calibration
from experiments.prototype_1_3.verify import verify_plan


def plan_of(b, sid):
    return b.store.latest_plan(sid)[1]


def buddy_from(seed, students, **kw):
    st = Store(KnowledgeGraph(seed), Calibration())
    st.reset_all(students)
    return Buddy(st, **kw)


def assert_no_empty_delta(b, sid):
    """Every saved version must show what changed in the plan."""
    for h in b.store.plan_history(sid):
        d = h["delta"]
        shown = [
            k
            for k in (
                "added_courses",
                "removed_courses",
                "moved_courses",
                "inserted_micro_bundles",
                "pruned_micro_bundles",
                "updated_micro_bundles",
                "unverified",
                "held",
                "released",
                "options",
                "options_withdrawn",
                "coverage",
                "other_changes",
            )
            if d.get(k)
        ]
        assert shown, f"version {h['version']} ({h['trigger']}) has an empty delta"


# ---------------- coverage boundary ----------------


def test_full_coverage_needs_a_reviewed_goal_and_names_eligibility_limits_apart():
    b = fresh("ra4kt")
    out = b.initial_plan("riya")
    c = plan_of(b, "riya")["coverage"]
    assert c["level"] == "full" and c["reviewed"]
    assert c["topics"]["self_paced"] == ["micro_sql_basics", "micro_sql_joins"] and not c["topics"]["no_material"]
    # the CGPA cut-off is a limit on this student, not a hole in the catalogue
    (lim,) = c["limits"]
    assert lim["course"] == "CS302" and lim["needs_cgpa"] == 7.5 and lim["cgpa"] == 7.4
    text = out["explanation"]["text"]
    assert "Coverage of GOAL_SWE: full" in text and "needs a CGPA of 7.5 (yours is 7.4)" in text
    assert out["delta"].coverage == c


def test_unreviewed_goal_is_never_called_full():
    b = fresh("ra4kt")
    out = b.initial_plan("kabir")  # GOAL_DATA_ANALYTICS declares nothing about what lies outside
    c = plan_of(b, "kabir")["coverage"]
    assert c["level"] == "unreviewed" and not c["reviewed"]
    assert "not reviewed" in out["explanation"]["text"]


def test_partial_coverage_states_the_boundary():
    b = fresh("ra4kt")
    b.initial_plan("kabir")
    out = b.change_goal("kabir", "GOAL_UPSC")
    plan = plan_of(b, "kabir")
    c = plan["coverage"]
    assert c["level"] == "partial" and c["no_topic_map"]
    assert c["courses"]["planned"] == ["HS301"]
    assert "current affairs" in c["outside_catalogue"]
    text = out["explanation"]["text"]
    assert "Coverage of GOAL_UPSC: partial" in text and "the course HS301" in text
    for area in c["outside_catalogue"]:
        assert area in text
    assert "partial route" in text
    assert plan["week"]["blocks"] == []  # nothing invented to fill the week
    assert out["delta"].coverage["level"] == "partial"


def _seed_without_material(topic="micro_graphs_discrete", course="MA204"):
    seed, students = mock_seed()
    seed["resources"] = [r for r in seed["resources"] if r["micro"] != topic]
    for c in seed["courses"]:
        if c["code"] == course:
            c["teaches"] = {k: v for k, v in c["teaches"].items() if k != topic}
    return seed, students


def test_topic_with_no_course_and_no_material_is_listed_not_silently_dropped():
    seed, students = _seed_without_material()
    b = buddy_from(seed, students)
    out = b.initial_plan("riya")
    plan = plan_of(b, "riya")
    assert plan["coverage"]["level"] == "partial"
    assert plan["coverage"]["topics"]["no_material"] == ["micro_graphs_discrete"]
    assert "any course or material for micro_graphs_discrete" in out["explanation"]["text"]
    assert "micro_graphs_discrete" not in [x["micro"] for x in plan["week"]["blocks"]]


def test_goal_with_nothing_in_the_catalogue_is_none():
    seed, students = mock_seed()
    seed["goals"].append(dict(id="GOAL_DESIGN", name="Designer", targets={}, weights={}, milestones=[]))
    b = buddy_from(seed, students)
    b.initial_plan("meher")
    out = b.change_goal("meher", "GOAL_DESIGN")
    assert plan_of(b, "meher")["coverage"]["level"] == "none"
    assert "there is no route to give" in out["explanation"]["text"]


def test_admin_adding_a_course_moves_the_boundary():
    seed, students = _seed_without_material()
    b = buddy_from(seed, students)
    b.initial_plan("meher")
    assert plan_of(b, "meher")["coverage"]["level"] == "partial"
    out = b.admin_add_course(
        dict(
            code="MA210",
            title="Graph Theory",
            credits=3,
            semester_offered="Both",
            course_type="Core",
            teaches={"micro_graphs_discrete": 1.0},
        ),
        ["meher"],
    )["meher"]
    c = plan_of(b, "meher")["coverage"]
    assert c["level"] == "full" and "micro_graphs_discrete" in c["topics"]["via_course"]
    assert out["delta"].coverage["level"] == "full" and "MA210" in out["delta"].added_courses


def test_coverage_does_not_churn_on_ordinary_events():
    b = fresh("ra4kt")
    b.initial_plan("riya")
    out = b.process_event(ev("riya", "micro_recursion", 35, 1))
    assert out["changed"] and out["delta"].coverage is None  # unchanged, so not repeated


def test_verifier_rejects_overstated_coverage():
    b = fresh("ra4kt")
    b.initial_plan("kabir")
    b.change_goal("kabir", "GOAL_UPSC")
    p, S = b.store.profile("kabir"), b.store.states("kabir")
    plan = copy.deepcopy(plan_of(b, "kabir"))
    assert verify_plan(plan, p, b.kg, S, DEFAULT_RULES) == []
    plan["coverage"]["level"] = "full"
    assert any("coverage says full" in x for x in verify_plan(plan, p, b.kg, S, DEFAULT_RULES))
    plan = copy.deepcopy(plan_of(b, "kabir"))
    plan["coverage"]["outside_catalogue"].remove("current affairs")
    assert any("declared gap: current affairs" in x for x in verify_plan(plan, p, b.kg, S, DEFAULT_RULES))
    # an unreviewed goal claimed as full
    b.change_goal("kabir", "GOAL_DATA_ANALYTICS")
    plan = copy.deepcopy(plan_of(b, "kabir"))
    plan["coverage"]["level"] = "full"
    assert any("nobody has reviewed" in x for x in verify_plan(plan, b.store.profile("kabir"), b.kg, S, DEFAULT_RULES))


def test_coverage_is_a_pure_function_of_catalogue_and_plan():
    b = fresh("ra4kt")
    b.initial_plan("riya")
    p = b.store.profile("riya")
    plan = plan_of(b, "riya")
    sems = {int(s): cs for s, cs in plan["semesters"].items()}
    again = cov_mod.coverage(b.kg.goals[p.goal_id], b.kg, p, sems, plan["excluded"])
    assert again == plan["coverage"] == cov_mod.coverage(b.kg.goals[p.goal_id], b.kg, p, sems, plan["excluded"])


# ---------------- T3: completed but not proven ----------------

MODES = ("routine", "proven", "bridge_pass")
GATES = ("micro_arrays", "micro_pointers", "micro_call_stack")


def week(b, sid):
    return plan_of(b, sid)["week"]


def lessons(b, sid):
    return [x["micro"] for x in week(b, sid)["blocks"] if x["reason"] == "GOAL_PATH"]


def held(b, sid):
    return {h["micro"]: h["waiting_on"] for h in week(b, sid)["held"]}


def started(mode, sid="riya"):
    b = fresh("ra4kt")
    b.rules["t3_unlock"] = mode
    b.initial_plan(sid)
    return b


@pytest.mark.parametrize("mode", MODES)
def test_t3_holds_what_depends_on_a_completed_but_unproven_topic(mode):
    b = started(mode)
    w = week(b, "riya")
    assert w["unverified"] == list(GATES)  # passed CS101, never checked
    assert held(b, "riya") == {
        "micro_recursion": ["micro_call_stack"],  # the nearest unproven check, not the whole chain
        "micro_trees": ["micro_call_stack"],
        "micro_dp_memoization": ["micro_call_stack"],
        "micro_graphs_discrete": ["micro_call_stack"],
        "micro_sql_basics": ["micro_arrays"],
        "micro_sql_joins": ["micro_arrays"],
    }
    assert lessons(b, "riya") == ["micro_sets_logic"]  # the one topic that waits on nothing
    p, S = b.store.profile("riya"), b.store.states("riya")
    assert verify_plan(plan_of(b, "riya"), p, b.kg, S, b.rules) == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("sid", ["riya", "kabir", "meher"])
def test_nothing_waits_on_a_check_that_is_not_in_the_week(mode, sid):
    b = started(mode, sid)
    w = week(b, sid)
    in_week = {x["micro"] for x in w["blocks"]}
    for h in w["held"]:
        assert set(h["waiting_on"]) <= in_week, h


def test_checks_get_time_before_lessons():
    # Kabir has 4 hours; his linear-algebra checks come late in graph order and used to be squeezed out
    b = started("routine", "kabir")
    checks = {x["micro"] for x in week(b, "kabir")["blocks"] if x["reason"] == "BRIDGE_VERIFY"}
    assert checks == {"micro_arrays", "micro_vectors", "micro_matrices", "micro_eigenvalues"}
    assert week(b, "kabir")["minutes"] <= week(b, "kabir")["budget_minutes"]


def test_a_check_is_fifteen_minutes_for_three_items_and_shrinks_as_they_are_done():
    b = started("routine")
    first = next(x for x in week(b, "riya")["blocks"] if x["micro"] == "micro_call_stack")
    assert first["checks_left"] == 3 and sum(i["minutes"] for i in first["items"]) == 15
    out = b.process_event(ev("riya", "micro_call_stack", 75, 1))
    after = next(x for x in week(b, "riya")["blocks"] if x["micro"] == "micro_call_stack")
    assert after["checks_left"] == 2 and sum(i["minutes"] for i in after["items"]) == 10
    (u,) = out["delta"].updated_micro_bundles
    assert (u["micro"], u["minutes_from"], u["minutes_to"], u["checks_left"]) == ("micro_call_stack", 15, 10, 2)
    assert "2 checks left" in out["explanation"]["text"]


def test_routine_rule_opens_dependents_after_three_passes_and_keeps_the_flag():
    b = started("routine")
    for t in (1, 2):
        b.process_event(ev("riya", "micro_call_stack", 75, t))
        assert "micro_recursion" in held(b, "riya")
    out = b.process_event(ev("riya", "micro_call_stack", 75, 3))
    s = b.store.state("riya", "micro_call_stack")
    assert s.routine_unlocked and not s.proficiency_demonstrated  # 75% never reaches the lower-bound bar
    assert "micro_recursion" not in held(b, "riya") and "micro_recursion" in lessons(b, "riya")
    assert "micro_recursion" in out["delta"].released
    assert "Now open: " in out["explanation"]["text"]
    # still flagged, still checked, and what waits on Arrays still waits
    assert "micro_call_stack" in week(b, "riya")["unverified"]
    assert any(x["micro"] == "micro_call_stack" and x["reason"] == "BRIDGE_VERIFY" for x in week(b, "riya")["blocks"])
    assert held(b, "riya")["micro_sql_basics"] == ["micro_arrays"]


def test_proven_rule_is_slow_at_75_percent_and_never_opens_at_70():
    # the numbers that made "proven" a poor default: the goal itself only asks for 0.70
    b = started("proven")
    for t in range(1, 15):
        b.process_event(ev("riya", "micro_call_stack", 75, t))
    assert "micro_recursion" in held(b, "riya")  # 14 checks at 75% and still shut
    b.process_event(ev("riya", "micro_call_stack", 75, 15))
    assert "micro_recursion" in lessons(b, "riya")  # the 15th opens it
    b = started("proven")
    for t in range(1, 61):
        b.process_event(ev("riya", "micro_call_stack", 70, t))
    assert "micro_recursion" in held(b, "riya")  # 60 checks at exactly the goal's level: never
    b = started("proven")
    outs = [b.process_event(ev("riya", "micro_call_stack", 95, t)) for t in range(1, 4)]
    assert "T1_FAST_FORWARD_SKIP" in outs[-1]["triggers"]
    assert "micro_recursion" in lessons(b, "riya") and "micro_call_stack" not in week(b, "riya")["unverified"]


def test_bridge_pass_rule_opens_after_one_clear_pass():
    b = started("bridge_pass")
    b.process_event(ev("riya", "micro_arrays", 65, 1))  # not a clear pass
    assert "micro_sql_basics" in held(b, "riya")
    b.process_event(ev("riya", "micro_arrays", 80, 2))
    assert "micro_sql_basics" in lessons(b, "riya")
    assert "micro_arrays" in week(b, "riya")["unverified"]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("score", [20, 45, 60])
def test_a_failed_or_middling_check_never_releases_dependents(mode, score):
    # 20%: a clear fail (T2 takes over). 45%: a miss that may not trip T2. 60%: neither pass nor miss.
    b = started(mode, "kabir")
    assert held(b, "kabir")["micro_sql_basics"] == ["micro_arrays"]
    out = b.process_event(ev("kabir", "micro_arrays", score, 1))
    w = week(b, "kabir")
    assert "micro_sql_basics" not in [x["micro"] for x in w["blocks"]]
    assert "micro_sql_basics" in held(b, "kabir") or "micro_sql_basics" in w["deferred"]
    if "T2_MICRO_STRUGGLE" not in out["triggers"] and score < 50:
        # the check was failed without tripping T2: Arrays gets its lesson back, and still gates
        assert "micro_arrays" in lessons(b, "kabir") and held(b, "kabir")["micro_sql_basics"] == ["micro_arrays"]


def test_t3_fires_on_a_completion_and_the_delta_says_what_it_did():
    b = started("routine", "meher")  # Meher has taken no course: nothing is flagged yet
    assert week(b, "meher")["unverified"] == [] and "micro_pointers" in lessons(b, "meher")
    e = ev("meher", "micro_arrays", 0, 1, signal="module_completion")
    out = b.process_event(e)
    assert out["triggers"] == ["T3_COMPLETED_UNVERIFIED"]
    d = out["delta"]
    assert d.unverified == ["micro_arrays"]
    assert any(x["micro"] == "micro_arrays" and x["reason"] == "BRIDGE_VERIFY" for x in d.inserted_micro_bundles)
    assert "micro_arrays (GOAL_PATH)" in d.pruned_micro_bundles
    waits = {h["micro"]: h["waiting_on"] for h in d.held}
    assert waits["micro_pointers"] == ["micro_arrays"] and waits["micro_recursion"] == ["micro_arrays"]
    text = out["explanation"]["text"]
    assert "Marked completed but not yet proven: micro_arrays" in text and "Waiting until a check is passed" in text
    assert "micro_pointers" not in lessons(b, "meher")


def test_remediation_path_is_not_held_by_t3():
    b = started("routine")
    b.process_event(ev("riya", "micro_recursion", 35, 1))  # T2: the path runs through three flagged topics
    reasons = [x["reason"] for x in week(b, "riya")["blocks"]]
    assert reasons[:4] == ["REMEDIATE:micro_recursion"] * 4
    assert held(b, "riya") == {"micro_sql_basics": ["micro_arrays"], "micro_sql_joins": ["micro_arrays"]}
    assert "micro_arrays" in {x["micro"] for x in week(b, "riya")["blocks"]}  # it can still be cleared


def test_verifier_rejects_a_lesson_on_a_held_topic_and_a_wrong_hold():
    b = started("routine")
    p, S = b.store.profile("riya"), b.store.states("riya")
    plan = copy.deepcopy(plan_of(b, "riya"))
    plan["week"]["blocks"].append(
        {
            "micro": "micro_recursion",
            "reason": "GOAL_PATH",
            "items": [{"id": "ex_recursion_practice", "activity": "active_exercise", "minutes": 40, "passive": False}],
        }
    )
    assert any(
        "micro_recursion is planned while it waits on the check for micro_call_stack" in x
        for x in verify_plan(plan, p, b.kg, S, b.rules)
    )
    plan = copy.deepcopy(plan_of(b, "riya"))
    plan["week"]["held"][0]["waiting_on"] = ["micro_arrays"]
    assert any("is held on" in x for x in verify_plan(plan, p, b.kg, S, b.rules))
    # a partial plan and rules without the key are still accepted
    assert verify_plan({"week": plan_of(b, "riya")["week"]}, p, b.kg, S, {}) == []


def test_admin_can_change_the_unlock_rule_and_it_takes_effect():
    b = started("routine")
    b.process_event(ev("riya", "micro_arrays", 80, 1))
    assert "micro_sql_basics" in held(b, "riya")  # one pass is not enough under the routine rule
    out = b.admin_change_rule("t3_unlock", "bridge_pass", ["riya"])["riya"]
    assert out["changed"] and "micro_sql_basics" in out["delta"].released
    with pytest.raises(ValueError):
        b.admin_change_rule("t3_unlock", "whenever", ["riya"])
    with pytest.raises(KeyError):
        b.admin_change_rule("no_such_rule", 1, ["riya"])


@pytest.mark.parametrize("mode", MODES)
def test_editing_a_check_score_matches_submitting_it(mode):
    live = started(mode)
    for t, s in enumerate([80, 80, 80], 1):
        live.process_event(ev("riya", "micro_arrays", s, t))
    b = started(mode)
    for t, s in enumerate([30, 80, 80], 1):
        b.process_event(ev("riya", "micro_arrays", s, t))
    b.admin_edit_score("riya", 1, 80)
    assert b.store.states("riya") == live.store.states("riya")
    assert week(b, "riya") == week(live, "riya")


def test_planned_courses_stay_in_the_semesters_while_topics_wait():
    # eligibility for CS201 is the institute's rule (CS101 passed); a pending check does not remove it
    b = started("routine")
    assert plan_of(b, "riya")["semesters"]["3"] == ["CS201"]
    assert "micro_recursion" in held(b, "riya")


def test_t3_history_has_no_empty_delta():
    b = started("routine")
    for t in range(1, 4):
        b.process_event(ev("riya", "micro_call_stack", 75, t))
    b.process_event(ev("riya", "micro_arrays", 45, 4))
    b.process_event(ev("riya", "micro_trees", 0, 5, signal="module_completion"))
    b.admin_change_rule("t3_unlock", "proven", ["riya"])
    assert len(b.store.plan_history("riya")) >= 5
    assert_no_empty_delta(b, "riya")


# ---------------- T4: interest and evidence disagree ----------------

REC = "micro_recursion"


def diverged(sid="meher", topic=REC, n=4, score=30):
    b = fresh("ra4kt")
    b.initial_plan(sid)
    outs = [b.process_event(ev(sid, topic, score, t)) for t in range(1, n + 1)]
    return b, outs


def test_t4_offer_reaches_the_plan_the_delta_and_the_explanation():
    b, outs = diverged()
    assert "T4_INTEREST_EVIDENCE_DIVERGENCE" not in outs[2]["triggers"]  # three results are not enough
    assert "T4_INTEREST_EVIDENCE_DIVERGENCE" in outs[3]["triggers"]
    offer = plan_of(b, "meher")["options"][REC]
    assert offer["A_close_gap"]["path"][-1] == REC and offer["A_close_gap"]["target_level"] == 0.75
    assert offer["B_pivot"] == {"goal": "GOAL_DATA_ANALYTICS", "still_needs_topic": False}
    d = outs[3]["delta"].options[REC]
    assert d["n"] == 4 and d["required"] == 0.70 and d["p_reach"] < 0.20
    assert d["A_close_gap"]["path_minutes"] > 0 and d["A_close_gap"]["est_strong_results"] >= 1
    assert d["A_close_gap"]["before_courses"] == ["CS201", "MA204"]
    text = outs[3]["explanation"]["text"]
    for needle in (
        "needs micro_recursion at 0.70",
        "After 4 assessed results",
        "Option A, close the gap",
        "Option B, change goal to GOAL_DATA_ANALYTICS",
        "Nothing changes until you choose",
    ):
        assert needle in text, needle


def test_option_b_does_not_pass_off_a_prior_as_evidence():
    b, outs = diverged()
    bp = outs[3]["delta"].options[REC]["B_pivot"]
    assert bp["fit"]["assessed"] == 0 and bp["fit"]["topics"] == 6  # Meher has no results on that goal at all
    assert "assessed results on 0 of its 6 topics" in outs[3]["explanation"]["text"]
    assert bp["fit"]["fit"] < 0.70  # a lower bound, not the 0.75 cohort prior


def test_an_open_offer_does_not_create_a_version_on_every_result():
    b, outs = diverged(n=4)
    v = outs[3]["version"]
    more = [b.process_event(ev("meher", REC, 30, t)) for t in (5, 6)]
    assert [m["changed"] for m in more] == [False, False] and more[-1]["version"] == v
    # the numbers still move, in the live view
    assert b.options("meher")[REC]["p_reach"] < outs[3]["delta"].options[REC]["p_reach"]


def test_the_cost_of_option_a_comes_from_replaying_the_engine():
    b, _ = diverged()
    n = b.options("meher")[REC]["A_close_gap"]["est_strong_results"]
    s = b.store.state("meher", REC)
    from experiments.prototype_1_3 import kt_engine as kt

    for _ in range(n):
        assert s.predicted_mean < 0.75
        s = kt.update_skill(s, 0.90, 1.8, None, s.last_timestamp_days + 1, b.store.calib)
    assert s.predicted_mean >= 0.75


def test_choosing_a_keeps_the_gap_work_until_075_and_is_remembered():
    b, _ = diverged()
    out = b.choose_option("meher", "A")
    plan = plan_of(b, "meher")
    assert plan["decisions"] == {"GOAL_SWE:micro_recursion": "A"} and plan["options"] == {}
    assert out["delta"].decisions == {"GOAL_SWE:micro_recursion": "A"}
    assert "Decision recorded: option A" in out["explanation"]["text"]
    # still diverging on the next weak result, but the offer is not made again
    again = b.process_event(ev("meher", REC, 30, 6))
    assert "T4_INTEREST_EVIDENCE_DIVERGENCE" in again["triggers"] and plan_of(b, "meher")["options"] == {}
    # one pass ends T2's remediation; the gap work goes on under its own label, and dependents still wait
    b.process_event(ev("meher", REC, 95, 7))
    w = plan_of(b, "meher")["week"]
    assert plan_of(b, "meher")["remediation"] == {}
    assert any(x["micro"] == REC and x["reason"] == "CLOSE_GAP:micro_recursion" for x in w["blocks"])
    assert "micro_trees" in w["deferred"]
    # it ends when the estimate reaches 0.75, and says so
    done = None
    for t in range(8, 40):
        out = b.process_event(ev("meher", REC, 95, t))
        if plan_of(b, "meher")["decisions"]["GOAL_SWE:micro_recursion"] == "A_DONE":
            done = out
            break
    assert done is not None and b.store.state("meher", REC).predicted_mean >= 0.75
    assert done["delta"].decisions == {"GOAL_SWE:micro_recursion": "A_DONE"}
    assert "option A is complete" in done["explanation"]["text"]
    assert not any(x["reason"].startswith("CLOSE_GAP") for x in plan_of(b, "meher")["week"]["blocks"])


def test_choosing_b_switches_goal_exactly_as_previewed():
    b, outs = diverged()
    preview = outs[3]["delta"].options[REC]["B_pivot"]
    before = b.store.states("meher")
    out = b.choose_option("meher", "B")
    assert out["delta"].trigger_code == "T6_GOAL_SWITCH"
    assert b.store.profile("meher").goal_id == "GOAL_DATA_ANALYTICS"
    assert b.store.states("meher") == before  # everything learned carries over
    assert out["delta"].added_courses == preview["courses_added"]
    assert out["delta"].removed_courses == preview["courses_removed"]
    assert out["delta"].coverage["level"] == preview["coverage_level"]
    plan = plan_of(b, "meher")
    assert plan["decisions"] == {"GOAL_SWE:micro_recursion": "B"} and plan["options"] == {}
    assert "Decision recorded: option B" in out["explanation"]["text"]


def test_choose_option_rejects_bad_requests():
    b = fresh("ra4kt")
    b.initial_plan("meher")
    with pytest.raises(ValueError, match="no offers are open"):
        b.choose_option("meher", "A")
    b, _ = diverged()
    with pytest.raises(ValueError, match="'A' or 'B'"):
        b.choose_option("meher", "C")
    with pytest.raises(ValueError, match="no open offer"):
        b.choose_option("meher", "A", "micro_trees")


def test_offer_is_withdrawn_when_the_evidence_recovers():
    b, _ = diverged()
    out = None
    for t in range(5, 30):
        out = b.process_event(ev("meher", REC, 95, t))
        if REC not in plan_of(b, "meher")["options"]:
            break
    assert out["delta"].options_withdrawn == [REC]
    assert "No longer on offer, because the evidence or the goal changed" in out["explanation"]["text"]
    assert plan_of(b, "meher")["decisions"] == {}


def test_a_goal_switch_drops_the_old_goals_offers():
    b, _ = diverged()
    out = b.change_goal("meher", "GOAL_DATA_ANALYTICS")  # that goal does not need Recursion
    assert plan_of(b, "meher")["options"] == {} and out["delta"].options_withdrawn == [REC]
    b.change_goal("meher", "GOAL_SWE")  # back again: the evidence still says the same, so the offer returns
    assert REC in plan_of(b, "meher")["options"]


def test_admin_edit_that_makes_a_fourth_weak_result_matches_submitting_it():
    live, _ = diverged(n=4)
    b = fresh("ra4kt")
    b.initial_plan("meher")
    for t, s in enumerate([30, 30, 30, 90], 1):
        b.process_event(ev("meher", REC, s, t))
    assert plan_of(b, "meher")["options"] == {}
    out = b.admin_edit_score("meher", 4, 30)
    assert b.store.states("meher") == live.store.states("meher")
    assert plan_of(b, "meher")["options"] == plan_of(live, "meher")["options"]
    assert week(b, "meher") == week(live, "meher")
    assert out["delta"].options[REC]["n"] == 4 and "Option A" in out["explanation"]["text"]


def test_a_pivot_that_still_needs_the_topic_says_so_and_ranks_last():
    # micro_sql_joins is in both mock goals with topics, so the only pivot does not escape it
    b, outs = diverged(topic="micro_sql_joins")
    offer = plan_of(b, "meher")["options"]["micro_sql_joins"]
    assert offer["B_pivot"] == {"goal": "GOAL_DATA_ANALYTICS", "still_needs_topic": True}
    assert "it also needs micro_sql_joins, so the gap stays" in outs[3]["explanation"]["text"]
    # add a goal that does not need it: it wins even with a weaker fit
    seed, students = mock_seed()
    seed["goals"].append(dict(id="GOAL_MATHS", name="Maths", targets={"micro_vectors": 0.7}, weights={}, milestones=[]))
    b = buddy_from(seed, students)
    b.initial_plan("meher")
    for t in range(1, 5):
        b.process_event(ev("meher", "micro_sql_joins", 30, t))
    assert plan_of(b, "meher")["options"]["micro_sql_joins"]["B_pivot"] == {
        "goal": "GOAL_MATHS",
        "still_needs_topic": False,
    }


def test_two_diverging_topics_get_two_offers_and_need_a_named_choice():
    b, _ = diverged()
    for t in range(5, 9):
        b.process_event(ev("meher", "micro_sql_joins", 30, t))
    assert sorted(plan_of(b, "meher")["options"]) == ["micro_recursion", "micro_sql_joins"]
    with pytest.raises(ValueError, match="name the topic"):
        b.choose_option("meher", "A")
    b.choose_option("meher", "A", "micro_sql_joins")
    assert sorted(plan_of(b, "meher")["options"]) == ["micro_recursion"]


def test_no_option_b_when_there_is_no_other_goal():
    seed, students = mock_seed()
    seed["goals"] = [g for g in seed["goals"] if g["id"] == "GOAL_SWE"]
    b = buddy_from(seed, [s for s in students if s["goal_id"] == "GOAL_SWE"])
    b.initial_plan("meher")
    outs = [b.process_event(ev("meher", REC, 30, t)) for t in range(1, 5)]
    assert plan_of(b, "meher")["options"][REC]["B_pivot"] is None
    assert "no other goal in the catalogue to offer as option B" in outs[3]["explanation"]["text"]
    with pytest.raises(ValueError, match="no option B"):
        b.choose_option("meher", "B")


def test_t4_history_is_deterministic_and_never_shows_an_empty_delta():
    dumps = []
    for _ in range(2):
        b, _ = diverged()
        b.choose_option("meher", "A")
        for t in range(6, 12):
            b.process_event(ev("meher", REC, 95, t))
        b.change_goal("meher", "GOAL_UPSC")
        assert_no_empty_delta(b, "meher")
        dumps.append(b.store.dump())
    assert dumps[0] == dumps[1]


class _RecordingLLM:
    def __init__(self, text):
        self.text, self.seen = text, None

    def complete_text(self, *, system, user):
        self.seen = user
        return self.text


def test_options_and_coverage_are_written_in_code_even_when_an_llm_narrates():
    from experiments.prototype_1_3.narrate import narrate

    b, outs = diverged()
    llm = _RecordingLLM("Your Recursion results are low, so the plan now offers two ways forward.")
    r = narrate(outs[3]["delta"], llm)
    assert r["source"] == "llm" and r["text"].startswith("Your Recursion results are low")
    assert "Option A, close the gap" in r["text"] and "on this evidence the chance of reaching 0.70" in r["text"]
    assert '"options"' not in llm.seen and '"coverage"' not in llm.seen  # the model is never asked to word them
    first = fresh("ra4kt").initial_plan("riya")["delta"]
    r = narrate(first, _RecordingLLM("Here is your first plan."))
    assert "Coverage of GOAL_SWE: full" in r["text"]


def test_verifier_rejects_an_offer_that_names_things_outside_the_catalogue():
    b, _ = diverged()
    p, S = b.store.profile("meher"), b.store.states("meher")
    plan = copy.deepcopy(plan_of(b, "meher"))
    plan["options"][REC]["B_pivot"]["goal"] = "GOAL_ASTRONAUT"
    plan["options"][REC]["A_close_gap"]["path"].append("micro_magic")
    v = verify_plan(plan, p, b.kg, S, b.rules)
    assert any("unknown goal GOAL_ASTRONAUT" in x for x in v) and any("unknown topic micro_magic" in x for x in v)


def test_released_means_actually_open_not_moved_to_another_queue():
    # a failed Arrays check trips T2: what waited on the check now waits on the remediation instead
    b = started("routine")
    assert "micro_sql_basics" in held(b, "riya")
    out = b.process_event(ev("riya", "micro_arrays", 20, 1))
    assert "T2_MICRO_STRUGGLE" in out["triggers"]
    w = week(b, "riya")
    assert "micro_sql_basics" not in held(b, "riya") and "micro_sql_basics" in w["deferred"]
    assert out["delta"].released == [] and "Now open" not in out["explanation"]["text"]


def test_a_topic_that_moves_from_held_into_remediation_is_not_called_open():
    b = started("routine")
    assert "micro_recursion" in held(b, "riya")
    out = b.process_event(ev("riya", "micro_recursion", 35, 1))  # T2: Recursion joins its own remediation path
    assert any(
        x["micro"] == "micro_recursion" and x["reason"].startswith("REMEDIATE") for x in week(b, "riya")["blocks"]
    )
    assert out["delta"].released == [] and "Now open" not in out["explanation"]["text"]


def test_a_rejected_course_is_named_as_the_students_choice_in_the_coverage_statement():
    b = started("routine")
    out = b.reject_course("riya", "MA204")
    assert "MA204 would cover micro_graphs_discrete but you turned it down" in out["explanation"]["text"]
    assert plan_of(b, "riya")["coverage"]["level"] == "full"  # a student's choice is not a hole in the catalogue


def test_a_course_is_not_lost_because_its_prerequisite_teaches_nothing_the_goal_wants():
    # Meher has not taken CS101. Data analytics needs CS302 (SQL), which needs CS101, which teaches
    # nothing that goal lists. The solver used to drop CS302; option B's preview then said so too.
    b = fresh("ra4kt")
    b.initial_plan("meher")
    b.change_goal("meher", "GOAL_DATA_ANALYTICS")
    plan = plan_of(b, "meher")
    placed = {c: int(s) for s, cs in plan["semesters"].items() for c in cs}
    assert {"CS101", "CS302", "MA201", "ST202"} <= set(placed)
    assert placed["CS101"] < placed["CS302"] and placed["MA201"] < placed["ST202"]
    assert "CS302" not in plan["excluded"]
    assert "micro_sql_joins" in plan["coverage"]["topics"]["via_course"]


def test_a_course_that_only_moves_semester_shows_in_the_delta():
    from experiments.prototype_1_3 import macro

    b = started("routine")
    out = b.request_placement("riya", [macro.Request("MA204", 5)])
    assert out["delta"].moved_courses == [{"course": "MA204", "from": 4, "to": 5}]
    assert "Moved: MA204 (semester 4 -> 5)" in out["explanation"]["text"]
    assert_no_empty_delta(b, "riya")


def test_diff_names_differing_keys_when_nothing_else_shows():
    from experiments.prototype_1_3.orchestrator import diff

    old = {
        "week": {
            "blocks": [
                {"micro": "a", "reason": "GOAL_PATH", "items": []},
                {"micro": "b", "reason": "GOAL_PATH", "items": []},
            ]
        }
    }
    new = {"week": {"blocks": list(reversed(old["week"]["blocks"]))}}
    d = diff(old, new, 1, 2, "X", "reorder only", {}, [])
    assert d.other_changes == ["week", "week.blocks"] and d.shows_a_plan_change()


def test_routine_rule_stays_shut_when_the_latest_result_is_a_miss():
    # two strong results then a miss: the notes' routine gate is open (finding 2), the hold is not
    b = started("routine")
    for t, s in enumerate([95, 95, 45], 1):
        out = b.process_event(ev("riya", "micro_call_stack", s, t))
    st = b.store.state("riya", "micro_call_stack")
    assert st.routine_unlocked and st.consecutive_misses == 1 and "T2_MICRO_STRUGGLE" not in out["triggers"]
    assert held(b, "riya")["micro_recursion"] == ["micro_call_stack"]
    # the failed check turns Call stack back into a lesson, which itself waits on the Pointers check
    assert held(b, "riya")["micro_call_stack"] == ["micro_pointers"]
