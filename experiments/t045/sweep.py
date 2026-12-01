"""T045 and the T046 proof arms on paired e12 runs with simulated students."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

from experiments.t020.common import GRAPH_REF
from experiments.t045.cohort import Cohort, adapt_profile, dev_path
from experiments.t045.offline import offline
from experiments.t045.watchers import (
    BANDS, FALSE_ADVANCED, FALSE_PROVEN, LEVELS, PROOF_ARMS, SETTINGS, TIMED_PROXY_MINUTES, WINDOW_DAYS,
    Crossing, ProofDWatcher, SweepWatcher, coverage, summarise,
)

FULL_SEEDS = (0, 1, 2)
DEFINITIONS = {
    "false_proven": f"First proof with post-answer hidden simulated leaf mastery strictly below {FALSE_PROVEN:.2f}.",
    "false_advanced": f"First Advanced with post-answer hidden simulated leaf mastery strictly below {FALSE_ADVANCED:.2f}.",
    "false_rate": "False first crossings divided by all first crossings for the same rule or setting. Null for zero crossings. Compare to 5% (M-27).",
    "checks_to_level": "Cumulative diagnostic quizzes on this student-seed-topic through the first crossing, including failures and repeats. Mean over topics that cross. Practice can affect proof but is excluded from this count.",
    "topics_reaching_level": "Number of student-seed-topic instances that first qualify during the run. Each counts once at each level reached. Per-seed and pooled aggregates are included.",
    "beginner": "At least the setting's number of distinct passed diagnostic quizzes, at any band.",
    "intermediate": "Arm c Proven and at least the setting's number of strong distinct quiz passes. The fixed two-pass proof bar remains active, so the one-pass and two-pass settings have the same Intermediate gate.",
    "advanced": f"Intermediate plus distinct hard passes within {WINDOW_DAYS} simulated days, using the setting's hard count. 03 requires a separate pressure pass in any band. 04e requires a pressure pass among the hard passes. The 14-day window is an experiment assumption.",
    "not_checkable_yet": "Graph-only count of topics with fewer than two distinct askable quiz items in a band. Reports all topics and each goal separately, independent of simulation.",
    "difficulty_proxy": "The graph has no raw difficulty ratings. Map e12's question-source hash difficulty linearly from 0.3–0.7 onto integer 4–16 and freeze bands on that score. The answer generator keeps e12's item-ID difficulties.",
    "pressure_proxy": f"The simulator has no timed or mixed assessment labels. A diagnostic quiz with at least {TIMED_PROXY_MINUTES} scheduled minutes stands in for a pressure pass. This cannot measure actual performance under pressure.",
    "goal_mapping": "Data analytics shares the cohort's AI journey. Cohort goals without a map in the e12 graph have empty goal targets and can still receive academic checks.",
    "undisclosed_hours": "Use the prototype StudentProfile default of eight hours per week when availability is undisclosed.",
    "proof_arms": {"b": "e12 plain CARD-09 + Elo (K 0.4, threshold 0.85)",
                   "c": "e12 CARD-09 + fast-K Elo (threshold 0.85)",
                   "d": "Prototype-2 Core.step with stock FSRS-6 and default config. The answered leaf gets its graph tests weight. Item difficulty uses the generating item's e12 difficulty on the logit scale, with the median across distinct question sources as b_ref (quiz copy preferred). Source repeats are retries for the student. Hints are zero and equal simulated actual and expected minutes are forwarded in seconds. Visible grades are dated at simulation start. Option counts are unavailable."},
}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    temp.replace(path)


def freeze(path, mode, students, seeds, weeks, provenance, manifest, arm=None):
    result = dict(status="running", population="simulated students", mode=mode, students=students,
                  seeds=seeds, weeks=weeks, provenance=provenance, manifest=manifest,
                  definitions=DEFINITIONS, bands={name: [[4, easy], [easy + 1, medium], [medium + 1, 16]]
                                                 for name, (easy, medium) in BANDS.items()},
                  settings={s.key: asdict(s) for s in SETTINGS})
    if arm == "d":
        result["definitions"] = {"false_proven": DEFINITIONS["false_proven"],
                                 "false_rate": DEFINITIONS["false_rate"],
                                 "checks_to_level": DEFINITIONS["checks_to_level"],
                                 "proof_arms": {"d": DEFINITIONS["proof_arms"]["d"]}}
        del result["settings"], result["bands"]
    write_json(path, result)
    return result


def _commit(path, ref="HEAD"):
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", ref], text=True).strip()


def configure(root, harness, graph_ref):
    root, harness = dev_path(root), dev_path(harness)
    if not (harness / "evals" / "t020_plus.py").is_file():
        raise ValueError("HARNESS_PATH needs an evals checkout with t020_plus.py")
    graph = _commit(Path.cwd(), graph_ref)
    os.environ.update(HARNESS_PATH=str(harness), E12_STUDENTS_ROOT=str(root), E12_GRAPH_REF=graph)
    return dict(graph=graph, harness=_commit(harness), cohort=_commit(root), worktree=_commit(Path.cwd()))


_cohort = None


def _init_worker(root, manifest_ids):
    global _cohort
    _cohort = Cohort(root)
    _cohort.validate(manifest_ids)


def _run_one(job, arm=None):
    with offline():
        from experiments.t020.e12_proof import run_job

        record = run_job(job, student_reader=_cohort.read, profile_adapter=adapt_profile,
                         extra_watcher=ProofDWatcher if arm == "d" else SweepWatcher, watch_proof=arm is None)
    levels, proof_d = record["watcher"]
    proof = {arm: [Crossing(v["first"][arm]["checks"], v["first"][arm]["truth"])
                   for v in record["topics"].values() if arm in v["first"]] for arm in record["arms"] if arm in ("b", "c")}
    proof["d"] = list(proof_d.values())
    return (record["seed"], proof,
            {key: {level: list(rows.values()) for level, rows in data.items()} for key, data in levels.items()},
            record["events"], record["invalid"])


def aggregate(rows, only_arm=None):
    arms = (only_arm,) if only_arm else PROOF_ARMS
    proof = {arm: summarise((crossing for row in rows for crossing in row[1][arm]), FALSE_PROVEN)
             for arm in arms}
    summary = dict(runs=len(rows), proof=proof, events=sum(row[3] for row in rows),
                   invalid_plans=sum(row[4] for row in rows))
    if only_arm:
        return summary
    thresholds = {"beginner": None, "intermediate": FALSE_PROVEN, "advanced": FALSE_ADVANCED}
    levels = {setting.key: {level: summarise((crossing for row in rows for crossing in row[2][setting.key][level]),
                                             thresholds[level]) for level in LEVELS} for setting in SETTINGS}
    return {**summary, "levels": levels}


def run(root, harness, graph_ref, out, mode, weeks=8, workers=4, arm=None):
    started = time.perf_counter()
    with offline():
        provenance = configure(root, harness, graph_ref)
        cohort = Cohort(root)
        out = dev_path(out)
        manifest = {"population": "simulated students", "ids": list(cohort.ids)}
        if mode == "coverage":
            from experiments.t020.e12_proof import make_world

            path = out / "coverage.json"
            result = freeze(path, mode, 0, [], 0, provenance, {})
            result.update(status="complete", coverage=coverage(make_world(0)[0]))
            write_json(path, result)
            return result

        smoke = mode == "smoke"
        students = cohort.select(2 if smoke else None)
        seeds = (0,) if smoke else FULL_SEEDS
        jobs = [(sid, seed, 0, "open", weeks) for seed in seeds for sid in students]
        for seed in seeds:
            cohort.validate((job[0] for job in jobs if job[1] == seed), smoke=smoke)
        manifest_path = out / "manifest.json"
        write_json(manifest_path, manifest)
        path = out / "results.json"
        result = freeze(path, mode, len(students), list(seeds), weeks, provenance,
                        {"file": manifest_path.name, "count": len(cohort.ids),
                         "sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest()}, arm)
        rows = []
        # Spawn workers before the parent offline guard exits. Worker code independently installs the guard.
        try:
            with ProcessPoolExecutor(max_workers=min(workers, len(jobs)), initializer=_init_worker,
                                     initargs=(root, cohort.ids)) as executor:
                futures = [executor.submit(_run_one, job, arm) for job in jobs]
                for future in as_completed(futures):
                    rows.append(future.result())
                    if smoke or len(rows) % 10 == 0 or len(rows) == len(jobs):
                        print(f"{len(rows)}/{len(jobs)} simulated student-seed pairs complete", flush=True)
        except BaseException as exc:
            result.update(status="failed", completed_runs=len(rows), error_type=type(exc).__name__)
            write_json(path, result)
            raise
        result.update(status="complete", elapsed_seconds=round(time.perf_counter() - started, 3),
                      pooled=aggregate(rows, arm),
                      per_seed={str(s): aggregate([r for r in rows if r[0] == s], arm) for s in seeds})
        write_json(path, result)
        print(f"{len(jobs)} simulated student-seed pairs in {result['elapsed_seconds']:.1f}s", flush=True)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("run", "smoke", "coverage"))
    parser.add_argument("--students-root", type=Path, default=os.environ.get("E12_STUDENTS_ROOT"))
    parser.add_argument("--harness-path", type=Path, default=os.environ.get("HARNESS_PATH"))
    parser.add_argument("--graph-ref", default=os.environ.get("E12_GRAPH_REF", GRAPH_REF))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--weeks", type=int, default=8)
    parser.add_argument("--procs", type=int, default=4)
    parser.add_argument("--arm", choices=("d",), help="score only the prototype-2 proof arm")
    args = parser.parse_args()
    if not args.students_root or not args.harness_path or min(args.weeks, args.procs) < 1:
        parser.error("provide the students and harness roots and positive weeks and processes")
    if args.mode == "coverage" and args.arm:
        parser.error("coverage has no proof arms")
    run(args.students_root, args.harness_path, args.graph_ref, args.out, args.mode, args.weeks, args.procs, args.arm)


if __name__ == "__main__":
    main()
