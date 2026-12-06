"""Answer one of the student's week blocks through the student route that saves evidence.
usage (run with the API's venv, PYTHONPATH=.:kb/src, DATABASE_URL of the demo3 DB, cwd = worktree):
  python quiz.py <sid> <topic|first> right|wrong
Prints the topic and the server's grading summary as JSON.
"""
import json, sys, urllib.request

from prototype.api import kg_read
from prototype.api.grading import parse_key  # noqa: F401  (kg_read.key_for uses it)

import os
API = os.environ.get("DEMO_API", "http://127.0.0.1:8010")


def http(method, path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def answer(item_id, right):
    k = kg_read.key_for(kg_read.question_id(item_id))
    if k is None or not k[0].gradable:
        return None
    key = k[0]
    if key.format == "mcq":
        c = next(iter(key.correct))
        n = len(k[1]["options"] or [])
        return c if right else (c + 1) % n
    if key.format == "msq":
        s = sorted(key.correct)
        return s if right else [x for x in range(len(k[1]["options"] or [])) if x not in key.correct][:1] or [0]
    if key.format == "numeric":
        v = float(key.rational) if key.rational is not None else key.correct
        return str(v) if right else str(v * 3 + 7)
    return None


def main():
    sid, topic, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    if topic == "first":
        wk = http("GET", f"/api/students/{sid}/plan/week")
        blocks = wk.get("blocks") or (wk.get("week") or {}).get("blocks") or []
        topic = next(b.get("topic") or b.get("micro") for b in blocks)
    b = http("GET", f"/api/students/{sid}/blocks/{topic}")
    ans = []
    for q in b["questions"]:
        r = answer(q["item_id"] if "item_id" in q else q["id"], mode == "right")
        if r is not None:
            ans.append({"item_id": q.get("item_id") or q["id"], "response": r, "seconds": 40})
    out = http("POST", f"/api/students/{sid}/blocks/{topic}/answers", {"answers": ans})
    res = out.get("results") or []
    print(json.dumps({"topic": topic, "sent": len(ans), "right": sum(1 for x in res if x.get("correct")),
                      "keys": [k for k in out if k != "results"][:20]}))


main()
