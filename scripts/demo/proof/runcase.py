"""Run one Adobe case on one student through a saving path, record before/after, then (optionally) reset.
usage: python3 runcase.py <sid> <case-no> '<json spec>'   spec = {"calls": [[METHOD, path, body|null], ...]}
Writes $DEMO_OUT/cases/<sid>-c<n>.json with before, calls, after, diff, plan-log top entry.
"""
import json, os, sys, time, urllib.request, urllib.error

API = "http://127.0.0.1:8010"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"null")
        except Exception:
            return e.code, None


def snap(sid):
    _, s = call("GET", f"/api/admin/lab/snapshot?student_id={sid}")
    p = (s or {}).get("plan") or {}
    wk = p.get("week") or {}
    _, today = call("GET", f"/api/students/{sid}/today")
    _, log = call("GET", f"/api/students/{sid}/plan-log")
    top = ((log or {}).get("entries") or [{}])[0]
    return {
        "version": (s or {}).get("version"), "hours": (s or {}).get("weekly_hours"), "goal": p.get("goal_id"),
        "standing": p.get("standing"), "semesters": p.get("semesters"),
        "week_min": sum(i.get("minutes", 0) for b in wk.get("blocks", []) for i in b.get("items", [])),
        "week_micros": [b.get("micro") for b in wk.get("blocks", [])],
        "options": p.get("options"), "excluded": p.get("excluded"),
        "today_top": json.dumps(today)[:400] if today else None,
        "log_top": {k: top.get(k) for k in ("version", "who", "origin", "what", "why", "reason", "effects")},
    }


def diff(a, b):
    d = {}
    for k in ("version", "hours", "goal", "standing", "week_min"):
        if a.get(k) != b.get(k):
            d[k] = [a.get(k), b.get(k)]
    sa, sb = a.get("semesters") or {}, b.get("semesters") or {}
    for sem in sorted(set(sa) | set(sb)):
        x, y = set(sa.get(sem, [])), set(sb.get(sem, []))
        if x != y:
            d[f"sem{sem}"] = {"out": sorted(x - y), "in": sorted(y - x)}
    ma, mb = a.get("week_micros") or [], b.get("week_micros") or []
    if ma != mb:
        d["week"] = {"out": [m for m in ma if m not in mb], "in": [m for m in mb if m not in ma], "n": [len(ma), len(mb)]}
    if a.get("options") != b.get("options"):
        d["options_changed"] = True
    return d


def main():
    sid, n, spec = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
    before = snap(sid)
    res = []
    for m, path, body in spec["calls"]:
        t = time.time()
        code, out = call(m, path.replace("{sid}", sid), body)
        res.append({"call": [m, path.replace("{sid}", sid), body], "status": code, "secs": round(time.time() - t, 1),
                    "out": json.dumps(out)[:1500]})
    after = snap(sid)
    rec = {"sid": sid, "case": n, "before": before, "calls": res, "after": after, "diff": diff(before, after)}
    json.dump(rec, open(f"{os.environ.get('DEMO_OUT', '/tmp/demo-proof')}/cases/{sid}-c{n}.json", "w"), indent=1)
    print(json.dumps({"sid": sid, "case": n, "status": [r["status"] for r in res], "diff": rec["diff"],
                      "log": after["log_top"]}, indent=None)[:2500])


main()
