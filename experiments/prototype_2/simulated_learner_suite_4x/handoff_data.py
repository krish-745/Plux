"""Build a frozen, policy-independent dataset for calibrated-item handoff tests."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from datetime import timedelta
import gzip
import json
from multiprocessing import get_context
from pathlib import Path
from random import Random
from statistics import correlation, fmean

from experiments.prototype_2.simulated_learner_suite_4x.generator import _build_cohort, sha256_file
from experiments.prototype_2.simulated_learner_suite_4x.learner_model import (
    QuestionBank, SimulatedLearnerEnvironment, _apply_learning_step, _question_demand, _stable_seed,
    advance_decay, init_skill_states, parse_utc, reference_mastery_prob,
)

SUITE = Path(__file__).resolve().parent
SOURCE = SUITE / "release_durable_recall"
DESTINATION = SUITE / "release_handoff_v1"
SEED = 318741
SKILLS_PER_CASE = 6
CHECKPOINTS = (0, 1, 2, 3, 4, 5, 6, 8, 10, 12)
_STATE = None


def order(label, *keys):
    return _stable_seed(SEED, label, *keys)


def assign_hidden_difficulty(bank):
    """Draw continuous family and item effects without consulting authored labels."""
    original = {q["id"]: _question_demand(q, bank) for q in bank.questions}
    for q in bank.questions:
        family = Random(order("family-demand", q["family"]))
        item = Random(order("item-demand", q["id"]))
        latent = 0.72 * item.betavariate(2.0, 2.0) + 0.28 * family.random()
        q["difficulty"] = 1.0 + 9.0 * latent
    return original


def copied_states(env, states, skill):
    return states | {s: copy(states[s]) for s in env._local_scope_skills(skill, states)}


def probe(env, case, session, qid, at, states):
    result = env.present_question(case, session, "assessment", f"{session}/{qid}", qid, at, 240_000,
                                  [], [], {}, precomputed_states=states)
    first = next((event for event in result.events if event["kind"] == "submission"), None)
    return result, first


def warm_and_cold(bank):
    practice, warm, cold = defaultdict(list), defaultdict(list), defaultdict(list)
    for q in bank.questions:
        if q["split"] == "practice":
            destination = practice
        else:
            # Withhold entire holdout families from calibration where possible.
            destination = warm if order("calibration-family", q["family"]) % 3 else cold
        destination[q["skill_id"]].append(q["id"])
    return practice, warm, cold


def trace_case(task):
    case_id, skills, calibration_skills = task
    env, practice, warm, cold = _STATE
    bank = env.bank
    profile, starts, courses, seed = env.profiles_by_case[case_id]
    initial = init_skill_states(profile, bank, courses, starts, seed)
    calibrating = []
    for skill, at in calibration_skills:
        responses = {}
        for q in practice[skill] + warm[skill]:
            _, answer = probe(env, case_id, "anchor-pilot", q, at, copied_states(env, initial, skill))
            if answer is not None:
                responses[q] = int(answer["is_correct"])
        calibrating.append({"skill": skill, "responses": responses})

    traces = []
    for skill, start in skills:
        states = copied_states(env, initial, skill)
        candidates = sorted(practice[skill], key=lambda q: order("practice", case_id, q))
        targets = {
            label: sorted(items[skill], key=lambda q: order("probe", case_id, q))[:3]
            for label, items in (("warm", warm), ("cold", cold))
        }
        events, probes = [], []

        def snapshot(count, at, label):
            advance_decay(states, profile, at, skill_ids=env._local_scope_skills(skill, states))
            observations = []
            for status, items in targets.items():
                for q in items:
                    _, answer = probe(env, case_id, f"{skill}/{label}", q, at, copied_states(env, states, skill))
                    if answer is not None:
                        observations.append([q, status, int(answer["is_correct"])])
            probes.append({"label": label, "attempts": count, "at": at.isoformat(), "responses": observations})

        snapshot(0, start, "0")
        offered = 0
        last = start
        for q in candidates:
            n = len(events)
            if n == CHECKPOINTS[-1]:
                break
            day = 0 if n < 6 else 2 if n < 10 else 5
            at = max(start + timedelta(days=day, minutes=4 * n), last)
            session = f"{skill}/study-day-{day}"
            result, answer = probe(env, case_id, session, q, at, states)
            offered += 1
            last = result.closed_at + timedelta(seconds=1)
            if answer is None:
                continue
            _apply_learning_step(states, profile, bank, skill, bank.question_by_id[q], result.closed_at,
                                 is_assessment=False, outcome_correct=answer["is_correct"], hints_used=0,
                                 max_hint_kind=None, revealed_solution=False, attempts_count=1, had_submission=True)
            events.append({"question": q, "correct": int(answer["is_correct"]), "at": answer["occurred_at"],
                           "active_ms": answer["active_ms"], "session": session})
            n = len(events)
            if n in CHECKPOINTS:
                snapshot(n, last, str(n))
        snapshot(len(events), last + timedelta(days=7), "delayed")
        traces.append({"skill": skill, "start": start.isoformat(), "history": events,
                       "probes": probes, "offered": offered})
    return case_id, calibrating, traces


def read_rows(path):
    with path.open() as stream:
        return list(map(json.loads, stream))


def write_records(path, records):
    payload = "".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in records)
    path.write_bytes(gzip.compress(payload.encode(), compresslevel=6, mtime=0))
    return {"rows": len(records), "sha256": sha256_file(path)}


def main():
    global _STATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DESTINATION)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("workers must be positive")
    manifest = json.loads((SOURCE / "manifest.json").read_text())
    bank_dir = SUITE / "expanded_bank"
    for folder, checks in ((bank_dir, manifest["reference_files"]), (SOURCE, manifest["files"])):
        for name, meta in checks.items():
            if sha256_file(folder / name) != meta["sha256"]:
                raise ValueError(f"Source release hash mismatch for {name}")
    bank = QuestionBank(bank_dir, SOURCE / "skill_scopes.jsonl", durable_recall=True)
    old_demand = assign_hidden_difficulty(bank)
    new_demand = {q["id"]: _question_demand(q, bank) for q in bank.questions}
    practice, warm, cold = warm_and_cold(bank)
    split = manifest["counts"]["learners_by_split"]
    learners, profiles, cases = _build_cohort(bank, split["development"], split["evaluation"], manifest["generator_seed"])
    by_learner = {row["learner_id"]: row["split"] for row in learners}
    profile_map = {profile.learner_id: profile for profile in profiles}
    case_learner = {case.case_id: case.learner_id for case in cases}
    env = SimulatedLearnerEnvironment(bank, {
        case.case_id: (profile_map[case.learner_id], case.starts_at, case.courses, case.case_seed) for case in cases
    })
    entries = defaultdict(list)
    claimed = set()
    for row in read_rows(SOURCE / "course_entries.jsonl"):
        entries[row["case_id"]].append((row["course_id"], parse_utc(row["entered_at"])))
    assignments = []
    for case in cases:
        case_id, learner = case.case_id, case.learner_id
        possible = [(s, at) for course, at in entries[case_id] for s in bank.skills_by_course[course]
                    if len(warm[s]) >= 2 and len(cold[s]) >= 2]
        sample = sorted(possible, key=lambda row: order("skill", case_id, row[0]))[:SKILLS_PER_CASE]
        calibration = []
        if by_learner[learner] == "development":
            for course, at in entries[case_id]:
                for skill in bank.skills_by_course[course]:
                    if (learner, skill) not in claimed:
                        claimed.add((learner, skill))
                        calibration.append((skill, at))
        assignments.append((case_id, sample, calibration))
    _STATE = env, practice, warm, cold
    public = {"calibration": [], "development": [], "evaluation": []}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=get_context("fork")) as pool:
        for case, calibration, traces in pool.map(trace_case, assignments, chunksize=2):
            learner = case_learner[case]
            common = {"case": case, "learner": learner}
            public["calibration"].extend(common | row for row in calibration)
            public[by_learner[learner]].extend(common | row for row in traces)
    args.out.mkdir(parents=True, exist_ok=True)
    files = {f"{name}.jsonl.gz": write_records(args.out / f"{name}.jsonl.gz", records)
             for name, records in public.items()}
    demand_bands = defaultdict(list)
    for row in public["calibration"]:
        for q, y in row["responses"].items():
            demand_bands[min(3, int(new_demand[q] * 4))].append(y)
    details = {
        "schema": 1, "seed": SEED, "source_manifest_sha256": sha256_file(SOURCE / "manifest.json"),
        "generator_sha256": sha256_file(Path(__file__)),
        "environment_sha256": sha256_file(SUITE / "learner_model.py"),
        "checkpoints": CHECKPOINTS, "files": files, "learner_counts": split,
        "quality": {
            "authored_to_hidden_demand_pearson": correlation(old_demand.values(), new_demand.values()),
            "calibration_accuracy_by_hidden_demand_quarter": {
                str(b): {"responses": len(demand_bands[b]), "accuracy": fmean(demand_bands[b])}
                for b in sorted(demand_bands)
            },
            "evaluation_history_lengths": dict(Counter(len(row["history"]) for row in public["evaluation"])),
            "offered_evaluation_practice": sum(row["offered"] for row in public["evaluation"]),
            "evaluation_format_counts": dict(Counter(
                bank.question_by_id[e["question"]]["format"] for row in public["evaluation"] for e in row["history"]
            )),
            "evaluation_target_coverage": dict(Counter(
                status for row in public["evaluation"] for point in row["probes"] for _, status, _ in point["responses"]
            )),
        },
    }
    (args.out / "manifest.json").write_text(json.dumps(details, indent=2, sort_keys=True) + "\n")
    print(json.dumps(details["quality"], indent=2))
    print("Frozen traces:", {name: len(rows) for name, rows in public.items()})


if __name__ == "__main__":
    main()
