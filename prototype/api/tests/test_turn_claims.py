"""6.4 (2026-12-01): hours, year, semester and grades the student states are read exactly and checked against the
record; a goal named in passing is not a switch."""

from prototype.api import professor as P


def test_hours_with_and_without_a_unit():
    assert P.hours_claim("i will work about 448hrs a week") == (448.0, "week")
    assert P.hours_claim("i can study 30 hours a day") == (30.0, "day")
    assert P.hours_claim("2.5 h daily") == (2.5, "day")
    assert P.hours_claim("give it 6 hours") == (6.0, None)
    assert P.hours_claim("set my hours to six") is None  # words go through the older parser


def test_claims_against_the_record():
    rec = {"year": 2, "semester": 3, "cgpa": 6.24}
    c = {x["what"]: x for x in P.record_claims("i am in the seveth semester with a 5.8 CPI", rec)}
    assert c["semester"]["said"] == 7 and c["semester"]["differs"]
    assert c["CGPA"]["said"] == 5.8 and c["CGPA"]["differs"]
    assert not P.record_claims("i am in 2nd year", rec)[0]["differs"]
    assert "record shows year 2" in P.clash_words(P.record_claims("4th year", rec))
    assert P.clash_words(P.record_claims("2nd year", rec)) == ""


def test_a_goal_named_in_passing_is_not_a_switch():
    assert not P.SWITCH_GOAL.search("i will give less time to the SDE things")
    assert P.SWITCH_GOAL.search("i want to switch my goal to data science")
    assert P.SWITCH_GOAL.search("i now want to become a designer")


def test_exam_time_reads_as_less_time():
    assert P.LIGHTER.search("i have my semester exams right now so i will give less tme to the SDE things")
    assert not P.LIGHTER.search("what should i study before the exams")
