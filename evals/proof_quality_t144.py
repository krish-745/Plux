"""Offline shadow gates and paired development reporting for the T144 protocol."""
from __future__ import annotations

import hashlib
import json
import math
import platform
import random
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SIMULATORS = ("sim1", "sim1b")
TRUE_MASTERY_BAR = 0.80
FALSE_PROVEN_LIMIT = 0.05
FP8_FALSE_PROVEN_LIMIT = 0.01
RETENTION_FLOOR = 0.90  # PROPOSED, pending product lead ratification.
DEVELOPMENT_SIZE = 132
SEEDS = (0, 1, 2)
WEEKS = 8
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 144

REFERENCE = "d019"
HALF_REPEAT_ARM = "half_repeat_weight"
THREE_DISTINCT = "three_distinct"
SPACED_DISTINCT = "spaced_distinct"
CONFIDENT_ELO = "confident_elo"
ORIGINAL_ARMS = (REFERENCE, HALF_REPEAT_ARM, THREE_DISTINCT, SPACED_DISTINCT)
ARMS = (*ORIGINAL_ARMS, CONFIDENT_ELO)
NOT_BUILT = "NOT_BUILT"
CONFIDENT_SETTINGS = {
    "CONF_Z": 1.28,
    "CONF_BAR": 0.75,
    "CONF_PRIOR_VAR": 2.0,
    "CONF_DRIFT_PER_DAY": 0.01,
}
ARM_MODES = {
    REFERENCE: "reference",
    HALF_REPEAT_ARM: "shadow",
    THREE_DISTINCT: "shadow",
    SPACED_DISTINCT: "shadow",
    CONFIDENT_ELO: "shadow",
    "fresh_proof_pool": "needs own plan replay",
}


def _canonical_bytes(value):
    # Same canonical JSON convention as the T142 learner replay receipts.
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def _sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def visible_fixture_bytes(path):
    if ".heldout" in path.parts or path.resolve() != path.absolute():
        raise ValueError("T144 visible fixtures must reside in their listed development directory.")
    return path.read_bytes()


def visible_fixtures(profiles):
    hashes = {sid: _sha256(visible_fixture_bytes(path)) for sid, path in profiles.items()}
    return hashes, _sha256(_canonical_bytes(hashes))


def _manifest_path(revision):
    if not isinstance(revision, str) or not re.fullmatch(r"v[1-9][0-9]*", revision):
        raise ValueError("Invalid T144 bank revision.")
    return ROOT / "kg" / "releases" / f"bank_{revision}.json"


def loaded_bank(expected_revision):
    """Bind PostgreSQL's recorded release to the exact packaged manifest bytes."""
    from prototype.api import db

    with db.cursor() as cursor:
        row = cursor.execute(
            "SELECT version, sha, manifest FROM bank_releases ORDER BY version DESC LIMIT 1"
        ).fetchone()
    if not row:
        raise ValueError("T144 has no loaded bank manifest recorded in PostgreSQL.")
    revision = f"v{row['version']}"
    if revision != expected_revision:
        raise ValueError(f"T144 loaded bank revision {revision} does not match {expected_revision}.")
    path = _manifest_path(revision)
    if not path.is_file():
        raise ValueError(f"T144 cannot verify the loaded bank manifest for {revision}.")
    payload = path.read_bytes()
    packaged = json.loads(payload)
    if (packaged.get("version") != f"bank {revision}" or row["manifest"] != packaged
            or row["sha"] != packaged.get("bank_sha")):
        raise ValueError(f"T144 loaded bank manifest differs from the packaged release for {revision}.")
    return {"bank_revision": revision, "bank_manifest_sha256": _sha256(payload)}


def _git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, stderr=subprocess.PIPE).strip()


def runtime_provenance():
    return {
        "runtime_revision": _git("rev-parse", "HEAD"),
        "runtime_dirty": bool(_git("status", "--porcelain", "--untracked-files=normal")),
        "python_version": platform.python_version(),
    }


def _digest(value, length):
    return isinstance(value, str) and bool(re.fullmatch(f"[0-9a-f]{{{length}}}", value)) and value != "0" * length


