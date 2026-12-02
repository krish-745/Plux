"""Count a three-level split (course, topic, micro-topic) of the CSE syllabus PDF.

Usage: pdftotext -layout <curriculum.pdf> out.txt; python -m experiments.prototype_1.kg3_count out.txt [--json out.json]

The PDF is the institute's curriculum. Nothing from it is copied into the repo except counts and two short examples.
The split is a counting rule, not the graph: it says how many nodes each level would have if the syllabus text were
cut mechanically. Real micro-topics need a model or a person to write them (see KG_THREE_LEVELS.md).
"""

from __future__ import annotations

import json
import re
import sys

LABELS = ["Course Number", "Course Credit", "Course Title", "Learning Mode", "Learning Objectives", "Learning Objective",
          "Course Description", "Course Outline", "Course Content", "Learning Outcomes", "Learning Outcome",
          "Assessment Method", "Prerequisite", "Textbooks", "Text books", "Reference Books"]
LABELS += ["Pre-requisites", "Pre-requisite", "Prerequisites", "Semester"]
LAB = re.compile(r"^\s*(" + "|".join(sorted((re.escape(x).replace("\\ ", r"\s+") for x in LABELS), key=len, reverse=True)) + r")\b:?\s*(.*)$")
HEAD = re.compile(r"^(Unit|Module|Week|Chapter|Section)\s+([IVX]+|\d+)\b[:.\-]?\s*(.*)$", re.I)
LECT = re.compile(r"^(.{3,80}?)\s*\(\s*\d+\s*(Lectures?|Hours?|hrs?)\s*\)\s*:?\s*(.*)$", re.I)
NUM = re.compile(r"^\d+\s*[\.\)]\s*(.*)$")
BULLET = re.compile(r"^[•●▪◦\-–]\s*")


def read_courses(path: str) -> list[dict]:
    courses, cur, field = [], None, None
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        m = LAB.match(line)
        if m and len(line) - len(line.lstrip()) <= 14:
            lab, rest = m.groups()
            lab = re.sub(r"\s+", " ", lab)
            if lab == "Course Number" and cur is not None and set(cur) == {"Course Number"}:
                if re.search(r"\d", rest):
                    cur["Course Number"] += " " + rest  # the number wrapped onto a second line
                else:
                    cur["Course Title"] = rest  # the PDF puts this course's title on a second "Course Number" line
                field = "Course Title" if "Course Title" in cur else lab
                continue
            if cur is None or lab == "Course Number" or (lab == "Course Title" and "Course Title" in cur):
                cur = {}
                courses.append(cur)
            field = lab
            cur[field] = cur.get(field, "") + " " + rest
        elif cur is not None and field:
            if re.match(r"^\s*\d+\s*$", line):
                continue
            if re.match(r"^\s*(Sl\.|SEMESTER|Minor|Department Elective|ELECTIVE GROUPS)", line):
                field = None
                continue
            cur[field] = cur.get(field, "") + "\n" + line
    out = []
    for c in courses:
        if "Course Title" in c:
            out.append({"title": re.sub(r"\s+", " ", c["Course Title"]).strip(), "body": c.get("Course Outline") or c.get("Course Content") or ""})
    return out


def lines_of(body: str) -> list[str]:
    out, skip = [], False
    for raw in body.split("\n"):
        s = BULLET.sub("", raw.strip())
        if not s:
            skip = False
            continue
        if re.match(r"^Practical component", s, re.I):
            skip = True  # the lab note runs to the next blank line
        if not skip:
            out.append(s)
    return out


def topics_of(lines: list[str]) -> list[str]:
    """Level 2. Headed units win; then numbered items; then line groups (a long line ending in a comma or colon continues, being a wrapped line)."""
    heads = [i for i, s in enumerate(lines) if HEAD.match(s) or LECT.match(s)]
    nums = [i for i, s in enumerate(lines) if NUM.match(s)]
    marks = heads if len(heads) >= 2 else nums if len(nums) >= 2 else []
    if marks:
        topics, cur = [], None
        for i, s in enumerate(lines):
            if i in marks:
                cur = [s]
                topics.append(cur)
            elif cur is not None:
                cur.append(s)
            else:
                topics.append([s])  # text before the first marker
        return [" ".join(t) for t in topics]
    topics, cur = [], []
    for s in lines:
        cur.append(s)
        # a long line that stops on a comma was wrapped by the page; a short one is a finished item
        wrapped = s.endswith((",", ":")) and len(s) >= 60
        if not (wrapped or s.endswith(("-", "(", "and", "&"))):
            topics.append(" ".join(cur))
            cur = []
    if cur:
        topics.append(" ".join(cur))
    return topics


def split_top(text: str, inside_parens: bool) -> list[str]:
    """Cut on commas, semicolons and full stops; only outside brackets unless inside_parens."""
    parts, depth, buf = [], 0, ""
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch in ",;" and (depth == 0 or inside_parens) or (ch == "." and depth == 0 and buf and not buf[-1].isdigit()):
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    parts.append(buf)
    return [p.strip(" .:-") for p in parts if len(p.strip(" .:-")) > 2]


def micro_count(topic: str, inside_parens: bool) -> int:
    t = topic
    m = HEAD.match(t)
    if m:
        t = m.group(3) or ""
    m = LECT.match(t)
    if m:
        t = m.group(3)
    t = NUM.sub(r"\1", t, count=1)
    # a short label before a colon or dash names the topic, so it is not a micro-topic of its own
    m = re.match(r"^([^:\-–]{3,60}?)\s*[:\-–]\s+(.+)$", t)
    if m and len(m.group(1).split()) <= 8:
        t = m.group(2)
    return max(1, len(split_top(t, inside_parens)))


def count(courses: list[dict]) -> list[dict]:
    rows = []
    for c in courses:
        ls = lines_of(c["body"])
        ts = topics_of(ls) if ls else []
        low = sum(micro_count(t, False) for t in ts)
        high = sum(micro_count(t, True) for t in ts)
        rows.append({"title": c["title"], "topics": len(ts), "micro_low": low, "micro_high": high})
    return rows


if __name__ == "__main__":
    rows = count(read_courses(sys.argv[1]))
    if "--json" in sys.argv:
        json.dump(rows, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
    for r in rows:
        print(f"{r['title'][:48]:48} {r['topics']:3} {r['micro_low']:4} {r['micro_high']:4}")
    print(f"{'TOTAL':48} {sum(r['topics'] for r in rows):3} {sum(r['micro_low'] for r in rows):4} {sum(r['micro_high'] for r in rows):4}  courses={len(rows)}")
