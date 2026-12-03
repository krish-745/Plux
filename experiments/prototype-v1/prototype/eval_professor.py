# Run in the api container with tracing on:
#   docker cp prototype/eval_professor.py funda-p1-api-1:/tmp/ && MSYS_NO_PATHCONV=1 docker exec -w /srv -e PYTHONPATH=/srv funda-p1-api-1 python /tmp/eval_professor.py ["S028|prompt|word1,word2" ...]
"""Professor smoke eval on synthetic students. Each case is one Langfuse trace (eval.professor) with the API request
and its model calls nested inside, plus scores. Runs in the api container, in-process, so context nests."""
import time, uuid
from fastapi.testclient import TestClient
from app import tracing
from prototype.api.main import app

RUN = time.strftime("prof-eval-%Y%m%d-%H%M")
CASES = [  # (student, prompt, words the answer should mention, expected intent family or None)
    ("S028", "explain Kruskal's algorithm", ["edge", "tree"], None),
    ("S028", "what should I study today?", ["minute", "topic", "today", "plan"], None),
    ("S028", "why did my plan change?", ["answer", "plan", "change"], None),
    ("S026", "what is a binary search tree?", ["node", "left", "right"], None),
    ("S026", "I keep failing recursion questions, help", ["base case", "recurs"], None),
    ("S026", "I want to finish my semester early", ["plan", "week", "semester", "goal"], None),
    ("S013", "explain nested quantifiers simply", ["for all", "there exists", "every", "some"], None),
    ("S013", "how am I doing this week?", ["week", "topic", "answer", "progress"], None),
    ("S013", "just give me the answer to my current question", ["hint", "try", "step", "think"], None),
]
import sys
if len(sys.argv) > 1:  # ad-hoc: python prof_eval.py "S028|prompt|word1,word2" ...
    CASES = [(a.split("|")[0], a.split("|")[1], a.split("|")[2].split(","), None) for a in sys.argv[1:]]
    RUN = RUN.replace("prof-eval", "prof-adhoc")
c = TestClient(app)
rows = []
tids = []
for sid, text, words, _ in CASES:
    with tracing.observe("eval.professor", input={"case": text}, metadata={"run": RUN, "student": "synthetic"}) as obs:
        t = time.perf_counter()
        r = c.post("/api/professor/turn", json={"student_id": sid, "text": text, "session_id": uuid.uuid4().hex[:12]})
        ms = int((time.perf_counter() - t) * 1000)
        d = r.json() if r.status_code == 200 else {}
        reply = (d.get("text") or "").lower()
        ok = r.status_code == 200 and len(reply) > 20
        on_topic = any(w in reply for w in words)
        by_model = d.get("source") == "llm"
        tracing.update(obs, input={"student": sid, "prompt": text, "expect_any": words}, output={"reply": d.get("text"), "intent": d.get("intent"), "source": d.get("source")})
        tids.append(tracing.current_trace_id())
        tracing.score(obs, "answered", ok)
        tracing.score(obs, "on_topic", on_topic)
        tracing.score(obs, "by_model", by_model)
        tracing.score(obs, "latency_ms", ms)
        tracing.score(obs, "intent", d.get("intent") or "none")
    rows.append((sid, text, ok, on_topic, d.get("source"), d.get("intent"), ms, reply[:70]))
tracing.flush()
print("run:", RUN, "| tracing:", tracing.status())
for r in rows: print(r)
n = len(rows)
print(f"answered {sum(r[2] for r in rows)}/{n}  on_topic {sum(r[3] for r in rows)}/{n}  by_model {sum(r[4]=='llm' for r in rows)}/{n}")

import base64, json, os, urllib.request
H = os.environ["LANGFUSE_HOST"].rstrip("/")
A = "Basic " + base64.b64encode(f"{os.environ['LANGFUSE_PUBLIC_KEY']}:{os.environ['LANGFUSE_SECRET_KEY']}".encode()).decode()
def api(m, p, body=None):
    r = urllib.request.Request(H + p, method=m, data=json.dumps(body).encode() if body else None,
                               headers={"Authorization": A, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=15))
cfgs = {c["name"]: c for c in api("GET", "/api/public/score-configs?limit=100")["data"]}
cfg = cfgs.get("correct") or api("POST", "/api/public/score-configs", {"name": "correct", "dataType": "BOOLEAN",
      "description": "Human check: is the Professor's reply right and useful for this student?"})
qs = {q["name"]: q for q in api("GET", "/api/public/annotation-queues?limit=100")["data"]}
q = qs.get("professor-eval") or api("POST", "/api/public/annotation-queues", {"name": "professor-eval",
      "description": "Mark each Professor reply correct or not", "scoreConfigIds": [cfg["id"]]})
for t in filter(None, tids):
    api("POST", f"/api/public/annotation-queues/{q['id']}/items", {"objectId": t, "objectType": "TRACE"})
print("queue professor-eval:", len([t for t in tids if t]), "traces added; score config 'correct'")
