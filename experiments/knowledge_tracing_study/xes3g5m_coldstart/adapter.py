"""Flatten the raw XES3G5M question-level sequences into one answer per row.

Input is the public dataset, already extracted; nothing here touches the network.
Output is a compressed npz with equal-length event arrays (one row per answer,
padding dropped, sorted by uid then position in the user's sequence) plus an
item table keyed by question id.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np

RAW = Path("/tmp/claude-1000/s/312203392374/scratchpad/xes_raw/XES3G5M")
OUT = Path("/tmp/claude-1000/s/312203392374/scratchpad/xes_events.npz")
TRAIN_VALID = RAW / "question_level" / "train_valid_sequences_quelevel.csv"
TEST = RAW / "question_level" / "test_quelevel.csv"
QUESTIONS = RAW / "metadata" / "questions.json"

SOURCE_TRAIN_VALID = 0
SOURCE_TEST = 1
MCQ_TYPE = "单选"  # single choice; fill-in is "填空"

csv.field_size_limit(10**9)


def _ints(text: str) -> np.ndarray:
    return np.array(text.split(","), dtype=np.int64)


def _read_file(path: Path):
    """Stream one CSV; return (event arrays, chunks per uid, odd response values)."""
    parts: dict[str, list[np.ndarray]] = {k: [] for k in ("uid", "qid", "kc", "correct", "ts")}
    chunks: Counter = Counter()
    odd: Counter = Counter()
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            uid = int(row["uid"])
            chunks[uid] += 1
            q = _ints(row["questions"])
            r = _ints(row["responses"])
            t = _ints(row["timestamps"])
            cparts = row["concepts"].split(",")
            if not (q.size == r.size == t.size == len(cparts)):
                raise ValueError(f"{path}: uid {uid} has mismatched field lengths")
            keep = np.flatnonzero((q != -1) & (r != -1))
            if keep.size == 0:
                continue
            vals = r[keep]
            odd.update(vals[(vals != 0) & (vals != 1)].tolist())
            # Multi-concept entries like "166_170": the first id is the kc.
            kc = np.array([cparts[i].split("_", 1)[0] for i in keep], dtype=np.int64)
            parts["uid"].append(np.full(keep.size, uid, dtype=np.int64))
            parts["qid"].append(q[keep])
            parts["kc"].append(kc)
            parts["correct"].append(vals)
            parts["ts"].append(t[keep])
    arrays = {
        k: (np.concatenate(v) if v else np.empty(0, dtype=np.int64)) for k, v in parts.items()
    }
    return arrays, chunks, odd


def parse_events(train_path: Path, test_path: Path):
    """Return (events, info). Train/valid rows come first, then test, in file order."""
    tv, tv_chunks, tv_odd = _read_file(Path(train_path))
    te, te_chunks, te_odd = _read_file(Path(test_path))

    n_tv = tv["uid"].size
    uid_all = np.concatenate([tv["uid"], te["uid"]])
    src_all = np.concatenate(
        [
            np.full(n_tv, SOURCE_TRAIN_VALID, dtype=np.int8),
            np.full(te["uid"].size, SOURCE_TEST, dtype=np.int8),
        ]
    )
    # Stable sort keeps file order inside each uid, so pos is the sequence index.
    order = np.argsort(uid_all, kind="stable")
    uid = uid_all[order]
    idx = np.arange(uid.size)
    starts = np.ones(uid.size, dtype=bool)
    starts[1:] = uid[1:] != uid[:-1]
    group_start = np.maximum.accumulate(np.where(starts, idx, 0))

    def col(key: str) -> np.ndarray:
        return np.concatenate([tv[key], te[key]])[order]

    events = {
        "uid": uid.astype(np.int32),
        "qid": col("qid").astype(np.int32),
        "kc": col("kc").astype(np.int32),
        "correct": col("correct").astype(np.int8),
        "ts": col("ts").astype(np.int64),
        "pos": (idx - group_start).astype(np.int32),
        "source": src_all[order],
    }
    overlap = sorted(set(tv_chunks) & set(te_chunks))
    info = {
        "chunks_train": tv_chunks,
        "chunks_test": te_chunks,
        "odd_responses": tv_odd + te_odd,
        "overlap_uids": overlap,
    }
    if overlap:
        print(f"WARNING: {len(overlap)} uid(s) appear in both sources; their test rows follow train rows")
    return events, info


def load_items(path: Path) -> dict[str, np.ndarray]:
    with open(path, encoding="utf-8") as fh:
        meta = json.load(fh)
    keys = sorted(meta, key=int)
    item_qid, item_mcq, item_nopt, item_guess = [], [], [], []
    for k in keys:
        info = meta[k] or {}
        is_mcq = info.get("type") == MCQ_TYPE
        n = len(info.get("options") or {})
        item_qid.append(int(k))
        item_mcq.append(1 if is_mcq else 0)
        item_nopt.append(n)
        item_guess.append(1.0 / n if is_mcq and n >= 2 else 0.0)
    return {
        "item_qid": np.array(item_qid, dtype=np.int32),
        "item_mcq": np.array(item_mcq, dtype=np.int8),
        "item_noptions": np.array(item_nopt, dtype=np.int16),
        "item_guess": np.array(item_guess, dtype=np.float32),
    }


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _summary(events, info, items, out: Path) -> None:
    src = events["source"]
    uid = events["uid"]
    qid = events["qid"]
    kc = events["kc"]
    correct = events["correct"]
    print(f"rows: {uid.size}")
    for s, name in ((SOURCE_TRAIN_VALID, "train_valid"), (SOURCE_TEST, "test")):
        m = src == s
        print(
            f"source {s} ({name}): rows={int(m.sum())} users={int(np.unique(uid[m]).size)} "
            f"mean_correct={float(correct[m].mean()) if m.any() else float('nan'):.4f}"
        )
    print(f"distinct qids: {int(np.unique(qid).size)}")
    print(f"distinct kcs: {int(np.unique(kc).size)}")

    loc = np.searchsorted(items["item_qid"], qid)
    loc = np.clip(loc, 0, items["item_qid"].size - 1)
    known = items["item_qid"][loc] == qid
    mcq = known & (items["item_mcq"][loc] == 1)
    print(f"MCQ share of answers: {float(mcq.mean()):.4f} (unknown qid rows: {int((~known).sum())})")
    missing = np.setdiff1d(np.unique(qid), items["item_qid"])
    print(f"qids in events missing from questions.json: {missing.size}")
    print(f"overlap uids (both sources): {len(info['overlap_uids'])}")
    print(f"chunks per user train_valid: {dict(sorted(Counter(info['chunks_train'].values()).items()))}")
    print(f"chunks per user test: {dict(sorted(Counter(info['chunks_test'].values()).items()))}")
    odd = info["odd_responses"]
    print(f"responses other than 0/1 (after padding drop): {dict(odd) if odd else 'none'}")
    print(f"OUT: {out}")
    print(f"sha256: {_sha256(out)}")


def main() -> None:
    events, info = parse_events(TRAIN_VALID, TEST)
    items = load_items(QUESTIONS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, **events, **items)
    _summary(events, info, items, OUT)


if __name__ == "__main__":
    main()
