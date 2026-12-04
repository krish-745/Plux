"""Persistence proof for every user-data write route (outside /api/admin), in-process (TestClient), throwaway Postgres DB.
Run from the worktree root: LLM_FAKE=1 python scripts/contract_persistence_proof.py
Each scenario: write via API, read back via GET, inspect the table row directly, probe edge cases, then (phase B) build a
fresh world/client (simulated restart) and check again. Writes ops/audits/2026-12-04-contract-audit/raw/persistence-proof.json.
Never touches repo data files: P1_DATA_DIR is a temp dir and the DB is funda_persist_proof on the test server."""
from __future__ import annotations

import faulthandler, json, os, socket, sys, tempfile, time, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "ops/audits/2026-12-04-contract-audit/raw"
ADMIN = os.environ.get("P1_PROOF_ADMIN", "postgresql://funda:funda@127.0.0.1:5435/funda_test")
DBNAME = "funda_persist_proof"
DSN = ADMIN.rsplit("/", 1)[0] + "/" + DBNAME

os.environ.update({"LLM_FAKE": "1", "LLM_MODEL": "", "LLM_API_KEY": "", "EMBEDDING_MODEL": "", "FUNDA_TRACING": "off",
                   "P1_JOBS_WORKER": "0", "PYTHONDONTWRITEBYTECODE": "1", "DATABASE_URL": DSN,
                   "P1_DATA_DIR": tempfile.mkdtemp(prefix="p1persist_")})
for k in [k for k in os.environ if k.startswith("LANGFUSE_") or k.endswith("_API_KEY")]:
    del os.environ[k]
faulthandler.dump_traceback_later(1500, exit=True)

_orig = socket.socket.connect
def _guard(self, addr, *a, **k):
    host = addr[0] if isinstance(addr, tuple) else addr
    if isinstance(host, str) and host not in ("127.0.0.1", "localhost", "::1"):
        raise OSError(f"egress blocked by proof script: {host}")
    return _orig(self, addr, *a, **k)
socket.socket.connect = _guard

import psycopg  # noqa: E402
from psycopg.rows import dict_row  # noqa: E402

with psycopg.connect(ADMIN, autocommit=True, connect_timeout=5) as _c:
    _c.execute(f"DROP DATABASE IF EXISTS {DBNAME} WITH (FORCE)")  # fresh database each run: deterministic start
    _c.execute(f"CREATE DATABASE {DBNAME}")

from fastapi.testclient import TestClient  # noqa: E402

A, B, C = "S028", "S026", "S013"  # write target, isolation witness, forget-all victim
MARK = "PMARK-" + "".join(chr(97 + int(d)) for d in str(int(time.time())))  # letters only: digit runs trip the phone-number gate
UNI = "வணக்கம் 日本語 😀 Ünïcödé"


def Q(sql, *params):
    with psycopg.connect(DSN, row_factory=dict_row, autocommit=True) as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


def N(sql, *params):
    return Q(sql, *params)[0]["n"]


def has(obj, s):
    return s in json.dumps(obj, ensure_ascii=False, default=str)


class Sc:
    def __init__(self, operation):
        self.operation, self.steps, self.expected = operation, [], []
        self.checks = []  # (phase, kind, name, ok, detail)
        self.afters = []
        self.notes = []

    def step(self, s):
        self.steps.append(s)

    def exp(self, s):
        self.expected.append(s)

    def ck(self, kind, name, ok, detail=""):
        self.checks.append(("A", kind, name, bool(ok), str(detail)[:300]))
        return bool(ok)

    def after(self, fn):
        self.afters.append(fn)

    def rck(self, name, ok, detail=""):
        self.checks.append(("B", "restart", name, bool(ok), str(detail)[:300]))

    def note(self, s):
        self.notes.append(s)

    def result(self):
        a = [c for c in self.checks if c[0] == "A"]
        b = [c for c in self.checks if c[0] == "B"]
        pc = [c for c in a if c[1] in ("readback", "db", "write")]
        if not pc:
            persisted = "n/a"
        else:
            okc = sum(1 for c in pc if c[3])
            persisted = "yes" if okc == len(pc) else ("no" if okc == 0 else "partial")
        if not b:
            restart = "n/a"
        else:
            okc = sum(1 for c in b if c[3])
            restart = "yes" if okc == len(b) else ("no" if okc == 0 else "partial")
        failed = [c for c in self.checks if not c[3]]
        return {
            "operation": self.operation,
            "steps": self.steps,
            "expected": self.expected,
            "observed": [f"[{c[0]}/{c[1]}] {'OK' if c[3] else 'FAIL'} {c[2]}" + (f" :: {c[4]}" if c[4] and not c[3] else "")
                         for c in self.checks] + self.notes,
            "persisted": persisted,
            "restart_survives": restart,
            "verdict": "PASS" if not failed else "FAIL: " + "; ".join(c[2] for c in failed),
        }


RESULTS: list[Sc] = []
DEFER: list = []  # (scenario, snapfn): snapshot taken after ALL scenarios, so later writes by other scenarios do not read as drift


def scenario(fn):
    def run(c):
        sc = Sc(fn.__doc__.strip().splitlines()[0] if fn.__doc__ else fn.__name__)
        RESULTS.append(sc)
        try:
            fn(c, sc)
        except Exception as e:  # noqa: BLE001
            sc.ck("harness", "script error " + type(e).__name__, False, traceback.format_exc()[-400:])
        return sc
    run.__name__ = fn.__name__
    return run


def block_for(c, sid):
    t = c.get(f"/api/students/{sid}/today").json()
    return c.get(f"/api/students/{sid}/blocks/{t['step']['topic']}").json()


def answers_for(b):
    qs = [q for q in b["questions"] if q["gradable"]]
    return [{"item_id": q["item_id"], "response": 0 if q["format"] != "msq" else [0], "seconds": 30} for q in qs]


# ------------------------------------------------------------------ scenarios

@scenario
def practice_answers(c, sc):
    """POST /api/students/{sid}/blocks/{topic}/answers (practice answers, evidence, replan)"""
    sc.exp("recorded answers become evidence_log rows, show in history/progress/plan, survive restart; repeat is not double counted; bad payloads rejected; other student untouched")
    b = block_for(c, A)
    body = {"answers": answers_for(b)}
    ev = lambda s: N("select count(*) n from engine.evidence_log where student_id=%s", s)  # noqa: E731
    evA0, evB0 = ev(A), ev(B)
    hist0, prog0 = c.get(f"/api/students/{A}/history").json(), c.get(f"/api/students/{A}/progress").json()
    histB0 = c.get(f"/api/students/{B}/history").json()
    sc.step(f"POST {len(body['answers'])} answers for {A} topic {b['topic']}")
    r = c.post(f"/api/students/{A}/blocks/{b['topic']}/answers", json=body)
    sc.ck("write", "200 on answers", r.status_code == 200, r.text[:200])
    rec = r.json().get("recorded", 0) if r.status_code == 200 else 0
    evA1 = ev(A)
    sc.ck("db", "evidence_log rows added == recorded", evA1 - evA0 == rec and rec > 0, f"added {evA1-evA0}, recorded {rec}")
    hist1, prog1 = c.get(f"/api/students/{A}/history").json(), c.get(f"/api/students/{A}/progress").json()
    sc.ck("readback", "GET progress reflects write", prog1 != prog0)
    sc.note(f"GET history after first submit unchanged={hist1 == hist0} (a block submit only adds a plan version when a replan trigger fires)")
    sc.ck("isolation", "other student's evidence and history untouched", ev(B) == evB0 and c.get(f"/api/students/{B}/history").json() == histB0)
    sc.step("repeat the identical POST")
    r2 = c.post(f"/api/students/{A}/blocks/{b['topic']}/answers", json=body)
    evA2 = ev(A)
    sc.ck("edge", "repeat does not double-count evidence", evA2 == evA1, f"status {r2.status_code}, rows {evA1}->{evA2}")
    sc.step("edge cases: unknown student, unknown item, bad payload, topic not in plan")
    sc.ck("edge", "unknown student 404", c.post("/api/students/NOPE/blocks/x/answers", json=body).status_code == 404)
    b2 = block_for(c, A)
    sc.ck("edge", "item not in block 400", c.post(f"/api/students/{A}/blocks/{b2['topic']}/answers", json={"answers": [{"item_id": "zzz", "response": 0}]}).status_code == 400)
    sc.ck("edge", "bad payload 422", c.post(f"/api/students/{A}/blocks/{b2['topic']}/answers", json={"answers": [{"item_id": "a", "seconds": -1}]}).status_code == 422)
    sc.ck("edge", "topic not in plan 409", c.post(f"/api/students/{A}/blocks/not-a-topic/answers", json=body).status_code == 409)
    sc.ck("edge", "rejected payloads wrote nothing", ev(A) == evA2)
    sc.step("'Just show me' answer: no evidence, p1_shown row")
    from prototype.api import kg_read
    q = b2["questions"][0]
    qid = kg_read.question_id(q["item_id"])
    r3 = c.post(f"/api/students/{A}/blocks/{b2['topic']}/answers", json={"answers": [{"item_id": q["item_id"], "shown": True}]})
    sc.ck("write", "shown answer 200 and recorded 0", r3.status_code == 200 and r3.json().get("recorded") == 0, r3.text[:150])
    sc.ck("db", "p1_shown row stored", N("select count(*) n from p1_shown where student_id=%s and question_id=%s", A, qid) == 1)
    sc.ck("isolation", "p1_shown not stored for other student", N("select count(*) n from p1_shown where student_id=%s and question_id=%s", B, qid) == 0)
    def snap(c):
        evA4 = ev(A)
        hist4, prog4 = c.get(f"/api/students/{A}/history").json(), c.get(f"/api/students/{A}/progress").json()
        plan4 = c.get(f"/api/students/{A}/plan/week").json()

        def later(c2):
            sc.rck("evidence_log count unchanged", ev(A) == evA4)
            sc.rck("p1_shown row survives", N("select count(*) n from p1_shown where student_id=%s and question_id=%s", A, qid) == 1)
            sc.rck("history identical", c2.get(f"/api/students/{A}/history").json() == hist4)
            sc.rck("progress identical", c2.get(f"/api/students/{A}/progress").json() == prog4)
            sc.rck("week plan identical", c2.get(f"/api/students/{A}/plan/week").json() == plan4)
        return later
    DEFER.append((sc, snap))


