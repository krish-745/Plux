"""Run the unified loop and both original comparison arms on the frozen 4x suite."""

import argparse
import io
import json
import multiprocessing
import subprocess
import tarfile
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import timedelta
from pathlib import Path
from statistics import fmean, median

from experiments.prototype_2.benchmark_sim.arms import IntegrationCode
from experiments.prototype_2.config import Config
from experiments.prototype_2.evidence import AnswerEvent, Hint
from experiments.prototype_2.simulated_learner_suite_4x import benchmark_4x as lab
from experiments.prototype_2.simulated_learner_suite_4x.generator import _fresh_lesson_check
from experiments.unified_loop.pipeline import FAST_ELO_DIFFICULTY_WEIGHT, FAST_ELO_STRONG_DIFFICULTY, Offer, UnifiedLoop

INTEGRATION_REF = "9deb8a30f865bcf0bab1337d9d146349522395a5"
ROOT = Path(__file__).resolve().parents[2]
ARMS = ("unified", "unified_ladder", "irt_fsrs", "integration_ladder")
SCOPED_RELEASE = lab.SUITE_DIR / "release_scope_lessons"
DURABLE_RECALL_RELEASE = lab.SUITE_DIR / "release_durable_recall"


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
        self.first_unique = {}
        self.practice_usage = Counter()
        self.missed_items = {}
        self.instructed = set()
        self.lesson_sessions = set()
        self.first_ready = {}

    def lesson_offer(self, session, at, remaining_ms):
        sid = session["session_id"]
        if not self.release.bank.learning_outcomes or sid in self.lesson_sessions or remaining_ms < 65_000:
            return None
        for skill, misses in self.missed_items.items():
            if skill in self.instructed or len(misses) < 2:
                continue
            triggers = dict(list(misses.items())[-2:])
            question = _fresh_lesson_check(
                self.release.bank, self.release.practice_by_band, skill, triggers,
                self.seen_items | getattr(self.arm, "practice_exclusions", set()), self.practice_usage,
            )
            if question is None:
                continue
            lesson = self.release.env.present_lesson(
                self.case_id, sid, f"{sid}_worked_example", skill, at, remaining_ms - 45_000, self.states,
                source_opportunity_ids=tuple(triggers.values()),
            )
            if lesson is None:
                continue
            self.instructed.add(skill)
            self.lesson_sessions.add(sid)
            self.counts["lessons"] += 1
            self.counts["lesson_ms"] += lesson["active_ms"]
            self.study_ms[skill] += lesson["active_ms"]
            start_check = lab.parse_utc(lesson["closed_at"]) + timedelta(seconds=1)
            qid = question["id"]
            if isinstance(self.arm, UnifiedLoop):
                chance = self.arm.predict_prob(question, start_check)
                self.arm.offer = Offer(skill, qid, "lesson_check", start_check, self.release.expected[qid], chance)
            return (skill, qid, False), start_check, lesson["lesson_id"]
        return None

    def study_offer(self, session, at, remaining_ms, used, reviewed, week):
        lesson = self.lesson_offer(session, at, remaining_ms)
        choice, at, lesson_id = lesson or super().study_offer(session, at, remaining_ms, used, reviewed, week)
        if choice is not None:
            skill, qid, due = choice
            repeat = qid in self.seen_items
            self.repeat_by_skill[skill] += repeat
            self.usage["repeated"] += repeat
            self.usage["due_repeated"] += due and repeat
            self.usage[self.release.graph.items[qid]["band"]] += 1
            self.practice_usage[qid] += 1
            self.seen_items.add(qid)
            if isinstance(self.arm, UnifiedLoop):
                self.intents[self.arm.offer.intent] += 1
                self.usage[f"repeats_{self.arm.offer.intent}"] += repeat
                if due and self.arm.offer.intent == "review":
                    self.intents[f"scheduled_{self.arm.scheduled[skill].scheduler}"] += 1
        return choice, at, lesson_id

    def after_study_answer(self, skill, generated):
        if self.arm.proven(skill) and skill not in self.first_proven:
            self.first_unique[skill] = self.presentations[skill] - self.repeat_by_skill[skill]
        if not self.release.bank.learning_outcomes:
            return
        reference = lab.reference_mastery_prob(self.states, self.profile, self.release.bank, skill)
        self.before_study_answer(skill, reference)
        first = next((event for event in generated.events if event["kind"] == "submission"), None)
        if "lesson_id" in generated.opportunity:
            self.counts["lesson_checks_submitted"] += first is not None
            self.counts["lesson_checks_correct"] += bool(first and first["is_correct"])
        if first is None:
            return
        misses = self.missed_items.setdefault(skill, {})
        if not first["is_correct"]:
            qid = generated.opportunity["question_id"]
            misses.pop(qid, None)
            misses[qid] = generated.opportunity["opportunity_id"]
        elif first["event_index"] == 1:
            misses.clear()

    def before_study_answer(self, skill, reference):
        if self.release.bank.learning_outcomes and reference >= lab.TRUE_BAR:
            self.first_ready.setdefault(skill, self.presentations[skill])

    def run(self):
        row = super().run()
        row["usage"] = dict(self.usage)
        row["intents"] = dict(self.intents)
        row["attempted_skills"] = len(self.presentations)
        if self.release.bank.learning_outcomes:
            scope = self.release.bank.learning_outcomes
            activity = defaultdict(Counter)
            for skill, count in self.presentations.items():
                activity[len(scope[skill])].update(
                    attempted_skills=1, presentations=count, repeated=self.repeat_by_skill[skill],
                    lessons=int(skill in self.instructed),
                )
            for skill, proof in row["first_proven"].items():
                proof["scope_outcomes"] = len(scope[skill])
                if proof["truth"] >= lab.TRUE_BAR:
                    proof["presentations_to_reference"] = self.first_ready[skill]
            row["first_ready"] = [(len(scope[skill]), count) for skill, count in self.first_ready.items()]
            row["scope_activity"] = dict(activity)
        if isinstance(self.arm, UnifiedLoop):
            row["usage"]["skills_needing_fresh_practice"] = len(self.arm.needs_fresh_practice())
        for skill, proof in row["first_proven"].items():
            proof["repeats"] = proof["presentations"] - self.first_unique[skill]
        return row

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
    fast_proof = name == "unified_fast_proof"
    code.settings.use("d019" if fast_proof else "d017")
    case = release.cases[case_id]
    config = Config.from_json(tuned["config"])
    weights, calibrated = tuple(tuned["fsrs_weights"]), tuned["calibrated_b"]
    episode = TrackedBaselineEpisode
    if name in {"unified", "unified_ladder", "unified_fast_proof"}:
        arm = SimulatedLoop(
            release.graph, release.expected, trusted, code, case_id, lab.parse_utc(case["starts_at"]),
            config=config, weights=weights, calibrated_b=calibrated,
            review="ladder" if name == "unified_ladder" else "fsrs",
        )
        episode = TrackedUnifiedEpisode
    elif name == "irt_fsrs":
        arm = lab.IrtArm4x(release.graph, case, config, weights, calibrated, tuned.get("use_topic_claims", True))
    else:
        arm = IntegrationBaseline(release.graph, case, code, release.expected)
    run = episode(release, case_id, arm, code.settings.REVIEW_CAP_PER_WEEK)
    return run.run()


