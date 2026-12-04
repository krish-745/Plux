"""Suggests NPTEL courses for each 4th-year elective (T033 step 3): online_match.jsonl.

    python3 -I seed/rules/online_match.py

Reads course_columns.jsonl (electives in semester 7 or 8; Core rows never, rule R019), elective_syllabus.jsonl
and online_course.jsonl. Scores each pair by text overlap, locally (TF-IDF, no model, no network):
  title  = cosine of the two titles (words and character trigrams)
  syllabus = how much of the NPTEL title and domains the elective's syllabus covers
A row is a suggestion for a person to check, and for the institute's DAPC to earmark (rule R020). Never "approved".
Standard library only. Hand checks (verified_by, verdict) survive reruns.
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
NP = "not published"
TOP_K = 3
MIN_SCORE = 0.30
MIN_SHARED = 0.34  # idf-weighted share of the two titles' words that both have (weighted Jaccard)
MIN_COVER = 0.5  # and at least half of the elective title's weight must be in the NPTEL title
STRONG = 0.6  # title score at or above this is a "strong" suggestion
W_TITLE, W_SYLLABUS = 0.65, 0.35
STATUS = "suggested: needs DAPC earmark (R020)"
ELECTIVE_TYPES = {"DE", "IDE", "SPEC", "HSS"}
STOP = set("""a an and the of in for to on with by from into its at as or vs using via based through
introduction introductory fundamentals fundamental principles principle basics basic elements element
course part i ii iii iv v advanced advances topics topic special applied application applications
theory concepts concept methods method engineering analysis design systems system science technology
technique technologie""".split())


def load(name: str) -> list[dict]:
    p = HERE / name
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z][a-z0-9+]*", (text or "").lower()):
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w not in STOP and len(w) > 1:
            out.append(w)
    return out


def grams(text: str) -> list[str]:
    s = " ".join(words(text))
    return [s[i:i + 3] for i in range(len(s) - 2)]


def tfidf(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    tf = Counter(tokens)
    v = {t: (1 + math.log(n)) * idf.get(t, 0.0) for t, n in tf.items()}
    norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {t: x / norm for t, x in v.items()}


def cos(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())


def idf_of(docs: list[list[str]]) -> dict[str, float]:
    df = Counter(t for d in docs for t in set(d))
    n = len(docs)
    return {t: math.log((n + 1) / (c + 1)) + 1 for t, c in df.items()}


def electives_y4(courses: list[dict]) -> list[dict]:
    """One row per elective code taught in semester 7 or 8 (any programme)."""
    by_code: dict[str, dict] = {}
    for c in courses:
        if c.get("course_type") not in ELECTIVE_TYPES or not set(c.get("semester") or []) & {7, 8}:
            continue
        e = by_code.setdefault(c["course_code"], {"course_code": c["course_code"], "title": c["title"],
                                                  "course_type": c["course_type"], "programmes": set()})
        if c.get("programme"):
            e["programmes"].add(c["programme"])
    return [dict(e, programmes=sorted(e["programmes"])) for e in sorted(by_code.values(), key=lambda e: e["course_code"])]


def syllabus_text(s: dict | None) -> str:
    if not s or s.get("status") != "published":
        return ""
    return " ".join(str(s.get(f)) for f in ("objectives", "description", "outline", "outcomes") if s.get(f) not in (None, NP))


def shared(a: list[str], b: list[str], idf: dict[str, float]) -> float:
    """Weighted Jaccard of two titles' words: a rare word in common counts, 'computer' or 'economics' barely does."""
    sa, sb = set(a), set(b)
    union = sum(idf.get(t, 1.0) for t in sa | sb)
    return sum(idf.get(t, 1.0) for t in sa & sb) / union if union else 0.0


def covered(a: list[str], b: list[str], idf: dict[str, float]) -> float:
    """The idf-weighted share of title a's words that title b also has."""
    sa = set(a)
    total = sum(idf.get(t, 1.0) for t in sa)
    return sum(idf.get(t, 1.0) for t in sa & set(b)) / total if total else 0.0


def match(electives: list[dict], syllabi: dict[str, dict], online: list[dict]) -> list[dict]:
    o_words = [words(o["title"]) for o in online]
    e_words = [words(e["title"]) for e in electives]
    idf_w = idf_of(o_words + e_words)
    idf_g = idf_of([grams(o["title"]) for o in online] + [grams(e["title"]) for e in electives])
    o_vw = [tfidf(w, idf_w) for w in o_words]
    o_vg = [tfidf(grams(o["title"]), idf_g) for o in online]
    # what a syllabus must cover: the NPTEL title words (weighted by idf) plus its domain words at half weight
    o_need = []
    for o, w in zip(online, o_words):
        need = {t: idf_w.get(t, 1.0) for t in w}
        for t in words(" ".join(o.get("domains") or [])):
            need.setdefault(t, 0.5 * idf_w.get(t, 1.0))
        o_need.append(need)
    out = []
    for e, ew in zip(electives, e_words):
        ev, eg = tfidf(ew, idf_w), tfidf(grams(e["title"]), idf_g)
        syl = set(words(syllabus_text(syllabi.get(e["course_code"])))) | set(ew)
        scored = []
        for i, o in enumerate(online):
            t = 0.7 * cos(ev, o_vw[i]) + 0.3 * cos(eg, o_vg[i])
            need = o_need[i]
            s = sum(x for k, x in need.items() if k in syl) / (sum(need.values()) or 1.0)
            score = W_TITLE * t + W_SYLLABUS * s
            j = shared(ew, o_words[i], idf_w)
            if score >= MIN_SCORE and j >= MIN_SHARED and covered(ew, o_words[i], idf_w) >= MIN_COVER:
                scored.append((round(score, 3), round(t, 3), round(s, 3), o, round(j, 3)))
        scored.sort(key=lambda x: (-x[0], x[3]["nptel_course_id"]))
        for rank, (score, t, s, o, j) in enumerate(scored[:TOP_K], 1):
            out.append({
                "course_code": e["course_code"], "title": e["title"], "course_type": e["course_type"],
                "programmes": e["programmes"], "rank": rank,
                "nptel_course_id": o["nptel_course_id"], "nptel_title": o["title"], "weeks": o["weeks"],
                "credits": o["credits"], "level": o["level"],
                "score": score, "title_score": t, "syllabus_score": s, "shared_words": j,
                "confidence": "strong" if t >= STRONG else "possible",
                "method": "tfidf-title+syllabus-coverage v3", "status": STATUS, "verdict": "", "verified_by": "",
            })
    return out


def keep_checks(new: list[dict], old: list[dict]) -> list[dict]:
    done = {(r["course_code"], r["nptel_course_id"]): r for r in old if r.get("verified_by")}
    for r in new:
        prev = done.get((r["course_code"], r["nptel_course_id"]))
        if prev:
            r["verdict"], r["verified_by"] = prev.get("verdict", ""), prev["verified_by"]
    return new


def main() -> int:
    online = [o for o in load("online_course.jsonl") if o.get("status") == "listed"]
    electives = electives_y4(load("course_columns.jsonl"))
    syllabi = {s["course_code"]: s for s in load("elective_syllabus.jsonl")}
    rows = keep_checks(match(electives, syllabi, online), load("online_match.jsonl"))
    (HERE / "online_match.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    hit = len({r["course_code"] for r in rows})
    print(f"wrote {len(rows)} suggestions for {hit} of {len(electives)} 4th-year elective codes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