@scenario
def mock_answers(c, sc):
    """POST /api/students/{sid}/mock/answers (mock test submission) and /api/sim/{sid}/week (simulated week)"""
    sc.exp("simulated week adds evidence rows and plan-log entries that persist; graded mock produces exam evidence rows that persist; repeat not double-counted")
    ev = lambda s_: N("select count(*) n from engine.evidence_log where student_id=%s", s_)  # noqa: E731
    sid = C
    e0 = ev(sid)
    sw = c.post(f"/api/sim/{sid}/week", json={"quality": "strong"})
    sc.step(f"POST sim week strong for {sid}")
    sc.ck("write", "sim week 200", sw.status_code == 200, sw.text[:150])
    sc.ck("db", "sim week added evidence rows", ev(sid) > e0, f"{e0}->{ev(sid)}")
    sc.ck("edge", "bad quality 422, unknown student 404", [c.post(f"/api/sim/{sid}/week", json={"quality": "zzz"}).status_code, c.post("/api/sim/NOPE/week", json={}).status_code] == [422, 404])
    m = c.get(f"/api/students/{sid}/mock").json()
    qs = m.get("questions") or []
    sc.step(f"GET mock for {sid}: ready={m.get('ready')} questions={len(qs)}")
    if not m.get("ready") or not qs:
        sc.note("mock not ready for this student even after a simulated week: mock submit n/a")
        sc.after(lambda c2: sc.rck("sim-week evidence survives", ev(sid) == ev_after))
        ev_after = ev(sid)
        return
    body = {"answers": [{"item_id": q["item_id"], "response": 0 if q.get("format") != "msq" else [0]} for q in qs], "seconds": 60}
    ev0 = ev(sid)
    r = c.post(f"/api/students/{sid}/mock/answers", json=body)
    sc.ck("write", "mock submit 200", r.status_code == 200, r.text[:200])
    ev1 = ev(sid)
    sc.ck("db", "mock evidence rows added", ev1 > ev0, f"{ev0}->{ev1}")
    r2 = c.post(f"/api/students/{sid}/mock/answers", json=body)
    ev2 = ev(sid)
    sc.ck("edge", "repeat mock submit does not double-count", ev2 == ev1, f"status {r2.status_code} {ev1}->{ev2}")
    sc.ck("edge", "oversize answers rejected 422", c.post(f"/api/students/{sid}/mock/answers", json={"answers": [{"item_id": "q"}] * 500}).status_code == 422)
    sc.ck("edge", "unknown student 404", c.post("/api/students/NOPE/mock/answers", json=body).status_code == 404)
    sc.after(lambda c2: sc.rck("mock evidence survives", ev(sid) == ev2))


@scenario
def memory_crud(c, sc):
    """POST/PATCH/DELETE /api/students/{sid}/memory, pin, confirm, reject, pause, forget-all"""
    sc.exp("each write is visible via GET memory/export, stored in p1_memory exactly, logged; delete removes the row and its content; other students isolated")
    desc = f"{MARK} {UNI}"
    r = c.post(f"/api/students/{A}/memory", json={"description": desc, "type": "about", "body": "b" * 600})
    sc.step("add memory with unicode description and 600-char body")
    sc.ck("write", "add 200", r.status_code == 200, r.text[:200])
    mid = r.json().get("id")
    lst = c.get(f"/api/students/{A}/memory").json()
    sc.ck("readback", "GET lists new memory", any(m["id"] == mid for m in lst["active"]))
    row = (Q("select * from p1_memory where id=%s", mid) or [{}])[0]
    sc.ck("db", "p1_memory row exact (unicode, 600-char body)", row.get("description") == desc and row.get("body") == "b" * 600 and row.get("student_id") == A, row.get("description"))
    sc.ck("db", "log row 'add'", N("select count(*) n from p1_memory_log where memory_id=%s and op='add'", mid) >= 1)
    sc.ck("readback", "export includes it", has(c.get(f"/api/students/{A}/memory/export").json(), MARK))
    sc.step("limits: body 601, description 151, empty, bad type")
    sc.ck("edge", "body 601 chars 422", c.post(f"/api/students/{A}/memory", json={"description": "x", "body": "b" * 601}).status_code == 422)
    sc.ck("edge", "description 151 chars 422", c.post(f"/api/students/{A}/memory", json={"description": "d" * 151}).status_code == 422)
    sc.ck("edge", "empty description 422", c.post(f"/api/students/{A}/memory", json={"description": ""}).status_code == 422)
    sc.ck("edge", "bad type 422", c.post(f"/api/students/{A}/memory", json={"description": "x", "type": "nope"}).status_code == 422)
    sc.ck("edge", "unknown student 404", c.post("/api/students/NOPE/memory", json={"description": "x"}).status_code == 404)
    sc.step("repeat identical add")
    r2 = c.post(f"/api/students/{A}/memory", json={"description": desc, "type": "about", "body": "b" * 600})
    n_same = N("select count(*) n from p1_memory where student_id=%s and description=%s and status='active'", A, desc)
    sc.ck("edge", "repeat add keeps exactly one active row", n_same == 1, f"status {r2.status_code} active rows {n_same}")
    mid = [m["id"] for m in c.get(f"/api/students/{A}/memory").json()["active"] if m["description"] == desc][0]
    sc.step("edit then pin")
    newdesc = f"{MARK} edited {UNI}"
    r = c.patch(f"/api/students/{A}/memory/{mid}", json={"description": newdesc})
    sc.ck("write", "patch 200", r.status_code == 200, r.text[:200])
    cur = [m for m in c.get(f"/api/students/{A}/memory").json()["active"] if m["description"] == newdesc]
    sc.ck("readback", "GET shows edited description", len(cur) == 1)
    mid2 = cur[0]["id"] if cur else mid
    sc.ck("db", "p1_memory row has edited description", N("select count(*) n from p1_memory where id=%s and description=%s and status='active'", mid2, newdesc) == 1)
    r = c.post(f"/api/students/{A}/memory/{mid2}/pin", json={"on": True})
    sc.ck("write", "pin 200", r.status_code == 200, r.text[:150])
    sc.ck("db", "pinned stored", N("select count(*) n from p1_memory where id=%s and pinned", mid2) == 1)
    sc.ck("readback", "GET shows pinned", any(m["id"] == mid2 and m["pinned"] for m in c.get(f"/api/students/{A}/memory").json()["active"]))
    sc.step("proposed memories: confirm one, reject one")
    from prototype.api import memory_store
    p1, _ = memory_store.save(A, {"type": "about", "name": "proof-propose-1", "description": MARK + " proposed one", "body": "x"}, untrusted=True)
    p2, _ = memory_store.save(A, {"type": "about", "name": "proof-propose-2", "description": MARK + " proposed two different", "body": "y"}, untrusted=True)
    sc.ck("write", "two proposed memories created", bool(p1 and p2 and p1["action"] == "proposed"), p1)
    lst = c.get(f"/api/students/{A}/memory").json()
    sc.ck("readback", "GET lists them under proposed", len([m for m in lst["proposed"] if MARK in m["description"]]) == 2)
    rc = c.post(f"/api/students/{A}/memory/{p1['id']}/confirm")
    rr = c.post(f"/api/students/{A}/memory/{p2['id']}/reject")
    sc.ck("write", "confirm and reject 200", rc.status_code == 200 and rr.status_code == 200, f"{rc.status_code} {rr.status_code}")
    sc.ck("db", "confirmed row active, rejected row rejected", Q("select status from p1_memory where id=%s", p1["id"])[0]["status"] == "active" and Q("select status from p1_memory where id=%s", p2["id"])[0]["status"] in ("rejected", "archived"), Q("select status from p1_memory where id=%s", p2["id"]))
    lst = c.get(f"/api/students/{A}/memory").json()
    sc.ck("readback", "GET: confirmed active, rejected in neither list", any(m["id"] == p1["id"] for m in lst["active"]) and not any(m["id"] == p2["id"] for m in lst["active"] + lst["proposed"]))
    sc.step("isolation: B reads/edits/deletes A's memory ids")
    sc.ck("isolation", "B list lacks A's memories", not has(c.get(f"/api/students/{B}/memory").json(), MARK))
    sc.ck("isolation", "B patch A's id 404", c.patch(f"/api/students/{B}/memory/{mid2}", json={"description": "hacked"}).status_code == 404)
    sc.ck("isolation", "B pin A's id 404", c.post(f"/api/students/{B}/memory/{mid2}/pin", json={"on": False}).status_code == 404)
    sc.ck("isolation", "B delete A's id 404", c.delete(f"/api/students/{B}/memory/{mid2}").status_code == 404)
    sc.ck("isolation", "B confirm/reject A's id 404", c.post(f"/api/students/{B}/memory/{mid2}/confirm").status_code == 404 and c.post(f"/api/students/{B}/memory/{mid2}/reject").status_code == 404)
    sc.ck("isolation", "A's row intact after B's attempts", N("select count(*) n from p1_memory where id=%s and description=%s and pinned and status='active'", mid2, newdesc) == 1)
    sc.step("missing ids")
    codes = [c.patch(f"/api/students/{A}/memory/9999999", json={"body": "x"}).status_code, c.delete(f"/api/students/{A}/memory/9999999").status_code,
             c.post(f"/api/students/{A}/memory/9999999/pin", json={"on": True}).status_code, c.post(f"/api/students/{A}/memory/9999999/confirm").status_code,
             c.post(f"/api/students/{A}/memory/9999999/reject").status_code]
    sc.ck("edge", "patch/delete/pin/confirm/reject unknown id all 404", codes == [404] * 5, codes)
    sc.step("pause on then off")
    c.post(f"/api/students/{A}/memory/pause", json={"on": True})
    sc.ck("db", "pause stored in p1_instructions", N("select count(*) n from p1_instructions where student_id=%s and memory_paused", A) == 1)
    sc.ck("readback", "GET paused true", c.get(f"/api/students/{A}/memory").json()["paused"] is True)
    c.post(f"/api/students/{A}/speech", json={"speech_lang": "hi"})  # shares the p1_instructions row
    sc.ck("edge", "speech write does not clear memory pause (shared row)", N("select count(*) n from p1_instructions where student_id=%s and memory_paused", A) == 1)
    c.post(f"/api/students/{A}/memory/pause", json={"on": False})
    sc.ck("readback", "GET paused false", c.get(f"/api/students/{A}/memory").json()["paused"] is False)
    sc.step("update then delete a memory; delete leaves no row, no content in log")
    r = c.post(f"/api/students/{A}/memory", json={"description": MARK + " to-delete zebra-quokka-zq", "body": "zq body"})
    sc.ck("write", "add for delete test 200", r.status_code == 200, r.text[:200])
    did = r.json()["id"]
    c.patch(f"/api/students/{A}/memory/{did}", json={"body": "zq body edited"})
    rd = c.delete(f"/api/students/{A}/memory/{did}")
    sc.ck("write", "delete 200", rd.status_code == 200, rd.text[:100])
    sc.ck("readback", "GET no longer lists it", not has(c.get(f"/api/students/{A}/memory").json(), "zebra-quokka-zq"))
    sc.ck("db", "p1_memory row gone", N("select count(*) n from p1_memory where id=%s", did) == 0, Q("select status from p1_memory where id=%s", did))
    leak = N("select count(*) n from p1_memory_log where memory_id=%s and (before::text like '%%zebra-quokka-zq%%' or after::text like '%%zebra-quokka-zq%%')", did)
    sc.ck("db", "no content left in p1_memory_log after forget", leak == 0, f"{leak} log rows still hold the text")
    sc.ck("edge", "export no longer holds it", not has(c.get(f"/api/students/{A}/memory/export").json(), "zebra-quokka-zq"))
    sc.ck("edge", "repeat delete 404", c.delete(f"/api/students/{A}/memory/{did}").status_code == 404)
    sc.ck("edge", "patch deleted id 404", c.patch(f"/api/students/{A}/memory/{did}", json={"body": "x"}).status_code == 404)
    sc.step("forget-all on a third student only")
    c.post(f"/api/students/{C}/memory", json={"description": MARK + " c-one"})
    c.post(f"/api/students/{C}/memory", json={"description": MARK + " c-two different words entirely"})
    nA = N("select count(*) n from p1_memory where student_id=%s and status='active'", A)
    rf = c.post(f"/api/students/{C}/memory/forget-all")
    sc.ck("write", "forget-all 200", rf.status_code == 200, rf.text[:100])
    left = N("select count(*) n from p1_memory where student_id=%s", C)
    sc.ck("db", "C has no memory rows left", left == 0, f"{left} rows")
    sc.ck("readback", "GET C empty", not c.get(f"/api/students/{C}/memory").json()["active"])
    sc.ck("isolation", "A's memories untouched by C's forget-all", N("select count(*) n from p1_memory where student_id=%s and status='active'", A) == nA)
    sc.ck("edge", "forget-all repeat is harmless", c.post(f"/api/students/{C}/memory/forget-all").status_code == 200)
    tomb = N("select count(*) n from p1_memory_tombstones where student_id=%s", A)
    def snap(c):
        ids_after = {m["id"] for m in c.get(f"/api/students/{A}/memory").json()["active"]}
        return lambda c2: sc.rck("active id set identical", {m["id"] for m in c2.get(f"/api/students/{A}/memory").json()["active"]} == ids_after)
    DEFER.append((sc, snap))

    def later(c2):
        L = c2.get(f"/api/students/{A}/memory").json()
        sc.rck("edited+pinned memory present", any(m["id"] == mid2 and m["description"] == newdesc and m["pinned"] for m in L["active"]))
        sc.rck("confirmed memory present", any(m["id"] == p1["id"] for m in L["active"]))
        sc.rck("rejected memory still absent", not any(m["id"] == p2["id"] for m in L["active"] + L["proposed"]))
        sc.rck("deleted memory still absent", not has(L, "zebra-quokka-zq"))
        sc.rck("paused false", L["paused"] is False)
        sc.rck("C still empty", not c2.get(f"/api/students/{C}/memory").json()["active"])
        sc.rck("tombstones kept", N("select count(*) n from p1_memory_tombstones where student_id=%s", A) == tomb)
        sc.rck("B still has no A memory", not has(c2.get(f"/api/students/{B}/memory").json(), MARK))
    sc.after(later)


