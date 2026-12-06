"""T303 review set: every unchecked question on v2-final, for one careful human pass.

Reads the pinned branch with `git show`; writes nothing. "Unchecked" = a question (not a stem) with no
`kg_answer_grading` row whose `checked_by` is set (ops/insights/2026-12-06-v2-final-question-coverage.md).
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from evals.labels.review.sources import record, resolve, show

GRAPHS = ("common", "cs", "me", "econ", "design", "founder", "upsc")
TYPE_ORDER = {"pyq": 0, "derived": 1, "assignment": 2, "tutorial": 3}
TYPE_NAME = {"pyq": "past paper", "derived": "derived from a note", "assignment": "assignment", "tutorial": "tutorial"}
COURSE_RANK = {"Core": 0, "DE": 2, "IDE": 3}
FIGURE = re.compile(r"\b(fig(ure|\.)?|diagram|table|graph|circuit|shown (below|above)|given below|image|plot)\b", re.I)
HAS_IMAGE = re.compile(r"!\[|<img|\.png|\.jpg", re.I)
NUM = re.compile(r"-?\d+(?:\.\d+)?")
MODEL_FLAGS = "evals/t303/model_flags.json"  # optional: {question_id: reason} from an independent model pass


def _rows(repo: Path, sha: str, graph: str, name: str) -> list:
    try:
        return json.loads(show(repo, sha, f"seed_data/kg/{graph}/{name}.json"))
    except ValueError:
        return []


def load_bank(repo: Path, sha: str) -> dict:
    """Everything the page and the export need, per graph."""
    bank = {"questions": {}, "answers": {}, "checked": set(), "course_of": {}, "courses": {}, "sources": {}, "graph": {}}
    for g in GRAPHS:
        for q in _rows(repo, sha, g, "kg_questions"):
            bank["questions"][q["id"]] = q
            bank["graph"][q["id"]] = g
        for a in _rows(repo, sha, g, "kg_answers"):
            bank["answers"][a["question_id"]] = a
        for r in _rows(repo, sha, g, "kg_answer_grading"):
            if r.get("checked_by"):
                bank["checked"].add(r["question_id"])
        for c in _rows(repo, sha, g, "kg_courses"):
            bank["courses"][(g, c["id"])] = c
        for s in _rows(repo, sha, g, "kg_question_sources"):
            bank["sources"][s["question_id"]] = s
        skill_course = {s["id"]: s.get("course_id") for s in _rows(repo, sha, g, "kg_skills")}
        best: dict[str, tuple[float, str]] = {}
        for e in _rows(repo, sha, g, "kg_edges"):
            if e["type"] == "tests" and skill_course.get(e["dst"]):
                if e["src"] not in best or e["w"] > best[e["src"]][0]:
                    best[e["src"]] = (e["w"], skill_course[e["dst"]])
        bank["course_of"].update({q: c for q, (_, c) in best.items()})
    return bank


def unchecked(bank: dict) -> list[str]:
    return [i for i, q in bank["questions"].items() if q.get("kind") == "question" and i not in bank["checked"]]


def course_info(bank: dict, qid: str) -> tuple[str, str, str]:
    g = bank["graph"][qid]
    cid = bank["course_of"].get(qid)
    c = bank["courses"].get((g, cid)) if cid else None
    if not c:
        return cid or "(no course)", "course not linked", "Other"
    return c.get("course_code") or c["id"], c["name"], c.get("course_type") or "Other"


def helper_flags(q: dict, a: dict | None, model: dict) -> list[str]:
    """Hints only, never a check. Cheap local signs that a key may be wrong."""
    flags = []
    key = ((a or {}).get("answer") or "").strip()
    if not key:
        return ["no key at all"]
    fmt = q.get("format")
    if fmt in ("numeric",) and not NUM.search(key):
        flags.append("numeric question but the key has no number")
    if fmt in ("mcq", "msq") and (a or {}).get("options"):
        letters = {chr(65 + n) for n in range(len(a["options"]))}
        if not (set(re.findall(r"[A-Za-z]", key)) & (letters | {o.strip() for o in map(str, a["options"])})) and key not in a["options"]:
            flags.append("key does not match any option")
    sol = (a or {}).get("solution") or ""
    if fmt == "numeric" and sol and NUM.search(key):
        nums = {n.lstrip("-").rstrip("0").rstrip(".") for n in NUM.findall(sol)}
        if not {n.lstrip("-").rstrip("0").rstrip(".") for n in NUM.findall(key)} & nums:
            flags.append("key number never appears in its own worked solution")
    if len(key) < 2 and fmt in ("long", "proof", "short", "code"):
        flags.append("key is one character for a written question")
    if re.search(r"\b(tbd|todo|see figure|not given|unknown)\b", key, re.I):
        flags.append("key is a placeholder")
    if q["id"] in model:
        flags.append("independent model answer disagrees: " + str(model[q["id"]])[:200])
    return flags


def t303_items(repo: Path, entry: dict) -> list[dict]:
    sha = resolve(repo, entry["ref"])
    bank = load_bank(repo, sha)
    try:
        model = json.loads((repo / MODEL_FLAGS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        model = {}
    ids = unchecked(bank)
    if entry.get("only"):  # recheck set: just the questions listed in this file
        keep = {json.loads(l)["question_id"] for l in (repo / entry["only"]).read_text(encoding="utf-8").splitlines() if l.strip()}
        ids = [i for i in ids if i in keep]
    zero_checked = defaultdict(int)  # core courses with no checked question at all
    seen = defaultdict(int)
    for qid, q in bank["questions"].items():
        if q.get("kind") == "question":
            code = course_info(bank, qid)
            seen[(bank["graph"][qid], code[0])] += 0 if qid not in bank["checked"] else 1
    rows = []
    for qid in ids:
        code, title, ctype = course_info(bank, qid)
        g = bank["graph"][qid]
        zero = ctype == "Core" and seen[(g, code)] == 0
        rank = 0 if zero else COURSE_RANK.get(ctype, 4) + (1 if ctype == "Core" else 0)
        rows.append((rank, g, code, TYPE_ORDER.get(bank["questions"][qid].get("source"), 9), qid, title, ctype, zero))
    rows.sort()
    totals = Counter((r[1], r[2]) for r in rows)
    items = []
    for rank, g, code, _, qid, title, ctype, zero in rows:
        q, a = bank["questions"][qid], bank["answers"].get(qid)
        stem = bank["questions"].get(q.get("stem_id") or "", {}).get("question_text")
        text = q.get("question_text") or ""
        figure = bool(FIGURE.search((stem or "") + " " + text)) and not HAS_IMAGE.search((stem or "") + text)
        src = bank["sources"].get(qid)
        source = f"{src['exam']} {src['year']}, question {src['number']}" if src else TYPE_NAME.get(q.get("source"), "")
        key = ((a or {}).get("answer") or "").strip()
        flags = helper_flags(q, a, model)
        view = record(f"{code} · {title}", [
            ("Shared stem", stem), ("Question", text), ("Format", q.get("format")),
            ("Options", (a or {}).get("options")),
            ("Answer key", key or "NO KEY"), ("Worked solution in the bank", (a or {}).get("solution")),
            ("Key source", source),
            ("Figure or table?", "The text refers to a figure or table that is not in the bank: press 3 if you cannot answer it." if figure else None),
            ("Helper hint (not a check)", "; ".join(flags) if flags and entry.get("flags", True) else None)],
            badges=[g, ctype, "zero-checked core course" if zero else None, TYPE_NAME.get(q.get("source")),
                    "NO KEY" if not key else None, "check this first" if flags else None])
        view["group"] = f"{g}/{code}"
        view["group_total"] = totals[(g, code)]
        view["flagged"] = bool(flags)
        view["needs_fix"] = not key
        items.append({"key": qid, "type": "nokey" if not key else "key", "view": view})
    return items
