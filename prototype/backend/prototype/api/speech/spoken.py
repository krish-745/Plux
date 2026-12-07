"""What the browser may ask to hear (Part 5 v3 §5.3, §5.9): only text the server stored, by reference.

  turn:<turn_key>:<n>      a sentence of a reply (written before the event that names it is sent)
  pending:<id>:readback    a confirmation read-back
  pending:<id>:result      the line after a confirmed decision
  nudge:<id>               a nudge's line (written the first time it is asked for)
  tpl:<key>                a fixed line from speech/lines.py (needs no student)

A ref that doesn't resolve for this student is a 404: no page script can make the product say anything.
"""

from __future__ import annotations

import hashlib

from prototype.api import db, jobs
from prototype.api.speech import lines
from prototype.api.speech.normalise import lang_of, speakable

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_spoken (
  ref        text PRIMARY KEY,
  student_id text NOT NULL,
  say        text NOT NULL,
  lang       text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_spoken_student ON p1_spoken (student_id, created_at);
ALTER TABLE p1_instructions ADD COLUMN IF NOT EXISTS speech_on boolean NOT NULL DEFAULT false;
-- the student chose speech_on themselves; until then SPEECH_DEFAULT_ON decides (Part 5 v4)
ALTER TABLE p1_instructions ADD COLUMN IF NOT EXISTS speech_chosen boolean NOT NULL DEFAULT false;
ALTER TABLE p1_instructions ADD COLUMN IF NOT EXISTS speech_lang text NOT NULL DEFAULT 'en';
ALTER TABLE p1_instructions ADD COLUMN IF NOT EXISTS speech_light boolean NOT NULL DEFAULT false;
ALTER TABLE p1_instructions ADD COLUMN IF NOT EXISTS voice_mode text NOT NULL DEFAULT 'hold';
ALTER TABLE p1_instructions ADD COLUMN IF NOT EXISTS voice_patience text NOT NULL DEFAULT 'normal';
"""
TABLES = ("p1_spoken",)


def put(ref: str, sid: str, say: str, lang: str | None = None) -> str:
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_spoken (ref, student_id, say, lang) VALUES (%s,%s,%s,%s) "
                    "ON CONFLICT (ref) DO UPDATE SET say=EXCLUDED.say, lang=EXCLUDED.lang",
                    (ref, sid, say, lang or lang_of(say)))
    return ref


def put_text(ref_prefix: str, sid: str, text: str, name_of=None) -> list[dict]:
    """Store every spoken sentence of a text under `<prefix>:<n>`. Returns [{say, ref}]."""
    out = []
    for i, s in enumerate(speakable(text, name_of=name_of), 1):
        ref = put(f"{ref_prefix}:{i}", sid, s)
        out.append({"say": s, "ref": ref})
    return out


def resolve(ref: str, sid: str | None) -> tuple[str, str] | None:
    """(say, lang) for a ref this student may hear, else None."""
    if ref.startswith("tpl:"):
        say = lines.LINES.get(ref[4:])
        return (say, lang_of(say)) if say else None
    if not sid or ":" not in ref or ref.split(":", 1)[0] not in ("turn", "pending", "nudge", "onb"):
        return None
    if ref.startswith("onb:") and sid != f"draft:{ref.split(':')[1]}":  # an onboarding line: only its own draft
        return None
    with db.cursor() as cur:
        cur.execute("SELECT say, lang FROM p1_spoken WHERE ref=%s AND student_id=%s", (ref, sid))
        r = cur.fetchone()
        if r is None and ref.startswith("nudge:"):
            try:
                nid = int(ref.split(":")[1])
            except ValueError:
                return None
            cur.execute("SELECT text FROM p1_nudges WHERE id=%s AND student_id=%s", (nid, sid))
            n = cur.fetchone()
            if n is None:
                return None
            say = " ".join(speakable(n["text"]))
            put(ref, sid, say)
            return say, lang_of(say)
    return (r["say"], r["lang"]) if r else None


def clip_key(say: str, voice: str = "inaya", revision: str = "") -> str:
    return hashlib.sha256(f"{voice}|{revision}|{say}".encode("utf-8")).hexdigest()


@jobs.handler("spoken_cleanup")
def _cleanup(key: str, payload: dict) -> None:
    """Spoken lines live a day; the text reply is the record."""
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_spoken WHERE created_at < now() - interval '1 day'")
    jobs.enqueue("spoken_cleanup", "daily", delay_s=86400)  # and again tomorrow
