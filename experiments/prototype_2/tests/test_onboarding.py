"""Onboarding end to end on Postgres (ONBOARDING.md 8, steps 1 and 3 to 8): raw facts, the two answer flags, the course
card, the programme rule, the diagnostic, spreading, the student's own level and the skill map. Replay equals live."""

from __future__ import annotations

import itertools
import json
from datetime import timedelta

import psycopg
import pytest

from experiments.prototype_2 import store, tuner
from experiments.prototype_2.config import Config
from experiments.prototype_2.diagnostic import Diagnostic
from experiments.prototype_2.engine import Engine, replay
from experiments.prototype_2.evidence import AnswerEvent
from experiments.prototype_2.onboarding import KNOWN_G, LOCKED_G, PROVEN_G, READY_G, Onboarding
from experiments.prototype_2.prior import CourseGrade

from .conftest import T0

_ids = itertools.count()
QUICK = ("mcq", "msq", "short", "numeric")


def ans(student, q, correct, at, **kw):
    return AnswerEvent(f"o{next(_ids)}", student, q, correct, at, **kw)


def _use_config(pg, **changes):
    store.active_config(pg)
    pg.execute("UPDATE p2_config SET active = false WHERE active")
    pg.execute("""INSERT INTO p2_config (active, note, "values") VALUES (true, 'test', %s)""",
               (json.dumps({**Config().to_json(), **changes}),))
    pg.commit()


@pytest.fixture(scope="session")
def chain(pg_url) -> dict:
    """A requires chain low -> mid -> high (high needs mid, mid needs low), each with quick single-skill questions,
    and a skill unrelated to all three. Chosen by query, so the tests follow the graph."""
    with psycopg.connect(pg_url) as c:
        kg = store.KG(c)

        def qs(k):
            return [q for q, _ in kg.quick_questions(k, QUICK) if set(kg.tags(q)) == {k}]

        skills = sorted({r[0] for r in c.execute("SELECT DISTINCT canonical FROM kg_skill_canonical")})
        good = {k for k in skills if len(qs(k)) >= 3}
        for high in sorted(good):
            for mid in kg.prereqs(high):
                if mid not in good:
                    continue
                lows = [x for x in kg.prereqs(mid) if x in good and x not in kg.prereqs(high) and x != high]
                if lows:
                    low = lows[0]
                    near = set(kg.within(high, 4, True)) | set(kg.within(high, 4, False)) | {high}
                    near |= set(kg.within(low, 4, False)) | set(kg.within(low, 4, True))
                    far = next(k for k in sorted(good) if k not in near and not (kg.courses(k) &
                               (kg.courses(high) | kg.courses(mid) | kg.courses(low))))
                    return {"low": low, "mid": mid, "high": high, "far": far,
                            "q": {k: qs(k) for k in (low, mid, high, far)}}
    pytest.fail("no requires chain of three skills with quick questions in the graph")


# ------------------------------------------------------------------------------------------------ step 1

def test_facts_are_stamped_and_read_as_of_a_moment(pg):
    store.ensure_student(pg, "s")
    store.set_profile(pg, "s", T0, programme="cse", semester=3, hours_per_week=6)
    store.set_profile(pg, "s", T0 + timedelta(days=5), semester=4)
    store.set_goal(pg, "s", "goal_ai_engineer", T0)
    store.set_goal(pg, "s", "goal_software_engineer", T0, leading=True)
    store.set_goal(pg, "s", "goal_ai_engineer", T0 + timedelta(days=5), active=False)
    store.set_claim(pg, "s", "CSX02", "confident", T0)
    early, late = store.facts_at(pg, "s", T0 + timedelta(days=1)), store.facts_at(pg, "s", T0 + timedelta(days=9))
    assert early.profile.semester == 3 and late.profile.semester == 4 and late.profile.programme == "cse"
    assert late.profile.hours_per_week == 6
    assert [g.goal_id for g in early.goals] == ["goal_software_engineer", "goal_ai_engineer"]
    assert [g.goal_id for g in late.goals] == ["goal_software_engineer"]
    assert early.claims == {"CSX02": "confident"}
    assert store.facts_at(pg, "s", T0 - timedelta(days=1)).goals == ()
    hist = store.FactsHistory(pg, "s")  # what replay reads: the same facts without a query per event
    for d in (-1, 0, 1, 5, 9):
        assert hist.at(T0 + timedelta(days=d)) == store.facts_at(pg, "s", T0 + timedelta(days=d))