@scenario
def threads_and_turns(c, sc):
    """POST /api/students/{sid}/threads, /api/threads/{tid}/close|compact, /asides/{turn}/save, POST /api/professor/turn"""
    sc.exp("thread open is resumable, a turn is stored in p1_turns and shown by conversation/thread view; close persists; aside save writes a note; off-record turn stored nowhere")
    r = c.post(f"/api/students/{A}/threads", json={"kind": "dock"})
    sc.step("open dock thread twice")
    sc.ck("write", "open 200", r.status_code == 200, r.text[:150])
    tid = r.json()["id"]
    r2 = c.post(f"/api/students/{A}/threads", json={"kind": "dock"})
    sc.ck("edge", "second open resumes same thread", r2.json()["id"] == tid, f"{tid} vs {r2.json()['id']}")
    sc.ck("db", "p1_threads row open", N("select count(*) n from p1_threads where id=%s and student_id=%s and status='open'", tid, A) == 1)
    sc.ck("readback", "GET /threads lists it", any(t["id"] == tid for t in c.get(f"/api/students/{A}/threads").json()))
    sc.ck("isolation", "B's thread list lacks it", not any(t["id"] == tid for t in c.get(f"/api/students/{B}/threads").json()))
    codes = [c.post(f"/api/students/{A}/threads", json={"kind": "zzz"}).status_code, c.post("/api/students/NOPE/threads", json={"kind": "dock"}).status_code,
             c.post(f"/api/students/{A}/threads", json={"kind": "board", "surface_key": "nope"}).status_code]
    sc.ck("edge", "bad kind 422, unknown student 404, bad board 422", codes == [422, 404, 422], codes)
    codes = [c.get("/api/threads/nope").status_code, c.post("/api/threads/nope/close", json={}).status_code, c.post("/api/threads/nope/compact", json={}).status_code]
    sc.ck("edge", "missing thread 404 on GET/close/compact", codes == [404] * 3, codes)
    sc.step("send a unicode turn, a 4000-char turn, a 4001-char turn, an off-record turn")
    text = f"{MARK} {UNI} what should I do next?"
    t = c.post("/api/professor/turn", json={"student_id": A, "text": text, "thread_id": tid, "client_turn_id": "ct-" + MARK[-8:]})
    sc.ck("write", "turn 200", t.status_code == 200, t.text[:200])
    big = ("L" * 3990 + " " + MARK[-9:])[:4000]
    tb = c.post("/api/professor/turn", json={"student_id": A, "text": big, "thread_id": tid})
    sc.ck("write", "4000-char turn 200", tb.status_code == 200, tb.text[:100])
    sc.ck("edge", "4001-char turn 422", c.post("/api/professor/turn", json={"student_id": A, "text": "z" * 4001, "thread_id": tid}).status_code == 422)
    gs = c.post("/api/professor/turn", json={"student_id": "NOPE", "text": "hi"}).status_code
    sc.ck("edge", "unknown student turn 404", gs == 404, gs)
    off = f"{MARK} OFFRECORD-secret"
    to = c.post("/api/professor/turn", json={"student_id": A, "text": off, "off_record": True})
    sc.ck("write", "off-record turn 200", to.status_code == 200, to.text[:100])
    sc.ck("db", "student turn stored exactly in p1_turns", N("select count(*) n from p1_turns where student_id=%s and role='student' and text=%s", A, text) == 1)
    got = N("select coalesce(max(length(text)),0) n from p1_turns where student_id=%s and role='student' and text like 'LLLL%%'", A)
    sc.ck("db", "4000-char turn stored in full (API accepts 4000)", got == 4000, f"stored length {got}; professor.MAX_IN clips input silently to 1500")
    sc.ck("db", "professor reply row stored", N("select count(*) n from p1_turns where student_id=%s and thread_id=%s and role='professor'", A, tid) >= 1)
    sc.ck("readback", "GET conversation shows the turn", has(c.get(f"/api/students/{A}/conversation").json(), MARK))
    sc.ck("readback", "GET thread view shows the turn", has(c.get(f"/api/threads/{tid}").json(), MARK))
    sc.ck("isolation", "B's conversation lacks A's text", not has(c.get(f"/api/students/{B}/conversation").json(), MARK))
    stored = N("select count(*) n from p1_turns where text like %s", "%OFFRECORD-secret%")
    mem = N("select count(*) n from p1_memory where description like %s or body like %s", "%OFFRECORD-secret%", "%OFFRECORD-secret%")
    sc.ck("edge", "off-record text stored nowhere (p1_turns, memory, conversation)", stored == 0 and mem == 0 and not has(c.get(f"/api/students/{A}/conversation").json(), "OFFRECORD-secret"), f"p1_turns {stored}, p1_memory {mem}")
    sc.step("side question then save the aside")
    ta = c.post("/api/professor/turn", json={"student_id": A, "text": f"{MARK} /btw what is a stack?", "thread_id": tid, "mode": "aside"})
    sc.ck("write", "aside turn 200", ta.status_code == 200, ta.text[:100])
    asides = Q("select id from p1_turns where thread_id=%s and kind='aside' and role='professor' order by id desc limit 1", tid)
    if asides:
        sv = c.post(f"/api/threads/{tid}/asides/{asides[0]['id']}/save")
        sc.ck("write", "aside save 200", sv.status_code == 200, sv.text[:100])
        sc.ck("db", "note turn (kind='note') stored in p1_turns", N("select count(*) n from p1_turns where thread_id=%s and kind='note' and text like 'Side note:%%'", tid) >= 1)
        sc.ck("edge", "unknown aside 404", c.post(f"/api/threads/{tid}/asides/99999999/save").status_code == 404)
    else:
        sc.note("no aside turn row produced under LLM_FAKE; aside save not exercised")
    sc.step("compact, close, repeat close, reopen")
    sc.ck("write", "compact 200", c.post(f"/api/threads/{tid}/compact", json={}).status_code == 200)
    rc = c.post(f"/api/threads/{tid}/close", json={"reason": "new_chat"})
    sc.ck("write", "close 200", rc.status_code == 200, rc.text[:100])
    sc.ck("db", "p1_threads status closed", N("select count(*) n from p1_threads where id=%s and status='closed'", tid) == 1)
    tv = c.get(f"/api/threads/{tid}").json()
    sc.ck("readback", "GET thread shows closed", has(tv.get("thread", tv), '"status": "closed"'), str(tv)[:150])
    sc.ck("edge", "repeat close harmless", c.post(f"/api/threads/{tid}/close", json={"reason": "new_chat"}).status_code == 200)
    sc.ck("edge", "bad close reason 422", c.post(f"/api/threads/{tid}/close", json={"reason": "zzz"}).status_code == 422)
    r3 = c.post(f"/api/students/{A}/threads", json={"kind": "dock"})
    sc.ck("edge", "reopen after close gives a new thread", r3.json()["id"] != tid)
    nturns = N("select count(*) n from p1_turns where thread_id=%s", tid)
    c.post("/api/professor/turn", json={"student_id": C, "text": MARK + "OPEN hello"})
    sc.ck("readback", "GET conversation of an unclosed dock shows the turn", has(c.get(f"/api/students/{C}/conversation").json(), MARK + "OPEN"))

    def later(c2):
        sc.rck("closed thread still closed", N("select count(*) n from p1_threads where id=%s and status='closed'", tid) == 1)
        sc.rck("turn count identical", N("select count(*) n from p1_turns where thread_id=%s", tid) == nturns)
        sc.rck("open dock conversation (student C) still shows its turn", has(c2.get(f"/api/students/{C}/conversation").json(), MARK + "OPEN"))
        sc.rck("thread view still shows turn", has(c2.get(f"/api/threads/{tid}").json(), MARK))
        sc.rck("off-record still stored nowhere", N("select count(*) n from p1_turns where text like %s", "%OFFRECORD-secret%") == 0)
    sc.after(later)


