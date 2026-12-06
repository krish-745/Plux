"""CodeBench (university CS1 Python course, 4 semesters) in the bench format.

Practice = homework exercises (Lab n, Extras n, ...) of topic n, graded by hidden test cases on every SUBMITION.
Check = the proctored TP n exam score of the same class; Advanced = the cumulative Prova Final.
Signals: right/wrong, attempts (submissions until right), time (first event to first submission). Open code answers.
Raw data stays in ~/Downloads (never copied); results hold aggregates only. The user.data files are never read.

Run: .venv/bin/python -m experiments.mastery_bench.codebench
"""

from __future__ import annotations

import json
import re
import statistics
import time
from collections import Counter, defaultdict
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

from . import bench

OUT = Path(__file__).parent / "results"
ROOT = Path.home() / "Downloads" / "MasteryData" / "codebench"
SEMESTERS = ("2022_2", "2023_1", "2023_2", "2024_1")
SECONDS_CAP = 3600.0
TOPIC_NAMES = {1: "sequential code and variables", 2: "simple and compound conditionals",
               3: "chained conditionals", 4: "condition loops (while)", 5: "lists/vectors and strings",
               6: "count loops (for)"}
# words that should appear in a title of topic n (when the title has any words besides the number)
TOPIC_WORDS = {1: r"vari[aá]ve|sequencial", 2: r"condicional|composta|simples", 3: r"encadead|elif",
               4: r"condi[cç][aã]o|while", 5: r"vetor|string", 6: r"contagem|for\b"}
HOMEWORK_RE = re.compile(r"(?:Lab(?:\s+Extra)?|Extras?|Desafios|Lista|Simulado)\s*0?(\d)\b", re.I)
EXAM_RE = re.compile(r"^TP\s*0?(\d)\b", re.I)
TS = "%Y-%m-%d %H:%M:%S"
BLOCK_RE = re.compile(r"^== (TEST|SUBMITION) \((\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\)", re.M)
GRADE_RE = re.compile(r"^-- GRADE:\s*\n\s*([\d.]+)%", re.M)


# ---------------------------------------------------------------- pure parsing
def parse_assessment(text: str) -> dict:
    """title, type, start, and `exercises`: one list of candidate exercise ids per slot."""
    out = {"title": "", "type": "", "start": None, "exercises": []}
    for line in text.splitlines():
        m = re.match(r"---- (assessment title|type|start): (.*)", line)
        if m:
            k, v = m.group(1), m.group(2).strip()
            if k == "assessment title":
                out["title"] = v
            elif k == "type":
                out["type"] = v
            else:
                out["start"] = datetime.strptime(v, "%Y-%m-%d %H:%M")
            continue
        m = re.match(r"---- exercise \d+: (.*)", line)
        if m:
            out["exercises"].append([int(x) for x in re.findall(r"\d+", m.group(1))])
    return out


def topic_of(title: str, kind: str) -> tuple[int | None, str]:
    """(topic number 1-6 or None, status). status: ok, no_words (number only), mismatch, none."""
    m = EXAM_RE.match(title) if kind == "exam" else HOMEWORK_RE.search(title)
    if not m:
        return None, "none"
    n = int(m.group(1))
    if n not in TOPIC_NAMES:
        return None, "none"
    words = re.sub(r"\d+", "", HOMEWORK_RE.sub("", title) if kind != "exam" else title)
    has_words = len(re.findall(r"[^\W\d_]{4,}", words)) > (1 if kind == "exam" else 0)
    if re.search(TOPIC_WORDS[n], title, re.I):
        return n, "ok"
    if re.search(r"revis[aã]o|em sala|^\W*lista", title, re.I) or not has_words:
        return n, "no_words"
    other = [k for k, w in TOPIC_WORDS.items() if k != n and re.search(w, title, re.I)]
    return (None, "mismatch") if other else (n, "no_words")


def parse_executions(text: str) -> list[tuple[str, datetime, float | None]]:
    """(kind, time, grade 0-100 or None for TEST) per block, in file order."""
    heads = list(BLOCK_RE.finditer(text))
    out = []
    for i, h in enumerate(heads):
        kind, when = h.group(1), datetime.strptime(h.group(2), TS)
        g = None
        if kind == "SUBMITION":
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            gm = GRADE_RE.search(text, h.end(), end)
            g = float(gm.group(1)) if gm else 0.0
        out.append((kind, when, g))
    return out


def practice_event(blocks, first_cm: datetime | None = None):
    """-> (at, first_correct, final_correct, attempts, seconds, best_grade) or None without any submission."""
    subs = [b for b in blocks if b[0] == "SUBMITION"]
    if not subs:
        return None
    first = min([b[1] for b in blocks] + ([first_cm] if first_cm else []))
    first_sub = subs[0][1]
    secs = (first_sub - first).total_seconds()
    secs = min(secs, SECONDS_CAP) if secs >= 0 else None
    full = [i for i, b in enumerate(subs) if b[2] >= 100.0]
    attempts = full[0] + 1 if full else len(subs)
    return (min(b[1] for b in blocks), subs[0][2] >= 100.0, bool(full), attempts, secs, max(b[2] for b in subs))


