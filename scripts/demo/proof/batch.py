"""Run the 8 Adobe cases on the three demo students through saving routes; reset between cases.
usage: python3 batch.py [case numbers...]   (default 1-8). Needs the API on :8010.
"""
import json, os, subprocess, sys, time, urllib.request

PY = os.environ.get("DEMO_PY", "python3")
ENV = {"DATABASE_URL": "postgresql://funda:funda@127.0.0.1:5432/funda_t_demo3", "PYTHONPATH": ".:kb/src", "LLM_FAKE": "1",
       "PATH": "/usr/bin:/bin:/opt/homebrew/bin"}
E = "/api/admin/edit/student/{sid}"

CASES = {
    1: {"N01": [["PATCH", E, {"weekly_hours_available": 4}]],
        "C011": [["PATCH", E, {"weekly_hours_available": 2}]],
        "S037": [["PATCH", E, {"weekly_hours_available": 4}]]},
    2: {s: [["PATCH", E, {"remaining_open_electives": 0}], ["POST", "/api/students/{sid}/profile", {"credit_headroom": 0}]]
        for s in ("N01", "C011", "S037")},
    3: {"N01": [["POST", "/api/students/{sid}/profile", {"cgpa": 7.6}], ["POST", "/api/engine2/{sid}/levers/minor", {"value": 7.6}]],
        "C011": [["POST", "/api/students/{sid}/profile", {"cgpa": 7.3}], ["POST", "/api/engine2/{sid}/levers/minor", {"value": 7.3}]],
        "S037": [["POST", "/api/students/{sid}/profile", {"cgpa": 7.6}], ["POST", "/api/engine2/{sid}/levers/minor", {"value": 7.6}]]},
    # 4: catalogue edits (course-changes apply), one per student's recommended elective
    4: {"N01": [["POST", "/api/admin/course-changes/apply", {"graph": "me", "title": "MEX39 offered in semester 8", "author": "admin",
                                                               "ops": [{"op": "set_course", "id": "MEX39", "semester": 8}]}]],
        "C011": [["POST", "/api/admin/course-changes/apply", {"graph": "common", "title": "HSX25 offered in semester 8", "author": "admin",
                                                                "ops": [{"op": "set_course", "id": "HSX25", "semester": 8}]}]],
        "S037": [["POST", "/api/admin/course-changes/apply", {"graph": "cs", "title": "CSX29 offered in semester 7", "author": "admin",
                                                                "ops": [{"op": "set_course", "id": "CSX29", "semester": 7}]}]]},
    5: {s: [["QUIZ", "first", "wrong"]] for s in ("N01", "C011", "S037")},
    6: {s: [["QUIZ", "first", "right"]] for s in ("N01", "C011", "S037")},
    7: {"N01": [["PATCH", E, {"goal_id": "GOAL_AI"}]],
        "C011": [["PATCH", E, {"goal_id": "GOAL_FINANCE"}]],
        "S037": [["PATCH", E, {"goal_id": "GOAL_SDE"}]]},
    8: {"N01": [["POST", "/api/students/{sid}/reject-course", {"code": "MEX31"}], ["POST", "/api/students/{sid}/profile", {"credit_headroom": -5}],
                ["POST", "/api/engine2/{sid}/levers/offering", {"course": "MEX39", "value": 99}]],
        "C011": [["POST", "/api/students/{sid}/reject-course", {"code": "HSX48"}], ["POST", "/api/students/{sid}/profile", {"credit_headroom": -5}],
                 ["POST", "/api/engine2/{sid}/levers/offering", {"course": "HSX25", "value": 99}]],
        "S037": [["POST", "/api/students/{sid}/reject-course", {"code": "CSX19"}], ["POST", "/api/students/{sid}/profile", {"credit_headroom": -5}],
                 ["POST", "/api/engine2/{sid}/levers/offering", {"course": "CSX29", "value": 99}]]},
}


def reset():
    t = time.time()
    req = urllib.request.Request("http://127.0.0.1:8010/api/admin/reset", data=b"{}", method="POST",
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        r.read()
    print(f"reset {time.time() - t:.0f}s", flush=True)


def run(sid, n, calls):
    quiz = [c for c in calls if c[0] == "QUIZ"]
    if quiz:  # snapshot around the quiz: runcase with a no-op GET, then the quiz in between is not possible, so
        # run the quiz inside runcase via a marker call handled here
        spec = {"calls": [["GET", "/api/students/{sid}/plan/week", None]]}
        subprocess.run(["python3", os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "runcase.py"), sid, f"{n}pre", json.dumps(spec)], capture_output=True)
        q = subprocess.run([PY, os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "quiz.py"), sid, quiz[0][1], quiz[0][2]], capture_output=True, text=True,
                           cwd=os.environ.get("DEMO_REPO", "."), env=ENV)
        print(sid, n, "quiz", q.stdout.strip()[:300], q.stderr.strip()[-300:], flush=True)
        spec = {"calls": [["GET", "/api/students/{sid}/plan/week", None]]}
        out = subprocess.run(["python3", os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "runcase.py"), sid, f"{n}post", json.dumps(spec)], capture_output=True, text=True)
        pre = json.load(open(f"{os.environ.get('DEMO_OUT', '/tmp/demo-proof')}/cases/{sid}-c{n}pre.json"))
        post = json.load(open(f"{os.environ.get('DEMO_OUT', '/tmp/demo-proof')}/cases/{sid}-c{n}post.json"))
        sys.path.insert(0, os.environ.get("DEMO_TOOLS", "scripts/demo/proof"))
        rec = {"sid": sid, "case": n, "quiz": q.stdout.strip(), "before": pre["before"], "after": post["after"]}
        import importlib.util
        spec_ = importlib.util.spec_from_file_location("rc", os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "runcase.py"))
        src = open(os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "runcase.py")).read().split("\ndef main")[0]
        ns = {}
        exec(src, ns)
        rec["diff"] = ns["diff"](pre["before"], post["after"])
        json.dump(rec, open(f"{os.environ.get('DEMO_OUT', '/tmp/demo-proof')}/cases/{sid}-c{n}.json", "w"), indent=1)
        print(json.dumps({"sid": sid, "case": n, "diff": rec["diff"], "log": post["after"]["log_top"]})[:2500], flush=True)
        return
    out = subprocess.run(["python3", os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "runcase.py"), sid, str(n), json.dumps({"calls": calls})],
                         capture_output=True, text=True)
    print(out.stdout.strip(), out.stderr.strip()[-500:], flush=True)


for n in [int(x) for x in sys.argv[1:]] or range(1, 9):
    for sid, calls in CASES[n].items():
        run(sid, n, calls)
    reset()