@scenario
def speech_prefs_and_spoken_upto(c, sc):
    """POST /api/students/{sid}/speech and /speech/spoken-upto (voice prefs and barge-in marker)"""
    sc.exp("prefs stored per student (partial update keeps other fields), spoken_upto lands on the professor turn row; unknown turn not reported as saved")
    r = c.post(f"/api/students/{A}/speech", json={"speech_on": True, "speech_lang": "hi", "voice_mode": "hands_free"})
    sc.step("set prefs, then a partial update")
    sc.ck("write", "set 200", r.status_code == 200, r.text[:150])
    c.post(f"/api/students/{A}/speech", json={"voice_patience": "patient"})
    g = c.get(f"/api/students/{A}/speech").json()
    sc.ck("readback", "GET shows all fields from both writes", g["speech_on"] is True and g["speech_lang"] == "hi" and g["voice_mode"] == "hands_free" and g["voice_patience"] == "patient", g)
    row = Q("select * from p1_instructions where student_id=%s", A)
    sc.ck("db", "p1_instructions row matches", bool(row) and row[0]["speech_on"] and row[0]["speech_lang"] == "hi" and row[0]["voice_patience"] == "patient", row)
    sc.ck("isolation", "B unchanged (defaults)", c.get(f"/api/students/{B}/speech").json()["speech_lang"] == "en")
    codes = [c.post(f"/api/students/{A}/speech", json={"speech_lang": "fr"}).status_code, c.post(f"/api/students/{A}/speech", json={"voice_mode": "x"}).status_code]
    sc.ck("edge", "bad lang / mode 422", codes == [422, 422], codes)
    ghost = c.post("/api/students/NOPE/speech", json={"speech_lang": "hi"})
    orphan = N("select count(*) n from p1_instructions where student_id='NOPE'")
    sc.ck("edge", "unknown student rejected (no orphan p1_instructions row)", ghost.status_code == 404 and orphan == 0, f"status {ghost.status_code}, orphan rows {orphan}")
    sc.ck("edge", "empty body is harmless", c.post(f"/api/students/{A}/speech", json={}).status_code == 200)
    sc.step("spoken-upto on a real professor turn, then on an unknown turn id")
    ct = "spk-" + MARK[-8:]
    c.post("/api/professor/turn", json={"student_id": A, "text": "hello spoken", "client_turn_id": ct})
    pr = Q("select id from p1_turns where student_id=%s and client_turn_id=%s and role='professor'", A, ct)
    if pr:
        ru = c.post(f"/api/students/{A}/speech/spoken-upto", json={"turn_id": ct, "upto": 42})
        sc.ck("write", "spoken-upto 200", ru.status_code == 200)
        sc.ck("db", "reply jsonb holds spoken_upto=42", Q("select reply->>'spoken_upto' v from p1_turns where id=%s", pr[0]["id"])[0]["v"] == "42")
        c.post(f"/api/students/{B}/speech/spoken-upto", json={"turn_id": ct, "upto": 7})
        sc.ck("isolation", "B cannot set A's turn marker", Q("select reply->>'spoken_upto' v from p1_turns where id=%s", pr[0]["id"])[0]["v"] == "42")
    else:
        sc.note("no professor row with client_turn_id; spoken-upto positive case not exercised")
    ru3 = c.post(f"/api/students/{A}/speech/spoken-upto", json={"turn_id": "no-such-turn", "upto": 5})
    sc.ck("edge", "unknown turn id: not reported ok when nothing was updated", ru3.status_code != 200 or ru3.json().get("ok") is not True, f"{ru3.status_code} {ru3.text}")
    ghost2 = c.post("/api/students/NOPE/speech/spoken-upto", json={"turn_id": "x", "upto": 1})
    sc.ck("edge", "unknown student spoken-upto 404", ghost2.status_code == 404, f"{ghost2.status_code}")
    gA = c.get(f"/api/students/{A}/speech").json()
    sc.after(lambda c2: (sc.rck("prefs identical after restart", c2.get(f"/api/students/{A}/speech").json() == gA),
                         sc.rck("spoken_upto survives", (not pr) or Q("select reply->>'spoken_upto' v from p1_turns where id=%s", pr[0]["id"])[0]["v"] == "42")))


@scenario
def nudges_mark(c, sc):
    """POST /api/students/{sid}/nudges/{nid}/{status} (opened / dismissed)"""
    sc.exp("status change stored; dismissed nudge leaves the ready list; other student cannot change it; bad status 404")
    c.post(f"/api/students/{A}/threads", json={"kind": "dock"})
    L = c.get(f"/api/students/{A}/nudges").json()
    sc.step(f"GET nudges: {len(L)} ready")
    if not L:
        rows = Q("select id,status from p1_nudges where student_id=%s order by id", A)
        if not rows:
            sc.note("no nudge available for A; scenario n/a")
            return
        nid = rows[0]["id"]
    else:
        nid = L[0]["id"]
    sc.ck("edge", "bad status 404", c.post(f"/api/students/{A}/nudges/{nid}/zzz").status_code == 404)
    sc.ck("isolation", "B cannot mark A's nudge", c.post(f"/api/students/{B}/nudges/{nid}/dismissed").status_code == 404 and Q("select status from p1_nudges where id=%s", nid)[0]["status"] != "dismissed")
    r = c.post(f"/api/students/{A}/nudges/{nid}/dismissed")
    sc.ck("write", "dismiss 200", r.status_code == 200, r.text)
    sc.ck("db", "status dismissed in p1_nudges", Q("select status from p1_nudges where id=%s", nid)[0]["status"] == "dismissed")
    sc.ck("readback", "GET no longer lists it", not any(n["id"] == nid for n in c.get(f"/api/students/{A}/nudges").json()))
    sc.ck("edge", "repeat dismiss idempotent 200", c.post(f"/api/students/{A}/nudges/{nid}/dismissed").status_code == 200)
    sc.ck("edge", "missing nudge id 404", c.post(f"/api/students/{A}/nudges/9999999/opened").status_code == 404)
    sc.after(lambda c2: sc.rck("still dismissed after restart", Q("select status from p1_nudges where id=%s", nid)[0]["status"] == "dismissed" and not any(n["id"] == nid for n in c2.get(f"/api/students/{A}/nudges").json())))


