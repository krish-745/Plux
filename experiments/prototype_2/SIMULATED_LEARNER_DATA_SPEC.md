# Simulated learner data specification

This handoff defines the data for a benchmark of two adaptive learning engines. The simulated learners, their circumstances, and the reference evaluation data must be defined independently of either engine. Use the same versioned question bank, learner cases, availability, and assessment assignments for both runs. Each run records the questions it actually presents and the learner’s responses to those questions.

## Reference inputs

| Input | Contents |
| --- | --- |
| [Skill catalog](benchmark_bank/skills.json) | 40 L3 skills. Discrete Mathematics (`CSX09`) and Digital Logic and Computer Organization (`CSX07`) have 20 skills each. Each row has a stable skill ID, course ID, name, and prerequisite skill IDs. |
| [Question bank](benchmark_bank/questions.jsonl) | 720 practice and 720 held-out questions. Every L3 skill has six questions per difficulty band in each split. The bank includes numerical, single-choice, and multiple-select questions. |

Use the catalog’s `skill_id` and each bank row’s `id` as the canonical identifiers. The bank provides `course_id`, `skill_id`, `family`, `split`, `format`, `difficulty` (1–10), `band` (`easy`, `medium`, `hard`), `prompt`, optional `stem`, `options`, and the answer key. Keep question and skill metadata in the bank and catalog. Learner records reference those IDs.

## File layout

Use UTF-8 JSON for the manifest and JSON Lines for record files. All IDs are opaque, nonempty strings. Use UTC ISO 8601 timestamps and nonnegative integer milliseconds for durations. Fields are required unless marked optional. Use `null` for an unavailable nullable value and `0` for a measured zero.

| File | One record per | Access during the benchmark |
| --- | --- | --- |
| `manifest.json` | Dataset release | Shared |
| `learners.jsonl` | Synthetic learner | Shared |
| `course_entries.jsonl` | Learner case and course | Shared at the recorded course-entry time |
| `cases.jsonl` | Benchmark case | Shared |
| `availability.jsonl` | Case and available study window | Shared |
| `assessment_assignments.jsonl` | Case and held-out question at a checkpoint | Evaluator only |
| `sessions.jsonl` | Study or assessment session in one run | Practice records shared when they occur, assessment records evaluator only |
| `opportunities.jsonl` | Presentation of one question in a session | Same access as the parent session |
| `events.jsonl` | Learner action within a question presentation | Same access as the parent session |
| `private_reference.jsonl` | Learner-case L3 reference at a point in time, if supplied | Evaluator only |

The question bank and skill catalog are versioned reference files. Practice and held-out keys belong to the grader. For an adaptive benchmark, the pre-run files define cases and conditions. Sessions, question presentations, and actions form the trace exported by each run. The learner-data interface for a presentation uses the case, question, session, and presentation time together with the learner’s earlier interactions in that trace. Internal engine state, scores, and decisions are outside the learner-data interface.

## Pre-run records

| Record | Fields |
| --- | --- |
| Dataset manifest | `schema_version`, `dataset_id`, `dataset_version`, `data_origin` (`synthetic`), `created_at`, reference file names and SHA-256 hashes, hashes and row counts for files distributed with the release, and counts of learners and cases by split. |
| Learner | `learner_id`, `split` (`development` or `evaluation`). Use synthetic IDs and synthetic values throughout. |
| Case | `case_id`, `learner_id`, `starts_at`, `ends_at`. A learner may have several cases. Use `case_id` to pair results from the two runs. |
| Course entry | `case_id`, `course_id`, `entered_at`, `self_report` (`unknown`, `beginner`, `intermediate`, `advanced`, or `null` for unanswered). Optional `topic_self_reports` maps canonical L2 IDs to those same values when the benchmark includes topic-level onboarding. Add one entry for each course the learner starts, at that course’s actual entry time. |
| Availability | `window_id`, `case_id`, `opens_at`, `closes_at`, `available_ms`. A period with no available study time may have no window record. Availability is distinct from actual attendance or time spent. |
| Held-out assignment | `assignment_id`, `case_id`, `checkpoint_id`, `checkpoint_kind` (`baseline`, `interim`, `final`, or `delayed`), `opens_at`, `closes_at`, `question_id`. Optional `reference_checkpoint_id` identifies the earlier checkpoint for a delayed assessment. Use the same assignment for both runs. An assignment records a planned assessment question even if the learner never answers it. |

