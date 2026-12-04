"""Conservative first-response audit and observational replay.

2009-10: https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data
Field glossary: https://sites.google.com/site/assistmentsdata/an-explanation-on-how-to-interpret-our-data-sets
2012-13: https://sites.google.com/site/assistmentsdata/datasets/2012-13-school-data-with-affect
The two source versions have different correctness definitions. Never mix them.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from .assist_actions import first_action
from .real_data import sha256
from .replay import split

VERSION = "real-first-replay-v1"
SOURCES = {
    "2009-10": "https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data",
    "2012-13": "https://sites.google.com/site/assistmentsdata/datasets/2012-13-school-data-with-affect",
}
GLOSSARY = "https://sites.google.com/site/assistmentsdata/an-explanation-on-how-to-interpret-our-data-sets"


def _rows(path, member):
    path = Path(path)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
            if member is None:
                if len(names) != 1:
                    raise ValueError("select exactly one CSV member")
                member = names[0]
            if member not in names:
                raise ValueError("CSV member not found")
            with archive.open(member) as binary, io.TextIOWrapper(binary, encoding="utf-8-sig", newline="") as stream:
                yield from _parse(stream, member)
    else:
        if member is not None:
            raise ValueError("member requires a ZIP archive")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            yield from _parse(stream, path.name)


def _parse(stream, member):
    reader = csv.DictReader(stream)
    if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("invalid CSV header")
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError("malformed CSV row")
        yield member, row


def _text(row, key):
    return row.get(key, "").strip()


def audit(path, dataset, member=None):
    """Read the entire member before making any event-level decisions."""
    if dataset not in SOURCES:
        raise ValueError("unsupported dataset")
    required = (
        {"order_id", "user_id", "problem_id", "skill_id", "original", "correct", "first_action"}
        if dataset == "2009-10"
        else {"problem_log_id", "user_id", "problem_id", "skill_id", "original", "correct", "actions"}
    )
    grouped = defaultdict(list)
    counts = Counter()
    audit_ids = Counter()
    selected = None
    for selected, row in _rows(path, member):  # noqa: B007 - member is recorded after the scan
        if not required.issubset(row):
            raise ValueError("missing required columns: " + ", ".join(sorted(required - row.keys())))
        counts["source_rows"] += 1
        if dataset == "2012-13":
            action = first_action(_text(row, "actions"))
            counts["action_" + (action.kind or action.status)] += 1
            if action.kind == "answer":
                counts["answer_outcome_unverified"] += 1
        event_id = _text(row, "order_id" if dataset == "2009-10" else "problem_log_id")
        if not event_id:
            counts["missing_event_id_rows"] += 1
            if dataset == "2009-10":
                grouped[""].append(row)
            continue
        if dataset == "2012-13":
            audit_ids[event_id] += 1
        else:
            grouped[event_id].append(row)
    if selected is None:
        raise ValueError("empty CSV or no data rows")
    counts["identified_events"] = len(audit_ids) if dataset == "2012-13" else len(grouped) - ("" in grouped)
    if dataset == "2012-13":
        counts["audit_only_events"] = len(audit_ids)
        counts["multirow_events"] = sum(n > 1 for n in audit_ids.values())
    events = []
    # All rows, including excluded ones, participate in repeat detection. If a
    # duplicate ID conflicts, mark each identifiable learner/item as seen at its
    # order, so a later answer cannot be treated as the first exposure.
    exposures = defaultdict(list)
    uncertain_learners = set()
    for event_id, group in grouped.items():
        if not event_id:
            if dataset == "2009-10":
                uncertain_learners.update(_text(r, "user_id") for r in group if _text(r, "user_id"))
            continue
        try:
            order = int(event_id)
            if order < 0:
                raise ValueError
        except ValueError:
            uncertain_learners.update(_text(r, "user_id") for r in group if _text(r, "user_id"))
            counts["invalid_order_events"] += 1
            continue
        for learner, item in {(_text(r, "user_id"), _text(r, "problem_id")) for r in group}:
            if learner and item:
                exposures[learner].append((order, event_id, item))
        if len(group) != 1:
            counts["duplicate_or_multiskill_events"] += 1
            continue
        row = group[0]
        learner, item, skill = (_text(row, k) for k in ("user_id", "problem_id", "skill_id"))
        if not learner or not item or not skill or "," in skill or "_" in skill:
            counts["missing_or_multiskill_identity"] += 1
        elif _text(row, "original") != "1":
            counts["non_main_or_unknown"] += 1
        elif _text(row, "first_action") != "0":
            action = _text(row, "first_action")
            counts[{"1": "hint_first", "2": "scaffold_first", "": "no_action"}.get(action, "unknown_action")] += 1
        elif _text(row, "correct") not in ("0", "1"):
            counts["nonbinary_correctness"] += 1
        elif _text(row, "correct") == "0":
            counts["ambiguous_incorrect"] += 1
        else:
            events.append((learner, item, skill, order, event_id, int(row["correct"].strip())))
    seen, repeated, ties = set(), set(), set()
    for learner, values in exposures.items():
        order_counts = Counter(order for order, _, _ in values)
        for order, eid, item in sorted(values):
            if order_counts[order] > 1:
                ties.add((learner, eid))
            if (learner, item) in seen:
                repeated.add((learner, eid))
            seen.add((learner, item))
    retained = []
    for event in events:
        learner, _, _, _, eid, _ = event
        if learner in uncertain_learners:
            counts["learner_with_unknown_order"] += 1
        elif (learner, eid) in ties:
            counts["tied_order"] += 1
        elif (learner, eid) in repeated:
            counts["repeated_item"] += 1
        else:
            retained.append(event)
    counts["eligible_events"] = len(retained)
    return retained, {
        "version": VERSION,
        "dataset": dataset,
        "dataset_url": SOURCES[dataset],
        "field_glossary_url": GLOSSARY,
        "input_filename": Path(path).name,
        "input_sha256": sha256(path),
        "csv_member": selected,
        "scope": "entire selected CSV member",
        "counts": dict(sorted(counts.items())),
    }


def replay(events):
    """Train a global prior on training learners; predict before each update."""
    training = [e for e in events if split(e[0]) == "train"]
    test = [e for e in events if split(e[0]) == "test"]
    split_counts = Counter(split(e[0]) for e in events)
    if len({e[-1] for e in events}) < 2:
        return {
            "status": "not run: fewer than two verified outcome classes",
            "split_event_counts": dict(split_counts),
            "metrics": {},
        }
    if not training or not test:
        return {"status": "insufficient train or test events", "split_event_counts": dict(split_counts), "metrics": {}}
    prior = (sum(e[-1] for e in training) + 1) / (len(training) + 2)
    histories = defaultdict(lambda: [0, 0])
    scores = defaultdict(list)
    for learner, _item, skill, _order, _eid, y in sorted(test, key=lambda e: (e[0], e[3], e[4])):
        success, n = histories[(learner, skill)]
        for name, p in [("training_base_rate", prior), ("skill_history", (2 * prior + success) / (2 + n))]:
            scores[name].append((p, y))
        histories[(learner, skill)][0] += y
        histories[(learner, skill)][1] += 1
    metrics = {}
    for name, pairs in scores.items():
        metrics[name] = {
            "n": len(pairs),
            "brier": sum((p - y) ** 2 for p, y in pairs) / len(pairs),
            "log_loss": -sum(y * math.log(p) + (1 - y) * math.log1p(-p) for p, y in pairs) / len(pairs),
        }
    return {
        "status": "exploratory",
        "split_event_counts": dict(split_counts),
        "train_learners": len({e[0] for e in training}),
        "test_learners": len({e[0] for e in test}),
        "training_smoothed_base_rate": prior,
        "metrics": metrics,
    }


def run(path, dataset, member=None):
    events, provenance = audit(path, dataset, member)
    return {
        "provenance": provenance,
        "replay": replay(events)
        if dataset == "2009-10"
        else {"status": "not run: first-answer correctness unverified", "metrics": {}},
        "split": "SHA-256 learner split, seed funda-kt-1: 60% train, 20% development, 20% test; development unused",
        "limitations": [
            (
                "Dataset identity and provenance of the supplied file ar"
                "e caller assertions; hash identifies the input bytes."
            ),
            (
                "2009-10 first-action codes use the general ASSISTments "
                "glossary; verify they apply to the selected export."
            ),
            (
                "Only single-row, single-skill, main-problem first actio"
                "ns that are attempts are scored; selection is not repre"
                "sentative."
            ),
            (
                "Zero correctness may reflect help including scaffolding"
                ", possibly after an attempt; it is excluded because fir"
                "st-answer correctness is not established."
            ),
            "Order IDs are documented chronological for 2009-10; missing IDs prevent identifying earlier exposures.",
            "2012-13 action labels are audited per source row; serialized answer correctness is not verified.",
            "Offline prediction of observed responses is not a causal policy, learning gain, or mastery comparison.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--dataset", required=True, choices=sorted(SOURCES))
    parser.add_argument("--member")
    parser.add_argument("--output", help="optional JSON output; otherwise stdout only")
    args = parser.parse_args()
    report = json.dumps(run(args.path, args.dataset, args.member), indent=2, sort_keys=True) + "\n"
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