def test_not_covered_is_a_full_weight_miss_with_no_guessing(pg, bank):
    eng = Engine(pg)
    q = bank["mcq"][0]
    eng.on_event(ans("s", q, False, T0, hints=3, time_spent_s=1.0, expected_time_s=60.0, not_covered=True,
                     context="onboarding"))
    y, w, c, grade, ctx, ev = pg.execute(
        "SELECT y, weight, c, fsrs_grade, context, event FROM p2_answer_log").fetchone()
    assert (y, w, c, grade, ctx) == (0.0, 1.0, 0.0, 1, "onboarding")
    assert ev["not_covered"] is True
    with pytest.raises(ValueError):
        ans("s", q, True, T0, not_covered=True)


def test_not_covered_tells_more_than_a_wrong_mcq(pg, bank):
    """A wrong MCQ answer carries a guessing floor; "haven't covered" has none, so it is the surer evidence."""
    eng = Engine(pg)
    q = bank["mcq"][0]
    eng.on_event(ans("a", q, False, T0))
    eng.on_event(ans("b", q, False, T0, not_covered=True))
    a, b = eng.read("a", bank["skill"], T0), eng.read("b", bank["skill"], T0)
    assert b.var < a.var and b.theta <= a.theta + 1e-3


# ------------------------------------------------------------------------------------------------ step 3

def test_a_finished_course_starts_a_card_and_fog_grows_through_fsrs(pg, bank):
    eng = Engine(pg)
    eng.set_grades("s", [CourseGrade(bank["course"], 0.9, T0 - timedelta(days=5))])
    soon, late = eng.read("s", bank["skill"], T0), eng.read("s", bank["skill"], T0 + timedelta(days=300))
    assert soon.state.memory is not None and soon.recall < 1.0
    assert late.var > soon.var and late.theta == soon.theta  # forgetting is fog, never a lower mean
    eng.on_event(ans("s", bank["open"][0], True, T0))
    assert pg.execute("SELECT fsrs_review, fsrs_from_course FROM p2_answer_log").fetchone() == (True, True)
    eng.on_event(ans("s", bank["open"][1], True, T0 + timedelta(days=2)))
    assert pg.execute("SELECT count(*) FROM p2_answer_log WHERE fsrs_from_course").fetchone()[0] == 1


def test_the_tuner_leaves_out_cards_a_course_started(pg, bank):
    eng = Engine(pg)
    eng.set_grades("c", [CourseGrade(bank["course"], 0.9, T0 - timedelta(days=5))])
    for i, q in enumerate(bank["open"][:3]):
        eng.on_event(ans("c", q, True, T0 + timedelta(days=2 * i)))
        eng.on_event(ans("p", q, True, T0 + timedelta(days=2 * i)))
    h = tuner.histories(pg)
    assert "c" not in h and len(h["p"]) == 1


# ------------------------------------------------------------------------------------------------ step 4

def _core_for(pg, skill) -> tuple[str, int, str] | None:
    """(course, semester, programme): an earlier compulsory course that teaches the skill."""
    kg = store.KG(pg)
    for c, (sem, progs) in sorted(kg.core_courses().items()):
        if c in kg.courses(skill) and sem and sem >= 1 and progs:
            return c, sem, sorted(progs)[0]
    return None


def test_the_programme_rule_counts_earlier_compulsory_courses(pg, pg_url):
    kg = store.KG(pg)
    skill, hit = None, None
    for c, (sem, progs) in sorted(kg.core_courses().items()):
        sk = kg.course_skills(c)
        if sk and sem and progs:
            skill, hit = sk[0], (c, sem, sorted(progs)[0])
            break
    assert hit, "no compulsory course teaches a skill"
    course, sem, prog = hit
    eng = Engine(pg)
    store.set_profile(pg, "later", T0, programme=prog, semester=sem + 1)
    store.set_profile(pg, "same", T0, programme=prog, semester=sem)
    store.set_profile(pg, "backlog", T0, programme=prog, semester=sem + 1, not_passed=[course])
    later, same, backlog = (eng.read(s, skill, T0 + timedelta(hours=1)) for s in ("later", "same", "backlog"))
    assert f"programme:{course}" in later.prior_source and later.theta > same.theta
    assert "programme:" not in same.prior_source and "programme:" not in backlog.prior_source


