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
    assert all(c["pass"] for c in out) and out[0]["note"] == "7 : 1"  # the browser prints 7, not 7.0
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
    assert st.evaluate({"B8": "=B2-A2"})["B8"] == {"err": "#VALUE!"}  # a label cell is text
    assert st.evaluate({"B8": "=B2-"})["B8"] == {"err": "#ERROR!"} and st.evaluate({"B8": "=Z99"})["B8"] == {"err": "#REF!"}
    assert st.evaluate({"B2": "nan", "B3": "1_000", "B4": "inf"}) | {} and all(
        isinstance(st.evaluate({"B2": t})["B2"], str) for t in ("nan", "1_000", "inf"))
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
    # a profile goal id or an unknown goal is mapped to a track, never a 422
    assert client.post(f"{URL}/pad/handin", json={"goal": "GOAL_QUANT", "text": "hi"}).status_code == 200
    assert client.post(f"{URL}/pad/handin", json={"goal": "GOAL_DESIGNER", "text": "hi"}).status_code == 200
    home = client.get(f"/api/students/{SID}/arena").json()
    assert [m["room"] for m in home["played"]][-2:] == ["canvas", "pad", "pad", "pad"] and home["levels"] == {}
    with db.connect() as conn:
        conn.execute("DELETE FROM p1_arena_runs WHERE student_id=%s", (SID,))


def test_pad_parity_with_the_browsers_cases():
    fill = lambda n: " ".join(["word"] * n)  # noqa: E731
    t = "Four people, one product.\n\nMicroservices help each part scale and deploy alone.\n\nHowever they cost a lot of overhead for four people.\n\nSo I would start with one service and split later."
    assert st.pad_roles(t) == ["opening", "for", "against", "decision"]
    assert st.pad_roles("A.\n\nIt helps.\n\nThe end.") == ["opening", "for", "close"]
    full = f"{fill(30)}\n\nIt helps because {fill(30)}\n\nHowever it costs {fill(30)}\n\nSo I would {fill(37)}"
    assert [c["pass"] for c in st.pad(full)] == [True] * 5
    over = st.pad(fill(160))
    assert not over[0]["pass"] and over[0]["note"] == "160 words"


def test_pitch_parity_with_the_browsers_cases():
    sample = ("College clubs run on WhatsApp and lose every sign-up. I built Huddle for my own club, and about 40,000 colleges "
              "have the same problem. We are raising ₹25 lakh to hire two campus reps and pay the server bill for a year, "
              "then grow club by club across every campus that we can reach from here.")
    answers = ["From the government list of colleges, which I counted myself."] * 4
    assert [(c["id"], c["pass"]) for c in st.pitch("backend", sample, answers)] == [(k, True) for k in ("time", "cust", "market", "ask", "answers")]
    assert "40,000 colleges" in st.pitch("backend", sample, answers)[2]["note"] and "₹25 lakh" in st.pitch("backend", sample, answers)[3]["note"]
    long = " ".join(["clubs ₹20 lakh raising"] * 500)
    assert not st.pitch("backend", long, [])[0]["pass"]
    assert not st.pitch("backend", sample, ["Yes.", *answers[1:]])[-1]["pass"]
    assert st.pitch("backend", sample, answers)[0]["note"].endswith("at 150 words a minute")
