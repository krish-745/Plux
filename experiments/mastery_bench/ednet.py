"""EdNet KT4 (Santa, TOEIC prep) in the bench format. No independent check: held-up scoring only.

Signals: right/wrong, time per question, answer changed, resources (lecture views per tag since the
student's previous answer on that tag). Raw data stays in ~/Downloads (CC BY-NC 4.0, never copied here); results hold
aggregates only, no user ids.

Run: .venv/bin/python -m experiments.mastery_bench.ednet
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import statistics
import time
import zipfile
from collections import defaultdict
from datetime import UTC, datetime
from multiprocessing import Pool
from pathlib import Path

from . import bench

OUT = Path(__file__).parent / "results"
DATA = Path.home() / "Downloads" / "MasteryData" / "ednet"
K = 1  # 1% of users; bench.run costs ~3.6 ms per answer per fold (folds run in parallel)
MIN_ANSWERS = 30  # answered questions per kept user
MIN_STREAM = 2
MIN_TAG_USERS = 50
MAX_SECONDS = 600.0


# ---------------------------------------------------------------- pure reconstruction
def parse_rows(text: str) -> list[tuple[int, str, str, str]]:
    """KT4 csv text -> (timestamp_ms, action_type, item_id, user_answer), time-ordered."""
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        try:
            rows.append((int(r["timestamp"]), r["action_type"], r["item_id"], r.get("user_answer") or ""))
        except (ValueError, KeyError, TypeError):
            continue
    rows.sort(key=lambda x: x[0])
    return rows


def reconstruct(rows, correct_answer: dict[str, str], part: dict[str, str]) -> list[tuple]:
    """Time-ordered events: ("a", submit_ms, qid, right, changed, seconds, n_options),
    ("l", ms, lecture_id) and ("x", ms, explanation_id). Bundles never submitted give nothing."""
    out: list[tuple] = []
    bundle, t_enter, resp, erased = None, 0, {}, set()
    for ts, act, item, ans in rows:
        if act == "enter" and item.startswith("b"):
            bundle, t_enter, resp, erased = item, ts, defaultdict(list), set()
        elif act == "enter" and item.startswith("l"):
            out.append(("l", ts, item))
        elif act == "enter" and item.startswith("e"):
            out.append(("x", ts, item))
        elif act == "respond" and bundle is not None:
            resp[item].append(ans)
        elif act == "erase_choice" and bundle is not None:
            erased.add(item)
        elif act == "quit" and item == bundle:
            bundle = None
        elif act == "submit" and item == bundle:
            qs = [q for q in resp if q in correct_answer]
            if qs:
                secs = min(MAX_SECONDS, max(0.0, (ts - t_enter) / 1000.0 / len(qs)))
                for q in qs:
                    out.append(("a", ts, q, resp[q][-1] == correct_answer[q], len(resp[q]) > 1 or q in erased,
                                secs, 3 if part.get(q) == "2" else 4))
            bundle = None
    return out


def build(events, q_tags: dict[str, tuple], l_tags: dict[str, tuple], e_tags: dict[str, tuple]):
    """Events -> per-answer tuples (ts, qid, tag, right, seconds, changed, resources, n_options) and the answer
    count per tag at each tag's first lecture view, plus (lecture, explanation) enter counts."""
    since: dict[str, int] = defaultdict(int)
    n_on: dict[str, int] = defaultdict(int)
    first_lec: dict[str, int] = {}
    ans, n_l, n_x = [], 0, 0
    for ev in events:
        if ev[0] == "l":
            n_l += 1
            for t in l_tags.get(ev[2], ()):
                since[t] += 1
                first_lec.setdefault(t, n_on[t])
        elif ev[0] == "x":
            n_x += 1  # an explanation is the solution of a question already answered: a review, not a resource
        else:
            _, ts, q, right, changed, secs, nopt = ev
            for t in q_tags.get(q, ()):
                ans.append((ts, q, t, right, secs, changed, since[t], nopt))
                since[t] = 0
                n_on[t] += 1
    return ans, first_lec, n_l, n_x


