# T110 privacy scan

Base a25d2c3f53f5b73e2b8be684c9fd482cf0d7a693. Scope is each fetched remote-tracking ref and each matching local tag visible in this clone.

For each ref, the table lists the exact `git diff --name-only <base>...<ref>` path set, plus paths appearing only in commits reachable from that tip and outside the base. The scan includes changed blob versions from those commits, including history removed before the tip. An inherited snapshot path can appear in a merge-parent comparison.

Text checks used team name terms (6 configured terms), repository-shaped roll numbers, email-shaped strings and personal path patterns. Local private term files read: 0. Paper-like text paths and opaque files were flagged by path and skipped for content. PDFs and suspected raw artifacts require review. The checks do not establish publication rights or identify every possible name. Identifying filenames are redacted.

An empty delta means the ref adds no object history outside the base. Archiving still exposes inherited history. A full reachable-history review and checks in the product lead clone are required before any archive push.

## refs/remotes/origin/codex/prd-v2-cross-programme-practice

0 tip-diff paths. 0 paths across the tip diff and exclusive commit history.

## refs/remotes/origin/codex/prd-v2-data-reconcile

0 tip-diff paths. 0 paths across the tip diff and exclusive commit history.

## refs/remotes/origin/codex/prd-v2-delivery-tracker

74 tip-diff paths. 74 paths across the tip diff and exclusive commit history.

