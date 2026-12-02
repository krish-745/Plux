"""Memory rules, lifted from 6.1's professor/memory.py, with llm_v2_b §8's types. Code refuses what Funda never stores;
the model only proposes."""
from __future__ import annotations

import re
from typing import Any

# llm_v2_b §8 (`arc` is written by code only, never by the model)
TYPES = ("about", "learning", "goals", "pointers", "episode", "confusion", "life", "followup")
MAX_DESC, MAX_BODY = 120, 600

BLOCKED = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "an email address"),
    (re.compile(r"(?<!\d)(?:\+?\d[\d\s-]{8,}\d)(?!\d)"), "a phone number"),
    (re.compile(r"\b(?:\d{2}|\d{4})[a-z]{1,4}\d{3,6}\b|\b[a-z]{2,4}\d{2}[a-z]{1,3}\d{3,5}\b", re.I),
     "something that looks like a roll number"),
    (re.compile(r"\b(c?gpa|sgpa|grade[sd]?|marks?|scored?|percentile|rank)\b", re.I), "grades or marks"),
    (re.compile(r"\b(my name is|named|call me|roll\s*(no|number))\b", re.I), "a name or roll number"),
    (re.compile(r"\b(password|api[ _-]?key|token|otp)\b", re.I), "a secret"),
]
PROFILE_WORDS = re.compile(r"\b(semesters? (done|finished|completed)|programme is|in (cse|aids)\b|goal is)", re.I)


def check(type_: str, name: str, description: str, body: str) -> tuple[dict[str, str] | None, str | None]:
    if type_ not in TYPES:
        return None, f"type must be one of {', '.join(TYPES)}"
    description, body = (description or "").strip(), (body or "").strip() or (description or "").strip()
    if not name or not description:
        return None, "a memory needs a name and a one-line description"
    if len(description) > MAX_DESC or "\n" in description or len(body) > MAX_BODY:
        return None, "keep one fact per memory: a one-line description and a short body"
    for pattern, what in BLOCKED:
        if pattern.search(f"{name} {description} {body}"):
            return None, f"it contains {what}, which Funda never stores"
    if PROFILE_WORDS.search(f"{description} {body}"):
        return None, "programme, semesters and goal already live in the profile"
    return {"type": type_, "name": name, "description": description, "body": body}, None


def index(memories: list[dict[str, Any]]) -> str:
    return "\n".join(f"- [{m['type']}] {m['name']} (id {m['id']}): {m['description']}" for m in memories)


def recall(memories: list[dict[str, Any]], query: str = "", ids: list[int] | None = None) -> list[dict[str, Any]]:
    if ids:
        hits = [m for m in memories if m["id"] in set(ids)]
    else:
        words = {w for w in re.findall(r"[a-z0-9]+", (query or "").lower()) if len(w) > 2}
        hits = [m for m in memories
                if words & set(re.findall(r"[a-z0-9]+", f"{m['name']} {m['description']} {m['body']}".lower()))]
    return [{"id": m["id"], "type": m["type"], "name": m["name"], "body": m["body"]} for m in hits]
