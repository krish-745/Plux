"""6 Dec: Plux sees what the screens show beyond the plan (context.app_digest): next step, how much of the week is done,
streak and points, exams, the last plan change and any change waiting. Each number is precomputed, so a natural reply
that reads it out survives the claim check; a failing source drops only its own row."""

from datetime import date, timedelta

from prototype.api import context, db, proposals, views
from prototype.api.engine import world
from prototype.api.plux import claims

SID = "S028"


def _shown(w) -> str:
    return context._dumps({"plan": context.plan_of(w, SID), "app": context.app_digest(w, SID)})


def test_the_digest_has_what_today_and_the_top_bar_show(client):
    w = world()
    app = context.app_digest(w, SID)
    t = views.today(w, SID)
    assert app["week_done"]["blocks_total"] == t["blocks_total"]
    assert app["week_done"]["blocks_done"] + app["week_done"]["blocks_left"] == t["blocks_total"]
    assert app["streak"]["points"] == t["progress"]["points"] and app["streak"]["streak_days"] == t["progress"]["streak"]
    if t["step"]:
        assert app["next_step"] == {"topic": t["step"]["topic_name"], "min": t["step"]["minutes"]}


def test_an_exam_the_student_added_shows_with_days_until(client):
    w = world()
    today = date.fromisoformat(views.today(w, SID)["calendar"]["on"])
    on = today + timedelta(days=5)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_calendar_exams WHERE student_id=%s", (SID,))
        cur.execute("INSERT INTO p1_calendar_exams (student_id, id, exam_date, course_id) VALUES (%s, %s, %s, %s)",
                    (SID, "test-exam-1", on, "CS201"))
    try:
        exams = context.app_digest(w, SID)["exams"]["yours"]
        assert exams[0]["date"] == on.isoformat() and exams[0]["days_until"] == 5
    finally:
        with db.cursor() as cur:
            cur.execute("DELETE FROM p1_calendar_exams WHERE student_id=%s", (SID,))


def test_replies_that_read_the_digest_out_keep_every_line(client):
    w = world()
    app = context.app_digest(w, SID)
    ctx = {"tool_results": [], "student_text": "", "shown": _shown(w)}
    wd, st = app["week_done"], app["streak"]
    replies = [f"You've done {wd['blocks_done']} of {wd['blocks_total']} blocks this week, {wd['blocks_left']} blocks left.",
               f"Your streak is {st['streak_days']} days and you have {st['points']} points."]
    if "next_step" in app and "min" in app["next_step"]:
        replies.append(f"Next up: {app['next_step']['topic']}, {app['next_step']['min']} minutes.")
    day = context.plan_of(w, SID)["this_week_days"]["days"][2]
    replies.append(f"{day['day']} has {day['min']} minutes planned.")
    for r in replies:
        assert claims.keep(r, ctx) == r, r


def test_the_plan_keeps_its_seven_days_after_the_cap(client):
    w = world()
    plan = context.fit_json(context.plan_of(w, SID), context.CAPS["V_plan"] - 10)
    assert len(plan["this_week_days"]["days"]) == 7


def test_one_failing_source_drops_only_its_row(client, monkeypatch):
    w = world()

    def boom(w, sid):
        raise RuntimeError("proposals down")

    monkeypatch.setattr(proposals, "open_for", boom)
    app = context.app_digest(w, SID)
    assert "week_done" in app and "streak" in app and "waiting_changes" not in app


def test_record_words_cover_how_did_i_do():
    for q in ("what was my spi in sem 2", "how did I do in the mock", "how am I doing"):
        assert context.RECORD_ASK.search(q), q