| Path | Scope | Flags |
| --- | --- | --- |
| ops/handoffs/2026-12-01-adobe-backend-results.json | Tip diff | — |
| ops/handoffs/2026-12-01-prd-v2-delivery-tracker.md | Tip diff | roll-number pattern |
| ops/handoffs/2026-12-01-tech-1-to-tech-pm-merge-and-state.md | Tip diff | — |
| ops/handoffs/2026-12-01-tech-2-w1.md | Tip diff | — |
| ops/handoffs/2026-12-01-tech-pm-one-day-plan.md | Tip diff | — |
| ops/handoffs/2026-12-02-false-proven-development.json | Tip diff | — |
| ops/insights/I-506-review-timing-and-proof-arms.md | Tip diff | — |
| ops/insights/I-507-level-rules-sweep.md | Tip diff | — |
| ops/insights/I-508-student-survey-counts.md | Tip diff | — |
| ops/status.md | Tip diff | — |
| ops/tasks/T003-anonymity-history.md | Tip diff | — |
| ops/tasks/T008-one-llm-gateway.md | Tip diff | — |
| ops/tasks/T012-gold-sets-to-evals.md | Tip diff | — |
| ops/tasks/T018-gold-sets-as-langfuse-runs.md | Tip diff | — |
| ops/tasks/T033-minors-rules-online-credit.md | Tip diff | — |
| ops/tasks/T034-kg-kb-endterm.md | Tip diff | — |
| ops/tasks/T035-data-quality-human-audit.md | Tip diff | — |
| ops/tasks/T036-quantitative-survey.md | Tip diff | — |
| ops/tasks/T037-profiles-multi-semester.md | Tip diff | — |
| ops/tasks/T038-interest-vs-evidence-engine.md | Tip diff | — |
| ops/tasks/T039-studio.md | Tip diff | — |
| ops/tasks/T040-deep-goal-content.md | Tip diff | — |
| ops/tasks/T041-deep-goal-source-map-collection.md | Tip diff | — |
| ops/tasks/T042-plan-by-semester-and-changes.md | Tip diff | — |
| ops/tasks/T043-plan-follows-transcript-grades-cgpa.md | Tip diff | — |
| ops/tasks/T044-minors-cpi-eligibility-and-seats.md | Tip diff | — |
| ops/tasks/T045-levels-are-tested-not-guessed.md | Tip diff | — |
| ops/tasks/T046-review-timing-fsrs-vs-irt-vs-fastk-vs-ladder.md | Tip diff | — |
| ops/tasks/T047-build-item-families.md | Tip diff | roll-number pattern |
| ops/tasks/T048-premade-hints-for-premade-questions.md | Tip diff | — |
| ops/tasks/T050-plux-v2-agent-skeleton-and-guardrails.md | Tip diff | — |
| ops/tasks/T051-ground-and-retrieval-api-for-the-agent.md | Tip diff | — |
| ops/tasks/T052-wire-the-engine-in-shadow.md | Tip diff | — |
| ops/tasks/T053-speech-in-and-out.md | Tip diff | — |
| ops/tasks/T054-contracts-freeze-and-daily-integration.md | Tip diff | roll-number pattern |
| ops/tasks/T055-eval-lab-admin-and-blocking-evals.md | Tip diff | roll-number pattern |
| ops/tasks/T056-adobe-cases-planner-and-engine-behaviour.md | Tip diff | — |
| ops/tasks/T057-adobe-cases-data-behind-the-plan.md | Tip diff | — |
| ops/tasks/T058-adobe-cases-explanations-and-infeasible-reply.md | Tip diff | — |
| ops/tasks/T059-adobe-cases-eight-case-suite-and-split-screen.md | Tip diff | — |
| ops/tasks/T060-engine-nearer-exam-sprint-lever.md | Tip diff | — |
| ops/tasks/T061-review-reject-course-no-swap-reason.md | Tip diff | — |
| ops/tasks/T062-boot-reset-and-measure-the-actual-image-set.md | Tip diff | — |
| ops/tasks/T063-resolve-and-verify-incremental-course-processing.md | Tip diff | — |
| ops/tasks/T064-product-owned-presets-weak-strong-split-and-eval-lab.md | Tip diff | — |
| ops/tasks/T065-student-surfaces-read-the-same-decisions.md | Tip diff | — |
| ops/tasks/T066-short-diagnostic-and-restart-that-preserve-real-mastery.md | Tip diff | — |
| ops/tasks/T067-daily-review-calibration-and-weak-to-checked-capture.md | Tip diff | — |
| ops/tasks/T068-calendar-exam-windows-and-offline-bookings.md | Tip diff | — |
| ops/tasks/T069-seeded-actions-outside-study-and-a-check-on-return.md | Tip diff | — |
| ops/tasks/T070-checked-graph-routes-walk-back-and-exam-ordering.md | Tip diff | — |
| ops/tasks/T071-historical-paper-signals-and-sourced-practice.md | Tip diff | — |
| ops/tasks/T072-useful-partial-plans-and-diverse-goal-specific-guidance.md | Tip diff | — |
| ops/tasks/T073-code-drawn-lessons-grading-and-stock-fallback.md | Tip diff | — |
| ops/tasks/T074-make-board-interaction-adaptive-without-changing-proof-authority.md | Tip diff | — |
| ops/tasks/T075-persist-notes-without-leaking-content-into-proof.md | Tip diff | — |
| ops/tasks/T076-safely-review-student-contributed-items.md | Tip diff | — |
| ops/tasks/T077-consent-gated-photo-to-notebook-experiment.md | Tip diff | — |
| ops/tasks/T078-evidence-backed-points-streaks-shop-and-comeback.md | Tip diff | — |
| ops/tasks/T079-optional-daily-challenge-stop-line-ghost-run-and-confidence-bet.md | Tip diff | — |
| ops/tasks/T080-ordered-goals-neighbourhood-and-next-horizon.md | Tip diff | — |
| ops/tasks/T081-optional-private-by-default-sharing-and-synthetic-paths.md | Tip diff | — |
| ops/tasks/T082-talk-role-play-modality-routes-and-switch-rehearsal.md | Tip diff | — |
| ops/tasks/T083-grade-open-work-and-verify-an-external-artifact.md | Tip diff | — |
| ops/tasks/T084-consent-isolation-deletion-and-off-record-behavior.md | Tip diff | — |
| ops/tasks/T085-grounded-continuity-consented-follow-ups-and-weekly-arc.md | Tip diff | — |
| ops/tasks/T086-view-change-and-forget-what-plux-knows.md | Tip diff | — |
| ops/tasks/T087-degraded-paths-and-budget-telemetry.md | Tip diff | — |
| ops/tasks/T088-dev-only-inspection-with-no-release-egress.md | Tip diff | — |
| ops/tasks/T089-independent-agent-continuity-and-studio-suite-outcomes.md | Tip diff | — |
| ops/tasks/T090-calibrate-evaluators-and-compare-models-with-an-approved-budget.md | Tip diff | — |
| ops/tasks/T091-stretch-item-calibration-and-g7-budget-decision.md | Tip diff | — |
| ops/tasks/T092-validate-usefulness-and-any-learning-claim.md | Tip diff | — |
| ops/tasks/T093-assemble-a-reproducible-honest-submission.md | Tip diff | — |

## refs/remotes/origin/codex/prd-v2-eval-stack

0 tip-diff paths. 0 paths across the tip diff and exclusive commit history.

## refs/remotes/origin/codex/prd-v2-learning-loop

73 tip-diff paths. 73 paths across the tip diff and exclusive commit history.