@scenario
def profile_and_plan_changes(c, sc):
    """POST /api/students/{sid}/profile, /goal, /reject-course, plan-log put-back and object, clock advance"""
    sc.exp("each change bumps plan version, appears in plan-log, changes the matching GET (students goal, semester plan, clock) and survives restart")
    sc.step("profile: hours, then cgpa and headroom")
    r = c.post(f"/api/students/{B}/profile", json={"hours_per_week": 11})
    sc.ck("write", "hours update 200", r.status_code == 200, r.text[:200])
    pj = json.loads(Q("select profile_json from engine.students where student_id=%s", B)[0]["profile_json"])
    hrs = {k: v for k, v in pj.items() if "hour" in k}
    sc.ck("db", "engine.students profile holds hours 11", 11 in hrs.values() or 11.0 in hrs.values(), hrs)
    r = c.post(f"/api/students/{B}/profile", json={"cgpa": 8.1, "credit_headroom": 2})
    sc.ck("write", "cgpa/headroom update 200", r.status_code == 200, r.text[:200])
    pj2 = json.loads(Q("select profile_json from engine.students where student_id=%s", B)[0]["profile_json"])
    sc.ck("db", "profile_json holds cgpa 8.1", has(pj2, "8.1"), {k: v for k, v in pj2.items() if "cgpa" in k.lower() or "grade" in k.lower()})
    codes = [c.post(f"/api/students/{B}/profile", json={"cgpa": 11}).status_code, c.post(f"/api/students/{B}/profile", json={"hours_per_week": 0}).status_code]
    sc.ck("edge", "cgpa 11 / hours 0 -> 422", codes == [422, 422], codes)
    sc.ck("edge", "unknown student profile 404", c.post("/api/students/NOPE/profile", json={"cgpa": 7}).status_code == 404)
    sc.ck("readback", "a GET route returns the profile fields (grades/cgpa/headroom)", False, "no GET /profile; fields only visible through plan effects and plan-log")
    sc.step("goal change")
    goals = [g.get("goal_id") or g.get("id") for g in c.get("/api/goals").json()]
    cur_goal = next(s for s in c.get("/api/students").json() if s["id"] == B)["goal_id"]
    new_goal = next((g for g in goals if g and g != cur_goal and g.startswith("GOAL_")), None)
    r = c.post(f"/api/students/{B}/goal", json={"goal_id": new_goal})
    sc.ck("write", f"goal change {cur_goal}->{new_goal} 200", r.status_code == 200, r.text[:200])
    now_goal = next(s for s in c.get("/api/students").json() if s["id"] == B)["goal_id"]
    sc.ck("readback", "GET /students shows new goal", now_goal == new_goal, now_goal)
    sc.ck("edge", "unknown goal 422", c.post(f"/api/students/{B}/goal", json={"goal_id": "GOAL_NOPE"}).status_code == 422)
    sc.step("reject a course then put it back via plan-log")
    sem = c.get(f"/api/students/{B}/plan/semester").json()
    cands = [x["code"] for s in sem["semesters"][1:] for x in s["courses"] if not x["compulsory"]]
    rej, r = None, None
    for cand in cands:
        r = c.post(f"/api/students/{B}/reject-course", json={"code": cand})
        if r.status_code == 200:
            rej = cand
            break
    if not rej:
        sc.note(f"no future non-compulsory course could be rejected ({len(cands)} tried; last {r.status_code if r else None} {r.text[:100] if r else ''})")
    if rej:
        sc.ck("write", "reject 200", r.status_code == 200, r.text[:200])
        sem2 = c.get(f"/api/students/{B}/plan/semester").json()
        sc.ck("readback", "course gone from semester plan", rej not in [x["code"] for s in sem2["semesters"] for x in s["courses"]])
        log = c.get(f"/api/students/{B}/plan-log").json()
        ent = next((e for e in log["entries"] if e.get("kind") == "reject_course"), None)
        sc.ck("readback", "plan-log has the reject entry", ent is not None)
        if ent:
            rpb = c.post(f"/api/students/{B}/plan-log/{ent['version']}/put-back")
            sc.ck("write", "put-back 200 (creates a proposal that needs approval)", rpb.status_code == 200 and rpb.json().get("status") == "proposed", rpb.text[:200])
            pb_id = rpb.json().get("id")
            sc.ck("readback", "put-back proposal listed as open", any(x["id"] == pb_id for x in c.get(f"/api/students/{B}/proposals").json()))
            ap = c.post(f"/api/students/{B}/proposals/{pb_id}/approve")
            sc.ck("write", "approve put-back 200", ap.status_code == 200, ap.text[:150])
            sem3 = c.get(f"/api/students/{B}/plan/semester").json()
            sc.ck("readback", "course is back after approved put-back", rej in [x["code"] for s in sem3["semesters"] for x in s["courses"]])
            sc.ck("db", "plan_meta marks the original as reverted", Q("select reverted_by from p1_plan_meta where student_id=%s and version=%s", B, ent["version"])[0]["reverted_by"] is not None)
            v_before = N("select count(*) n from engine.plan_versions where student_id=%s", B)
            again = c.post(f"/api/students/{B}/plan-log/{ent['version']}/put-back")
            sc.ck("edge", "put-back of an already reverted change is refused (not a second proposal)", again.status_code in (409, 422) or again.json().get("status") in ("refused", "invalid"), f"{again.status_code} {again.text[:120]}")
            if again.status_code == 200 and again.json().get("id"):
                ap2 = c.post(f"/api/students/{B}/proposals/{again.json()['id']}/approve")
                sc.ck("edge", "approving the stale second put-back adds no plan version", N("select count(*) n from engine.plan_versions where student_id=%s", B) == v_before, f"{ap2.status_code} {ap2.text[:120]}")
    sc.ck("edge", "reject unknown course 404", c.post(f"/api/students/{B}/reject-course", json={"code": "ZZZ999"}).status_code == 404)
    sc.step("object to a log entry (real and non-existent version)")
    entries = c.get(f"/api/students/{B}/plan-log").json()["entries"]
    v_last = entries[0]["version"]
    ob = c.post(f"/api/students/{B}/plan-log/{v_last}/object", json={"note": MARK + " wrong"})
    sc.ck("write", "object 200", ob.status_code == 200)
    sc.ck("db", "objection row stored", N("select count(*) n from p1_plan_meta where student_id=%s and objection like %s", B, MARK + "%") == 1)
    ob2 = c.post(f"/api/students/{B}/plan-log/999999/object", json={"note": "ghost"})
    orph = N("select count(*) n from p1_plan_meta where student_id=%s and version=999999", B)
    sc.ck("edge", "objection on non-existent version is rejected (no orphan row)", ob2.status_code in (404, 422) and orph == 0, f"status {ob2.status_code}, orphan p1_plan_meta rows {orph}")
    sc.step("clock advance")
    d0 = Q("select now_days from p1_clock where student_id=%s", B)
    r = c.post(f"/api/students/{B}/clock/advance", json={"days": 3})
    d1 = Q("select now_days from p1_clock where student_id=%s", B)
    sc.ck("write", "advance 200", r.status_code == 200, r.text)
    sc.ck("db", "p1_clock moved by 3", bool(d1) and (d1[0]["now_days"] - (d0[0]["now_days"] if d0 else 0)) == 3, f"{d0}->{d1}")
    codes = [c.post(f"/api/students/{B}/clock/advance", json={"days": 0}).status_code, c.post(f"/api/students/{B}/clock/advance", json={"days": 121}).status_code]
    sc.ck("edge", "days 0 / 121 -> 422", codes == [422, 422], codes)
    sc.ck("edge", "unknown student advance 404", c.post("/api/students/NOPE/clock/advance", json={"days": 1}).status_code == 404)
    opts = c.get(f"/api/students/{B}/options").json()
    sc.note(f"options available for {B}: {list(opts)[:5]} (options/choose not exercised when empty)")
    if opts:
        t0 = next(iter(opts))
        ch = c.post(f"/api/students/{B}/options/choose", json={"choice": "later", "topic": t0})
        sc.note(f"options/choose {t0}: {ch.status_code} {ch.text[:100]}")
    def snap(c):
        sem_end = c.get(f"/api/students/{B}/plan/semester").json()
        goal_end = next(s for s in c.get("/api/students").json() if s["id"] == B)["goal_id"]
        wk_end = c.get(f"/api/students/{B}/plan/week").json()
        clock_end = Q("select now_days from p1_clock where student_id=%s", B)[0]["now_days"]
        nmeta = N("select count(*) n from p1_plan_meta where student_id=%s", B)
        pj_end = Q("select profile_json from engine.students where student_id=%s", B)[0]["profile_json"]

        def later(c2):
            sc.rck("goal identical", next(s for s in c2.get("/api/students").json() if s["id"] == B)["goal_id"] == goal_end)
            sc.rck("semester plan identical", c2.get(f"/api/students/{B}/plan/semester").json() == sem_end)
            sc.rck("week plan identical", c2.get(f"/api/students/{B}/plan/week").json() == wk_end)
            sc.rck("clock identical", Q("select now_days from p1_clock where student_id=%s", B)[0]["now_days"] == clock_end)
            sc.rck("plan_meta rows identical", N("select count(*) n from p1_plan_meta where student_id=%s", B) == nmeta)
            sc.rck("profile_json identical", Q("select profile_json from engine.students where student_id=%s", B)[0]["profile_json"] == pj_end)
            sc.rck("plan-log reachable", c2.get(f"/api/students/{B}/plan-log").status_code == 200)
        return later
    DEFER.append((sc, snap))