def summarize(rows):
    summary = lab.summarize_arm(rows)
    counters, intents, formats, events = Counter(), Counter(), Counter(), Counter()
    for row in rows:
        counters.update(row["usage"])
        intents.update(row["intents"])
        formats.update(row["formats"])
        events.update(row["counts"])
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
    if any("scope_activity" in row for row in rows):
        summary["usage"].update(submissions=events["submissions"], retries=events["retries"])
        summary["lessons"] = {key: events[key] for key in (
            "lessons", "lesson_ms", "lesson_checks_submitted", "lesson_checks_correct",
        )}
        summary["proofs"]["median_presentations_per_genuine"] = median(
            p["presentations"] for p in genuine
        ) if genuine else None
        summary["scope"] = {}
        for outcomes in (1, 2, 3):
            activity = Counter()
            for row in rows:
                activity.update(row["scope_activity"].get(outcomes, {}))
            proofs = [p for row in rows for p in row["first_proven"].values() if p["scope_outcomes"] == outcomes]
            genuine_here = [p for p in proofs if p["truth"] >= lab.TRUE_BAR]
            false = len(proofs) - len(genuine_here)
            reached = [n for row in rows for scope, n in row["first_ready"] if scope == outcomes]
            learned = [n for n in reached if n > 0]
            badge_wait = [p["presentations"] - p["presentations_to_reference"] for p in genuine_here]
            summary["scope"][str(outcomes)] = {
                **activity, "genuine_proofs": len(genuine_here), "false_proofs": false,
                "false_proof_rate": lab.ratio(false, len(proofs)),
                "questions_per_genuine_proof": fmean(p["presentations"] for p in genuine_here)
                if genuine_here else None,
                "reached_reference_mastery": len(reached),
                "newly_reached_reference_mastery": len(learned),
                "median_questions_to_new_reference_mastery": median(learned) if learned else None,
                "median_extra_questions_to_genuine_badge": median(badge_wait) if badge_wait else None,
            }
    return summary