# ---------------------------------------------------------------- contents and parsing
def load_contents():
    z = zipfile.ZipFile(DATA / "EdNet-Contents.zip")
    qs = list(csv.DictReader(io.TextIOWrapper(z.open("contents/questions.csv"), encoding="utf-8")))
    ls = list(csv.DictReader(io.TextIOWrapper(z.open("contents/lectures.csv"), encoding="utf-8")))

    def tg(s):
        return tuple(sorted({t for t in s.split(";") if t and t != "-1"}))

    correct = {r["question_id"]: r["correct_answer"] for r in qs}
    part = {r["question_id"]: r["part"] for r in qs}
    q_tags = {r["question_id"]: tg(r["tags"]) for r in qs}
    e_acc: dict[str, set] = defaultdict(set)
    for r in qs:
        e_acc[r["explanation_id"]].update(tg(r["tags"]))
    e_tags = {e: tuple(sorted(v)) for e, v in e_acc.items()}
    l_tags = {r["lecture_id"]: tg(r["tags"]) for r in ls}
    return correct, part, q_tags, e_tags, l_tags


_G: dict = {}


def _init(contents):
    _G["c"] = contents
    _G["z"] = zipfile.ZipFile(DATA / "EdNet-KT4.zip")


def _work(name: str):
    correct, part, q_tags, e_tags, l_tags = _G["c"]
    ev = reconstruct(parse_rows(_G["z"].read(name).decode()), correct, part)
    n_q = sum(1 for e in ev if e[0] == "a")
    if n_q < MIN_ANSWERS:
        return None
    ans, first_lec, n_l, n_x = build(ev, q_tags, l_tags, e_tags)
    return name[4:-4], ans, first_lec, n_l, n_x, n_q


def _keep(uid: str) -> bool:
    return int(hashlib.sha256(uid.encode()).hexdigest(), 16) % 100 < K


def load(k: int | None = None) -> tuple[bench.Dataset, dict]:
    global K
    if k is not None:
        K = k
    contents = load_contents()
    names = [n for n in zipfile.ZipFile(DATA / "EdNet-KT4.zip").namelist() if n.endswith(".csv")]
    names = [n for n in names if _keep(n[4:-4])]
    raw = defaultdict(list)
    first_lec: dict[tuple[str, str], int] = {}
    n_l = n_x = n_users = n_q = 0
    with Pool(14, initializer=_init, initargs=(contents,)) as pool:
        for r in pool.imap_unordered(_work, names, chunksize=64):
            if r is None:
                continue
            uid, ans, fl, a, b, nq = r
            n_users += 1
            n_l += a
            n_x += b
            n_q += nq
            for t, k_ in fl.items():
                first_lec[(uid, t)] = k_
            for ts, q, t, right, secs, changed, res, nopt in ans:
                raw[(uid, t)].append((ts, q, right, secs, changed, res, nopt))
    users_by_tag = defaultdict(set)
    for (u, t), v in raw.items():
        if len(v) >= MIN_STREAM:
            users_by_tag[t].add(u)
    streams = {}
    for (u, t), v in raw.items():
        if len(v) < MIN_STREAM or len(users_by_tag[t]) < MIN_TAG_USERS:
            continue
        v.sort(key=lambda x: x[0])
        streams[(u, t)] = [bench.Ev(student=u, topic=t, item=q, at=datetime.fromtimestamp(ts / 1000, UTC),
                                    first_correct=right, seconds=secs, answer_changed=changed,
                                    resources_since_last=res, n_options=nopt)
                           for ts, q, right, secs, changed, res, nopt in v]
    evs = [e for v in streams.values() for e in v]
    users = {s for s, _ in streams}
    pct = lambda x: f"{100 * x:.1f}%"  # noqa: E731
    notes = [
        f"Subsample: users with sha256(id) % 100 < {K} and at least {MIN_ANSWERS} answered questions: "
        f"{n_users:,} users kept ({len(users):,} with a stream after filtering).",
        f"{len(evs):,} answers (one per question per tag) in {len(streams):,} streams over "
        f"{len({t for _, t in streams}):,} tags (streams of 2+ answers, tags with {MIN_TAG_USERS}+ users); median "
        f"stream length {statistics.median(len(v) for v in streams.values()):.0f}.",
        f"Answer changed (more than one respond or an erase) on {pct(sum(e.answer_changed for e in evs) / len(evs))} "
        f"of answers; resources_since_last > 0 on {pct(sum(e.resources_since_last > 0 for e in evs) / len(evs))}.",
        f"Resource views among kept users: {n_l:,} lecture enters, {n_x:,} explanation enters "
        f"({n_q:,} answered questions).",
        "English test prep (TOEIC), not STEM; no independent check, so only the held-up score applies. "
        "Time per question is bundle time split evenly over its questions (capped at 600 s); a bundle's audio "
        "and reading time is included.",
    ]
    ds = bench.Dataset("EdNet KT4 (Santa TOEIC prep)", streams, signals=("time", "resources", "answer_changed"),
                       notes=notes)
    return ds, first_lec