| Path | Scope | Flags |
| --- | --- | --- |
| evals/learning_loop/__init__.py | Tip diff | — |
| evals/learning_loop/bank_comparison.py | Tip diff | — |
| evals/learning_loop/candidate_bank.py | Tip diff | — |
| evals/learning_loop/chainrule_questions.py | Tip diff | — |
| evals/learning_loop/cohort.py | Tip diff | — |
| evals/learning_loop/continuation.py | Tip diff | — |
| evals/learning_loop/coverage.py | Tip diff | — |
| evals/learning_loop/draft_quality.py | Tip diff | — |
| evals/learning_loop/fixtures/normal_shear_seed_keys.json | Tip diff | — |
| evals/learning_loop/fixtures/residual_sources.json | Tip diff | — |
| evals/learning_loop/fixtures/scale_sources.json | Tip diff | — |
| evals/learning_loop/glm_questions.py | Tip diff | — |
| evals/learning_loop/knn_questions.py | Tip diff | — |
| evals/learning_loop/memory_questions.py | Tip diff | — |
| evals/learning_loop/paradigms_questions.py | Tip diff | — |
| evals/learning_loop/partials_questions.py | Tip diff | — |
| evals/learning_loop/preorder_questions.py | Tip diff | — |
| evals/learning_loop/prerequisite_sequence.py | Tip diff | — |
| evals/learning_loop/process_questions.py | Tip diff | — |
| evals/learning_loop/proof.py | Tip diff | — |
| evals/learning_loop/question_families.py | Tip diff | — |
| evals/learning_loop/question_wave.py | Tip diff | — |
| evals/learning_loop/ranking.py | Tip diff | — |
| evals/learning_loop/README.md | Tip diff | — |
| evals/learning_loop/reviews.py | Tip diff | — |
| evals/learning_loop/rnnintro_questions.py | Tip diff | — |
| evals/learning_loop/route_matrix.py | Tip diff | — |
| evals/learning_loop/run.py | Tip diff | — |
| evals/learning_loop/scale_discrete.py | Tip diff | — |
| evals/learning_loop/scale_math.py | Tip diff | — |
| evals/learning_loop/scale_mechanics.py | Tip diff | — |
| evals/learning_loop/scale_ml.py | Tip diff | — |
| evals/learning_loop/scale_next_ml.py | Tip diff | — |
| evals/learning_loop/scale_next_physics.py | Tip diff | — |
| evals/learning_loop/scale_next_systems.py | Tip diff | — |
| evals/learning_loop/scale_residual.py | Tip diff | — |
| evals/learning_loop/scale_systems.py | Tip diff | — |
| evals/learning_loop/separable_questions.py | Tip diff | — |
| evals/learning_loop/stressstrain_questions.py | Tip diff | — |
| evals/learning_loop/transcripts.py | Tip diff | — |
| evals/tests/test_chainrule_questions.py | Tip diff | — |
| evals/tests/test_glm_questions.py | Tip diff | — |
| evals/tests/test_knn_questions.py | Tip diff | — |
| evals/tests/test_learning_loop_bank_comparison.py | Tip diff | — |
| evals/tests/test_learning_loop_cohort.py | Tip diff | — |
| evals/tests/test_learning_loop_continuation.py | Tip diff | — |
| evals/tests/test_learning_loop_draft_quality.py | Tip diff | — |
| evals/tests/test_learning_loop_prerequisite_sequence.py | Tip diff | — |
| evals/tests/test_learning_loop_proof.py | Tip diff | — |
| evals/tests/test_learning_loop_question_families.py | Tip diff | — |
| evals/tests/test_learning_loop_question_wave.py | Tip diff | — |
| evals/tests/test_learning_loop_ranking.py | Tip diff | — |
| evals/tests/test_learning_loop_reviews.py | Tip diff | — |
| evals/tests/test_learning_loop_route_matrix.py | Tip diff | — |
| evals/tests/test_learning_loop_transcripts.py | Tip diff | — |
| evals/tests/test_learning_loop.py | Tip diff | — |
| evals/tests/test_memory_questions.py | Tip diff | — |
| evals/tests/test_paradigms_questions.py | Tip diff | — |
| evals/tests/test_partials_questions.py | Tip diff | — |
| evals/tests/test_preorder_questions.py | Tip diff | — |
| evals/tests/test_process_questions.py | Tip diff | — |
| evals/tests/test_rnnintro_questions.py | Tip diff | — |
| evals/tests/test_scale_discrete.py | Tip diff | — |
| evals/tests/test_scale_math.py | Tip diff | — |
| evals/tests/test_scale_mechanics.py | Tip diff | — |
| evals/tests/test_scale_ml.py | Tip diff | — |
| evals/tests/test_scale_next_ml.py | Tip diff | — |
| evals/tests/test_scale_next_physics.py | Tip diff | — |
| evals/tests/test_scale_next_systems.py | Tip diff | — |
| evals/tests/test_scale_residual.py | Tip diff | — |
| evals/tests/test_scale_systems.py | Tip diff | — |
| evals/tests/test_separable_questions.py | Tip diff | — |
| evals/tests/test_stressstrain_questions.py | Tip diff | — |