## Run trace records

| Record | Fields |
| --- | --- |
| Session | `trace_id`, `session_id`, `case_id`, `kind` (`study` or `assessment`), `started_at`, `ended_at`. Optional `window_id` references the available study window when applicable. `trace_id` identifies one execution of a case. |
| Opportunity | `opportunity_id`, `session_id`, `question_id`, `presented_at`, `closed_at`, `close_reason` (`submitted`, `skipped`, `not_covered`, or `abandoned`). `assignment_id` is required for assessment opportunities and absent for study opportunities. Use a fresh opportunity ID each time a question is presented, including when it appears again in a later session. |
| Action | `event_id`, `opportunity_id`, `event_index`, `occurred_at`, `kind` (`hint`, `solution_reveal`, or `submission`). `event_index` starts at 1 and orders actions within the opportunity, including actions with identical timestamps. |
| Hint fields | `hint_kind` (`nudge` or `step`), recorded for each hint action. Place each hint in the event order at the time it was received, including hints before the first submission and hints between retries. |
| Submission fields | `attempt_number`, `response`, `is_correct`, `active_ms`. `attempt_number` starts at 1 for each opportunity and increments for every submitted answer. `active_ms` is the time spent on that attempt alone, in milliseconds. Use `null` for unobserved active time. |

For a numerical item, `response` is a JSON number. For a single-choice item it is a list with one zero-based option index. For a multiple-select item it is a list of distinct zero-based option indices. `is_correct` is the grade for that specific submission. Use a separate action for a solution reveal so the trace distinguishes an answer submitted before the reveal from one submitted after it. An opportunity can close without a submission. Repeated misses remain visible as individual incorrect submissions tied to their questions and L3 skills.

## Private reference records

The held-out assignments and their observed outcomes provide a common assessment record. If the simulator also provides a private L3 reference state, use `case_id`, `skill_id`, `observed_at`, `reference_scale_id`, and `reference_value` in `private_reference.jsonl`. Describe the value type and its meaning for each `reference_scale_id` in the manifest. Use the documented scale consistently across cases and timestamps. Any private learner attributes used to define the cohort belong with the evaluator’s files. Reference values must come from the independent simulated learner data.

## Validation before handoff

- Verify unique primary IDs, all foreign keys, and the catalog’s course and skill links. Every question’s course must match its skill’s course. Verify manifest counts and file hashes against the release.
- Keep each learner and all of their cases in one split. Use development learners for tuning and evaluation learners for the final comparison. Verify that practice and held-out rows share neither question IDs nor question families. Keep held-out prompts, answer keys, responses, and private reference records in the evaluator’s scope.
- Check that case, course entry, window, session, opportunity, and action timestamps agree. Study sessions linked to a window fit inside it. For each opportunity, actions occur within its presentation and close times. Action indices and submission attempt numbers are contiguous within their respective sequences. A skipped or `not_covered` opportunity has zero submissions, and `submitted` requires at least one. A later presentation of the same question starts again at attempt 1.
- Validate response types and option bounds against the question format. Verify grades against the question key. Report missing durations separately from zero durations and keep duration totals based on per-attempt time, so a retry does not count the earlier attempt’s time again.
- Report counts by learner split, course, L3 skill, difficulty band, format, and checkpoint for assessment assignments and completed responses. Report practice coverage by first attempts, retries, hints before the first answer, hints between answers, solution reveals, and subsequent presentations of the same question. Include missed sessions, repeated wrong answers on a skill, and gaps between sessions in the coverage summary. Report zero counts explicitly so unexercised cases are visible.
- Verify that both runs use the same case IDs, bank and catalog versions, course entries, availability windows, and held-out assignments. Practice opportunities and submissions are recorded per run and can differ. Record whether each held-out assignment was answered, skipped, or never opened by joining the assignments to the assessment trace.
