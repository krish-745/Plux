from kb.catalogue.curricula import parse_lines

PAGE = ["SEMESTER III", "L", "T", "P", "C",
        "1.", "CS2101", "Algorithm", "3", "0", "3", "4.5",
        "2.", "CS2102", "Digital Logic and Computer Organization", "3", "0", "3", "4.5",
        "3.", "HS21XX HSS Elective I", "3", "0", "0", "3",
        "TOTAL", "9", "0", "6", "12"]


def test_parse_rows_and_totals():
    r = parse_lines([PAGE])
    assert [x["code"] for x in r["rows"]] == ["CS2101", "CS2102", "HS21XX"]
    assert r["rows"][2]["title"] == "HSS Elective I" and r["rows"][2]["C"] == 3.0
    assert r["checks"] == [{"semester": 3, "parsed_credits": 12.0, "printed_total": 12.0, "ok": True}]


def test_total_mismatch_detected():
    bad = PAGE[:-1] + ["13"]
    assert parse_lines([bad])["checks"][0]["ok"] is False
