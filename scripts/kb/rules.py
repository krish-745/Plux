"""Copy the final rules markdown byte for byte to academic_rules.md.

Usage: python scripts/kb/rules.py --rules-md <file.md> --out data/knowledge_base
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
from pathlib import Path

SOURCE = "ordinance and revised curriculum"


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("**", "").replace("`", "")).strip()


def cells(line: str) -> list[str]:
    return [clean(c) for c in line.strip().strip("|").split("|")]


def parse(md: str) -> list[dict]:
    rows: list[dict] = []
    path: list[str] = []
    lines = md.splitlines()
    i = 0

    def add(kind, subject, text, values=None):
        rows.append({"section": " > ".join(path), "kind": kind, "subject": subject,
                     "text": clean(text), "values_json": json.dumps(values or {}, ensure_ascii=False)})

    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^(#{1,3})\s+(.*)", ln)
        if m:
            lvl = len(m.group(1))
            path = path[: lvl - 1] + [clean(m.group(2))]
            i += 1
            continue
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?$", lines[i + 1]):
            head = cells(ln)
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                c = cells(lines[i])
                i += 1
                if head[0].startswith("Four-year"):
                    add("programme_credits", c[0], f"{c[0]}: {c[1]} credits including first year", {"credits": float(c[1])})
                elif head[0] == "Minor":
                    courses = [{"code": a, "semester": int(b), "credits": float(d)}
                               for a, b, d in re.findall(r"([A-Z]{2,3}X?\d+) \[S(\d)\] \(([\d.]+)\)", c[1])]
                    add("minor", c[0], f"{c[0]} minor: {c[1]}",
                        {"courses": courses, "credits_total": float(c[2])})
                elif head[0] == "Area":
                    add("ordinance", c[0], c[1])
                elif head[0] == "Scheduled work":
                    add("load_cap", c[0], f"{c[0]}: credit cap {c[1]}, contact-hour cap {c[2]}",
                        {"credit_cap": c[1], "contact_hour_cap": c[2]})
            continue
        if ln.startswith("- "):
            buf = [ln[2:]]
            i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("- ", "|", "#")):
                buf.append(lines[i]); i += 1
            t = clean(" ".join(buf))
            subj = re.split(r"\. ", t)[0][:60]
            add("curriculum_note", subj, t)
            continue
        if ln.strip():
            buf = [ln]
            i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("- ", "|", "#")):
                buf.append(lines[i]); i += 1
            t = clean(" ".join(buf))
            if len(path) >= 2 and path[-1] == "Semester load":
                add("load_note", "Semester load", t)
            elif re.match(r"^(One minor per student|Repeat grades|DD improvement|First-year clearance)\.", t):
                add("policy", re.split(r"\. ", t)[0].rstrip("."), t)
            else:
                add("curriculum_note", re.split(r"\. ", t)[0][:60], t)
            continue
        i += 1
    for n, r in enumerate(rows, 1):
        r["rule_id"] = f"AR{n:03d}"
        r["source"] = SOURCE
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules-md", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    src = Path(a.rules_md)
    text = src.read_bytes().decode("utf8").replace("\r\n", "\n")
    (out / "academic_rules.md").write_bytes(text.encode("utf8"))
    print("copied", len(text), "chars; parsed rules:", len(parse(text)))


if __name__ == "__main__":
    main()