def test_a_fact_learned_later_never_changes_an_earlier_start(pg, bank):
    """Stage B adds a grade after a skill already has answers: the stored state and its replay both ignore it."""
    eng = Engine(pg)
    eng.on_event(ans("s", bank["open"][0], True, T0))
    eng.set_grades("s", [CourseGrade(bank["course"], 0.95, T0 - timedelta(days=100))], "you_said",
                   recorded_at=T0 + timedelta(days=1))
    stored = store.load_states(pg, "s")
    assert "grade" not in stored[bank["skill"]].prior_source
    assert replay(pg, "s") == stored


# ------------------------------------------------------------------------------------------------ step 5

def _run_check(ob, student, at, answer):
    picks = []
    while (p := ob.next_question(student, at)) is not None:
        picks.append(p)
        ob.answer(student, p.question_id, answer(p), at, time_spent_s=30.0)
        at += timedelta(minutes=1)
    return picks, at


def test_the_check_is_deterministic_capped_and_spread_out(pg):
    eng = Engine(pg)
    ob = Onboarding(eng)
    ob.save_facts("a", T0, programme="cse", semester=3, goals=[("goal_software_engineer", True)])
    pa, at = _run_check(ob, "a", T0 + timedelta(minutes=1), lambda p: len(p.question_id) % 2 == 0)
    pg.execute("DELETE FROM p2_answer_log WHERE student_id = 'a'")
    pg.execute("DELETE FROM p2_topic_state WHERE student_id = 'a'")
    pb, _ = _run_check(ob, "a", T0 + timedelta(minutes=1), lambda p: len(p.question_id) % 2 == 0)
    assert [p.question_id for p in pa] == [p.question_id for p in pb]  # same student, same answers, same questions
    assert len(pa) == eng.cfg.diag_max_questions and ob.status("a", at).why == "cap"
    assert len({p.question_id for p in pa}) == len(pa)
    assert all(p.format in QUICK for p in pa)
    areas = [eng.kg.area(p.skill_id) for p in pa]
    assert max(areas.count(a) for a in set(areas)) <= eng.cfg.diag_per_area
    needs = eng.kg.goal_needs("goal_software_engineer")
    assert all(p.skill_id in needs or any(p.skill_id in eng.kg.prereqs(k) for k in needs) for p in pa)


def test_the_check_stops_on_time(pg):
    eng = Engine(pg)
    ob = Onboarding(eng)
    ob.save_facts("s", T0, goals=[("goal_ai_engineer", True)])
    picks, at = [], T0 + timedelta(minutes=1)
    while (p := ob.next_question("s", at)) is not None:
        picks.append(p)
        ob.answer("s", p.question_id, True, at, time_spent_s=200.0)
        at += timedelta(minutes=4)
    assert len(picks) == 3 and ob.status("s", at).why == "time"


def test_goals_take_turns_leading_first(pg):
    eng = Engine(pg)
    ob = Onboarding(eng)
    ob.save_facts("s", T0, goals=[("goal_ai_engineer", False), ("goal_software_engineer", True)])
    picks, _ = _run_check(ob, "s", T0 + timedelta(minutes=1), lambda p: True)
    assert [p.goal_id for p in picks[:4]] == ["goal_software_engineer", "goal_ai_engineer"] * 2


def test_claimed_skills_are_asked_first_among_equals(pg):
    eng = Engine(pg)
    d = Diagnostic(eng)
    ob = Onboarding(eng)
    ob.save_facts("plain", T0, goals=[("goal_software_engineer", True)])
    first = d.next("plain", T0)
    pool = d.goal_pool("goal_software_engineer")
    top = max(pool.values())
    other = sorted(k for k, w in pool.items() if w == top and k != first.skill_id
                   and eng.kg.area(k) != eng.kg.area(first.skill_id))[-1]
    ob.save_facts("claimer", T0, goals=[("goal_software_engineer", True)], claims={other: "confident"})
    assert d.next("claimer", T0).skill_id == other