def first_codemirror(path: Path) -> datetime | None:
    try:
        with open(path, errors="replace") as f:
            line = f.readline()
        return datetime.strptime(line[:19], TS)
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- one class
def _read(p: Path) -> str:
    return p.read_text(errors="replace")


def load_class(args):
    sem, cdir = args
    cdir = Path(cdir)
    cls = cdir.name
    ass = {}
    for p in sorted((cdir / "assessments").glob("*.data")):
        a = parse_assessment(_read(p))
        a["id"] = p.stem
        ass[p.stem] = a
    info = {"titles": Counter(), "no_words": Counter(), "mismatch": Counter()}
    hw: dict[int, list[dict]] = defaultdict(list)
    tp: dict[int, dict] = {}
    final = None
    dup_tp = 0
    for a in ass.values():
        if a["type"] == "exam":
            if re.match(r"^Prova Final", a["title"], re.I):
                final = a
                continue
            n, st = topic_of(a["title"], "exam")
            if n:
                if n in tp:
                    dup_tp += 1
                    if a["start"] < tp[n]["start"]:
                        continue
                tp[n] = a
            continue
        n, st = topic_of(a["title"], a["type"])
        if st == "mismatch":
            info["mismatch"][a["title"]] += 1
        if n:
            hw[n].append(a)
            info["titles"][(re.sub(r"\d{4}", "", a["title"]).strip(), n)] += 1
            if st == "no_words":
                info["no_words"][a["title"]] += 1
    for n, a in tp.items():
        info["titles"][(re.sub(r"\d{4}", "", a["title"]).strip(), n)] += 1
    if final:
        info["titles"][("Prova Final", 0)] += 1
    # pool -> topic for the final
    pool_topic = {}
    for n, a in tp.items():
        for slot in a["exercises"]:
            for e in slot:
                pool_topic.setdefault(e, n)
    for n, lst in hw.items():  # exercises not in a TP pool: fall back to the same topic's homework
        for a in lst:
            for slot in a["exercises"]:
                for e in slot:
                    pool_topic.setdefault(e, n)
    slot_topic = []
    if final:
        for slot in final["exercises"]:
            c = Counter(pool_topic[e] for e in slot if e in pool_topic)
            slot_topic.append(c.most_common(1)[0][0] if c else None)

    streams, checks, adv = {}, {}, {}
    n_students = 0
    for udir in sorted((cdir / "users").iterdir()):
        ex = udir / "executions"
        if not ex.is_dir():
            continue
        uid = f"{sem}/{cls}/{udir.name}"
        n_students += 1
        cache = {}

        def blocks(aid, e, _ex=ex, _cache=cache):
            k = (aid, e)
            if k not in _cache:
                p = _ex / f"{aid}_{e}.log"
                _cache[k] = parse_executions(_read(p)) if p.exists() else None
            return _cache[k]

        def exam_best(a, _blocks=blocks):
            """Best submission grade (0-1) per slot, over the exercise ids the student could have drawn."""
            if a is None:
                return None
            best, seen = [], False
            for slot in a["exercises"]:
                g = 0.0
                for e in slot:
                    bl = _blocks(a["id"], e)
                    if bl:
                        seen = True
                        g = max([g] + [b[2] / 100 for b in bl if b[0] == "SUBMITION"])
                best.append(g)
            return best if seen else None

        for n, assessments in hw.items():
            cutoff = tp[n]["start"] if n in tp else None
            if cutoff is None:
                continue
            seen_items = {}
            for a in assessments:
                for slot in a["exercises"]:
                    for e in slot:
                        bl = blocks(a["id"], e)
                        if not bl:
                            continue
                        cm = first_codemirror(udir / "codemirror" / f"{a['id']}_{e}.log")
                        r = practice_event(bl, cm)
                        if r is None or r[0] >= cutoff:
                            continue
                        if e in seen_items and seen_items[e][0] <= r[0]:
                            continue
                        seen_items[e] = r
            if seen_items:
                streams[(uid, str(n))] = sorted(
                    [bench.Ev(student=uid, topic=str(n), item=str(e), at=r[0], first_correct=r[1], final_correct=r[2],
                              attempts=r[3], seconds=r[4], long_answer=True) for e, r in seen_items.items()],
                    key=lambda x: x.at)
        for n, a in tp.items():
            if (uid, str(n)) not in streams:
                continue
            gp = ass.get(a["id"])
            g = (cdir / "users" / udir.name / "grades" / f"{a['id']}.log")
            score = None
            if g.exists():
                m = re.search(r"grade \(0-10\):\s*([\d.]+)", _read(g))
                if m:
                    score = float(m.group(1)) / 10
            if score is None:
                best = exam_best(gp)
                if best:
                    score = sum(best) / len(best)
            if score is not None:
                checks[(uid, str(n))] = min(1.0, score)
        if final:
            best = exam_best(final)
            if best:
                by = defaultdict(list)
                for t, g in zip(slot_topic, best, strict=True):
                    if t:
                        by[t].append(g)
                overall = sum(best) / len(best)
                for n in range(1, 7):
                    if (uid, str(n)) in streams:
                        adv[(uid, str(n))] = (statistics.mean(by[n]) if by.get(n) else None, overall)
    mapped = sum(t is not None for t in slot_topic)
    return {"sem": sem, "cls": cls, "students": n_students, "streams": streams, "checks": checks, "adv": adv,
            "info": info, "final_slots": (mapped, len(slot_topic)), "dup_tp": dup_tp, "tps": sorted(tp)}


