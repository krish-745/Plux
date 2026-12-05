"""The Studio rooms' hand-in checks are pure functions of what was handed in, and the route records them as Practised."""

import math

from prototype.api import arena_studio as st

SID = "S026"
URL = f"/api/students/{SID}/arena/studio"


def _para(n, extra=""):
    return " ".join(["word"] * n) + extra


def test_pad_reads_the_shape_and_both_sides():
    page = "\n\n".join([
        _para(20, " Should a team of four start with microservices?"),
        _para(25, " It helps because each service can ship faster and it is easier to own."),
        _para(25, " However the cost is a burden and the risk of operating many services is real."),
        _para(20, " So I would start with one service, and that is my call."),
    ])
    checks = {c["id"]: c for c in st.pad(page)}
    assert checks["limit"]["pass"] and checks["shape"]["pass"] and checks["for"]["pass"] and checks["against"]["pass"]
    assert checks["decide"]["pass"] and checks["decide"]["note"] == "Last paragraph"
    short = {c["id"]: c for c in st.pad("Too short.")}
    assert not short["limit"]["pass"] and short["limit"]["note"] == "2 words" and not short["shape"]["pass"]
    assert all(not c["tried"] for c in st.pad(""))


def test_canvas_measures_contrast_target_grid():
    planted = {"bodyInk": "#a3a3a3", "buttonH": 20, "gap": 13, "secondary": "primary", "error": False}
    assert [c["pass"] for c in st.canvas(planted)] == [False] * 5
    fixed = {"bodyInk": "#595959", "buttonH": 44, "gap": 16, "secondary": "link", "error": True}
    out = st.canvas(fixed)
    assert all(c["pass"] for c in out) and out[0]["note"].startswith("7.")
    assert st.contrast("#000000") == 21.0
    assert not st.canvas({**fixed, "bodyInk": "not a colour"})[0]["pass"]


def test_pitch_checks_customer_market_ask_and_answers():
    pitch = ("College clubs run on WhatsApp and lose every sign-up. I built Huddle for my own club, and about 43,000 colleges "
             "have the same problem. We are raising ₹25 lakh to hire two campus reps and pay the server bill for a year, "
             "then grow club by club across every campus that we can reach from here.")
    answers = ["From the government list of colleges, which I counted myself."] * 4
    checks = {c["id"]: c for c in st.pitch("backend", pitch, answers)}
    assert all(checks[k]["pass"] for k in ("time", "cust", "market", "ask", "answers")), checks
    bare = {c["id"]: c for c in st.pitch("backend", "Hello there.", [])}
    assert not bare["time"]["pass"] and bare["time"]["note"].endswith("too short to pitch") and not bare["answers"]["tried"]


def test_sheet_formulas_are_worked_out_here_not_trusted():
    cells = {"B2": "199", "B3": "59", "B4": "900", "B5": "8", "B8": "=B2-B3", "B9": "=100/B5", "B10": "=B8*B9",
             "B11": "=B4/B8", "B12": "=B10/B4", "C2": "the price on our site", "C3": "hosting bill per user",
             "C4": "ads we ran so far", "C5": "a survey of twenty users", "B14": "No"}
    checks = {c["id"]: c for c in st.sheet(cells)}
    assert all(c["pass"] for c in checks.values()), checks
    vals = st.evaluate(cells)
    assert math.isclose(vals["B10"], 140 * 12.5) and vals["B12"] > 1
    wrong = {**cells, "B8": "100", "B14": "Yes", "C3": "x"}
    bad = {c["id"]: c for c in st.sheet(wrong)}
    assert not bad["margin"]["pass"] and bad["margin"]["note"] == "Works out to 140"
    assert not bad["verdict"]["pass"] and not bad["why"]["pass"]
    assert st.evaluate({"B2": "=B2"})["B2"] == {"err": "#CYCLE!"}
    assert st.evaluate({"B2": "=1/0"})["B2"] == {"err": "#DIV/0!"}


def test_handin_route_rechecks_and_records_practised(client):
    from prototype.api import db

    with db.connect() as conn:
        conn.execute("DELETE FROM p1_arena_runs WHERE student_id=%s", (SID,))
    body = {"goal": "backend", "spec": {"bodyInk": "#595959", "buttonH": 44, "gap": 16, "secondary": "link", "error": True}}
    out = client.post(f"{URL}/canvas/handin", json=body).raise_for_status().json()
    assert out["passed"] == 5 and out["status"] == "Practised" and out["evidence_weight"] == 0
    # the browser's own claim is never read: only the artefact is
    assert client.post(f"{URL}/pad/handin", json={"goal": "backend", "text": "hi"}).json()["passed"] == 0
    assert client.post(f"{URL}/nope/handin", json={}).status_code == 404
    home = client.get(f"/api/students/{SID}/arena").json()
    assert [m["room"] for m in home["played"]][-2:] == ["canvas", "pad"] and home["levels"] == {}
    with db.connect() as conn:
        conn.execute("DELETE FROM p1_arena_runs WHERE student_id=%s", (SID,))
