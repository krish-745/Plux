"""Exercise the calendar through the real API and disposable test database."""
from datetime import date

from prototype.api import db
from prototype.api.engine import world


def test_admin_holiday_updates_student_today_and_reset_restores_seed(client):
    sid = "S026"
    first = client.get(f"/api/calendar/student/{sid}")
    assert first.status_code == 200, first.text
    seeded = sorted(slot["id"] for slot in first.json()["slots"])  # the evening windows a reset gives
    w = world()
    w.set_clock(sid, 3)
    with db.cursor() as cur:
        cur.execute("UPDATE p1_calendar_settings SET anchor_date=%s, cohort=%s WHERE student_id=%s",
                    (date(2026, 11, 16), "continuing_ug", sid))
    baseline = client.get(f"/api/students/{sid}/plan/week")
    assert baseline.status_code == 200, baseline.text
    assert baseline.json()["calendar"]["day_targets"][3]["weight"] == 1.0
    request = {"day": "2026-11-19", "cohort": "all", "kind": "holiday", "label": "Holiday"}
    response = client.put("/api/admin/calendar/overrides", json=request)
    assert response.status_code == 200, response.text
    today = client.get(f"/api/students/{sid}/today")
    assert today.status_code == 200, today.text
    assert today.json()["calendar"]["holiday"]["name"] == "Holiday"
    assert today.json()["holiday_off"] and today.json()["step"] is None
    week = client.get(f"/api/students/{sid}/plan/week")
    assert week.status_code == 200, week.text
    assert week.json()["calendar"]["day_targets"][3]["weight"] == 0.3
    assert week.json()["calendar"]["day_targets"][3]["minutes"] < baseline.json()["calendar"]["day_targets"][3]["minutes"]
    assert all(session["on"] != "2026-11-19" for session in week.json()["calendar"]["schedule"]["sessions"])
    opt_in = client.put(f"/api/calendar/student/{sid}/settings",
                        json={"cohort": "continuing_ug", "study_holidays": True})
    assert opt_in.status_code == 200, opt_in.text
    assert not client.get(f"/api/students/{sid}/today").json()["holiday_off"]
    opt_in_week = client.get(f"/api/students/{sid}/plan/week")
    assert opt_in_week.json()["calendar"]["day_targets"][3]["weight"] == 1.0
    exam = client.post(f"/api/calendar/student/{sid}/exams", json={"exam_date": "2026-11-20", "course_id": "CS01"})
    assert exam.status_code == 200, exam.text
    settings = client.put(f"/api/calendar/student/{sid}/settings",
        json={"cohort": "continuing_ug", "study_holidays": True, "exam_schedule_known": True})
    assert settings.status_code == 200, settings.text
    personal = settings.json()
    assert personal["exam_schedule_known"] and personal["days"][4]["assessments"][0]["course_id"] == "CS01"
    assert 4 in w.calendar_frozen(sid, 0, 6)
    for slot in (
        {"kind": "free", "weekday": 3, "start_minute": 600, "end_minute": 720},
        {"kind": "class", "weekday": 0, "start_minute": 600, "end_minute": 660, "course_id": "CS01"},
    ):
        saved = client.post(f"/api/calendar/student/{sid}/slots", json=slot)
        assert saved.status_code == 200, saved.text
    assert len(client.get(f"/api/calendar/student/{sid}").json()["slots"]) == 2 + len(seeded)
    copy = w.copy(sid, "calendar-test")
    try:
        from prototype.api import calendar_student
        copy_week = calendar_student.week(w, copy)
        assert copy_week["today"] == personal["today"]
        assert copy_week["exams"] == personal["exams"]
    finally:
        w.drop(copy)
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_calendar_exams WHERE student_id=%s", (copy,))
        assert cur.fetchone()["n"] == 0
    reset = client.post("/api/admin/reset")
    assert reset.status_code == 200, reset.text
    overrides = client.get("/api/admin/calendar/overrides?start=2026-11-19&end=2026-11-19")
    assert overrides.json() == []
    restored = client.post("/api/calendar/week", json={
        "on": "2026-11-19", "autumn_semester": 5, "options": {"cohort": "other"},
    })
    assert restored.status_code == 200, restored.text
    assert restored.json()["days"][3]["holiday"] is None
    assert client.get(f"/api/calendar/student/{sid}").json()["exams"] == []
    assert sorted(s["id"] for s in client.get(f"/api/calendar/student/{sid}").json()["slots"]) == seeded