## refs/remotes/origin/codex/prd-v2-programme-goal-matrix

0 tip-diff paths. 0 paths across the tip diff and exclusive commit history.

## refs/remotes/origin/codex/prd-v2-source-intake

7 tip-diff paths. 7 paths across the tip diff and exclusive commit history.

| Path | Scope | Flags |
| --- | --- | --- |
| docs/sources/deep-goals/coverage.md | Tip diff | possible raw/source artifact |
| docs/sources/deep-goals/learn/design-tool.md | Tip diff | possible raw/source artifact |
| docs/sources/deep-goals/learn/first-version.md | Tip diff | possible raw/source artifact |
| docs/sources/deep-goals/learn/getting-users.md | Tip diff | possible raw/source artifact |
| docs/sources/deep-goals/learn/pitching.md | Tip diff | possible raw/source artifact |
| docs/sources/deep-goals/source-map.yaml | Tip diff | possible raw/source artifact |
| scripts/archive-intake.py | Tip diff | — |

## refs/remotes/origin/codex/prd-v2-verified-runtime

0 tip-diff paths. 0 paths across the tip diff and exclusive commit history.

## refs/remotes/origin/codex/team-ops-branch-discovery

72 tip-diff paths. 72 paths across the tip diff and exclusive commit history.

| Path | Scope | Flags |
| --- | --- | --- |
| .claude/skills/team-ops/SKILL.md | Tip diff | — |
| ops/handoffs/2026-12-01-tech-1-to-tech-pm-merge-and-state.md | Tip diff | — |
| ops/handoffs/2026-12-01-tech-2-w1.md | Tip diff | — |
| ops/handoffs/2026-12-01-tech-pm-one-day-plan.md | Tip diff | — |
| ops/insights/I-506-review-timing-and-proof-arms.md | Tip diff | — |
| ops/insights/I-507-level-rules-sweep.md | Tip diff | — |
| ops/insights/I-508-student-survey-counts.md | Tip diff | — |
| ops/status.md | Tip diff | — |
| ops/tasks/T003-anonymity-history.md | Tip diff | — |
| ops/tasks/T008-one-llm-gateway.md | Tip diff | — |
| ops/tasks/T012-gold-sets-to-evals.md | Tip diff | — |
| ops/tasks/T018-gold-sets-as-langfuse-runs.md | Tip diff | — |
| ops/tasks/T033-minors-rules-online-credit.md | Tip diff | — |
| ops/tasks/T034-kg-kb-endterm.md | Tip diff | — |
| ops/tasks/T035-data-quality-human-audit.md | Tip diff | — |
| ops/tasks/T036-quantitative-survey.md | Tip diff | — |
| ops/tasks/T037-profiles-multi-semester.md | Tip diff | — |
| ops/tasks/T038-interest-vs-evidence-engine.md | Tip diff | — |
| ops/tasks/T039-studio.md | Tip diff | — |
| ops/tasks/T040-deep-goal-content.md | Tip diff | — |
| ops/tasks/T041-deep-goal-source-map-collection.md | Tip diff | — |
| ops/tasks/T042-plan-by-semester-and-changes.md | Tip diff | — |
| ops/tasks/T043-plan-follows-transcript-grades-cgpa.md | Tip diff | — |
| ops/tasks/T044-minors-cpi-eligibility-and-seats.md | Tip diff | — |
| ops/tasks/T045-levels-are-tested-not-guessed.md | Tip diff | — |
| ops/tasks/T046-review-timing-fsrs-vs-irt-vs-fastk-vs-ladder.md | Tip diff | — |
| ops/tasks/T047-build-item-families.md | Tip diff | — |
| ops/tasks/T048-premade-hints-for-premade-questions.md | Tip diff | — |
| ops/tasks/T050-plux-v2-agent-skeleton-and-guardrails.md | Tip diff | — |
| ops/tasks/T051-ground-and-retrieval-api-for-the-agent.md | Tip diff | — |
| ops/tasks/T052-wire-the-engine-in-shadow.md | Tip diff | — |
| ops/tasks/T053-speech-in-and-out.md | Tip diff | — |
| ops/tasks/T054-contracts-freeze-and-daily-integration.md | Tip diff | — |
| ops/tasks/T055-eval-lab-admin-and-blocking-evals.md | Tip diff | — |
| ops/tasks/T056-adobe-cases-planner-and-engine-behaviour.md | Tip diff | — |
| ops/tasks/T057-adobe-cases-data-behind-the-plan.md | Tip diff | — |
| ops/tasks/T058-adobe-cases-explanations-and-infeasible-reply.md | Tip diff | — |
| ops/tasks/T059-adobe-cases-eight-case-suite-and-split-screen.md | Tip diff | — |
| ops/tasks/T060-engine-nearer-exam-sprint-lever.md | Tip diff | — |
| ops/tasks/T061-review-reject-course-no-swap-reason.md | Tip diff | — |
| ops/tasks/T062-boot-reset-and-measure-the-actual-image-set.md | Tip diff | — |
| ops/tasks/T063-resolve-and-verify-incremental-course-processing.md | Tip diff | — |
| ops/tasks/T064-product-owned-presets-weak-strong-split-and-eval-lab.md | Tip diff | — |
| ops/tasks/T065-student-surfaces-read-the-same-decisions.md | Tip diff | — |
| ops/tasks/T066-short-diagnostic-and-restart-that-preserve-real-mastery.md | Tip diff | — |
| ops/tasks/T067-daily-review-calibration-and-weak-to-checked-capture.md | Tip diff | — |
| ops/tasks/T068-calendar-exam-windows-and-offline-bookings.md | Tip diff | — |
| ops/tasks/T069-seeded-actions-outside-study-and-a-check-on-return.md | Tip diff | — |
| ops/tasks/T070-checked-graph-routes-walk-back-and-exam-ordering.md | Tip diff | — |
| ops/tasks/T071-historical-paper-signals-and-sourced-practice.md | Tip diff | — |
| ops/tasks/T072-useful-partial-plans-and-diverse-goal-specific-guidance.md | Tip diff | — |
| ops/tasks/T073-code-drawn-lessons-grading-and-stock-fallback.md | Tip diff | — |
| ops/tasks/T074-make-board-interaction-adaptive-without-changing-proof-authority.md | Tip diff | — |
| ops/tasks/T075-persist-notes-without-leaking-content-into-proof.md | Tip diff | — |
| ops/tasks/T076-safely-review-student-contributed-items.md | Tip diff | — |
| ops/tasks/T077-consent-gated-photo-to-notebook-experiment.md | Tip diff | — |
| ops/tasks/T078-evidence-backed-points-streaks-shop-and-comeback.md | Tip diff | — |
| ops/tasks/T079-optional-daily-challenge-stop-line-ghost-run-and-confidence-bet.md | Tip diff | — |
| ops/tasks/T080-ordered-goals-neighbourhood-and-next-horizon.md | Tip diff | — |
| ops/tasks/T081-optional-private-by-default-sharing-and-synthetic-paths.md | Tip diff | — |
| ops/tasks/T082-talk-role-play-modality-routes-and-switch-rehearsal.md | Tip diff | — |
| ops/tasks/T083-grade-open-work-and-verify-an-external-artifact.md | Tip diff | — |
| ops/tasks/T084-consent-isolation-deletion-and-off-record-behavior.md | Tip diff | — |
| ops/tasks/T085-grounded-continuity-consented-follow-ups-and-weekly-arc.md | Tip diff | — |
| ops/tasks/T086-view-change-and-forget-what-plux-knows.md | Tip diff | — |
| ops/tasks/T087-degraded-paths-and-budget-telemetry.md | Tip diff | — |
| ops/tasks/T088-dev-only-inspection-with-no-release-egress.md | Tip diff | — |
| ops/tasks/T089-independent-agent-continuity-and-studio-suite-outcomes.md | Tip diff | — |
| ops/tasks/T090-calibrate-evaluators-and-compare-models-with-an-approved-budget.md | Tip diff | — |
| ops/tasks/T091-stretch-item-calibration-and-g7-budget-decision.md | Tip diff | — |
| ops/tasks/T092-validate-usefulness-and-any-learning-claim.md | Tip diff | — |
| ops/tasks/T093-assemble-a-reproducible-honest-submission.md | Tip diff | — |

## Unverified

No matching product-lead archive tags were present in this clone. Scan the exact refs and inherited reachable history on the product lead machine before any tag is pushed. Review flagged paths without copying contents into a handoff.
