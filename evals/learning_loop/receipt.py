"""Schema and completion checks shared by the replay and its suite runner."""

import hashlib
import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt, StringConstraints

from evals.learning_loop import PRESET_LABEL, REPLAY_LABEL, RUNTIME_LABEL

SCHEMA_VERSION = 2
SIMULATOR_ID = "prototype_1_3/d019/V7_floor_decay/perfect-answer"
DEVELOPMENT_DIRS = {"profiles": 60, "named": 3, "cohort150/profiles": 64, "cohort150/named": 5}
V37_RELEASE_SHA = "a6dd65d6e75007143dcd93ee830b09caf227fb00a1a682d470f04a33a133fc20"
MEMBERSHIP_MODE = "released_membership_counterfactual"
DETERMINISM_MODE = "same_release_determinism"
COMPARISON_MODE = "paired_releases"

Label = Annotated[str, StringConstraints(min_length=1)]
SHA256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
GitSHA = Annotated[str, StringConstraints(pattern=r"^([0-9a-f]{40}|[0-9a-f]{64})$")]
Counts = dict[str, NonNegativeInt]


def canonical_bytes(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


class ReceiptModel(BaseModel):
    model_config = ConfigDict(strict=True, hide_input_in_errors=True)


class MembershipPin(ReceiptModel):
    path: Label
    sha256: SHA256
    version: Literal["bank v36"]
    bank_sha: SHA256
    excluded_questions: PositiveInt
    method: Label


class ReleasePin(ReceiptModel):
    path: Label
    sha256: SHA256
    version: Annotated[str, StringConstraints(pattern=r"^bank v[1-9][0-9]*$")]
    seed_path: Label
    bank_sha: SHA256
    graph_sha256: SHA256
    questions: PositiveInt
    membership_counterfactual: MembershipPin | None = None


class Fixtures(ReceiptModel):
    model_config = ConfigDict(extra="forbid")

    count: PositiveInt
    sha256: SHA256
    directory_counts: Counts
    content_sha256: list[SHA256]


class GoalInputs(ReceiptModel):
    goals: SHA256
    courses: SHA256
    resources: SHA256


class AncillaryInputs(ReceiptModel):
    cards: SHA256
    journey_cards: SHA256 | Literal["absent"]
    course_aliases: SHA256 | Literal["absent"]
    goals: dict[Literal["cs", "founder", "design"], GoalInputs]


class Runtime(ReceiptModel):
    adapter: Literal[RUNTIME_LABEL]
    python: Label
    sqlite: Label
    ortools: Label
    networkx: Label
    pydantic: Label


class Rate(ReceiptModel):
    numerator: NonNegativeInt
    denominator: PositiveInt


class Intake(ReceiptModel):
    profiles: PositiveInt
    first_weeks: PositiveInt
    intake_errors: NonNegativeInt
    intake_errors_by_type: Counts
    learners_with_empty_held_pool: NonNegativeInt
    held_on_empty_pool_pairs: NonNegativeInt
    held_topics: NonNegativeInt
    eligible_quiz_offers: NonNegativeInt
    budget_overruns: NonNegativeInt
    empty_held_pool_rate: Rate


class Journeys(ReceiptModel):
    attempted: PositiveInt
    error: NonNegativeInt
    errors_by_type: Counts
    proof: NonNegativeInt
    proof_outcomes: Counts
    cleared_any_initial_hold: NonNegativeInt
    initial_holds_cleared: NonNegativeInt
    cleared_topics_scheduled_after_proof: NonNegativeInt
    cleared_dependent_outcomes: Counts
    fresh_return_review_passed: NonNegativeInt
    lost_proof_on_goal_switch: NonNegativeInt
    journeys_with_verifier_violations: NonNegativeInt
    stale_saved_plans_after_gap: NonNegativeInt
    journeys_with_budget_overruns: NonNegativeInt


class Outcomes(ReceiptModel):
    intake: Intake
    longitudinal: Journeys


class CoverageCounts(ReceiptModel):
    skills: NonNegativeInt
    zero_mapped: NonNegativeInt
    zero_eligible: NonNegativeInt
    mapped_but_zero_eligible: NonNegativeInt
    below_minimum: NonNegativeInt
    mapped_skill_question_pairs: NonNegativeInt
    eligible_skill_question_pairs: NonNegativeInt
    eligible_generated_skill_question_pairs: NonNegativeInt
    skill_question_pairs_needed_for_minimum: NonNegativeInt


class Coverage(ReceiptModel):
    all: CoverageCounts
    loaded_programmes: list[Label]


class Cohort(Outcomes):
    discovered: PositiveInt
    with_first_week: PositiveInt
    with_held_skills: NonNegativeInt
    with_shallow_held_on_pool: NonNegativeInt
    with_verifier_errors: NonNegativeInt
    with_budget_overrun: NonNegativeInt
    with_missing_or_fallback_course_display: NonNegativeInt
    status: Counts
    goal_scope: Counts
    programme_scope: Counts
    replay_scope: Counts
    coverage: Coverage


class Routes(ReceiptModel):
    programmes: PositiveInt
    goals: PositiveInt
    pairs: PositiveInt
    by_plan_mode: Counts
    zero_checkable_pairs: NonNegativeInt
    zero_subject_pairs: NonNegativeInt
    zero_target_material_pairs: NonNegativeInt
    unsupported_zero_target_goals: list[Label]


class BankArm(Outcomes):
    release: ReleasePin


class Comparison(ReceiptModel):
    shipped: BankArm
    reference: BankArm
    mode: Literal[MEMBERSHIP_MODE, DETERMINISM_MODE, COMPARISON_MODE]
    paired_cases: PositiveInt
    targeted_skills: NonNegativeInt
    cohort_exclusions: Counts
    case_order_sha256: SHA256


class ReplayReceipt(ReceiptModel):
    schema_version: Literal[SCHEMA_VERSION]
    status: Literal["PASS"]
    replay_revision: GitSHA
    seed: int
    policy_id: Literal["stock", "candidate"]
    simulator_id: Literal[SIMULATOR_ID]
    preset: Literal[PRESET_LABEL]
    release: ReleasePin
    fixtures: Fixtures
    ancillary_inputs: AncillaryInputs
    runtime: Runtime
    cohort: Cohort
    route_matrix: Routes
    bank_comparison: Comparison

    def check_completion(self) -> None:
        fixtures = self.fixtures
        hashes = fixtures.content_sha256
        if (fixtures.directory_counts != DEVELOPMENT_DIRS or fixtures.count != sum(DEVELOPMENT_DIRS.values())
                or len(hashes) != fixtures.count or hashes != sorted(hashes)):
            raise ValueError("incomplete or unsorted development fixture inventory")
        inventory = fixtures.model_dump(exclude={"sha256"})
        if hashlib.sha256(canonical_bytes(inventory)).hexdigest() != fixtures.sha256:
            raise ValueError("development fixture inventory checksum mismatch")
        if self.ancillary_inputs.goals.keys() != {"cs", "founder", "design"}:
            raise ValueError("incomplete ancillary goal inputs")

        routes = self.route_matrix
        if routes.pairs != routes.programmes * routes.goals or sum(routes.by_plan_mode.values()) != routes.pairs:
            raise ValueError("incomplete route matrix")
        cohort = self.cohort
        if (cohort.discovered != fixtures.count or cohort.with_first_week != fixtures.count
                or cohort.status != {"ok": fixtures.count} or cohort.with_verifier_errors or cohort.with_budget_overrun):
            raise ValueError("incomplete or invalid development cohort")
        banks = self.bank_comparison
        if self.release != banks.shipped.release or cohort.intake != banks.shipped.intake or (
            cohort.longitudinal != banks.shipped.longitudinal
        ):
            raise ValueError("inconsistent shipped release or cohort metrics")
        different_manifests = banks.shipped.release.sha256 != banks.reference.release.sha256
        if different_manifests != (banks.mode == COMPARISON_MODE):
            raise ValueError("release pins disagree with the comparison mode")
        membership = banks.reference.release.membership_counterfactual
        if (membership is not None) != (banks.mode == MEMBERSHIP_MODE) or self.release.membership_counterfactual:
            raise ValueError("membership pin disagrees with the comparison mode")
        if membership and (self.release.version != "bank v37" or
                           self.release.questions - banks.reference.release.questions != membership.excluded_questions):
            raise ValueError("membership pin disagrees with the reported v37 bank size")
        for name, arm in (("shipped", banks.shipped), ("reference", banks.reference)):
            intake, journey = arm.intake, arm.longitudinal
            if (intake.profiles != fixtures.count or intake.first_weeks != fixtures.count
                    or intake.empty_held_pool_rate.denominator != intake.first_weeks
                    or intake.empty_held_pool_rate.numerator != intake.learners_with_empty_held_pool
                    or intake.learners_with_empty_held_pool > intake.first_weeks
                    or intake.intake_errors or intake.intake_errors_by_type or intake.budget_overruns
                    or journey.attempted != banks.paired_cases or journey.error or journey.errors_by_type
                    or journey.journeys_with_verifier_violations or journey.lost_proof_on_goal_switch
                    or journey.journeys_with_budget_overruns):
                raise ValueError(f"incomplete or invalid {name} intake or journeys")

    def summary(self) -> str:
        gap = self.cohort.intake.empty_held_pool_rate
        return (f"PASS learner_replay ({REPLAY_LABEL}) — {self.bank_comparison.mode}. "
                f"{gap.numerator}/{gap.denominator} first weeks with a zero-eligible held prerequisite, "
                f"{self.route_matrix.pairs} routes, {self.bank_comparison.paired_cases} paired journeys")