# ---------------------------------------------------------------- the extra table
def completed_vs_proficient(ds: bench.Dataset, first_lec: dict) -> str:
    acc = lambda xs: (f"{sum(xs) / len(xs):.3f} (n {len(xs):,})" if xs else "n/a")  # noqa: E731
    rows = {"all answers": ([], []), "first exposure to the question": ([], [])}
    for evs in ds.streams.values():
        seen = set()
        for e in evs:
            side = int(e.resources_since_last > 0)
            rows["all answers"][side].append(int(e.first_correct))
            if e.item not in seen:
                rows["first exposure to the question"][side].append(int(e.first_correct))
            seen.add(e.item)
    L = ["", "## Completed vs proficient: do resources show skill?", "",
         "Share right on a tag's answers when the student opened a lecture or explanation on that tag since their "
         "previous answer there, against none. Opening a resource is the \"completed\" side; the right/wrong "
         "column is the \"proficient\" side.", "",
         "| answers | resources_since_last = 0 | resources_since_last > 0 |", "|---|---|---|"]
    for k, (a, b) in rows.items():
        L.append(f"| {k} | {acc(a)} | {acc(b)} |")
    # after the first lecture view on a tag: next 3 answers, against no-lecture streams at the same answer count
    lec: dict[int, list] = defaultdict(list)
    ctl: dict[int, list] = defaultdict(list)
    for key, evs in ds.streams.items():
        k = first_lec.get(key)
        if k is not None and k >= 1 and len(evs) >= k + 3:
            lec[k].append(sum(e.first_correct for e in evs[k:k + 3]) / 3)
        elif k is None:
            for j in range(1, len(evs) - 2):
                ctl[j].append(sum(e.first_correct for e in evs[j:j + 3]) / 3)
    a_l, a_c, n = 0.0, 0.0, 0
    for k, v in lec.items():
        if ctl.get(k):
            a_l += sum(v)
            a_c += len(v) * statistics.fmean(ctl[k])
            n += len(v)
    L += ["", "Next 3 answers after a stream's first lecture view (at least 1 earlier answer), against streams with "
          "no lecture view on that tag at the same answer count (matched on the answer count, so it is not a "
          "clean experiment: students who watch lectures differ).", ""]
    if n:
        L += ["| streams with a lecture | after first lecture | no-lecture streams, same count |", "|---|---|---|",
              f"| {n:,} | {a_l / n:.3f} | {a_c / n:.3f} |"]
    else:
        L.append("Too few lecture views to compare.")
    return "\n".join(L) + "\n"


def main():
    t0 = time.time()
    ds, first_lec = load()
    print(f"loaded in {time.time() - t0:.0f}s", flush=True)
    res = bench.run(ds)
    md, js = bench.report(ds, res)
    md += completed_vs_proficient(ds, first_lec)
    OUT.mkdir(exist_ok=True)
    (OUT / "EDNET.md").write_text(md)
    (OUT / "ednet.json").write_text(json.dumps(js, indent=1, default=str))
    print(md)
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
