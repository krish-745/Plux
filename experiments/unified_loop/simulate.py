"""Run the unified loop and both original comparison arms on the frozen 4x suite."""

import argparse
import io
import json
import multiprocessing
import subprocess
import tarfile
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path
from statistics import fmean

from experiments.prototype_2.benchmark_sim.arms import IntegrationCode
from experiments.prototype_2.config import Config
from experiments.prototype_2.evidence import AnswerEvent, Hint
from experiments.prototype_2.simulated_learner_suite_4x import benchmark_4x as lab
from experiments.unified_loop.pipeline import UnifiedLoop

INTEGRATION_REF = "9deb8a30f865bcf0bab1337d9d146349522395a5"
ROOT = Path(__file__).resolve().parents[2]
ARMS = ("unified", "unified_ladder", "irt_fsrs", "integration_ladder")


def load_integration() -> IntegrationCode:
    # Pin the same APIs as the original comparison. git archive leaves the checkout and index alone.
    archive = subprocess.run(
        ["git", "archive", INTEGRATION_REF, "experiments/prototype_1_3", "app/planner"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout
    directory = tempfile.TemporaryDirectory(prefix="unified-integration-")
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        source.extractall(directory.name, filter="data")
    code = IntegrationCode(Path(directory.name))
    code.checkout = directory  # Keep the source available for lazy imports during the run.
    return code


class UnifiedEpisode(lab.Episode4x):
    def select(self, at, used, reviewed, week):
        offer = self.arm.recommend(at, (self.session_end - at).total_seconds(), excluded=used,
                                   reviewed=reviewed, reviews_left=self.weeks[week] < self.review_cap)
        if offer:
            self.arm.offer = offer
            return offer.skill_id, offer.question_id, offer.intent in {"review", "follow_up"}
        return None

    def study(self, session):
        window = self.release.windows[session["window_id"]]
        start = lab.parse_utc(session["started_at"])
        self.session_end = min(lab.parse_utc(window["closes_at"]),
                               start + timedelta(milliseconds=window["available_ms"]))
        super().study(session)


class SimulatedLoop(UnifiedLoop):
    """Convert simulator receipts to the same evidence interface used by the core loop."""

    def grade(self, skill, generated, expected):
        opportunity = generated.opportunity
        hints, answers, reveal = [], [], None
        for event in generated.events:
            at = lab.parse_utc(event["occurred_at"])
            if event["kind"] == "hint":
                hints.append(Hint(at, event["hint_kind"]))
            elif event["kind"] == "solution_reveal":
                reveal = at
            elif event["kind"] == "submission":
                answers.append(AnswerEvent(
                    event["event_id"], self.student_id, self.offer.question_id, event["is_correct"], at,
                    attempt=event["attempt_number"], time_spent_s=lab.sec(event["active_ms"]),
                    session_id=opportunity["session_id"],
                    context="onboarding" if self.offer.intent == "diagnose" else "practice",
                ))
        if opportunity["close_reason"] == "not_covered":
            answers.append(AnswerEvent(
                opportunity["opportunity_id"], self.student_id, self.offer.question_id, False, generated.closed_at,
                not_covered=True, session_id=opportunity["session_id"],
            ))
        self.record(opportunity["opportunity_id"], self.offer, generated.closed_at, answers,
                    close_reason=opportunity["close_reason"], hints=hints, revealed_at=reveal)
        return len(answers)


class TrackedEpisode:
    def __init__(self, *args):
        super().__init__(*args)
        self.seen_items = set()
        self.usage = Counter()
        self.repeat_by_skill = Counter()
        self.intents = Counter()

    def select(self, at, used, reviewed, week):
        choice = super().select(at, used, reviewed, week)
        if choice is not None:
            skill, qid, due = choice
            repeat = qid in self.seen_items
            self.repeat_by_skill[skill] += repeat
            self.usage["repeated"] += repeat
            self.usage["due_repeated"] += due and repeat
            self.usage[self.release.graph.items[qid]["band"]] += 1
            self.seen_items.add(qid)
            if isinstance(self.arm, UnifiedLoop):
                self.intents[self.arm.offer.intent] += 1
                self.usage[f"repeats_{self.arm.offer.intent}"] += repeat
                if due and self.arm.offer.intent == "review":
                    self.intents[f"scheduled_{self.arm.scheduled[skill].scheduler}"] += 1
        return choice

    def run(self):
        row = super().run()
        row["usage"] = dict(self.usage)
        row["intents"] = dict(self.intents)
        row["attempted_skills"] = len(self.presentations)
        if isinstance(self.arm, UnifiedLoop):
            row["usage"]["skills_needing_fresh_practice"] = len(self.arm.needs_fresh_practice())
        for skill, proof in row["first_proven"].items():
            proof["repeats"] = proof["presentations"] - self.first_unique[skill]
        return row

    def study(self, session):
        # Capture the first-proof question count at record time, before subsequent reviews.
        original = self.arm.grade

        def grade(skill, generated, expected):
            count = original(skill, generated, expected)
            if self.arm.proven(skill) and skill not in self.first_proven:
                self.first_unique[skill] = self.presentations[skill] - self.repeat_by_skill[skill]
            return count

        self.arm.grade = grade
        try:
            super().study(session)
        finally:
            self.arm.grade = original


class TrackedUnifiedEpisode(TrackedEpisode, UnifiedEpisode):
    pass


class TrackedBaselineEpisode(TrackedEpisode, lab.Episode4x):
    pass


class IntegrationBaseline(lab.LadderArm4x):
    def predict_skill_mastery(self, skill, at):
        # The old report returned a constant 0.5 here. Leave that incomparable metric out.
        return None


_STATE = None


def _run(task):
    name, case_id = task
    release, code, tuned, trusted = _STATE
    case = release.cases[case_id]
    config = Config.from_json(tuned["config"])
    weights, calibrated = tuple(tuned["fsrs_weights"]), tuned["calibrated_b"]
    episode = TrackedBaselineEpisode
    if name in {"unified", "unified_ladder"}:
        arm = SimulatedLoop(
            release.graph, release.expected, trusted, code, case_id, lab.parse_utc(case["starts_at"]),
            config=config, weights=weights, calibrated_b=calibrated, review="fsrs" if name == "unified" else "ladder",
        )
        episode = TrackedUnifiedEpisode
    elif name == "irt_fsrs":
        arm = lab.IrtArm4x(release.graph, case, config, weights, calibrated, tuned.get("use_topic_claims", True))
    else:
        arm = IntegrationBaseline(release.graph, case, code, release.expected)
    run = episode(release, case_id, arm, code.settings.REVIEW_CAP_PER_WEEK)
    run.first_unique = {}
    return run.run()


def summarize(rows):
    summary = lab.summarize_arm(rows)
    counters, intents, formats = Counter(), Counter(), Counter()
    for row in rows:
        counters.update(row["usage"])
        intents.update(row["intents"])
        formats.update(row["formats"])
    n = sum(formats.values())
    skills = sum(row["attempted_skills"] for row in rows)
    genuine = [p for row in rows for p in row["first_proven"].values() if p["truth"] >= lab.TRUE_BAR]
    summary["usage"] = {
        "presentations": n,
        "repeated": counters["repeated"],
        "repeat_rate": lab.ratio(counters["repeated"], n),
        "due_repeats": counters["due_repeated"],
        "attempted_case_skills": skills,
        "questions_per_attempted_skill": lab.ratio(n, skills),
        "repeats_per_attempted_skill": lab.ratio(counters["repeated"], skills),
        "repeats_per_genuine_proof": fmean(p["repeats"] for p in genuine) if genuine else None,
        "difficulty": {band: counters[band] for band in ("easy", "medium", "hard")},
        "formats": dict(formats),
        "intents": dict(intents),
    }
    if intents:
        summary["usage"]["repeats_by_intent"] = {
            intent: counters[f"repeats_{intent}"] for intent in ("diagnose", "practice", "follow_up", "review")
        }
        summary["usage"]["case_skills_needing_fresh_practice"] = counters["skills_needing_fresh_practice"]
    return summary


def main():
    global _STATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("evaluation", "development"), default="evaluation")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1 or (args.limit is not None and args.limit < 1):
        parser.error("worker and case counts must be positive")
    release = lab.Release4x()
    config_path = lab.RELEASE_DIR / "tuned_irt_config.json"
    tuned = json.loads(config_path.read_text(encoding="utf-8"))
    trusted = {q["id"] for q in release.bank.questions if q["split"] == "practice" and q["answer"] is not None}
    _STATE = release, load_integration(), tuned, trusted
    cases = [case["case_id"] for case in release.cases.values() if release.learners[case["learner_id"]] == args.split]
    cases = cases[:args.limit]
    print(f"Running {len(cases)} {args.split} cases across {len(ARMS)} arms", flush=True)

    results = {name: [] for name in ARMS}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=multiprocessing.get_context("fork")) as pool:
        for name in ARMS:
            results[name] = list(pool.map(_run, ((name, case) for case in cases), chunksize=2))
            print(f"Finished {name}", flush=True)

    paired = {
        other: {k: lab.paired_delta(results["unified"], results[other], k) for k in lab.CHECKPOINTS}
        for other in ARMS if other != "unified"
    }
    report = {
        "dataset": release.manifest["dataset_id"], "dataset_version": release.manifest["dataset_version"],
        "manifest_sha256": lab.digest(lab.RELEASE_DIR / "manifest.json"), "integration_ref": INTEGRATION_REF,
        "irt_preset": tuned["best_candidate"], "irt_config_sha256": lab.digest(config_path), "split": args.split,
        "cases": len(cases), "arms": {name: summarize(rows) for name, rows in results.items()},
        "unified_minus": paired,
    }
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