def main():
    global _STATE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("evaluation", "development"), default="evaluation")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=8)
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--scope-lessons", action="store_true", help="Use the original scope-and-lessons release")
    variant.add_argument("--durable-recall", action="store_true", help="Use the corrected scope-and-lessons release")
    parser.add_argument("--compare-fast-proof", action="store_true", help="Include the opt-in unified D019 proof arm")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1 or (args.limit is not None and args.limit < 1):
        parser.error("worker and case counts must be positive")
    if args.compare_fast_proof and not args.durable_recall:
        parser.error("--compare-fast-proof needs --durable-recall")
    release_dir = DURABLE_RECALL_RELEASE if args.durable_recall else (
        SCOPED_RELEASE if args.scope_lessons else lab.RELEASE_DIR
    )
    release = lab.Release4x(release_dir, timeline_dir=lab.RELEASE_DIR)
    arms = ("irt_fsrs", "integration_ladder", "unified") if release.bank.learning_outcomes else ARMS
    if args.compare_fast_proof:
        arms = (*arms, "unified_fast_proof")
    release.practice_by_band = defaultdict(list)
    for question in release.bank.questions:
        if question["split"] == "practice":
            release.practice_by_band[question["skill_id"], question["band"]].append(question)
    config_path = lab.RELEASE_DIR / "tuned_irt_config.json"
    tuned = json.loads(config_path.read_text(encoding="utf-8"))
    trusted = {q["id"] for q in release.bank.questions if q["split"] == "practice" and q["answer"] is not None}
    _STATE = release, load_integration(), tuned, trusted
    cases = [case["case_id"] for case in release.cases.values() if release.learners[case["learner_id"]] == args.split]
    cases = cases[:args.limit]
    print(f"Running {len(cases)} {args.split} cases across {len(arms)} arms", flush=True)

    results = {name: [] for name in arms}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=multiprocessing.get_context("fork")) as pool:
        for name in arms:
            results[name] = list(pool.map(_run, ((name, case) for case in cases), chunksize=2))
            print(f"Finished {name}", flush=True)

    paired = {
        other: {k: lab.paired_delta(results["unified"], results[other], k) for k in lab.CHECKPOINTS}
        for other in arms if other != "unified"
    }
    report = {
        "dataset": release.manifest["dataset_id"], "dataset_version": release.manifest["dataset_version"],
        "manifest_sha256": lab.digest(release_dir / "manifest.json"), "integration_ref": INTEGRATION_REF,
        "irt_preset": tuned["best_candidate"], "irt_config_sha256": lab.digest(config_path), "split": args.split,
        "cases": len(cases), "arms": {name: summarize(rows) for name, rows in results.items()},
        "unified_minus": paired,
    }
    if args.compare_fast_proof:
        report["fast_proof"] = {
            "preset": "d019",
            "authored_difficulty_weight": FAST_ELO_DIFFICULTY_WEIGHT,
            "strong_evidence_min_difficulty": FAST_ELO_STRONG_DIFFICULTY,
            "heldout_minus_unified": {
                k: lab.paired_delta(results["unified_fast_proof"], results["unified"], k) for k in lab.CHECKPOINTS
            },
        }
    if release.bank.learning_outcomes:
        report["timeline_manifest_sha256"] = lab.digest(lab.RELEASE_DIR / "manifest.json")
        report["lesson_policy"] = {
            "trigger": "First submissions missed on two distinct questions since last unaided first-attempt pass",
            "frequency": "At most one lesson per session and one per skill per case",
            "check": "Fresh practice question from a different family; one unaided submission",
            "time": "Charged to the common study window and to elapsed study effort for that skill",
        }
        report["reference_milestone"] = (
            "First sampled 80% unaided canonical numeric success before/after a practice presentation; "
            "zero means reached before the first question shown on that skill."
        )
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
