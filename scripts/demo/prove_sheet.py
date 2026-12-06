"""The presenter's answer sheet for the onboarding replay's "Prove it" test-out (one per walk-through student).

The replay (frontend riffs/onboarding/v4/autopilot.ts) offers each student's PROVE course and runs the live test-out
with replay_of, so the questions come in the same order on every replay. This walks the same route against a running
API, answers from the server's own key, and prints each question with the option to pick. The drafts it opens are
never finished, so nothing reaches any student's record.

Usage (the API's env, from the repo root):
  PYTHONPATH=.:kb/src DATABASE_URL=... python scripts/demo/prove_sheet.py http://127.0.0.1:8028 > docs/demo/prove-it-answers.md
"""
from __future__ import annotations

import json
import sys
import urllib.request

from prototype.api import kg_read

API = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/") + "/api/onboarding"
# Keep in step with PROVE in frontend/src/riffs/onboarding/v4/autopilot.ts (names there, codes here).
PROVE = {"N01": "MAX01", "C011": "HSX39", "S037": "CSX03"}


def call(method: str, path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def students() -> dict[str, dict]:
    with urllib.request.urlopen(API.replace("/api/onboarding", "/api/students"), timeout=60) as r:
        return {s["id"]: s for s in json.loads(r.read())}


def main() -> None:
    rows = students()
    print("# Prove it: the onboarding replay's test-out answers\n")
    print("The replay asks these in this order every time (replay_of). Pick the marked option each time to get "
          "\"proven on day one\". A wrong pick sends the test-out down a different path, so the later questions may "
          "differ. The replay's draft is never finished, so these answers never reach the student's record.\n")
    for sid, code in PROVE.items():
        row = rows[sid]
        d = call("POST", "")["id"]
        call("PATCH", f"/{d}", {"step": "background", "value": {"programme": row["programme"], "semester": int(round(row["semester"]))}})
        call("POST", f"/{d}/teach", {"code": code, "replay_of": sid})
        print(f"## {sid}: {row['programme']}, semester {int(round(row['semester']))}\n")
        n = 0
        while True:
            nx = call("POST", f"/{d}/testout/next")
            if nx["done"]:
                s = nx["summary"]
                print(f"Result: {s['right']} of {s['asked']} on {s['name']}.\n")
                break
            q = nx["question"]
            if n == 0:
                print(f"Course: {nx['subject']['name']} ({code})\n")
            n += 1
            key, _ = kg_read.key_for(kg_read.question_id(q["item_id"]))
            right = sorted(key.correct)[0] if key.format in ("mcq", "msq") else key.correct
            opts = q.get("options") or []
            pick = opts[int(right)] if str(right).isdigit() and int(right) < len(opts) else right
            text = " ".join(str(q.get("text") or q.get("stem") or "").split())
            print(f"{n}. {text}")
            for i, o in enumerate(opts):
                print(f"   - {'**' if o == pick else ''}{' '.join(str(o).split())}{'** (pick this)' if o == pick else ''}")
            print()
            call("POST", f"/{d}/testout/answer", {"item_id": q["item_id"], "response": int(right) if str(right).isdigit() else right, "seconds": 20})


if __name__ == "__main__":
    main()