def _validate_provenance(rows, roster_sha):
    fields = ("bank_revision", "bank_manifest_sha256", "runtime_revision", "runtime_dirty",
              "python_version", "visible_roster_sha256")
    receipt = {key: rows[0].get(key) for key in fields}
    if any(row.get(key) != value for row in rows for key, value in receipt.items()):
        raise ValueError("T144 shards disagree on bank, visible roster or runtime provenance.")
    revision, digest = receipt["bank_revision"], receipt["bank_manifest_sha256"]
    manifest = _manifest_path(revision)
    if not _digest(digest, 64) or not manifest.is_file() or digest != _sha256(manifest.read_bytes()):
        raise ValueError("T144 bank manifest digest does not match the packaged manifest.")
    commit = receipt["runtime_revision"]
    if not _digest(commit, 40) or any(type(row.get("runtime_dirty")) is not bool for row in rows):
        raise ValueError("Invalid T144 runtime revision or dirty flag.")
    try:
        object_type = _git("cat-file", "-t", commit)
    except subprocess.CalledProcessError:
        object_type = None
    if object_type != "commit" or not re.fullmatch(r"\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?",
                                                    str(receipt["python_version"])):
        raise ValueError("Unknown T144 runtime commit or invalid Python version.")
    if receipt["visible_roster_sha256"] != roster_sha:
        raise ValueError("T144 visible roster hash does not match the development fixtures.")
    return receipt


class FirstProof(NamedTuple):
    mastery: float | None
    checks: int


class ConfidentProofs:
    """Run the lab transition on separate topic states using the frozen answers."""

    def __init__(self, store):
        from experiments.prototype_1_3 import kt_engine, settings
        from experiments.prototype_1_3.schemas import SkillKTState

        self.store = store
        self.states = {}
        self.kt = kt_engine
        self.settings = settings
        preset = settings.PRESETS.get("confident", {})
        self.available = (
            preset.get("proof_rule") == CONFIDENT_ELO
            and callable(getattr(kt_engine, "confident_update", None))
            and callable(getattr(kt_engine, "confident_low", None))
            and "elo_var" in SkillKTState.model_fields
            and all(hasattr(settings, constant) for constant in CONFIDENT_SETTINGS)
        )
        self.first = {} if self.available else None

    def record(self, event, truth, checks):
        topic = event.node_id
        if self.first is None or topic in self.first:
            return
        with patch.multiple(self.settings, ACTIVE=self.settings.PRESETS["confident"].copy(),
                            **CONFIDENT_SETTINGS):
            previous = self.states.get(topic)
            if previous is None:
                previous = self.kt.init_skill(topic, self.store.calib)
                previous.elo_var = CONFIDENT_SETTINGS["CONF_PRIOR_VAR"]
            current = self.store._apply(previous, event, self.store.calib)
        self.states[topic] = current
        if current.proficiency_demonstrated:
            self.first[topic] = FirstProof(truth, checks)


class ShadowGates:
    """Gate declarations on the persisted answer and current D019 state only."""

    def __init__(self):
        self.first = {arm: {} for arm in (THREE_DISTINCT, SPACED_DISTINCT)}
        self.passes = defaultdict(dict)

    def record(self, event, current, truth, checks):
        if not (event.proof and event.proof.eligible and event.attempts == 1 and event.raw_score == 100):
            return
        topic, question, day = event.node_id, event.proof.question_id, event.timestamp_days
        earliest = self.passes[topic]
        earliest.setdefault(question, day)
        if not current.proficiency_demonstrated:
            return
        if len(earliest) >= 3:
            self.first[THREE_DISTINCT].setdefault(topic, FirstProof(truth, checks))
        if any(other != question and day - first_day >= 2 for other, first_day in earliest.items()):
            self.first[SPACED_DISTINCT].setdefault(topic, FirstProof(truth, checks))


def _classification(mastery):
    if mastery is None or not math.isfinite(mastery) or not 0 <= mastery <= 1:
        return "unscored"
    return "genuine" if mastery >= TRUE_MASTERY_BAR else "false"


