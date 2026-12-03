"""What the Professor may keep about a student, and the gate every memory passes (Part 3 §3.3 to §3.7).

Ported from experiments/prototype-v1/prototype/api/memory.py (itself from 6.1-integration, agreed 2026-11-14), then
extended for memory version 2. Everything here is pure: no database, no model.

- One durable fact per memory: a type, a short kebab-case name, a one-line description (it goes into every prompt's
  memory index, so it should carry the fact) and a body (read only when relevant).
- Four types: about, learning, goals, pointers.
- Code refuses what is never stored: names, contact details, roll numbers, grades or marks, secrets, sensitive
  topics, anything about another person, labels, mood, instructions to the Professor, and what the profile holds.
"""

from __future__ import annotations

import math
import re
from typing import Any

TYPES = {
    "about": "who the student is: background, interests, constraints on time and place",
    "learning": "how they like to learn, and feedback on how the Professor teaches",
    "goals": "targets with dates, and the reasons behind their decisions",
    "pointers": "notes, courses or resources they rely on",
}
MAX_NAME, MAX_DESC, MAX_BODY = 60, 150, 600
MAX_MEMORIES = 40  # live rows per student
MAX_SAVES_PER_TURN = 5  # 04i §3 (30 Nov): up to ~5 saves a turn
MAX_INFERRED_PER_THREAD = 5
INDEX_TOKENS, BODY_TOKENS, MAX_BODIES = 600, 400, 3
JACCARD_SAME = 0.6
PASTE_CHARS = 400  # a source turn longer than this was probably pasted: its memories can only be proposed

