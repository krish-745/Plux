"""Seed students with no free window get evening windows from their weekly hours, so the week is placed on days; every
block is either placed or carries a reason. Pure allocator checks (no database)."""

from __future__ import annotations

from prototype.api import calendar_student as C


def _week(start="2026-10-19", today="2026-10-21", holidays=("2026-10-19", "2026-10-20")):
    from datetime import date, timedelta

    d0 = date.fromisoformat(start)
    days = []
    for i in range(7):
        on = (d0 + timedelta(days=i)).isoformat()
        days.append({"on": on, "phase": "NORMAL_TERM", "holiday": {"name": "Holiday"} if on in holidays else None,
                     "class_timetable": None})
    return {"days": days, "today": today, "study_holidays": False}


def _blocks(sizes):
    return [{"micro": f"t{i}", "items": [{"minutes": m}]} for i, m in enumerate(sizes)]


def _run(hours, sizes, budget):
    week = _week()
    slots = C.evening_windows(hours)
    targets = [{"minutes": 0 if d["holiday"] else budget // 7} for d in week["days"]]
    return C.allocate_sessions(week, targets, _blocks(sizes), slots)


def test_evening_windows_follow_weekly_hours():
    five = C.evening_windows(5, "S1")
    assert len(five) == 7 and {w["weekday"] for w in five} == set(range(7))
    assert all(w["kind"] == "free" for w in five)
    # stored like a window the student adds: a plain 32-character hex id, stable per student and weekday
    assert all(len(w["id"]) == 32 and int(w["id"], 16) >= 0 for w in five)
    assert [w["id"] for w in five] == [w["id"] for w in C.evening_windows(5, "S1")]
    assert {w["id"] for w in five}.isdisjoint(w["id"] for w in C.evening_windows(5, "S2"))
    assert five[0]["end_minute"] - five[0]["start_minute"] == 90 and five[0]["start_minute"] == 19 * 60
    assert C.evening_windows(1)[0]["end_minute"] - C.evening_windows(1)[0]["start_minute"] == 60
    assert all(w["end_minute"] <= 1440 for w in C.evening_windows(40))


def test_evenings_place_the_week_and_every_left_block_has_a_reason():
    # C011's shape: a 58-minute block first, against 42-minute days, from a Wednesday
    sizes = [58, 2, 6, 6, 6, 6, 6, 26, 6, 6, 2, 7, 6, 6, 6, 9, 2, 2, 6, 2, 4, 58, 34, 12, 6, 6, 2, 2]
    out = _run(5, sizes, 300)
    assert out["status"] == "scheduled" and out["classes_known"] is False
    placed = {s["topic"] for s in out["sessions"]}
    assert "t0" in placed and len(placed) > 1  # the long first block takes a day of its own
    assert all(s["on"] >= "2026-10-21" for s in out["sessions"])  # never in a day already gone
    assert set(out["unscheduled"]) == {f"t{i}" for i in range(len(sizes))} - placed
    assert all(out["reasons"].get(t) for t in out["unscheduled"])


def test_fewer_hours_still_place_fewer_minutes():
    sizes = [10] * 30
    many = sum(s["end_minute"] - s["start_minute"] for s in _run(8, sizes, 480)["sessions"])
    one = sum(s["end_minute"] - s["start_minute"] for s in _run(1, sizes, 60)["sessions"])
    assert 0 < one < many


def test_free_windows_without_classes_are_used_and_flagged():
    week = _week()
    mine = [{"id": "mine", "kind": "free", "weekday": 2, "start_minute": 600, "end_minute": 700}]
    out = C.allocate_sessions(week, [{"minutes": 60}] * 7, _blocks([10]), mine)
    assert out["status"] == "scheduled" and out["classes_known"] is False
    assert [s["topic"] for s in out["sessions"]] == ["t0"]


def test_no_free_window_places_nothing_and_says_why():
    out = C.allocate_sessions(_week(), [{"minutes": 60}] * 7, _blocks([10]), [])
    assert out["status"] == "availability_needed" and out["reasons"]["t0"]


def test_now_and_free_windows_for_the_evening_strip():
    from prototype.api.riff_pages import DEMO_EVENING, free_windows, now_minute

    assert now_minute(3.0) == (DEMO_EVENING, "demo_evening")
    assert now_minute(3.5) == (720, "clock")
    slots = C.evening_windows(5)  # 19:00-20:30 every day
    on = "2026-10-21"
    assert free_windows(slots, on, []) == [{"from": "19:00", "minutes": 90}]
    # a 65-minute session from 19:00 leaves 25 minutes from 20:05; from now (19:40) nothing earlier counts
    assert free_windows(slots, on, [(1140, 1205)], after=1180) == [{"from": "20:05", "minutes": 25}]
    assert free_windows(slots, on, [(1140, 1230)]) == []