def test_a_goal_with_no_map_falls_back_to_the_programme(pg):
    eng = Engine(pg)
    ob = Onboarding(eng)
    ob.save_facts("s", T0, programme="cse", semester=3)
    p = ob.next_question("s", T0)
    assert p is not None and p.goal_id == "programme"
    ob.save_facts("nothing", T0, hours_per_week=5)
    assert ob.next_question("nothing", T0) is None and ob.status("nothing", T0).why == "empty"


# ------------------------------------------------------------------------------------------------ step 6

def test_a_right_onboarding_answer_credits_untested_prerequisites(pg, chain):
    eng = Engine(pg)
    for q in chain["q"][chain["high"]][:2]:
        eng.on_event(ans("s", q, True, T0, context="onboarding"))
        eng.on_event(ans("p", q, True, T0, context="practice"))
    base = eng.read("nobody", chain["mid"], T0)
    up, practice = eng.read("s", chain["mid"], T0), eng.read("p", chain["mid"], T0)
    assert up.theta > base.theta and "spread" in up.prior_source
    assert "spread" not in practice.prior_source  # only onboarding answers spread
    two_hops = eng.read("s", chain["low"], T0)
    assert base.theta < two_hops.theta < up.theta or two_hops.theta - eng.read("nobody", chain["low"], T0).theta < (
        up.theta - base.theta)


def test_a_miss_lowers_untested_skills_built_on_it_never_their_basics(pg, chain):
    eng = Engine(pg)
    for q in chain["q"][chain["mid"]][:2]:
        eng.on_event(ans("s", q, False, T0, context="onboarding", not_covered=True))
    assert eng.read("s", chain["high"], T0).theta < eng.read("nobody", chain["high"], T0).theta
    low = eng.read("s", chain["low"], T0)
    assert "spread" not in low.prior_source


def test_spreading_never_proves_and_keeps_a_minimum_fog(pg, chain):
    eng = Engine(pg)
    at = T0
    for q in itertools.islice(itertools.cycle(chain["q"][chain["high"]]), 12):
        eng.on_event(ans("s", q, True, at, context="onboarding"))
        at += timedelta(minutes=1)
    v = eng.read("s", chain["mid"], at)
    assert v.status == "new" and v.var >= eng.cfg.var_floor_prior


def test_spreading_stops_once_the_skill_has_its_own_answer(pg, chain):
    eng = Engine(pg)
    eng.on_event(ans("s", chain["q"][chain["mid"]][0], True, T0, context="onboarding"))
    before = store.load_states(pg, "s")[chain["mid"]]
    eng.on_event(ans("s", chain["q"][chain["high"]][0], False, T0 + timedelta(minutes=1), context="onboarding"))
    assert store.load_states(pg, "s")[chain["mid"]] == before


# ------------------------------------------------------------------------------------------------ step 7

def test_the_students_own_level_lifts_an_unrelated_untested_skill(pg, chain, bank):
    eng = Engine(pg)
    at = T0
    for q in bank["open"]:
        eng.on_event(ans("strong", q, True, at))
        eng.on_event(ans("weak", q, False, at))
        at += timedelta(hours=1)
    far = chain["far"]
    strong, weak, nobody = (eng.read(s, far, at) for s in ("strong", "weak", "nobody"))
    assert weak.theta < nobody.theta < strong.theta
    assert "self:" in strong.prior_source and nobody.prior_source == "none"


# ------------------------------------------------------------------------------------------------ claims

def test_claims_never_prove_and_an_overclaimer_is_corrected_fast(pg, chain):
    _use_config(pg, claims_pull=True)
    eng = Engine(pg)
    ob = Onboarding(eng)
    k = chain["far"]
    ob.save_facts("over", T0, claims={k: "confident"})
    claimed = eng.read("over", k, T0)
    assert claimed.status == "new" and "claim:confident" in claimed.prior_source
    at = T0
    for q in chain["q"][k][:3]:
        ob.answer("over", q, False, at, not_covered=True)
        at += timedelta(minutes=1)
    assert eng.read("over", k, at).mastery < 0.5


# ------------------------------------------------------------------------------------------------ step 8