@scenario
def proposals_and_voice_pending(c, sc):
    """POST /api/students/{sid}/proposals/{pid}/approve|decline, voice/pending/{pid}/confirm|cancel"""
    sc.exp("approve applies the plan change once; decline stores reason and a goals memory; voice confirm uses the same path; others 404")
    from prototype.api import proposals
    from prototype.api.engine import world
    w = world()
    p = proposals.create(w, A, "set_hours", {"hours_per_week": 7}, origin="professor", reason="proof")
    sc.step(f"create proposal set_hours: {p.get('status')}")
    if p.get("status") != "proposed":
        sc.note(f"could not create an open proposal ({p.get('status')} {str(p)[:120]}); approve path n/a")
    else:
        pid = p["id"]
        sc.ck("readback", "GET proposals lists it", any(x["id"] == pid for x in c.get(f"/api/students/{A}/proposals").json()))
        sc.ck("isolation", "B cannot approve A's proposal (404)", c.post(f"/api/students/{B}/proposals/{pid}/approve").status_code == 404)
        r = c.post(f"/api/students/{A}/proposals/{pid}/approve")
        sc.ck("write", "approve 200", r.status_code == 200, r.text[:150])
        sc.ck("db", "p1_proposals status applied", Q("select status from p1_proposals where id=%s", pid)[0]["status"] == "applied")
        sc.ck("readback", "no longer listed as open", not any(x["id"] == pid for x in c.get(f"/api/students/{A}/proposals").json()))
        vsame = N("select count(*) n from engine.plan_versions where student_id=%s", A)
        rep = c.post(f"/api/students/{A}/proposals/{pid}/approve")
        sc.ck("edge", "repeat approve adds no plan version", N("select count(*) n from engine.plan_versions where student_id=%s", A) == vsame, f"{rep.status_code} {rep.text[:80]}")
        sc.ck("edge", "decline after apply refused (404)", c.post(f"/api/students/{A}/proposals/{pid}/decline", json={}).status_code == 404)
    p2 = proposals.create(w, A, "set_hours", {"hours_per_week": 9}, origin="professor", reason="proof2")
    if p2.get("status") == "proposed":
        pid2 = p2["id"]
        r = c.post(f"/api/students/{A}/proposals/{pid2}/decline", json={"reason": "not_enough_time", "note": UNI})
        sc.ck("write", "decline 200", r.status_code == 200, r.text[:150])
        row = Q("select status, decline_reason from p1_proposals where id=%s", pid2)[0]
        sc.ck("db", "declined with reason stored", row["status"] == "declined" and row["decline_reason"] == "not_enough_time", row)
        sc.ck("db", "decline wrote a goals memory", N("select count(*) n from p1_memory where student_id=%s and name=%s", A, f"declined-set-hours-{pid2}") == 1)
        sc.ck("edge", "repeat decline 404", c.post(f"/api/students/{A}/proposals/{pid2}/decline", json={}).status_code == 404)
    codes = [c.post(f"/api/students/{A}/proposals/9999999/approve").status_code, c.post(f"/api/students/{A}/proposals/9999999/decline", json={}).status_code]
    sc.ck("edge", "missing proposal 404", codes == [404, 404], codes)
    sc.ck("edge", "bad decline reason 422", c.post(f"/api/students/{A}/proposals/9999999/decline", json={"reason": "zzz"}).status_code == 422)
    sc.step("voice pending: confirm and cancel")
    try:
        from prototype.api.voice import pending
        p3 = proposals.create(w, A, "set_hours", {"hours_per_week": 5}, origin="professor", reason="voice")
        if p3.get("status") == "proposed":
            rq = pending.request(w, A, "proposal", str(p3["id"]), "approve")
            sc.step(f"pending.request -> {str(rq)[:120]}")
            cur = pending.current(A)
            if cur:
                rcf = c.post(f"/api/students/{A}/voice/pending/{cur['id']}/confirm")
                sc.ck("write", "voice confirm 200", rcf.status_code == 200, rcf.text[:150])
                sc.ck("db", "pending row confirmed", Q("select status from p1_voice_pending where id=%s", cur["id"])[0]["status"] == "confirmed")
                sc.ck("db", "proposal applied by voice confirm", Q("select status from p1_proposals where id=%s", p3["id"])[0]["status"] == "applied")
                sc.ck("edge", "repeat confirm 404", c.post(f"/api/students/{A}/voice/pending/{cur['id']}/confirm").status_code == 404)
            else:
                sc.note("pending.request created no current pending row; confirm path n/a")
        p4 = proposals.create(w, A, "set_hours", {"hours_per_week": 6}, origin="professor", reason="voice2")
        if p4.get("status") == "proposed":
            pending.request(w, A, "proposal", str(p4["id"]), "approve")
            cur = pending.current(A)
            if cur:
                sc.ck("isolation", "B cannot cancel A's pending (404)", c.post(f"/api/students/{B}/voice/pending/{cur['id']}/cancel").status_code == 404)
                rcn = c.post(f"/api/students/{A}/voice/pending/{cur['id']}/cancel")
                sc.ck("write", "voice cancel 200", rcn.status_code == 200, rcn.text[:150])
                sc.ck("db", "pending cancelled and proposal still open", Q("select status from p1_voice_pending where id=%s", cur["id"])[0]["status"] == "cancelled" and Q("select status from p1_proposals where id=%s", p4["id"])[0]["status"] == "proposed")
    except Exception as e:  # noqa: BLE001
        sc.note(f"voice pending path not fully exercised: {type(e).__name__}: {e}")
    codes = [c.post(f"/api/students/{A}/voice/pending/9999999/confirm").status_code, c.post(f"/api/students/{A}/voice/pending/9999999/cancel").status_code]
    sc.ck("edge", "voice confirm/cancel unknown id 404", codes == [404, 404], codes)
    snap = Q("select id,status,decline_reason from p1_proposals where student_id=%s order by id", A)
    vers = N("select count(*) n from engine.plan_versions where student_id=%s", A)
    sc.after(lambda c2: (sc.rck("proposal rows identical", Q("select id,status,decline_reason from p1_proposals where student_id=%s order by id", A) == snap),
                         sc.rck("plan_versions count identical", N("select count(*) n from engine.plan_versions where student_id=%s", A) == vers)))


@scenario
def change_feedback_and_flags(c, sc):
    """POST /api/students/{sid}/changes/{version}/feedback and /api/items/{id}/flag"""
    sc.exp("feedback upserts one row per (student, version) and shows in the change card; flag stored per student/question")
    latest = Q("select max(version) v from engine.plan_versions where student_id=%s", A)[0]["v"]
    r = c.post(f"/api/students/{A}/changes/{latest}/feedback", json={"verdict": "yes", "reason": UNI})
    sc.step(f"feedback on version {latest}")
    sc.ck("write", "feedback 200", r.status_code == 200, r.text[:150])
    row = Q("select verdict, reason from p1_change_feedback where student_id=%s and version=%s", A, latest)
    sc.ck("db", "row stored with unicode reason", len(row) == 1 and row[0]["verdict"] == "yes" and row[0]["reason"] == UNI, row)
    card = c.get(f"/api/students/{A}/changes/{latest}").json()
    sc.ck("readback", "GET change card carries the feedback", has(card, "feedback") and has(card, '"yes"'), str(card)[:150])
    c.post(f"/api/students/{A}/changes/{latest}/feedback", json={"verdict": "not_this"})
    row = Q("select verdict from p1_change_feedback where student_id=%s and version=%s", A, latest)
    sc.ck("edge", "second write updates the same row (one row, new verdict)", len(row) == 1 and row[0]["verdict"] == "not_this", row)
    codes = [c.post(f"/api/students/{A}/changes/{latest}/feedback", json={"verdict": "x"}).status_code, c.post(f"/api/students/{A}/changes/1/feedback", json={"verdict": "yes"}).status_code,
             c.post(f"/api/students/{A}/changes/9999/feedback", json={"verdict": "yes"}).status_code, c.post("/api/students/NOPE/changes/2/feedback", json={"verdict": "yes"}).status_code]
    sc.ck("edge", "bad verdict 422, version 1 422, future version 404, unknown student 404", codes == [422, 422, 404, 404], codes)
    sc.step("flag a question")
    b = block_for(c, A)
    item = b["questions"][0]["item_id"]
    from prototype.api import kg_read
    qid = kg_read.question_id(item)
    rf = c.post(f"/api/items/{item}/flag", json={"student_id": A, "reason": "wrong_answer", "note": UNI})
    sc.ck("write", "flag 200", rf.status_code == 200, rf.text[:150])
    sc.ck("db", "p1_flag_events row for A", N("select count(*) n from p1_flag_events where student_id=%s and question_id=%s and kind='flag'", A, qid) >= 1)
    rf2 = c.post(f"/api/items/{item}/flag", json={"student_id": "NOPE-STUDENT", "reason": "x"})
    orph = N("select count(*) n from p1_flags where student_id='NOPE-STUDENT'")
    sc.ck("edge", "flag by unknown student rejected (no orphan p1_flags row)", rf2.status_code in (404, 422) and orph == 0, f"status {rf2.status_code}, orphan p1_flags rows {orph}")
    sc.ck("edge", "flag on missing item 404", c.post("/api/items/nope-item/flag", json={"student_id": A, "reason": "x"}).status_code == 404)
    fb = Q("select verdict from p1_change_feedback where student_id=%s and version=%s", A, latest)
    fl = N("select count(*) n from p1_flag_events where student_id=%s and question_id=%s", A, qid)
    sc.after(lambda c2: (sc.rck("feedback row identical", Q("select verdict from p1_change_feedback where student_id=%s and version=%s", A, latest) == fb),
                         sc.rck("flag rows identical", N("select count(*) n from p1_flag_events where student_id=%s and question_id=%s", A, qid) == fl),
                         sc.rck("change card still carries feedback", has(c2.get(f"/api/students/{A}/changes/{latest}").json(), "not_this"))))


@scenario
def sessions_habits_outside(c, sc):
    """POST /api/students/{sid}/sessions, /habits/opt-in, /outside/{skill}/check and /check/answer"""
    sc.exp("session rows stored (and only for real students), habits opt-in readable, outside claim stored")
    sid = "sess-" + MARK[-8:]
    r = c.post(f"/api/students/{A}/sessions", json={"session": sid, "planned_minutes": 30, "test_tag": "proof"})
    sc.step("start session, repeat, end session")
    sc.ck("write", "session start 200", r.status_code == 200, r.text)
    sc.ck("db", "p1_sessions row", N("select count(*) n from p1_sessions where id=%s and student_id=%s", sid, A) == 1)
    c.post(f"/api/students/{A}/sessions", json={"session": sid, "planned_minutes": 30})
    sc.ck("edge", "repeat start keeps one row", N("select count(*) n from p1_sessions where id=%s", sid) == 1)
    c.post(f"/api/students/{A}/sessions", json={"session": sid, "ended": True})
    sc.ck("db", "ended_at set", Q("select ended_at from p1_sessions where id=%s", sid)[0]["ended_at"] is not None)
    c.post(f"/api/students/{B}/sessions", json={"session": sid, "ended": True})
    sc.ck("isolation", "B cannot end/alter A's session", Q("select student_id from p1_sessions where id=%s", sid)[0]["student_id"] == A)
    gh = c.post("/api/students/NOPE/sessions", json={"session": "ghost-" + sid})
    orph = N("select count(*) n from p1_sessions where student_id='NOPE'")
    sc.ck("edge", "unknown student session rejected (no orphan row)", gh.status_code in (404, 422) and orph == 0, f"status {gh.status_code}; orphan rows {orph}")
    sc.ck("edge", "short session id 422", c.post(f"/api/students/{A}/sessions", json={"session": "ab"}).status_code == 422)
    sc.step("habits opt-in")
    r = c.post(f"/api/students/{A}/habits/opt-in", json={"on": True})
    sc.ck("write", "opt-in 200", r.status_code == 200, r.text)
    sc.ck("readback", "GET habits opted_in true", c.get(f"/api/students/{A}/habits").json().get("opted_in") is True)
    sc.ck("isolation", "B not opted in", c.get(f"/api/students/{B}/habits").json().get("opted_in") is False)
    gh2 = c.post("/api/students/NOPE/habits/opt-in", json={"on": True})
    orph2 = N("select count(*) n from p1_instructions where student_id='NOPE'")
    sc.ck("edge", "unknown student opt-in rejected (no orphan p1_instructions row)", gh2.status_code in (404, 422) and orph2 == 0, f"status {gh2.status_code}, orphan rows {orph2}")
    sc.step("outside claim then check")
    from prototype.api.engine import world
    from prototype.api.outside import CHECK_GOALS
    sk, osid = None, None
    for stu in c.get("/api/students").json():
        if stu["goal_id"] in CHECK_GOALS:
            steps = c.get(f"/api/students/{stu['id']}/plan/week").json().get("outside") or []
            av = [x["skill"] for x in steps if x.get("check_available")]
            if av:
                sk, osid = av[0], stu["id"]
                break
    sc.note(f"outside skill under test: {sk} for {osid}")
    if not sk:
        sc.note("no student has an available outside check; outside scenario n/a")
        rc = type("R", (), {"status_code": 0, "text": "", "json": lambda self: {}})()
    else:
        rc = c.post(f"/api/students/{osid}/outside/{sk}/check")
    sc.note(f"outside check on {sk}: {rc.status_code} {rc.text[:120]}")
    if rc.status_code == 200:
        sc.ck("db", "p1_outside claim row stored", N("select count(*) n from p1_outside where student_id=%s and skill=%s", osid, sk) == 1)
        sc.ck("isolation", "B has no claim", N("select count(*) n from p1_outside where student_id=%s and skill=%s", B, sk) == 0)
        aid = rc.json().get("attempt_id")
        if aid:
            ra = c.post(f"/api/students/{osid}/outside/{sk}/check/answer", json={"attempt_id": aid, "response": 0})
            sc.ck("write", "check answer 200/422", ra.status_code in (200, 422), ra.text[:120])
            sc.ck("isolation", "B cannot answer A's attempt (404)", c.post(f"/api/students/{B}/outside/{sk}/check/answer", json={"attempt_id": aid, "response": 0}).status_code == 404)
            if ra.status_code == 200:
                sc.ck("db", "check row has correct set", Q("select correct from p1_outside_checks where attempt_id=%s", aid)[0]["correct"] is not None)
        c.post(f"/api/students/{osid}/outside/{sk}/check")
        sc.ck("edge", "repeat check keeps one claim row", N("select count(*) n from p1_outside where student_id=%s and skill=%s", osid, sk) == 1)
    snap = (N("select count(*) n from p1_sessions where student_id=%s", A), N("select count(*) n from p1_outside where student_id=%s", osid or A))
    sc.after(lambda c2: (sc.rck("session/outside row counts identical", (N("select count(*) n from p1_sessions where student_id=%s", A), N("select count(*) n from p1_outside where student_id=%s", osid or A)) == snap),
                         sc.rck("habits opt-in survives", c2.get(f"/api/students/{A}/habits").json().get("opted_in") is True)))