# ---------------------------------------------------------------- the dataset
def load() -> bench.Dataset:
    jobs = [(s, str(c)) for s in SEMESTERS for c in sorted((ROOT / f"x{s}" / s.replace("_", "-")).iterdir())
            if (c / "users").is_dir()]
    with Pool(min(8, len(jobs))) as pool:
        parts = pool.map(load_class, jobs)
    streams, checks, adv_raw = {}, {}, {}
    titles, no_words, mism = Counter(), Counter(), Counter()
    slots_m = slots_t = dup = 0
    full_map = part_map = no_map = 0
    for p in parts:
        streams.update(p["streams"])
        checks.update(p["checks"])
        adv_raw.update(p["adv"])
        titles.update(p["info"]["titles"])
        no_words.update(p["info"]["no_words"])
        mism.update(p["info"]["mismatch"])
        slots_m += p["final_slots"][0]
        slots_t += p["final_slots"][1]
        dup += p["dup_tp"]
        if p["final_slots"][1]:
            if p["final_slots"][0] == p["final_slots"][1]:
                full_map += 1
            elif p["final_slots"][0]:
                part_map += 1
            else:
                no_map += 1
    checks = {k: v for k, v in checks.items() if k in streams}
    streams = {k: v for k, v in streams.items() if k in checks}  # only pairs with a TP score
    adv, adv_topic, adv_overall = {}, 0, 0
    for k, (by_topic, overall) in adv_raw.items():
        if k not in streams:
            continue
        if by_topic is not None:
            adv[k] = by_topic
            adv_topic += 1
        else:
            adv[k] = overall
            adv_overall += 1
    students = {s for s, _ in streams}
    lens = [len(v) for v in streams.values()]
    firsts = [v[0].first_correct for v in streams.values()]
    allev = [e for v in streams.values() for e in v]
    notes = [
        f"Semesters: {', '.join(SEMESTERS)}; {len(parts)} classes; {len(students)} students with practice and a "
        f"TP score; {len(streams)} (student, topic) pairs, all with a TP check; {len(adv)} with an Advanced check "
        f"(Prova Final).",
        f"Median practice answers per pair: {statistics.median(lens):.0f} (mean {statistics.mean(lens):.1f}). "
        f"Share of first submissions that pass: {statistics.mean(e.first_correct for e in allev):.1%} "
        f"({sum(e.first_correct for e in allev)} of {len(allev)}); eventually passed: "
        f"{statistics.mean(e.final for e in allev):.1%}. Pairs where the first answer was right: "
        f"{statistics.mean(firsts):.1%}.",
        "Practice = homework exercises of topic n (Lab, Extra(s), Desafios, Lista, Simulado) strictly before that "
        "class's TP n starts; one event per (student, exercise), earliest. attempts = submissions up to the first "
        "100%; seconds = first event (test, submission or editor) to first submission, capped at 3600. Check = "
        "TP n grade/10 (else mean best submission over its exercises).",
        f"Prova Final: its slots were mapped to topics by finding the drawn exercise ids in the TP pools "
        f"(then the homework pools) of the same class ({slots_m} of {slots_t} slots mapped; classes fully "
        f"mapped {full_map}, partly {part_map}, none "
        f"{no_map}). Pairs scored on the final's exercises of that topic: {adv_topic}; pairs falling back to the "
        f"overall Prova Final score (no final exercise of that topic): {adv_overall}.",
        f"Duplicate TP n in a class: {dup} (the later one kept). Homework titles with a number but a different "
        f"topic's words (skipped): {sum(mism.values())}. Titles with a number but no topic words "
        f"(accepted on the number): {sum(no_words.values())}.",
        "Title -> topic table (assessments across all classes; topic 0 = Prova Final):",
    ]
    for (t, n), c in sorted(titles.items(), key=lambda kv: (kv[0][1], -kv[1], kv[0][0])):
        notes.append(f"  {c} x '{t}' -> {n} ({TOPIC_NAMES.get(n, 'cumulative final')})")
    if mism:
        notes.append("  Skipped on mismatch: " + "; ".join(f"{t} ({c})" for t, c in mism.items()))
    return bench.Dataset("CodeBench (CS1 Python, 4 semesters)", streams, checks, adv,
                         signals=("attempts", "time"), notes=notes)


def main():
    t0 = time.time()
    ds = load()
    print(f"loaded in {time.time() - t0:.0f}s", flush=True)
    res = bench.run(ds)
    md, js = bench.report(ds, res)
    OUT.mkdir(exist_ok=True)
    (OUT / "CODEBENCH.md").write_text(md)
    (OUT / "codebench.json").write_text(json.dumps(js, indent=1, default=str))
    print(md)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