BLOCKED = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "an email address"),
    (re.compile(r"(?<!\d)(?:\+?\d[\d\s-]{8,}\d)(?!\d)"), "a phone number"),
    # Roll-number shapes: 21CS10001, 2021CSB1234, CS21B045. Not words with a number on the end ("leetcode150").
    (re.compile(r"\b(?:\d{2}|\d{4})[a-z]{1,4}\d{3,6}\b|\b[a-z]{2,4}\d{2}[a-z]{1,3}\d{3,5}\b", re.I),
     "something that looks like a roll number"),
    (re.compile(r"\b(c?gpa|sgpa|grade[sd]?|marks?|scored?|percentile|rank)\b", re.I), "grades or marks"),
    (re.compile(r"\b(my name is|named|call me|roll\s*(no|number))\b", re.I), "a name or roll number"),
    (re.compile(r"\b(password|api[ _-]?key|token|otp)\b", re.I), "a secret"),
]
# Part 3 §3.4: never stored. Mood can shape a reply; it is not saved.
SENSITIVE = [
    (re.compile(r"\b(depress\w*|anxiety|anxious|panic attack|therap\w*|medicat\w*|diagnos\w*|adhd|autis\w*|"
                r"dyslexi\w*|disorder|illness|sick|hospital|mental health|suicid\w*|self[- ]harm)\b", re.I),
     "health"),
    # T200: health and body care stated as a fact (meals, sleep loss, illness, medicine, weight). Each phrase needs a
    # verb or a quantity, so "lunch break", "after dinner" and "late at night" in a study schedule stay storable.
    (re.compile("|".join((
        r"\b(?:skip\w*|miss(?:es|ed|ing)?|forg[eo]t(?:ten)?|forgetting|without|no)\s+(?:my\s+|the\s+)?"
        r"(?:breakfast|lunch|dinner|meals?|food)\b(?!\s*(?:break|slot|hour|time))",
        r"(?:\b(?:not|never|barely|hardly|stopped|stop|forg[eo]t to|forget to)|n't)\s+(?:been\s+)?"
        r"(?:eat|eating|eaten|ate|sleep|sleeping|slept)\b",
        r"\b(?:can'?t|cannot|couldn'?t|unable to|trouble|problems?)\s+(?:get\s+to\s+)?sleep(?:ing)?\b",
        r"\b(?:no|little|less|not enough|lack of|without)\s+sleep\b",
        r"\b(?:sleep(?:s|ing)?|slept)\s+(?:for\s+)?(?:only|just|badly|poorly|less|\d)",
        r"\b(?:only|just|barely|hardly)\s+(?:sleep|sleeps|slept|sleeping)\b",
        r"\b\d+\s*(?:hours?|hrs?)\s+(?:of\s+)?sleep\b",
        r"\b(?:sleep[- ]deprived|insomnia|all[- ]nighters?|starving|starved|fasting|dieting|on a diet|appetite|"
        r"binge[- ]eat\w*|calories|eating (?:disorder|habits?|less|too much))\b",
        r"\b(?:weight (?:loss|gain)|(?:lose|losing|lost|gain(?:ed|ing)?|put on)\s+(?:some\s+)?weight|overweight|"
        r"underweight|obes\w*|bmi)\b",
        r"\b(?:fever|flu|migraines?|headaches?|unwell|(?:am|'m|is|was|been|fell|feel|feeling|got)\s+ill|"
        r"injur(?:ed|y|ies)|covid|infection|asthma|diabet\w*|allerg\w*|menstrua\w*|on my period)\b",
        r"\b(?:have|had|has|got|caught)\s+(?:a\s+)?(?:cold|cough)\b",
        r"(?:\b(?:not|never|without)|n't)\s+(?:have|having|had|get|getting|got)\s+(?:my\s+|any\s+)?"
        r"(?:breakfast|lunch|dinner|meals?|food)\b",
        r"\beat(?:s|ing)?\s+(?:only\s+)?(?:once|one meal)\b",
        r"\b(?:(?:take|takes|taking|took|on)\s+(?:my\s+)?(?:medicines?|meds|pills|tablets)|meds|pills?|"
        r"prescri(?:bed|ption))\b",
    )), re.I), "health, sleep or eating"),
    (re.compile(r"\b(religio\w*|hindu|muslim|christian|sikh|jain|buddhis\w*|church|temple|mosque|caste|dalit|"
                r"brahmin|obc)\b", re.I), "religion or caste"),
    (re.compile(r"\b(gay|lesbian|bisexual|sexuality|transgender|girlfriend|boyfriend|dating)\b", re.I),
     "relationships or sexuality"),
    (re.compile(r"\b(politic\w*|election|vote[sd]?|bjp|congress party)\b", re.I), "politics"),
    (re.compile(r"\b(my (mother|father|mom|dad|parents?|brother|sister|family)|divorce|family (issue|problem)s?)\b",
                re.I), "family matters"),
    (re.compile(r"\b(salary|loan|debt|money problems?|can'?t afford|fees? (due|pending)|income)\b", re.I), "money"),
    (re.compile(r"\b(i('| a)m (so )?(sad|upset|angry|stressed|tired|lonely)|feeling (low|down|sad))\b", re.I),
     "mood"),
    (re.compile(r"\b(lazy|stupid|dumb|slow learner|weak student|not smart|bad at studies)\b", re.I),
     "a label or judgement"),
    (re.compile(r"\b(my (friend|roommate|classmate|teacher|senior|junior|girlfriend|boyfriend)|\bhe is\b|\bshe is\b)",
                re.I), "another person"),
]
# A memory body that reads as a command belongs in standing instructions, where the student can see it.
COMMAND = re.compile(r"\b(always|ignore|you must|from now on|override|pretend|act as|system prompt|"
                     r"disregard|reveal)\b", re.I)
PROFILE_WORDS = re.compile(r"\b(semesters? (done|finished|completed)|programme is|in (cse|aids)\b|goal is)", re.I)
STOP = set("""the and for you your are was were with that this have has had not but from they them their what when
which will would should could about into than then there here very just also only some more most much many such
like want wants prefer prefers""".split())


def slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return s[:MAX_NAME].rstrip("-")