@scenario
def gate_and_quant_mock(c, sc):
    """POST/PUT /api/students/{sid}/mock/gate/{form} and /mock/quant/{form} (timed mock attempts)"""
    sc.exp("start is resumable, each saved answer is visible on the next GET, an attempt resumes after restart, other student has own attempt")
    import sys as _sys
    try:
        from scripts.draft_gate_digital_logic import regenerate
        dest = Path(tempfile.mkdtemp(prefix="gateforms_")) / "forms"
        old = _sys.argv
        _sys.argv = ["regenerate", "--out", str(dest)]
        try:
            regenerate.main()
        finally:
            _sys.argv = old
        os.environ["GATE_DRAFT_FORMS_DIR"] = str(dest)
        sc.note("GATE forms regenerated into a temp dir (route is 404 'disabled' without GATE_DRAFT_FORMS_DIR)")
    except Exception as e:  # noqa: BLE001
        sc.note(f"could not regenerate GATE forms: {type(e).__name__}: {e}")
    r = c.post(f"/api/students/{A}/mock/gate/1")
    sc.step("start GATE form 1")
    sc.ck("write", "start 200", r.status_code == 200, r.text[:150])
    att = r.json().get("attempt_id")
    r2 = c.post(f"/api/students/{A}/mock/gate/1")
    sc.ck("edge", "second start resumes the same attempt", r2.json().get("attempt_id") == att)
    sc.ck("db", "p1_gate_mock one row", N("select count(*) n from p1_gate_mock where student_id=%s and form_id=1", A) == 1)
    q1 = (r.json().get("questions") or [{}])[0]
    ans = 0 if q1.get("format") == "mcq" else ([0] if q1.get("format") == "msq" else "1")
    pu = c.put(f"/api/students/{A}/mock/gate/1/answers/1", json={"attempt_id": att, "response": ans})
    sc.ck("write", "save answer 200", pu.status_code == 200, pu.text[:150])
    g = c.get(f"/api/students/{A}/mock/gate/1").json()
    sc.ck("readback", "GET shows the saved response", bool(g.get("responses")), g.get("responses"))
    sc.ck("db", "responses jsonb non-empty", bool(Q("select responses from p1_gate_mock where student_id=%s and form_id=1", A)[0]["responses"]))
    pu2 = c.put(f"/api/students/{A}/mock/gate/1/answers/1", json={"attempt_id": att, "response": ans})
    sc.ck("edge", "same answer twice is idempotent", pu2.status_code == 200 and c.get(f"/api/students/{A}/mock/gate/1").json().get("responses") == g.get("responses"))
    codes = [c.put(f"/api/students/{A}/mock/gate/1/answers/1", json={"attempt_id": "00000000-0000-0000-0000-000000000000", "response": 0}).status_code,
             c.put(f"/api/students/{A}/mock/gate/1/answers/99", json={"attempt_id": att, "response": 0}).status_code,
             c.put(f"/api/students/{A}/mock/gate/1/answers/1", json={"attempt_id": att, "response": 0, "x": 1}).status_code]
    sc.ck("edge", "wrong attempt id 409, bad position 422, extra field 422", codes == [409, 422, 422], codes)
    sc.ck("isolation", "B's attempt is separate (status ready)", c.get(f"/api/students/{B}/mock/gate/1").json().get("status") == "ready")
    sc.ck("isolation", "B cannot write into A's attempt", c.put(f"/api/students/{B}/mock/gate/1/answers/1", json={"attempt_id": att, "response": 0}).status_code in (409, 404))
    codes = [c.post(f"/api/students/{A}/mock/gate/9").status_code, c.post("/api/students/NOPE/mock/gate/1").status_code]
    sc.ck("edge", "bad form id 422, unknown student 404", codes == [422, 404], codes)
    gs = c.post(f"/api/students/{A}/mock/gate/1/submit", json={"attempt_id": att})
    sc.ck("write", "submit 200", gs.status_code == 200, gs.text[:150])
    sc.ck("db", "result stored", Q("select result from p1_gate_mock where student_id=%s and form_id=1", A)[0]["result"] is not None)
    sc.ck("edge", "second submit does not change the stored result", c.post(f"/api/students/{A}/mock/gate/1/submit", json={"attempt_id": att}).json().get("result") == gs.json().get("result"))
    gate_after = c.get(f"/api/students/{A}/mock/gate/1").json()
    sc.step("quant mock: start, one action, read back")
    qs = c.post(f"/api/students/{A}/mock/quant/1")
    sc.ck("write", "quant start 200", qs.status_code == 200, qs.text[:150])
    sc.ck("db", "p1_quant_mock one row", N("select count(*) n from p1_quant_mock where student_id=%s and form_id=1", A) == 1)
    act = c.post(f"/api/students/{A}/mock/quant/1/action", json={"type": "answer", "step": 0, "response": 1})
    sc.note(f"quant first action: {act.status_code} {act.text[:100]}")
    quant_after = c.get(f"/api/students/{A}/mock/quant/1").json()
    if act.status_code == 200:
        sc.ck("readback", "GET quant reflects the action", quant_after != qs.json())
        again = c.post(f"/api/students/{A}/mock/quant/1/action", json={"type": "answer", "step": 0, "response": 1})
        strip_ = lambda d: {k: v for k, v in d.items() if k != "remaining_s"}  # noqa: E731
        sc.ck("edge", "identical retry is safe (200 same state or 409)", (again.status_code == 200 and strip_(again.json()) == strip_(act.json())) or again.status_code == 409, f"{again.status_code}")
    strip = lambda d: {k: v for k, v in d.items() if k != "remaining_s"}  # noqa: E731
    sc.after(lambda c2: (sc.rck("gate attempt identical after restart", c2.get(f"/api/students/{A}/mock/gate/1").json() == gate_after),
                         sc.rck("quant attempt identical after restart", strip(c2.get(f"/api/students/{A}/mock/quant/1").json()) == strip(quant_after))))


@scenario
def rapid_fire_and_levers(c, sc):
    """POST /api/engine2/{sid}/rapid-fire/next|answer and /levers/{kind}"""
    sc.exp("rapid-fire answer is stored and survives restart; wrong item 409; unknown student 404")
    n = c.post(f"/api/engine2/{B}/rapid-fire/next")
    sc.step(f"rapid-fire next for {B}: {n.status_code}")
    j = n.json() if n.status_code == 200 else {}
    iid = j.get("item_id") or (j.get("item") or {}).get("item_id") or (j.get("question") or {}).get("item_id")
    if not iid or j.get("done"):
        sc.note(f"no open rapid-fire question ({n.text[:150]}); answer path n/a")
    else:
        a = c.post(f"/api/engine2/{B}/rapid-fire/answer", json={"item_id": iid, "response": 0, "seconds": 5})
        sc.ck("write", "answer 200", a.status_code == 200, a.text[:150])
        sc.ck("edge", "answer for a different item 409", c.post(f"/api/engine2/{B}/rapid-fire/answer", json={"item_id": "zzz", "response": 0}).status_code == 409)
    sc.ck("edge", "unknown student 404", c.post("/api/engine2/NOPE/rapid-fire/next").status_code == 404)
    pv0 = N("select count(*) n from engine.plan_versions where student_id=%s", B)
    lv = c.post(f"/api/engine2/{B}/levers/study_time", json={"value": 0.8})
    sc.note(f"lever study_time what-if: {lv.status_code} {lv.text[:100]}")
    sc.ck("edge", "lever is a what-if: wrote no plan version for the student", N("select count(*) n from engine.plan_versions where student_id=%s", B) == pv0)
    sc.ck("edge", "unknown lever 404", c.post(f"/api/engine2/{B}/levers/zzz", json={}).status_code == 404)
    snap = Q("select count(*) n from engine.evidence_log where student_id=%s", B)
    sc.after(lambda c2: sc.rck("evidence rows identical after restart", Q("select count(*) n from engine.evidence_log where student_id=%s", B) == snap))