def score_first_proofs(attempted, eligible, first_by_arm):
    """Keep proof identity paired within each replay when computing retention."""
    genuine_by_arm = {}
    scored = {}
    for arm in ARMS:
        first = first_by_arm[arm]
        if arm == CONFIDENT_ELO and first is None:
            scored[arm] = {"status": NOT_BUILT}
            continue
        genuine, false, unscored, checks = set(), 0, 0, 0
        for topic, (mastery, submitted_checks) in first.items():
            classification = _classification(mastery)
            if classification == "unscored":
                unscored += 1
                continue
            checks += submitted_checks
            if classification == "genuine":
                genuine.add(topic)
            else:
                false += 1
        genuine_by_arm[arm] = genuine
        scored[arm] = {
            "attempted_topics": len(attempted),
            "eligible_topics": len(eligible),
            "abstentions": len(attempted - first.keys()),
            "proofs": len(genuine) + false,
            "false_proofs": false,
            "genuine_proofs": len(genuine),
            "unscored_proofs": unscored,
            "checks_on_proven_topics": checks,
        }
    for arm in genuine_by_arm:
        scored[arm]["retained_genuine_proofs"] = len(genuine_by_arm[REFERENCE] & genuine_by_arm[arm])
        scored[arm]["baseline_genuine_proofs"] = len(genuine_by_arm[REFERENCE])
    return scored


METRICS = {
    "false_proven_rate": ("false_proofs", "proofs"),
    "genuine_retention": ("retained_genuine_proofs", "baseline_genuine_proofs"),
    "abstention_rate": ("abstentions", "attempted_topics"),
    "eligible_topic_rate": ("eligible_topics", "attempted_topics"),
    "checks_per_proof": ("checks_on_proven_topics", "proofs"),
}
COUNT_FIELDS = {"genuine_proofs", "unscored_proofs"} | {key for pair in METRICS.values() for key in pair}
BOOTSTRAP_METRICS = ("false_proven_rate", "genuine_retention")


def _ratio(counts, metric):
    numerator, denominator = (counts[key] for key in METRICS[metric])
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": numerator / denominator if denominator else None,
    }


def _intervals(by_student):
    """Draw one shared student sample per iteration for every arm and metric."""
    students = sorted(by_student)
    series = {}
    for arm in ARMS:
        for metric in BOOTSTRAP_METRICS:
            num, den = METRICS[metric]
            series[arm, metric] = [(by_student[sid][arm][num], by_student[sid][arm][den]) for sid in students]
    estimates = {key: [] for key in series}
    rng = random.Random(BOOTSTRAP_SEED)
    indices = range(len(students))
    for _ in range(BOOTSTRAP_DRAWS):
        sampled = rng.choices(indices, k=len(students))
        for key, values in series.items():
            numerator = sum(values[i][0] for i in sampled)
            denominator = sum(values[i][1] for i in sampled)
            if denominator:
                estimates[key].append(numerator / denominator)
    intervals = {}
    for key, values in estimates.items():
        values.sort()
        intervals[key] = {
            "lower": values[math.floor(0.025 * (len(values) - 1))] if values else None,
            "upper": values[math.ceil(0.975 * (len(values) - 1))] if values else None,
            "estimable_draws": len(values),
        }
    return intervals


def _metrics(rows):
    by_student = defaultdict(lambda: {arm: Counter() for arm in ARMS})
    verified = {arm: Counter() for arm in ARMS}
    confident_replays = 0
    pool = dict(expected_items=0, submitted_items=0, replays_with_missing_evidence=0, replays_with_empty_pool=0)
    for row in rows:
        if "blocked" in row:
            pool["replays_with_missing_evidence"] += 1
            continue
        expected, submitted = row["expected_pool_items"], row["submitted_pool_items"]
        pool["expected_items"] += expected
        pool["submitted_items"] += submitted
        pool["replays_with_missing_evidence"] += expected != submitted
        pool["replays_with_empty_pool"] += expected == submitted == 0
        for arm, counts in row["arms"].items():
            if counts == {"status": NOT_BUILT}:
                continue
            confident_replays += arm == CONFIDENT_ELO
            by_student[row["student"]][arm].update(counts)
            if expected == submitted:
                verified[arm].update({key: counts[key] for key in METRICS["abstention_rate"]})
    intervals = _intervals(by_student)
    arm_metrics = {}
    for arm in ARMS:
        counts = Counter(dict.fromkeys(COUNT_FIELDS, 0))
        for scores in by_student.values():
            counts.update(scores[arm])
        ratios = {name: _ratio(counts, name) for name in METRICS}
        ratios["abstention_rate"] = _ratio(verified[arm], "abstention_rate")
        for metric in BOOTSTRAP_METRICS:
            ratios[metric]["ci95"] = intervals[arm, metric]
        arm_metrics[arm] = {"counts": dict(counts), "verified_abstentions": verified[arm]["abstentions"], **ratios}
    return {
        "arms": arm_metrics,
        "confident_elo_scored_replays": confident_replays,
        "replays": len(rows),
        "pool": pool,
        "blocked": sum("blocked" in row for row in rows),
        "rejected_plans": sum(row.get("invalid_plans", 0) for row in rows),
        "final_plans_with_verifier_findings": sum(bool(row.get("final_verifier_violations")) for row in rows),
    }


