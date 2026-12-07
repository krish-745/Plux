"""Off the record (T154, 04c's off-record lane): a chat that stores nothing.

The student can still ask, and the Professor still answers from what is already on file (the student card, read only),
but nothing of the conversation is written anywhere:
- no turn, thread, memory, proposal, job or note row in Postgres; the chat lives in this process's memory only, for
  at most OFF_TTL_S after its last message and OFF_TURNS messages, and is gone on restart;
- model calls run under call_meta(off_record=True): the gateway caches nothing and logs type, model, tokens and cost
  only (the daily caps still count them), with no text, student, thread or request id;
- request timing (p1_request_perf) is tied to no student;
- "remember that…", a plan change or a goal switch gets a fixed reply: off the record nothing is saved or changed.
There are no tools here at all, so nothing can write by mistake.
"""

from __future__ import annotations

import re
import secrets
import threading
import time

from prototype.api.modeldoor.door import call_meta

OFF_TTL_S = 2 * 3600
OFF_TURNS = 20
OFF_CHATS = 500
_chats: dict[str, dict] = {}
_lock = threading.Lock()

NO_WRITES = re.compile(r"^\s*/remember\b|\bremember (that|this|me)\b|\b(drop|add|swap|remove|change|switch|move|"
                       r"update|reset|forget)\b.{0,40}\b(course|courses|plan|goal|hours|elective|minor|semester|"
                       r"credits?|memory|memories)\b", re.I | re.S)
NO_WRITES_TEXT = ("We're off the record, so I won't save or change anything right now. Switch off the record off and "
                  "ask again, and I'll do it properly.")
SYSTEM_EXTRA = (" This chat is off the record: nothing in it is saved, and you cannot remember, save or change "
                "anything in it. Never say you will remember something.")
FALLBACK_TEXT = "I can't answer that right now. Ask me again in a moment."


def _sweep(now: float) -> None:
    for k in [k for k, v in _chats.items() if now - v["last"] > OFF_TTL_S]:
        del _chats[k]
    while len(_chats) > OFF_CHATS:
        del _chats[min(_chats, key=lambda k: _chats[k]["last"])]


def _chat(sid: str, chat_id: str | None) -> tuple[str, dict]:
    now = time.time()
    with _lock:
        _sweep(now)
        c = _chats.get(chat_id or "")
        if c is None or c["sid"] != sid:  # another student's id is a new chat, never theirs
            chat_id = "off_" + secrets.token_hex(8)
            c = _chats[chat_id] = {"sid": sid, "turns": [], "last": now}
        c["last"] = now
        return chat_id, c


def end(sid: str, chat_id: str) -> bool:
    """Close an off-the-record chat now (the student switched it off)."""
    with _lock:
        c = _chats.get(chat_id)
        if c is None or c["sid"] != sid:
            return False
        del _chats[chat_id]
        return True


def forget_student(sid: str) -> int:
    """Forget everything also drops any off-the-record chat still in memory."""
    with _lock:
        ks = [k for k, v in _chats.items() if v["sid"] == sid]
        for k in ks:
            del _chats[k]
        return len(ks)


def turn(w, sid: str, text: str, chat_id: str | None = None) -> dict:
    from prototype.api import context, professor
    from prototype.api.llm import get_llm, note_off

    chat_id, c = _chat(sid, chat_id)
    t = professor.Turn(sid=sid, session=chat_id, text=text or "")
    r = professor.guard(t)
    if r is None and NO_WRITES.search(t.text):
        r = professor.reply("words", NO_WRITES_TEXT, intent="off_record_no_write")
    if r is None:
        card = context.card_of(w, sid)
        llm = get_llm()
        txt = ""
        if llm is None:
            note_off("turn")
        else:
            msgs = [{"role": "system", "content": professor.SYSTEM + SYSTEM_EXTRA
                     + "\n\nFacts on file (read only): " + context._dumps({"student": card})}]
            msgs += [{"role": "user" if who == "student" else "assistant", "content": x} for who, x in c["turns"]]
            msgs.append({"role": "user", "content": t.text})
            with call_meta(off_record=True):
                res, _ = llm.messages("turn", msgs)
                if res.ok:
                    from support_data.safety import model_phone

                    raw = res.text or ""
                    keep = [] if model_phone(raw) else [s for s in professor.stream.split_all(raw)
                                                       if not professor._bad(s, card, None)]
                    txt = " ".join(keep).strip()
                if not txt:  # T156: the call failed, or every sentence failed the check: the fixed line, counted
                    llm.note_fallback("turn", ("rejected" if res.ok else (res.error_kind or "error")) + ":off_record")
        r = professor.reply("words", txt or FALLBACK_TEXT, intent="off_record", source="model" if txt else "rules")
    with _lock:
        c["turns"] = (c["turns"] + [("student", t.text), ("professor", r["text"])])[-OFF_TURNS:]
    r.update({"off_record": True, "off_record_id": chat_id, "thread_id": None, "turn_id": None, "row_id": None,
              "sources": [], "memory_saved": None, "proposal": None, "resume": None, "context": None})
    return r
