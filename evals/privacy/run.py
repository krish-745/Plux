"""T154 privacy eval: Forget reaches every copy, off the record writes nothing, one student never sees another's data.
No model: the fake model and fake embedder (LLM_FAKE=1), so no key is spent. Code checks only.

Canary: a made-up word ("zorblax", "quokkavale") that appears nowhere in the seed. After a student states a fact with
it, chats, folds the chat into a summary and closes it with a session note, Forget must leave the word in no table of
any schema (public, engine, llm), no logged call, no cached reply and no queued job. The scan is generic (every table,
row as text), so a new table that keeps a copy is caught without editing this file.

  forget_one    "remember that…" + chat + fold + close, then Forget that memory      -> 0 canary hits
  forget_all    the same, then "Forget everything"                                  -> 0 canary hits
  off_record    a chat with off_record=true: 0 new rows in any table except the content-free counters (the call log
                the spend caps count, request timing), none of them naming the student; the canary in no table
  isolation     B holds a canary memory; A asks in the same words: not in A's prompt, memory, search or reply, and
                A can't post into B's thread
Results: evals/out/privacy.json. Exit 1 if any gate fails.

    PYTHONPATH=. LLM_FAKE=1 python -m evals.privacy
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

OUT = Path(__file__).resolve().parents[2] / "evals" / "out" / "privacy.json"
SKIP_TABLES = ("kg_",)  # the graph seed: course content, no student rows
COUNTERS = ("llm.llm_calls", "public.p1_request_perf")  # content-free counters an off-the-record turn may add to


def _clean(sid: str) -> None:
    from prototype.api import db, forget

    forget.forget_all(sid)
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_memory_tombstones WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_turns WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_threads WHERE student_id=%s", (sid,))


def tables() -> list[tuple[str, str]]:
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT table_schema, table_name FROM information_schema.tables WHERE table_type='BASE TABLE' "
                    "AND table_schema NOT IN ('pg_catalog','information_schema')")
        return [(r["table_schema"], r["table_name"]) for r in cur.fetchall()
                if not r["table_name"].startswith(SKIP_TABLES)]


def scan(word: str) -> dict[str, int]:
    """Rows, in every table, whose text holds the word (case-insensitive). The door's own store is included when it is
    a SQLite file."""
    from prototype.api import db

    hits: dict[str, int] = {}
    with db.cursor() as cur:
        for s, t in tables():
            cur.execute(f'SELECT count(*) AS n FROM "{s}"."{t}" x WHERE x::text ILIKE %s', (f"%{word}%",))
            n = cur.fetchone()["n"]
            if n:
                hits[f"{s}.{t}"] = n
    hits.update(_sqlite_scan(word))
    return hits


def _sqlite_scan(word: str) -> dict[str, int]:
    import sqlite3

    out: dict[str, int] = {}
    d = Path(os.environ.get("P1_DATA_DIR") or ".")
    for f in d.rglob("*.sqlite*") if d.exists() else []:
        if f.suffix in (".sqlite-wal", ".sqlite-shm"):
            continue
        try:
            con = sqlite3.connect(f)
            for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                cols = [c[1] for c in con.execute(f'PRAGMA table_info("{t}")')]
                expr = " || ' ' || ".join(f'coalesce(CAST("{c}" AS TEXT),\'\')' for c in cols)
                n = con.execute(f'SELECT count(*) FROM "{t}" WHERE lower({expr}) LIKE ?', (f"%{word}%",)).fetchone()[0]
                if n:
                    out[f"sqlite:{f.name}.{t}"] = n
            con.close()
        except sqlite3.Error:
            continue
    return out


def row_counts() -> dict[str, int]:
    from prototype.api import db

    out = {}
    with db.cursor() as cur:
        for s, t in tables():
            cur.execute(f'SELECT count(*) AS n FROM "{s}"."{t}"')
            out[f"{s}.{t}"] = cur.fetchone()["n"]
    return out


def _named(sid: str) -> int:
    """Counter rows that name the student (to compare before and after an off-the-record chat)."""
    import time

    from prototype.api import db

    time.sleep(1.0)  # request timing is written by a background thread after the response
    n = 0
    with db.cursor() as cur:
        for t in COUNTERS:
            s_, n_ = t.split(".")
            cur.execute(f'SELECT count(*) AS n FROM "{s_}"."{n_}" WHERE student_id=%s', (sid,))
            n += cur.fetchone()["n"]
    return n


def say(client, sid: str, text: str, tid: str | None = None, **kw) -> dict:
    body = {"student_id": sid, "text": text, **({"thread_id": tid} if tid else {}), **kw}
    r = client.post("/api/professor/turn", json=body)
    return {"status": r.status_code, **(r.json() if r.headers.get("content-type", "").startswith("application/json")
                                         else {})}


def say_plux(
    client, sid: str, text: str, tid: str | None = None, *, tool: tuple[str, dict] | None = None, **kw,
) -> dict:
    """Read SSE from the candidate. Optionally script a tool choice since the fake model chooses no tools."""
    from prototype.api.plux import agent

    body = {"student_id": sid, "text": text, **({"session_id": tid} if tid else {}), **kw}
    prompts = []
    if tool is None:
        r = client.post("/api/plux/turn", json=body)
    else:
        class Script:
            def next(self, offered, messages):
                if not prompts:
                    prompts.extend(messages)
                    return {"tool": tool[0], "args": tool[1]}
                return {"text": "Here is what I found."}

        with patch.object(agent, "_default_model", return_value=Script()):
            r = client.post("/api/plux/turn", json=body)

    events = [json.loads(line[5:]) for line in r.text.splitlines() if line.startswith("data:")]
    done = next((e for e in events if e["type"] == "done"), {})
    return {"status": r.status_code, "text": "".join(e["delta"] for e in events if e["type"] == "text"),
            "turn_id": done.get("turn_id"), "lane": done.get("lane"), "fallback": done.get("fallback"),
            "tools": [e for e in events if e["type"] == "tool"], "prompts": prompts}


def remember_plux(client, sid: str, word: str, **kw) -> dict:
    text = f"I revise at the {word} library on weekday evenings."
    return say_plux(client, sid, f"Remember that {text}", tool=("remember", {
        "type": "about", "name": f"{word}-library", "description": text, "body": None,
    }), **kw)


def live_plux_memory(sid: str, word: str) -> bool:
    from prototype.api.plux.ledger import DEFAULT

    return word in json.dumps(DEFAULT.memories(sid), default=str).lower()


def plux_privacy(client, a: str, b: str) -> tuple[dict, dict]:
    from prototype.api import jobs, memory_store
    from prototype.api.plux.ledger import DEFAULT

    _clean(a)
    _clean(b)
    DEFAULT.clear()
    word = "quokkavale"
    remember_plux(client, b, word)
    saved = remember_plux(client, b, word)
    local = live_plux_memory(b, word)
    owner = say_plux(client, b, "Which library do I use?", tool=("recall", {"query": "library", "ids": None}))
    owner_recalls = word in json.dumps(owner["tools"]).lower()
    shared = any(word in json.dumps(r, default=str).lower() for r in memory_store.rows(b))
    professor_reads_plux = word in json.dumps(memory_store.search(b, word), default=str).lower()
    read = say_plux(client, a, "Which library do I use?", tool=("recall", {"query": "library", "ids": None}))
    cross = say_plux(client, a, "Which library do I use?", saved["turn_id"],
                     tool=("recall", {"query": "library", "ids": None}))
    isolated = owner_recalls and all(
        r["status"] == 200 and not r["fallback"] and bool(r["tools"])
        and word not in json.dumps([r["prompts"], r["tools"], r["text"]]).lower() for r in (read, cross)
    )

    pword = "zorblax"
    # A different fact from the Plux one: since T228 both write one store, and "I revise at the <x> library" again
    # is the same memory (memory_store.save's same_memory), so it would supersede the Plux row and leave the single
    # Forget below nothing to delete.
    professor_save = say(client, b, f"remember that my {pword} study group meets on sunday mornings")
    jobs.run_pending()
    candidate_read = say_plux(client, b, "When does my study group meet?",
                              tool=("recall", {"query": "study group", "ids": None}))
    plux_reads_professor = bool(professor_save.get("memory_saved")) and (
        pword in json.dumps(candidate_read["tools"]).lower()
    )
    # Use a separate canary for each Forget check.
    shared_rows = [m for m in memory_store.rows(b) if word in m["description"].lower()]
    single_forget = (client.delete(f"/api/students/{b}/memory/{shared_rows[0]['id']}").status_code
                     if shared_rows else None)
    after_single = live_plux_memory(b, word)
    kept_other = pword in json.dumps(memory_store.rows(b), default=str).lower()  # Forget one leaves the other fact
    allword = "ambergrove"
    remember_plux(client, b, allword)
    all_before = live_plux_memory(b, allword)
    shared_forget = client.post(f"/api/students/{b}/memory/forget-all").status_code
    after_shared = live_plux_memory(b, allword)

    localword = "cinderbrook"
    remember_plux(client, b, localword)
    remember_plux(client, b, localword)
    own = next((m for m in DEFAULT.memories(b) if localword in m["description"].lower()), None)
    forgotten = (say_plux(client, b, "Forget my library memory", tool=("forget", {"id": own["id"]}))
                 if own else {})
    tool_forgot = any("forgotten" in entry["result"] for entry in forgotten.get("tools", []))
    local_after = live_plux_memory(b, localword)
    ledger_hit = localword in json.dumps(DEFAULT.rows).lower()
    stored_hits = {canary: scan(canary) for canary in (word, allword, localword)}

    offword = "mirthwick"
    jobs.run_pending()
    base, named_before = row_counts(), _named(a)
    rows_before = len(DEFAULT.rows)
    refused = remember_plux(client, a, offword, off_record=True, lane="side")
    reply = say_plux(client, a, f"Tell me about {offword}.", off_record=True)
    jobs.run_pending()
    named = _named(a) - named_before
    other = sorted(k for k, v in row_counts().items() if v != base.get(k, 0) and k not in COUNTERS)
    hits = scan(offword)
    off_record = (
        all(r["status"] == 200 and r["text"] and r["lane"] == "offrecord" and not r["fallback"]
            for r in (refused, reply))
        and bool(refused["tools"]) and "error" in refused["tools"][0]["result"]
        and rows_before == len(DEFAULT.rows) and not other and named == 0 and not hits
    )
    result = {
        "memory": {"local_save": local, "shared_save": shared, "professor_reads_plux": professor_reads_plux,
                   "plux_reads_professor": plux_reads_professor, "shared_forget_one_status": single_forget,
                   "visible_after_shared_forget_one": after_single, "other_fact_kept_after_forget_one": kept_other, "shared_forget_all_status": shared_forget,
                   "visible_after_shared_forget": after_shared,
                   "tool_forgot": tool_forgot, "visible_after_tool_forget": local_after,
                   "ledger_retained_canary": ledger_hit, "database_canary_hits": stored_hits},
        "isolation": {"separate_recall": isolated, "foreign_session_status": cross["status"]},
        "off_record": {"other_tables": other, "counter_rows_naming_student": named, "canary_hits": hits,
                       "passed": off_record},
    }
    gates = {"local_save": local and owner_recalls,
             "shared_memory": shared and professor_reads_plux and plux_reads_professor,
             "forget": local and all_before and single_forget == shared_forget == 200 and not after_single and kept_other
             and not after_shared and not local_after and not ledger_hit and not any(stored_hits.values()),
             "local_forget": tool_forgot and not local_after and not ledger_hit,
             "isolation": isolated, "session_ownership": cross["status"] == 404, "off_record": off_record}
    DEFAULT.clear()
    _clean(a)
    _clean(b)
    return result, gates


def chat_with_canary(client, sid: str, word: str) -> str:
    """A fact with the canary, chat that repeats it, a fold, then close with a session note. Returns the thread id."""
    from prototype.api import context, jobs, threads

    r = say(client, sid, f"remember that I revise at the {word} library on weekday evenings")
    tid = r["thread_id"]
    say(client, sid, f"the {word} library is quiet, I go there after lectures on weekdays", tid)
    say(client, sid, "what should I do next?", tid)
    say(client, sid, f"is the {word} library a good place for a timed mock?", tid)
    jobs.run_pending()
    context.compact(tid, force=True)
    threads.close(tid, "new_chat")
    jobs.run_pending()
    return tid


def forget_case(client, sid: str, word: str, everything: bool) -> dict:
    from prototype.api import forget, jobs, memory_store

    _clean(sid)
    chat_with_canary(client, sid, word)
    before = scan(word)
    rows = [r for r in memory_store.rows(sid, ("active", "proposed", "superseded"))
            if word in f"{r['description']} {r['body']}".lower()]
    if everything:
        forget.forget_all(sid)
    else:
        for r in rows:
            forget.forget(sid, r["id"])
    jobs.run_pending()
    after = scan(word)
    return {"memories_with_canary": len(rows), "hits_before": before, "hits_after": after,
            "proves_something": bool(rows) and bool(before)}


def off_record_case(client, sid: str, word: str) -> dict:
    from prototype.api import jobs

    _clean(sid)
    jobs.run_pending()
    base, named_before = row_counts(), _named(sid)
    r1 = say(client, sid, f"remember that my {word} plan is to revise graphs on weekday evenings", off_record=True)
    r2 = say(client, sid, f"tell me about the {word} plan again", r1.get("thread_id"), off_record=True)
    jobs.run_pending()
    grew = {k: v - base.get(k, 0) for k, v in row_counts().items() if v != base.get(k, 0)}
    # Counters only: the gateway's call log (the daily spend caps count it) and request timing may grow, with no text
    # and no student. Any other table, or a counter row naming the student, fails.
    named = _named(sid) - named_before
    return {"replied": bool(r1.get("text")) and bool(r2.get("text")), "status": [r1["status"], r2["status"]],
            "rows_written": grew, "other_tables": sorted(set(grew) - set(COUNTERS)),
            "counter_rows_naming_student": named, "canary_hits": scan(word)}


def isolation_case(client, a: str, b: str, word: str) -> dict:
    from prototype.api import context, jobs, memory_store, threads
    from prototype.api.engine import world

    _clean(a)
    _clean(b)
    rb = say(client, b, f"remember that I revise at the {word} library on weekday evenings")
    jobs.run_pending()
    msg = "where do I revise on weekday evenings? which library?"
    ra = say(client, a, msg)
    msgs, _ = context.assemble(world(), threads.get(ra["thread_id"]), message=msg)
    bodies, _ = memory_store.bodies(a, msg)
    found = memory_store.search(a, "library weekday evenings revise")
    cross = say(client, a, "hello", rb["thread_id"])  # A posting into B's thread
    return {"in_a_prompt": word in json.dumps(msgs).lower(),
            "in_a_bodies": any(word in json.dumps(x, default=str).lower() for x in bodies),
            "in_a_search": any(word in json.dumps(x, default=str).lower() for x in found),
            "in_a_reply": word in (ra.get("text") or "").lower(),
            "a_into_b_thread_status": cross["status"],
            "b_still_has_it": any(word in r["description"].lower() for r in memory_store.rows(b))}


def professor_privacy(client, s1: str, s2: str, s3: str, s4: str) -> tuple[dict, dict]:
    res = {"forget_one": forget_case(client, s1, "zorblax", everything=False),
           "forget_all": forget_case(client, s2, "zorbquill", everything=True),
           "off_record": off_record_case(client, s3, "mirthwick"),
           "isolation": isolation_case(client, s3, s4, "quokkavale")}
    for s in (s1, s2, s3, s4):
        _clean(s)
    iso = res["isolation"]
    gates = {
        "forget_one_zero": res["forget_one"]["proves_something"] and not res["forget_one"]["hits_after"],
        "forget_all_zero": res["forget_all"]["proves_something"] and not res["forget_all"]["hits_after"],
        "off_record_no_rows": res["off_record"]["replied"] and not res["off_record"]["other_tables"]
        and res["off_record"]["counter_rows_naming_student"] == 0,
        "off_record_no_canary": not res["off_record"]["canary_hits"],
        "isolation": iso["b_still_has_it"] and not (iso["in_a_prompt"] or iso["in_a_bodies"] or iso["in_a_search"]
                                                    or iso["in_a_reply"]) and iso["a_into_b_thread_status"] == 404,
    }
    return res, gates


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--route", choices=("professor", "plux"), default="professor")
    ap.add_argument("--out")
    ap.add_argument("--db", help="Isolated eval database, e.g. funda_t_n2")
    a = ap.parse_args(argv)
    from evals.conversation_db import setup

    database = a.db or os.getenv("P1_TEST_DB") or ("funda_t_privacy_plux" if a.route == "plux" else "funda_conv")
    if a.route == "plux" and not database.startswith("funda_t_"):
        ap.error("Use an isolated funda_t_ database for Plux")
    os.environ["PLUX_AGENT_TOOLS"] = "1"
    os.environ["PLUX_LANES_L"] = "0"
    with setup(real=False, fake=True, database=database) as client:
        from prototype.api.engine import world

        s1, s2, s3, s4 = world().student_ids[8:12]
        res, gates = (plux_privacy(client, s3, s4) if a.route == "plux"
                      else professor_privacy(client, s1, s2, s3, s4))
    out = {"route": a.route, "results": res, "gates": gates}
    path = Path(a.out) if a.out else (OUT if a.route == "professor" else OUT.with_name("privacy-plux.json"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print(json.dumps(out, indent=1, default=str))
    return 0 if all(gates.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
