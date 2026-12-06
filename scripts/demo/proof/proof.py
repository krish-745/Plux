"""Before/after frontend proof for every Adobe case on the three demo students.
usage: python3 proof.py <api> <web> <outdir> [cases...]
For each case: reset, shoot the screens the case should move (before), apply the case through saving routes, shoot again (after),
record the API diff. Quiz cases answer through the student's own block route (quiz.py, needs QUIZ_ENV)."""
import json, os, subprocess, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.environ.get("DEMO_TOOLS", "scripts/demo/proof"))
API, WEB, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.environ["DEMO_API"] = API
src = open(os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "runcase.py")).read().split("\ndef main")[0].replace('API = "http://127.0.0.1:8010"', f'API = "{API}"')
ns = {}; exec(src, ns)
bsrc = open(os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "batch.py")).read().split("\ndef reset")[0]
bns = {}; exec(bsrc, bns)
CASES = bns["CASES"]
SCREENS = {1: "plan", 2: "plan", 3: "plan|you", 4: "plan", 5: "today|plan|cards", 6: "today|plan|cards", 7: "today|plan|arena|cards", 8: "plan"}
QUIZ_PY = os.environ.get("QUIZ_PY", bns["PY"]); QUIZ_CWD = os.environ.get("QUIZ_CWD", os.environ.get("DEMO_REPO", "."))
QUIZ_ENV = dict(bns["ENV"], DATABASE_URL=os.environ.get("QUIZ_DB", bns["ENV"]["DATABASE_URL"]), DEMO_API=API)

def reset():
    t = time.time()
    req = urllib.request.Request(API + "/api/admin/reset", data=b"{}", method="POST", headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r: r.read()
    print(f"reset {time.time()-t:.0f}s", flush=True)

def shoot(sid, d, only):
    r = subprocess.run(["node", os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "shoot.mjs"), WEB, d, sid, only], capture_output=True, text=True)
    return r.stdout.strip()[-200:]

summary = []
for n in [int(x) for x in sys.argv[4:]] or range(1, 9):
    reset()
    os.environ["PROOF_PLAN_VIEWS"] = {1: "This week", 2: "Semester", 3: "Semester,Degree", 4: "Semester", 5: "This week", 6: "This week", 7: "Goals,This week", 8: "Semester,History"}[n]
    for sid, calls in CASES[n].items():
        if os.environ.get("SIDS") and sid not in os.environ["SIDS"].split(","): continue
        base = f"{OUT}/{sid}/case{n}"
        before = ns["snap"](sid)
        e1 = shoot(sid, base + "/before", SCREENS[n])
        results = []
        for c in calls:
            if c[0] == "QUIZ":
                q = subprocess.run([QUIZ_PY, os.path.join(os.environ.get("DEMO_TOOLS", "scripts/demo/proof"), "quiz.py"), sid, c[1], c[2]], capture_output=True, text=True, cwd=QUIZ_CWD, env=QUIZ_ENV)
                results.append({"quiz": q.stdout.strip()[-400:], "err": q.stderr.strip()[-300:]})
            else:
                m, p, b = c
                st, body = ns["call"](m, p.format(sid=sid), b)
                results.append({"call": [m, p.format(sid=sid), b], "status": st, "body": json.dumps(body)[:600]})
        after = ns["snap"](sid)
        e2 = shoot(sid, base + "/after", SCREENS[n])
        rec = {"sid": sid, "case": n, "calls": results, "diff": ns["diff"](before, after), "log_after": after["log_top"], "shots": [e1, e2]}
        os.makedirs(base, exist_ok=True)
        json.dump(rec, open(base + "/result.json", "w"), indent=1)
        summary.append(rec)
        print(json.dumps({"sid": sid, "case": n, "diff": rec["diff"], "status": [r.get("status") for r in results], "log": after["log_top"].get("what")})[:700], flush=True)
json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1)