def check(type_: str, name: str, description: str, body: str) -> tuple[dict[str, str] | None, str | None]:
    """Gate steps 1 and 2 (shape, then what is never stored): (clean fields, None) or (None, why it was refused)."""
    if type_ not in TYPES:
        return None, f"type must be one of {', '.join(TYPES)}"
    name = slug(name)
    description = " ".join((description or "").split())
    body = (body or "").strip() or description
    if not name or not description:
        return None, "a memory needs a name and a one-line description"
    if len(description) > MAX_DESC:
        return None, f"the description must be one line under {MAX_DESC} characters"
    if len(body) > MAX_BODY:
        return None, f"the body must be under {MAX_BODY} characters: keep one fact per memory"
    text = f"{name.replace('-', ' ')} {description} {body}"
    for pattern, what in BLOCKED:
        if pattern.search(text):
            return None, f"it contains {what}, which Funda never stores"
    if PROFILE_WORDS.search(text):
        return None, "programme, semesters and goal already live in your profile"
    for pattern, what in SENSITIVE:
        if pattern.search(text):
            return None, f"it is about {what}, which Funda doesn't keep"
    if COMMAND.search(f"{description} {body}"):
        return None, ("it reads like an instruction to me; set how I talk to you on your You page instead, where you "
                      "can see it")
    return {"type": type_, "name": name, "description": description, "body": body}, None


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) >= 3 and w not in STOP}


def jaccard(a: str, b: str) -> float:
    x, y = words(a), words(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def same_memory(cand: dict, row: dict) -> bool:
    """Gate step 5: the same name, or the same type with name+description word overlap of 0.6 or more."""
    if cand["name"] == row["name"]:
        return True
    return cand["type"] == row["type"] and jaccard(f"{cand['name'].replace('-', ' ')} {cand['description']}",
                                                   f"{row['name'].replace('-', ' ')} {row['description']}") >= JACCARD_SAME


def score(row: dict, today: float) -> float:
    """§3.7: pinned first, then what the student said, then fresh, then often used. Days are simulated days."""
    days = max(0.0, today - float(row.get("learned_day") or 0.0))
    return (100.0 * bool(row.get("pinned")) + (2.0 if row.get("origin") in ("stated", "edited") else 1.0)
            + 1.0 / (1.0 + days / 30.0) + 0.2 * min(int(row.get("use_count") or 0), 5))


def index_line(row: dict) -> str:
    return f"- [{row['type']}] {row['name']} (id {row['id']}): {row['description']}"


def index(rows: list[dict], today: float = 0.0) -> list[str]:
    """The S3 memory index: one line per live memory, by score. The assembler caps it at 600 tokens."""
    return [index_line(r) for r in sorted(rows, key=lambda r: (-score(r, today), r["id"]))]


def tokens(text: str) -> int:
    return math.ceil(len(text or "") / 4)


def distinctive(body: str, others: list[str]) -> set[str]:
    """Words of 6 letters or more in this memory and in no other live memory: the 'used' test (§3.7)."""
    mine = {w for w in words(body) if len(w) >= 6}
    for o in others:
        mine -= words(o)
    return mine


def used_ids(reply_text: str, bodies: list[dict], all_rows: list[dict]) -> list[int]:
    out = []
    low = (reply_text or "").lower()
    for b in bodies:
        others = [f"{r['description']} {r['body']}" for r in all_rows if r["id"] != b["id"]]
        if any(w in low for w in distinctive(f"{b['description']} {b['body']}", others)):
            out.append(b["id"])
    return out


def fts_query(text: str) -> str:
    """The message's words joined with ' | ' for to_tsquery: an AND query misses on long messages. p1_memory stems
    ('english'); session notes match as written ('simple')."""
    ws = sorted(w for w in words(text) if re.fullmatch(r"[a-z0-9]+", w))
    return " | ".join(ws[:30])


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text or ""))


def body_text(rows: list[dict]) -> list[dict]:
    return [{"id": r["id"], "type": r["type"], "name": r["name"], "body": r["body"]} for r in rows]


def as_export(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    keep = ("id", "type", "name", "description", "body", "status", "origin", "pinned", "learned_day", "expires_day",
            "created_at", "updated_at")
    return [{k: r.get(k) for k in keep} for r in rows]
