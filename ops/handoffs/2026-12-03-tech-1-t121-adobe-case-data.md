# T121 handoff for tech-1 (3 Dec)

T121 branched from `e1bab411`. The product lead authorised the stream 5 edits
and parked T033. Cases 2 and 3 now return a blocked response with
`not published` when their rules are missing. The app checks every requested
credit or elective limit before solving. The engine2 endpoint keeps the
existing HTTP 503 and `missing_source` response for credits and uses it for
the new minor lever. Neither endpoint supplies a plan when the rule is
missing. The deterministic engine is unchanged.

## Decision requested from tech lead

**Status:** tech-1 implementation and offline verification are complete.
The handoff is on `wbs/4.8-adobe-case-data` for review. The branch passed
base-check and 306 offline tests, with 23 skipped. The persisted checks
still need an isolated Postgres run.

| Decision | Proposed action |
| --- | --- |
| Database verification | Designate a disposable Postgres target and a test window for T059, the persisted router and study-hours checks, and `kb/tests/test_seed.py::test_seed_round_trip`. |
| Stream 5 integration | Sign off on the product-authorised planner and engine2 changes for a named integration window, after reviewing the database results. |
| T121 status on main | Approve updating T121 to `doing` while verification and integration are pending. Mark it `done` after those steps if the lead confirms that the dependencies below remain separate. |
| Stream 6 task on main | Approve filing the reply-validator task drafted below and name its owner. |

T033 remains parked and T103 retains goal graphs and bank trust. Keep
delivery mode and effective date at `not published` until sourced.

**Tech lead response:** Please mark each item approved, deferred, or
declined. For database verification and integration, include the target
or window. For the stream 6 task, include the owner.

## Facts and rule loading

- `seed_data/course_facts.json` covers 217 internal courses across six graphs.
  Offering parity and skill prerequisites are derived. Delivery mode and
  effective date remain `not published`. The checked local sources lack both.
  `registry_source_ids` identifies course materials. The per-field `basis`
  explains each known value. The seed stays outside the recursive graph export.
- Case 3 uses T033's `minor_cgpa` kind. The loader still needs to translate
  T033's value, applicability and effective-term fields into the planner's
  rule shape. tech-3's `credit_min_sem` and `credit_max_sem` have no match for
  `min_remaining_credits` and `min_elective_slots`. Loading needs a
  verified mapping for the remaining-credit and elective-slot rules.
- T033 remains parked for T121. The latest T033 task records verified source
  tables on tech-3's branch and a separate loader handoff. The rows are still
  absent from 6.4. Goal graphs and bank trust stay with T103.

## Verification

| Check | Detached base | T121 |
| --- | --- | --- |
| All app tests | 57 passed (11 in the Adobe case file) | 62 passed (13 in that file) |
| Offline engine2 lever tests | New tests failed against the pushed implementation | 2 passed |
| Prototype 1.3 engine | 228 passed, 23 skipped | 228 passed, 23 skipped |
| Course facts and guard | Files absent | 14 passed, including byte-for-byte regeneration |
| Data quality | Incomplete | Identical Markdown and JSON reports. DQ-10, DQ-13 and DQ-14 fail in both |
| T059 | Seven distinct nodes require Postgres | Same fixture dependency. New offline checks cover cases 2 and 3 |

An early baseline study-hours test reached its configured Postgres store
despite the temporary directory in the test. The second replay saw 2 hours
and an unchanged plan, where the test expected 4 hours before the edit and
a replan. The isolated rerun reproduced the failure. The test can persist an
edit to its synthetic learner. The study-hours checks, persisted router
checks, T059 and `kb/tests/test_seed.py::test_seed_round_trip` were excluded
from the branch run. Docker was not started.

Independent review covered the integration-base diff and the pending
changes, then verified the planner rule check and provenance wording.
Existing code comments were retained. The repository-wide anonymity check
still fails on existing history and tracked content. The current integration
tip `9deb8a30` merged cleanly into the local T121 branch in `a6cc0dd8`.
The base check now passes, the T121 file list is unchanged, and the offline
regression counts in the table were reproduced after the merge. The two
data-quality reports still match the detached baseline byte for byte.

## Integration verification against `3bf9450b`

The tech lead approved merging T121 into 6.4, subject to testing and review
of the current decision register. The candidate keeps Q5's Postgres lever
replay and adds the blocked-response assertions for credits and minor.
O3 still governs the unpublished rules. D2 keeps the Professor route live
until T151's cut-over gate and makes the Plux agent the cut-over candidate.

T059 ran in fake mode against separate disposable Postgres databases. The
base and candidate each reported five passing assertions and two failures.
Cases 5, 6 and 7 passed. Cases 1, 2 and 3 were blocked at acceptance. The
persisted study-hours and missing-credit assertions passed, and the latter
confirmed `not published` on the candidate. Case 4's offering edit returned
409. Case 8's fixture had no registered courses. Both failures predate T121.
PLAN §0's stop rule holds the merge while the base checks are red.

The offline regression passed 306 tests with 23 skipped. The seed round-trip
ran on both revisions. Both failed the byte-for-byte comparison against the
packaged graph seed on eight files, starting with `cs/documents.json`. All
96 Postgres-exported graph JSON files matched between the two runs. The
data-quality reports also matched byte for byte, including DQ-10, DQ-13 and
DQ-14. The standalone T121 course-facts regeneration test passed.

The lever, study-hours and egress regression returned 13 passed and four
failed on the base, and 15 passed and the same four failed on the candidate.
Both study-hours tests passed. The failures were the empty prerequisite
lesson fixture, the offering 409, the missing first-plan registration and
the egress assertion expecting a model-routed reply. Behaviour, journey
and the rest of the merge-window suite are pending a green base.

### 4 Dec refresh

The tech lead landed D4 in `9c98b0f7`: refreshed Adobe fixtures, the egress
probe and first-plan creation. The T121 candidate keeps those changes. The
overlapping local fixture and egress repairs were set aside. The Adobe
harness also needs D4's offering and first-plan learner, `S030`, in its
seeded cohort. That adjustment is on a separate eval topic branch.

On the earlier repair checkout, the offline behaviour tier passed 21 of 21
and the three journey goals passed on disposable Postgres. The D4 merge
does not change the graph seed, loader or round-trip test. Reordering bank
files changes the release hash, so the packaged seed and manifest need to
be reconciled together under T103.

On the D4 candidate, the focused Postgres regression passed all 95 checks.
The Adobe harness passed all seven persisted assertions. Cases 5–8 passed
at acceptance and cases 1–4 stayed blocked on their documented data or
fixture dependencies. The wider API run stopped at the credit-headroom
fixture. Its request expected 422 and returned 200 on both the D4 base and
the candidate. A test-local synthetic registration fixes both headroom tests
on `wbs/6.32-credit-headroom-fixture`. The later `9e518116` base preserves
the T121 paths. The seed round-trip still holds the merge gate.

## Stream 6 task draft for tech lead approval

**Reject unknown course codes in student-facing replies.** Call
`kg.course_guard.unknown_codes(text)` before publishing through the current
Professor reply path and the Plux agent candidate. Pass known catalogue
codes and valid aliases. Route unknown codes through the checked fallback.
Verify a known internal course, an external course, a valid alias, an invented
code and ordinary credits or CPI text through both reply entry points.
Keep the rollout under T151's cut-over gate.
