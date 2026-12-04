"""NPTEL online courses and suggested matches (T033 steps 2 and 3). Run: python3 -m pytest -q seed/rules"""

import csv
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402
import online_courses  # noqa: E402
import online_match  # noqa: E402

HERE = Path(__file__).resolve().parent
FILES = ("minor.jsonl", "rule.jsonl", "sources.csv", "rule.csv", "open_elective.jsonl", "course_columns.jsonl",
         "online_course.jsonl", "online_match.jsonl")


def copy(tmp_path):
    for f in FILES:
        shutil.copy(HERE / f, tmp_path / f)
    return tmp_path


def edit(path, name, fn):
    rows = [json.loads(x) for x in (path / name).read_text().splitlines() if x.strip()]
    (path / name).write_text("".join(json.dumps(r) + "\n" for r in fn(rows)))


def test_sheet_rows_parse(tmp_path):
    p = tmp_path / "list.csv"
    head = ["Course ID", "Discipline", "Course Name", "SME Name", "Institute", "Coordinating Institute", "Duration",
            "Type", "Start date", "End date", "Exam date", "Enrollment End date", "Exam Registration End date", "UG/PG",
            "Core/Elective", "FDP", "Applicable NPTEL Domain", "NPTEL ID", "NPTEL ID"]
    with p.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["TIMELINE", "12 Weeks"])
        w.writerow(head)
        w.writerow(["noc26-cs01", "CSE", "Cloud  Computing", "Prof. X", "IIT A", "IIT A", "12 Weeks", "Rerun", "", "", "",
                    "", "", "UG/PG", "Elective", "", "Networks,\nSystems", "https://example.org/courses/106105167", ""])
        w.writerow(["noc26-cs02", "CSE", "Split", "", "IIT A", "", "8 Weeks (Rerun) + 4 Weeks (New)", "", "", "", "",
                    "", "", "UG", "Core", "", "", "", "106105168"])
    a, b = online_courses.rows_from(p)
    assert (a["title"], a["weeks"], a["credits"], a["nptel_id"], a["domains"]) == (
        "Cloud Computing", 12, 4, "106105167", ["Networks", "Systems"])
    assert "SME Name" not in json.dumps(a) and "Prof. X" not in json.dumps(a)  # no instructor names kept
    assert (b["weeks"], b["credits"], b["nptel_id"]) == ("not published", "not published", "106105168")


def test_matcher_finds_the_same_course_and_skips_one_shared_generic_word():
    online = [{"nptel_course_id": "noc26-a1", "title": "Cloud Computing", "weeks": 12, "credits": 4, "level": "UG",
               "domains": []},
              {"nptel_course_id": "noc26-a2", "title": "Computer Graphics", "weeks": 12, "credits": 4, "level": "UG",
               "domains": []}]
    for i in range(20):  # a corpus, so 'computer' is common and 'forensics' and 'cloud' are rare
        online.append({"nptel_course_id": f"noc26-z{i}", "title": f"Computer Topic{i}", "weeks": 4, "credits": 2,
                       "level": "UG", "domains": []})
    electives = [{"course_code": "CS4205", "title": "Cloud Computing", "course_type": "DE", "programmes": ["CSE"]},
                 {"course_code": "CS4213", "title": "Computer Forensics", "course_type": "DE", "programmes": ["CSE"]}]
    rows = online_match.match(electives, {}, online)
    assert [(r["course_code"], r["nptel_course_id"], r["confidence"]) for r in rows] == [("CS4205", "noc26-a1", "strong")]
    assert rows[0]["status"] == check.MATCH_STATUS


def test_hand_checks_survive_a_rerun():
    new = [{"course_code": "C1", "nptel_course_id": "n1", "verdict": "", "verified_by": ""}]
    old = [{"course_code": "C1", "nptel_course_id": "n1", "verdict": "good", "verified_by": "tech-3"}]
    assert online_match.keep_checks(new, old)[0]["verdict"] == "good"


def test_wrong_credits_and_approved_status_fail(tmp_path):
    d = copy(tmp_path)
    edit(d, "online_course.jsonl", lambda rs: [dict(rs[0], credits=3)] + rs[1:])
    edit(d, "online_match.jsonl", lambda rs: [dict(rs[0], status="approved")] + rs[1:])
    errors = check.check(here=d)[0]
    assert any("weeks should give credits" in e for e in errors)
    assert any("never approved" in e for e in errors)


def test_match_on_core_or_unknown_course_fails(tmp_path):
    d = copy(tmp_path)
    core = next(c["course_code"] for c in check.load("course_columns.jsonl", d)
                if {x["course_type"] for x in check.load("course_columns.jsonl", d)
                    if x["course_code"] == c["course_code"]} == {"Core"})
    edit(d, "online_match.jsonl", lambda rs: [dict(rs[0], course_code=core), dict(rs[1], nptel_course_id="noc26-xx999")]
         + rs[2:])
    errors = check.check(here=d)[0]
    assert any("R019" in e for e in errors)
    assert any("not in online_course.jsonl" in e for e in errors)


def test_checked_match_needs_a_verdict(tmp_path):
    d = copy(tmp_path)
    edit(d, "online_match.jsonl", lambda rs: [dict(rs[0], verified_by="tech-3", verdict="")] + rs[1:])
    assert any("needs verdict" in e for e in check.check(here=d)[0])