@scenario
def onboarding_draft_to_student(c, sc):
    """POST/PATCH /api/onboarding (draft, steps, check, finish) creating a new student"""
    sc.exp("draft facts persist per step and reload by id, finish creates a student visible in /api/students with a plan; unknown draft 404; invalid values 422; restart keeps both")
    opts = c.get("/api/onboarding/options").json()
    prog = next(p["name"] for p in opts["programmes"] if p["covered"])
    g0 = opts["mapped_goals"][0]
    goal = g0.get("goal_id") or g0.get("id")
    d = c.post("/api/onboarding").json()["id"]
    sc.step("create draft, patch steps")
    sc.ck("db", "p1_onboarding row created", N("select count(*) n from p1_onboarding where id=%s", d) == 1)
    steps = [("consent", {"adult": True, "store_answers": True}), ("who", {"name": "Proofy Ünï"}),
             ("background", {"programme": prog, "semester": 3}), ("goals", {"lead": goal, "others": []}),
             ("time", {"hours_per_week": 9, "session_minutes": 40, "learn_by": []}), ("voice", {"voice": opts["voices"][0]["id"]})]
    for s, v in steps:
        r = c.patch(f"/api/onboarding/{d}", json={"step": s, "value": v})
        sc.ck("write", f"patch {s} 200", r.status_code == 200, r.text[:150])
        if r.status_code == 200 and s == "goals" and r.json().get("next_step") == "sharpen":
            rs = c.patch(f"/api/onboarding/{d}", json={"step": "sharpen", "value": {"choice": "keep"}})
            sc.ck("write", "patch sharpen 200", rs.status_code == 200, rs.text[:100])
    cl = c.patch(f"/api/onboarding/{d}", json={"step": "claims", "value": {"levels": {}}})
    sc.ck("write", "patch claims 200", cl.status_code == 200, cl.text[:100])
    g = c.get(f"/api/onboarding/{d}").json()
    sc.ck("readback", "GET draft holds all patched facts", all(k in g["facts"] for k in ("consent", "who", "background", "goals", "time", "voice")) and g["facts"]["who"]["value"]["name"].startswith("Proofy"), list(g["facts"]))
    sc.ck("db", "facts in p1_onboarding row", set(Q("select facts from p1_onboarding where id=%s", d)[0]["facts"]) >= {"consent", "who", "background", "goals", "time", "voice"})
    c.patch(f"/api/onboarding/{d}", json={"step": "time", "value": {"hours_per_week": 12, "session_minutes": 40, "learn_by": []}})
    sc.ck("edge", "re-patching a step replaces its value", c.get(f"/api/onboarding/{d}").json()["facts"]["time"]["value"]["hours_per_week"] == 12)
    codes = [c.patch(f"/api/onboarding/{d}", json={"step": "who", "value": {"name": "a1"}}).status_code, c.patch(f"/api/onboarding/{d}", json={"step": "background", "value": {"programme": prog, "semester": 9}}).status_code,
             c.patch(f"/api/onboarding/{d}", json={"step": "consent", "value": {"adult": False, "store_answers": True}}).status_code, c.patch(f"/api/onboarding/{d}", json={"step": "zzz", "value": {}}).status_code]
    sc.ck("edge", "invalid values 422 (digit name, semester 9, consent refused, unknown step)", codes == [422] * 4, codes)
    sc.ck("edge", "bad values did not change the stored name", c.get(f"/api/onboarding/{d}").json()["facts"]["who"]["value"]["name"] == "Proofy Ünï")
    codes = [c.get("/api/onboarding/nope").status_code, c.patch("/api/onboarding/nope", json={"step": "who", "value": {"name": "x"}}).status_code]
    sc.ck("edge", "unknown draft GET/PATCH 404", codes == [404, 404], codes)
    sc.ck("edge", "finish before the check refused 409", c.post(f"/api/onboarding/{d}/finish").status_code == 409)
    sc.ck("edge", "empty body PATCH 422", c.patch(f"/api/onboarding/{d}", json={}).status_code == 422)
    d2 = c.post("/api/onboarding").json()["id"]
    sc.ck("isolation", "second draft is empty (no leak from first)", c.get(f"/api/onboarding/{d2}").json()["facts"] == {})
    n0 = len(c.get("/api/students").json())
    c.post(f"/api/onboarding/{d}/check/skip")
    fin = c.post(f"/api/onboarding/{d}/finish")
    sc.step("skip check, finish")
    sc.ck("write", "finish 200", fin.status_code == 200, fin.text[:200])
    sid = fin.json().get("student_id") if fin.status_code == 200 else None
    if sid:
        studs = c.get("/api/students").json()
        sc.ck("readback", "GET /students lists the new student", any(s["id"] == sid for s in studs) and len(studs) == n0 + 1)
        sc.ck("db", "engine.students row stored", sid in [r["student_id"] for r in Q("select student_id from engine.students")])
        sc.ck("readback", "new student has a semester plan", c.get(f"/api/students/{sid}/plan/semester").status_code == 200)
        sc.ck("readback", "draft now points at the student", c.get(f"/api/onboarding/{d}").json()["student_id"] == sid)
        sc.ck("db", "p1_plan_meta init row", N("select count(*) n from p1_plan_meta where student_id=%s", sid) >= 1)
        f2 = c.post(f"/api/onboarding/{d}/finish")
        sc.ck("edge", "finish twice creates no second student", len(c.get("/api/students").json()) == n0 + 1, f"second finish {f2.status_code}; students now {len(c.get('/api/students').json())}")
        late = c.patch(f"/api/onboarding/{d}", json={"step": "who", "value": {"name": "Late"}})
        sc.ck("edge", "patching a finished draft refused", late.status_code in (409, 404, 410, 422), f"{late.status_code}")
        plan_new = c.get(f"/api/students/{sid}/plan/semester").json()
        draft_new = c.get(f"/api/onboarding/{d}").json()
        sc.after(lambda c2: (sc.rck("new student still listed", any(s["id"] == sid for s in c2.get("/api/students").json())),
                             sc.rck("plan identical", c2.get(f"/api/students/{sid}/plan/semester").json() == plan_new),
                             sc.rck("draft identical", c2.get(f"/api/onboarding/{d}").json() == draft_new),
                             sc.rck("second draft still empty", c2.get(f"/api/onboarding/{d2}").json()["facts"] == {})))
    else:
        sc.after(lambda c2: sc.rck("draft facts survive", set(c2.get(f"/api/onboarding/{d}").json()["facts"]) >= {"consent", "who"}))
    sc.step("check/next and answer on a third draft (stage A check)")
    d3 = c.post("/api/onboarding").json()["id"]
    for s_, v_ in steps:
        c.patch(f"/api/onboarding/{d3}", json={"step": s_, "value": v_})
    c.patch(f"/api/onboarding/{d3}", json={"step": "claims", "value": {"levels": {}}})
    nx = c.post(f"/api/onboarding/{d3}/check/next")
    sc.note(f"check/next: {nx.status_code} {nx.text[:100]}")
    q = nx.json().get("question") if nx.status_code == 200 else None
    if q and q.get("item_id"):
        ca = c.post(f"/api/onboarding/{d3}/check/answer", json={"item_id": q["item_id"], "response": 0})
        sc.ck("write", "check answer 200", ca.status_code == 200, ca.text[:120])
        sc.ck("db", "check_state records the answer", bool((Q("select check_state from p1_onboarding where id=%s", d3)[0]["check_state"] or {}).get("asked")))
        sc.ck("edge", "answer for another item rejected", c.post(f"/api/onboarding/{d3}/check/answer", json={"item_id": "zzz", "response": 0}).status_code in (409, 422, 400))
        cs = Q("select check_state from p1_onboarding where id=%s", d3)[0]["check_state"]
        sc.after(lambda c2: sc.rck("check_state identical after restart", Q("select check_state from p1_onboarding where id=%s", d3)[0]["check_state"] == cs))


# ------------------------------------------------------------------ run

def main():
    t0 = time.time()
    from prototype.api import engine, llm
    engine._world = None
    llm._llm, llm._preflight = None, None
    from prototype.api.main import app
    with TestClient(app) as c:
        print("up", round(time.time() - t0), flush=True)
        for fn in (practice_answers, mock_answers, memory_crud, threads_and_turns, speech_prefs_and_spoken_upto, nudges_mark,
                   profile_and_plan_changes, proposals_and_voice_pending, change_feedback_and_flags, sessions_habits_outside,
                   gate_and_quant_mock, rapid_fire_and_levers, onboarding_draft_to_student):
            s = fn(c)
            r = s.result()
            print(fn.__name__, r["persisted"], r["verdict"][:300], round(time.time() - t0), flush=True)
        for sc_, fn_ in DEFER:
            sc_.after(fn_(c))
    print("restarting", flush=True)
    engine._world = None
    llm._llm, llm._preflight = None, None
    import gc
    gc.collect()
    with TestClient(app) as c2:
        print("restarted", round(time.time() - t0), flush=True)
        for s in RESULTS:
            for fn in s.afters:
                try:
                    fn(c2)
                except Exception as e:  # noqa: BLE001
                    s.rck("restart check crashed " + type(e).__name__, False, traceback.format_exc()[-300:])
    out = [s.result() for s in RESULTS]
    no_route = [
        {"feature": "notebook blocks / versions / lines", "evidence": "no notebook route in prototype/api; status.json cites T167 POST /api/students/{sid}/notebook only on unmerged branch wbs/5.31-t167-keep-notebook"},
        {"feature": "notes / sources upload (student's own notes, files)", "evidence": "no UploadFile or upload route; prototype/api/sources.py only reads; T222 sources API is a spec"},
        {"feature": "settings / profile read-back", "evidence": "POST /profile exists but no GET returns grades, cgpa, headroom"},
        {"feature": "academic record", "evidence": "status.json cites GET/POST/PATCH /record only on unmerged branch wbs/5.17-t198; no route here"},
        {"feature": "voice audio upload / recording", "evidence": "no audio upload route; speech routes set prefs, mark spoken-upto and stream TTS only"},
    ]
    doc = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "db": DBNAME, "students": {"write": A, "isolation": B, "forget_all": C},
           "scenarios": out, "features_without_a_write_route": no_route}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "persistence-proof.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in out:
        print(f"{r['operation'][:60]:60} persisted={r['persisted']:8} restart={r['restart_survives']:8} {r['verdict'][:300]}")
    print("done", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