def test_the_skill_map_groups_follow_the_rules(pg, chain):
    eng = Engine(pg)
    ob = Onboarding(eng)
    ob.save_facts("s", T0, goals=[("goal_software_engineer", True)])
    maps = ob.skill_maps("s", T0)
    (m,) = maps
    assert m.mapped and {e.group for e in m.entries} <= {PROVEN_G, KNOWN_G, READY_G, LOCKED_G}
    assert m.to_go == len(m.group(READY_G)) + len(m.group(LOCKED_G))
    assert not m.group(PROVEN_G)  # nothing is Proven without answers
    cfg = eng.cfg
    for e in m.entries:
        if e.group == KNOWN_G:
            assert e.view.cautious >= cfg.known_cautious and e.view.status not in ("proven", "due")
        if e.group == LOCKED_G:
            assert e.waiting_on
        if e.group == READY_G:
            assert not e.waiting_on
    assert ob.reveal(maps) == [f"You're {m.to_go} skills from Software engineer."]


def test_proven_and_probably_known_stay_apart(pg, bank):
    eng = Engine(pg)
    ob = Onboarding(eng)
    goal = next(g for g in eng.kg.goals() if bank["skill"] in eng.kg.goal_needs(g)) if any(
        bank["skill"] in eng.kg.goal_needs(g) for g in eng.kg.goals()) else None
    if goal is None:
        pytest.skip("the bank skill is in no goal")
    ob.save_facts("s", T0, goals=[(goal, True)])
    at = T0
    for q in bank["open"][-3:] * 4:
        (st, *_) = ob.answer("s", q, True, at)
        at += timedelta(hours=1)
        (m,) = ob.skill_maps("s", at)
        e = next(x for x in m.entries if x.skill_id == bank["skill"])
        assert e.group == (PROVEN_G if st.status == "proven" else e.group)
        if e.group == KNOWN_G:
            assert st.status != "proven"  # Probably known is a group of its own, never counted as Proven
        if st.status == "proven":
            assert e.group == PROVEN_G
            return
    pytest.fail("never reached Proven")


# ------------------------------------------------------------------------------------------------ replay

def test_replay_equals_live_through_a_whole_onboarding(pg, chain, bank):
    eng = Engine(pg)
    ob = Onboarding(eng)
    kg = eng.kg
    hit = _core_for(pg, chain["high"]) or _core_for(pg, bank["skill"])
    prog = hit[2] if hit else "cse"
    sem = (hit[1] + 1) if hit else 4
    ob.save_facts("s", T0, programme=prog, semester=sem, goals=[("goal_software_engineer", True)],
                  claims={chain["far"]: "rusty"}, grades=[CourseGrade(bank["course"], 0.8, T0 - timedelta(days=60))],
                  hours_per_week=7)
    picks, at = _run_check(ob, "s", T0 + timedelta(minutes=1), lambda p: hash(p.question_id) % 3 != 0)
    for q in chain["q"][chain["high"]][:2]:
        ob.answer("s", q, False, at, not_covered=True)
        at += timedelta(minutes=1)
    for q in bank["open"][:4]:
        eng.on_event(ans("s", q, True, at, time_spent_s=50.0, expected_time_s=60.0))
        at += timedelta(days=1)
    ob.save_facts("s", at, semester=sem + 1, grades=[CourseGrade(sorted(kg.courses(chain["far"]))[0], 0.4,
                                                                 at - timedelta(days=30))])
    eng.on_event(ans("s", chain["q"][chain["far"]][0], True, at + timedelta(days=1)))
    stored = store.load_states(pg, "s")
    rebuilt = replay(pg, "s")
    assert rebuilt.keys() == stored.keys()
    for k, s in stored.items():
        assert rebuilt[k] == s, k


# ------------------------------------------------------------------------------------------------ step 9

def test_the_evaluation_harness_runs_end_to_end(pg_url, monkeypatch, tmp_path):
    """A tiny run of every arm: it finishes, keeps the hard checks, and is the same on a second run."""
    from experiments.prototype_2 import eval_onboarding as ev
    monkeypatch.setenv("DATABASE_URL", pg_url)
    monkeypatch.setattr(ev, "OUT", tmp_path / "eval.json")
    args = ["--students", "2", "--skills", "30", "--seed", "3"]
    a = ev.main(args)
    b = ev.main(args)
    assert set(a["arms"]) == set(ev.ARMS)
    for name, arm in a["arms"].items():
        checks = arm["summary"]["checks"]
        assert checks["proven_untested"] == 0 and checks["guesser_proven"] == 0 and checks["replay_ok"], name
        assert [s["picks"] for s in arm["students"]] == [s["picks"] for s in b["arms"][name]["students"]]