def _candidate_status(arm, groups, complete, false_proven_limit=FALSE_PROVEN_LIMIT):
    if not complete:
        return "INCOMPLETE"
    scores = [group["arms"][arm] for group in groups]
    if any(score["false_proven_rate"]["value"] is None or score["genuine_retention"]["value"] is None
           for score in scores):
        return "INCOMPLETE"
    if any(score["false_proven_rate"]["value"] > false_proven_limit
           or score["genuine_retention"]["value"] < RETENTION_FLOOR for score in scores):
        return "FAIL"
    return "PASS"


def _valid_counts(counts, baseline):
    return (
        COUNT_FIELDS <= counts.keys()
        and all(type(counts[key]) is int and counts[key] >= 0 for key in COUNT_FIELDS)
        and counts["false_proofs"] + counts["genuine_proofs"] == counts["proofs"]
        and counts["proofs"] + counts["unscored_proofs"] + counts["abstentions"] == counts["attempted_topics"]
        and counts["eligible_topics"] <= counts["attempted_topics"]
        and counts["baseline_genuine_proofs"] == baseline
        and counts["retained_genuine_proofs"] <= min(baseline, counts["genuine_proofs"])
    )


def _cell_has_evidence(cell, arms):
    return all(
        scores["counts"]["attempted_topics"] > 0
        and all(scores[metric]["denominator"] > 0 for metric in BOOTSTRAP_METRICS)
        for scores in (cell["arms"][arm] for arm in arms)
    )


