"""6 Dec: Plux's plan context carries the week day by day, the same days the Plan page shows (riff_pages.plan_days),
so "what's my plan on Tuesday?" has an answer. If the day placement fails, the week's topics still go in."""

from datetime import date

from prototype.api import context, riff_pages
from prototype.api.engine import world

SID = "S028"


def test_the_plan_context_has_the_plan_pages_seven_days(client):
    w = world()
    days = context.plan_of(w, SID)["this_week_days"]
    page = riff_pages.plan_days(w, SID)
    assert len(days["days"]) == 7
    today = date.fromisoformat(page["today"])
    assert days["today"] == days["days"][0]["day"] == f"{riff_pages.WEEKDAYS[today.weekday()]} {today.day} {today:%b}"
    for mine, theirs in zip(days["days"], page["days"]):
        assert [(s["t"], s["m"]) for s in mine["sessions"]] == [(s["t"][:48], s["m"]) for s in theirs["sessions"]]


def test_a_failed_day_placement_still_gives_the_weeks_topics(client, monkeypatch):
    def boom(w, sid):
        raise RuntimeError("no calendar")

    monkeypatch.setattr(riff_pages, "plan_days", boom)
    w = world()
    _, plan = w.latest(SID)
    days = context.plan_of(w, SID)["this_week_days"]
    assert "days" not in days and days["topics"] == [b["micro"] for b in plan["week"]["blocks"]][:12]