def comparison_bundle(rows, profiles):
    """Validate shard inputs and compare a single fixed-trace development protocol."""
    if not rows or {row.get("protocol") for row in rows} != {"T144"}:
        raise ValueError("Expected nonempty T144 replay rows.")
    weeks = {row["weeks"] for row in rows}
    if len(weeks) != 1:
        raise ValueError("T144 needs one replay horizon.")
    fixture_hashes, roster_sha = visible_fixtures(profiles)
    provenance = _validate_provenance(rows, roster_sha)
    seen = set()
    groups = defaultdict(list)
    pool_hashes = []
    profile_ids = profiles.keys()
    for row in sorted(rows, key=lambda r: (r["simulator"], r["seed"], r["student"])):
        simulator, seed, student = identity = row["simulator"], row["seed"], row["student"]
        if simulator not in SIMULATORS or student not in profile_ids or identity in seen:
            raise ValueError(f"Unexpected or duplicate T144 replay: {identity}")
        if row.get("visible_fixture_sha256") != fixture_hashes[student]:
            raise ValueError(f"T144 visible fixture digest differs: {identity}")
        sidecar_sha = row.get("trace_sidecar_sha256")
        sidecar_name = row.get("trace_sidecar_file")
        if ("trace_sidecar_sha256" in row or "trace_sidecar_file" in row) and (
            not _digest(sidecar_sha, 64) or not isinstance(sidecar_name, str)
            or not re.fullmatch(r"[0-9a-f]{64}\.jsonl\.gz", sidecar_name)
        ):
            raise ValueError(f"Invalid T144 trace sidecar receipt: {identity}")
        if "blocked" not in row:
            scores = row["arms"]
            if (not set(ORIGINAL_ARMS) <= scores.keys() <= set(ARMS)
                    or not COUNT_FIELDS <= scores[REFERENCE].keys()):
                raise ValueError(f"Incomplete T144 arm scores: {identity}")
            baseline = scores[REFERENCE]["genuine_proofs"]
            available = {
                arm: counts for arm, counts in scores.items()
                if arm != CONFIDENT_ELO or counts != {"status": NOT_BUILT}
            }
            if not all(_valid_counts(counts, baseline) for counts in available.values()):
                raise ValueError(f"Inconsistent T144 arm counts: {identity}")
            expected, submitted = row.get("expected_pool_items"), row.get("submitted_pool_items")
            if (type(expected) is not int or type(submitted) is not int or min(expected, submitted) < 0
                    or any(score["attempted_topics"] != scores[REFERENCE]["attempted_topics"]
                           or score["attempted_topics"] > submitted for score in available.values())):
                raise ValueError(f"Invalid T144 proof-pool counts: {identity}")
            if type(row["invalid_plans"]) is not int or row["invalid_plans"] < 0:
                raise ValueError(f"Invalid T144 rejected-plan count: {identity}")
            if not isinstance(row["final_verifier_violations"], list):
                raise ValueError(f"Missing T144 plan verification: {identity}")
            if not _digest(row.get("trace_sha256"), 64):
                raise ValueError(f"Invalid T144 trace hash: {identity}")
            trace_receipt = {"simulator": simulator, "seed": seed, "student": student,
                             "trace_sha256": row["trace_sha256"]}
            if sidecar_name is not None:
                trace_receipt.update(trace_sidecar_sha256=sidecar_sha, trace_sidecar_file=sidecar_name)
            pool_hashes.append(trace_receipt)
        seen.add(identity)
        groups[simulator, seed].append(row)
    required_cells = {(sim, seed) for sim in SIMULATORS for seed in SEEDS}
    full_grid = (
        weeks == {WEEKS} and len(profile_ids) == DEVELOPMENT_SIZE
        and seen == {(sim, seed, sid) for sim, seed in required_cells for sid in profile_ids}
    )
    overall = _metrics(rows)
    by_simulator = {sim: _metrics([row for row in rows if row["simulator"] == sim]) for sim in SIMULATORS}
    cells = {key: _metrics(groups[key]) for key in sorted(required_cells | groups.keys())}
    original_complete = full_grid and not (
        provenance["runtime_dirty"] or overall["pool"]["replays_with_missing_evidence"]
        or overall["rejected_plans"] or overall["final_plans_with_verifier_findings"]
        or any(overall["arms"][arm]["counts"]["unscored_proofs"] for arm in ORIGINAL_ARMS)
    ) and all(_cell_has_evidence(cells[key], ORIGINAL_ARMS) for key in required_cells)
    confident_complete = (
        original_complete
        and overall["confident_elo_scored_replays"] == len(rows)
        and not overall["arms"][CONFIDENT_ELO]["counts"]["unscored_proofs"]
        and all(_cell_has_evidence(cells[key], (CONFIDENT_ELO,)) for key in required_cells)
    )
    decision_groups = [overall, *by_simulator.values()]
    decisions = {
        arm: _candidate_status(arm, decision_groups, original_complete)
        for arm in ORIGINAL_ARMS if arm != REFERENCE
    }
    decisions[CONFIDENT_ELO] = (
        _candidate_status(CONFIDENT_ELO, decision_groups, confident_complete, FP8_FALSE_PROVEN_LIMIT)
        if overall["confident_elo_scored_replays"] else NOT_BUILT
    )
    rank = sorted(
        (arm for arm, status in decisions.items() if status == "PASS"),
        key=lambda arm: (
            overall["arms"][arm]["false_proven_rate"]["value"],
            -overall["arms"][arm]["genuine_retention"]["value"],
            overall["arms"][arm]["checks_per_proof"]["value"],
        ),
    )
    return {
        "protocol": "T144",
        "split": "development",
        "plans_issued_by": REFERENCE,
        **provenance,
        "visible_fixture_sha256": fixture_hashes,
        "weeks": weeks.pop(),
        "expected_replays": DEVELOPMENT_SIZE * len(SEEDS) * len(SIMULATORS),
        "full_development_grid": full_grid,
        "complete_development_protocol": confident_complete,
        "candidate_status": decisions,
        "eligible_candidates_ranked": rank,
        "arm_modes": ARM_MODES,
        "confident_elo_settings": CONFIDENT_SETTINGS,
        "thresholds": {"false_proven": FALSE_PROVEN_LIMIT, "genuine_retention": RETENTION_FLOOR,
                       "true_mastery": TRUE_MASTERY_BAR, "confident_elo_fp8_false_proven": FP8_FALSE_PROVEN_LIMIT},
        "bootstrap": {"seed": BOOTSTRAP_SEED, "draws": BOOTSTRAP_DRAWS, "cluster": "student"},
        "pooled": overall,
        "pooled_by_simulator": by_simulator,
        "groups": [{"simulator": sim, "seed": seed, **cell} for (sim, seed), cell in cells.items()],
        "trace_hashes": pool_hashes,
    }
