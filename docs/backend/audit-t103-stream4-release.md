# T103 audit: stream 4 release on the base

Branch `wbs/4.2-stream4-release`, cut from `wbs/6.4-unified-backend` at `a25d2c3f` (tag `pre-t103/base`), written by tech-1's session on 2-3 Dec. Nothing here is merged into the base. The merge needs the tech lead's yes in the window (E18).

## 1. What the branch holds

| Step | Commit | What it did |
| --- | --- | --- |
| 1 | `36ac5253` | Merged stream 4's graphs, `pre-t103/kg-v34` (`4658f0cc`). Three expected conflicts, all by hand. |
| 2 | `b66e0c36` | Merged student items (`13435599`). No conflicts. |
| 3 | `1f455e78` | Merged past papers (`27da04c8`). No conflicts. T071 paper signals stay off (nothing outside `kg/paper_*` and their tests imports them). |
| 4 | `05ad3773` | Parked stream 4's `bank_v34.json` as `kg/releases/parked/bank_v34.stream4.json`. Beside `bank_v34.json` it broke the release loader's `bank_v*.json` glob. The base's `bank_v34.json` stays in place. |
| 5 | `a1e2c6eb` | Founder seed files re-exported with the multiplication sign (10 lines). |
| 6 | `e8df5408` | Seed additions (section 3). |
| 7 | `37e67aba` | 1,505 new note vectors at 768. |
| 8 | `74f351fe` | G1 report and gate forms rerun on the combined tree. |
| 9 | `def6507c` | Release `bank_v38`: the combined stream 4 and base bank. |
| 10 | `45b5429d` | Status note in `ARCHITECTURE.md` (section 5). |
| 11 | `4bf727ab` | Merged the base's newer tip into the branch. Clean; those commits touch only `prototype/api`, `evals` and docs. |

## 2. Nothing was lost

Checked with a keyed snapshot and diff (item id plus content hash for bank items, row key for seed rows, manifest hashes). The tools are `inventory.py` and `diff_inventory.py` in the session folder `t103-task/tools`; they are not in the repo.

- Bank: 5,342 items on the branch. Against the base: 0 removed, 10 changed (all `founder_numeric`, each equal to stream 4's version: the multiplication-sign fix). Against stream 4: 0 removed. 420 items exist only on the base and 258 only on stream 4; both sets are kept.
- Manifests: 38 files, 0 removed. `bank_v35` to `bank_v37` are kept.
- Seed: the additive step added 9,133 rows (1,850 nodes plus their dependent rows) and removed or changed none.
- Vectors: 25,455 became 26,960; 0 removed, 0 changed.

## 3. The seed gap

`test_seed.py` failed: `kg_nodes` seed 27,521 against 29,371 built. The 1,850 missing ids were 1,471 notes (`n_...`) and 379 generated questions (`g_...`): the seed was exported before they existed. The seed files from stream 4 never came across because the base had changed them since the merge point.

A plain re-export is not safe. The export's content guard (`kg/load_pg.py:433-491`) refused it: 190 multiple-choice `options` in `common/kg_answers.json` can't be rebuilt from `work/`, and the committed seed holds them. `kg/seed_append.py` takes a fresh export and merges it into `seed_data/kg`, keeping every existing row's bytes. Where a row is in both but differs it keeps the seed's (for example the seed has `year` on 115 question sources where the fresh build has none) and counts the difference. 36 `common` answers only the seed holds are kept.

## 4. Checks

| Check | Result |
| --- | --- |
| `test_seed.py` | 13 pass, 1 fail. The fail is `test_seed_round_trip`, which fails the same way on the untouched base (`"w":1.0` against `1` in 319 `cs/kg_edges.json` rows, and 2 escaped answers in `common/kg_answers.json`). Formatting only. |
| G1 | Rerun. Stream 4's figure-description fix lifts `needs_figure` passes (for example common assignments 128 to 4 failing). |
| Release `bank_v38` | Two builds from the same inputs gave identical bytes. |
| Migrations | `020_project_note_sources` and `020_upload_queue` share a number but touch different tables and sort deterministically (`kb/src/kb/db.py:51` applies `sorted(*.sql)`, no tracking table). `021_student_items` widens the `origin` and `source` checks to supersets of the base's. No renumber needed. |
| `evals.retrieval_port` | Not at the bar here. See section 6. |

The continuation ran the wider suites against the pinned base. Section 10 records the initial results and section 11 gives the completed API comparison.

## 5. Review status

Questions carry `trust` and the picker filters on it. Notes and goals do not carry status into Postgres. The analysis and proposed change are in the review-status paragraph in `ARCHITECTURE.md`, under Engine and data. The tech lead reviews this seam.

## 6. Retrieval

`evals.retrieval_port` in this environment: base 62/86 hits@3, branch 59/86, bar 72. The helper's replay found the gap is two things.

- `x11` and `x12`: provider noise. The embedding call failed for those queries in the saved branch run. Fresh branch runs hit both, three times each.
- `g032`: real. Two notes that exist only on the branch (`n_csx03_50b042_9d402ccf`, `n_csx03_50b042_26a9c642`) take top-3 slots from the two expected notes, which sit at candidate positions 6 and 12 with cosines 0.69 and 0.60. Content-driven, deterministic, one row of 86.

Proposed fix (not applied; it changes ranking for the whole product, so it belongs to the retrieval owner and the tech lead): order floor-eligible notes by cosine within the note-first rule, in `prototype/api/retrieval_port.py:260-265` and the matching rule in `evals/retrieval_port/run.py:82-86`.

The first comparison had intermittent embedding failures (R5 in `audit-2026-12-01.md`). Section 10 records the paired rerun with zero embedding fallbacks, which also fell below 72.

## 7. Open checks for the v38 candidate

- Retrieval scored 67/86 at the shipped floors, below T103's 72/86 bar. The tech lead and retrieval owner decide whether to require a passing rerun or approve a release exception. The branch's additional miss is `g032`.
- The real regen reached the seed tests after completing graph, seed, vector, gate and release phases. The isolated seed checks confirmed graph parity and reproduced the pre-existing byte-for-byte round-trip failure (section 10).
- The API comparison covered every collected test ID on both trees. The failures that remain on the T103 branch all reproduced on the pinned base (section 11).
- The full reset check reproduced its `p1_degraded` row-count failure on the integration base (section 12). The release gate also requires the tech lead's review of note and goal status (section 5).
- Main records the product lead's selection of v51 as the stream 4 release. See the handoff below for the decision record.

## 8. Rollback

Merge into the base with `--no-ff` and no force. The pre-merge base SHA is recorded here: `a25d2c3f` at branch time. Reverting the merge is one `git revert -m 1 <merge commit>`. The inputs are pinned as tags `pre-t103/base`, `pre-t103/kg-v34`, `pre-t103/student` and `pre-t103/papers` on origin.

## 9. Continuation attempt on the release branch

- Started the existing KB Postgres service and confirmed `kb_regen` and the test database name were unused. The pre-run inventory at `e6545ffb` counted 5,342 bank items, 199,902 seed rows and 39 manifests.
- The real `kg/regen_all.sh` run loaded all six graphs into `kb_regen`, exported fresh seed files and reported zero additions. It ended during phase 5 (vectors) when available RAM fell to 335 MiB from 3,369 MiB. The vector phase did not report completion. Gates, release generation and seed tests were not reached.
- Post-run comparison with `HEAD` found zero seed or vector rows added, removed or changed. Bank outputs and release manifests stayed byte-identical. The run refreshed `coverage.json`, `graph.json` and `index.json` under both `kg/cs/aids/out` and `kg/cs/cse/out`. A&I went from 9,200 to 9,221 nodes and 16,153 to 16,206 edges. CSE went from 8,984 to 9,006 nodes and 15,984 to 16,051 edges. The generated files were left unstaged with the temporary export and vector metadata for inspection.
- Dropped this run's `kb_regen` and stopped the idle Postgres service. Kept the persistent volume, the earlier retrieval databases and the detached base checkout for the remaining checks.
- Section 10 records the subsequent run and the checks after it.

## 10. Second regen, base comparison and cleanup

The second real run started with 5,251 MiB free and reached all eight phases. All six graphs loaded into `kb_regen`. Additive export added zero seed rows. The vector phase loaded and exported 26,960 vectors with zero missing or embedded. G1 and the mock gate ran and the release step produced no new manifest. The script exited after pytest reported `13 passed, 1 error`. The wider checks exposed an ACL error on pytest's shared temp path, so the reruns used a private temp path per suite.

The post-run comparison with `HEAD` found zero added, removed or changed seed and vector rows. Bank outputs, vector files and release manifests matched `HEAD`. The six graph outputs listed in section 9 contained no removals or changes to existing nodes, edges or courses. Their regenerated copies were preserved in the handoff reports folder and the tracked files restored from Git.

The regen script now creates its own export directory and requires an unused scratch database. Shell syntax, all eight dry-run phases, protected database name rejection, and secret-free dry-run output passed. A real collision test preserved the existing scratch database's OID and removed the private export directory.

The comparison used the release worktree and the detached `pre-t103/base` at `a25d2c3f`, one suite at a time.

| Check | Release branch | Pinned base |
| --- | --- | --- |
| Top-level `kg` tests | 99 passed | 53 passed |
| `kg/gates` tests, including planted G3/G4 wrong keys | 27 passed | 27 passed |
| G4 recomputation CLI | All stored keys matched | All stored keys matched |
| `bank` | Initial run 372 passed, 3 failed, 50 skipped. The priority policy test passed after the fix. | 337 passed, 3 failed, 46 skipped |
| `kb/tests` | Initial run stopped after 86 passes. Split reruns completed the remaining ten ingest tests, 154 tests outside ingest, seed and trust, the isolated seed tests and both trust tests. Only the byte-for-byte seed round-trip failed. | 112 passed, 3 failed. The isolated reruns confirmed the two seed failures and both trust tests passed. |
| Isolated `test_seed.py` | 13 passed, 1 failed | 12 passed, 2 failed |
| Focused API checks for priority upgrades, course notes, graph adapter and retrieval port | 31 passed, 1 failed | 31 passed, 1 failed |
| Initial monolithic API run | At 12 minutes, 48 passed, 3 failed, 1 skipped. All three failures reproduced on the pinned base. | Stopped at 12 minutes with no suite total. Failure replay reproduced all three errors. |

The branch regression was in `_load_priority_items`. The v38 seed carries all 300 `priority_remaining` items, including 121 proposed items. The v37 upgrade treated all 300 as its 179-item batch and raised `ValueError: v37 additions differ from the packaged priority batch`. The fix selects the IDs in the pinned batch manifest. Both historical API upgrade tests and the family trust test passed. The 179 checked items and 121 proposed items retained their tiers and all rows stayed in the seed.

Pre-existing findings on the pinned base:

- `priority_ai` and `priority_software` seed-zero determinism checks differ only in item order. All 60 items per family match by ID and content. The base-only mock snapshot check passed on the release branch.
- The base seed parity check saw 27,521 nodes against 27,642 in graph JSON. It passed on the release branch. Both trees failed the byte-for-byte seed round trip. The branch diagnostic below identifies the current differences. The first base suite also hit a scratch-database schema lock during the trust check. The isolated trust tests passed on both trees.
- The API credit-edit check read the updated credits but selected the same semesters on both trees. Two Adobe credit-limit checks reproduced the unexpected response and missing `detail`. The score-replay check reproduced `AttributeError: 'World' object has no attribute 'path'`.

Retrieval used separate read-only, preloaded comparison databases and `EMBED_TIMEOUT_MS=10000`. Both runs had zero embedding fallbacks and zero candidate-bearing rows without cosines.

| Retrieval | Release branch | Pinned base |
| --- | --- | --- |
| Hits@3 at shipped floors | 67/86 | 68/86 |
| Hits@3 at chosen sweep floors | 68/86 | 69/86 |
| Gold hits in candidate pool | 79/86 | 79/86 |
| Off-topic leaks at shipped floors | 1 (`o01`) | 1 (`o01`) |

Both runs missed the shipped evaluator bars of 69 hits and 80 in-pool, and T103's 72-hit bar. The only additional miss at the chosen floors was `g032`, consistent with section 6. Ranking and shipped floors were unchanged. At the shipped floors, seven gold rows on each tree had no expected result in the candidate pool, and three had no expected candidate above its floor. A qualifying expected candidate finished outside the top three on nine branch rows and eight base rows. The extra branch miss was `g032`.

A fresh fetch confirmed the base was already included. Dropped the designated regen, test and comparison scratch databases and removed the detached base worktree and release worktree's duplicate `.env`. Before cleanup, both duplicate env files matched the original byte-for-byte. The original file and `kb_kbdata` were verified present afterward. The idle Postgres service was stopped.

After cleanup, a separate run of `prototype/api/tests/test_retrieval_port.py` against a fresh scratch database passed all 21 tests in 139.35 seconds. This covered the no-vector and retrieval-error fallbacks. The scratch database was dropped and the idle service stopped.

A fresh scratch-database round trip compared all 199,902 packaged seed rows across 96 files. The two byte differences on the current branch were `common/kg_answers.json` and `cs/kg_edges.json`. All 1,706 common answers matched by question ID and decoded field value, with zero additions, removals or duplicate IDs. Their row order differed. All 51,793 CS edges matched in order after parsing JSON numbers by value. Reloading Founder alone and exporting again left all 96 files byte-identical to the first database export. The scratch database was dropped and the idle service stopped.

A subsequent run of the hardened `kg/regen_all.sh` reached all eight phases. It exported 26,960 vectors with zero missing or newly embedded. Phase 8 reported `1 failed, 13 passed in 51.89s`. The sole failure was the byte-for-byte `test_seed_round_trip` assertion. Git showed no changes to packaged seed, vectors, bank outputs, gate reports or release manifests. The regenerated graph outputs and pytest diagnostics were preserved separately. The private export directory and scratch databases were removed.

The serial API runs exposed a course-change regression. The stream 4 merge replaced the ingest skill-index cache, but the API still called `locate._index.clear()` before synchronizing notes and replanning. Removed the obsolete call because the merged index reads course and skill metadata fresh. All four affected course-change tests passed on the pinned base and passed on the release branch after the fix (`a97bb2d0`). The simulation assertion `0 > 0` reproduced on both trees.

Through serial batch five, the branch logged 265 passes, six failures and 18 expected failures, counting the four verified course-change reruns as passes. The pinned base logged 232 passes, the same six failures and 18 expected failures. The targeted base replay reproduced the prerequisite assertion `0 == 2` and the paired egress check reproduced the default-versus-template assertion. These are partial totals. Several timed batches left cases unexecuted and the remaining batches continue serially.

Serial batch six added 60 branch passes and one failure in `test_goal_round_trip_preserves_the_learner_record`. The same test failed on the pinned base. The unchanged test still expects `World.path` for a SQLite connection, while the engine persists in Postgres.

Serial batch seven finished with 17 passes and one skip on each tree. Serial batch eight finished with 50 passes and the same three planner-lever failures on each tree: prerequisite-grade minutes, an offering change returning HTTP 409, and a first plan missing the expected course.

Serial batch nine passed on both trees (73 branch tests and 53 pinned-base tests). The ten observed failures through that batch all reproduced on both trees after the course-change fix.

The integration base advanced from `9deb8a30` to `420052dc` during the serial comparison. A merge-tree preflight against `a97bb2d0` completed without conflicts and preserved the seed, bank outputs, gate reports and release manifests. The base changes add Plux and model/fallback accounting. The current API comparison still uses the candidate above and the original `pre-t103/base` baseline. The updated integration base needs to be merged into the release branch and its affected paths rechecked after the running comparison releases the checkout.

Serial batch ten passed all 66 tests on the branch. Its pinned-base counterpart passed 65 and failed the guide fallback test with `NameError: name 'COVERED' is not defined`. Batch eleven finished with 16 passes and the same credit-replan assertion on both trees.

The detached `420052dc` merge preview matched the preflight tree. All 53 incoming Python files parsed, and four focused checks passed in 16.85 seconds. Those checks covered the v38 manifest, Plux fake-mode turn, lane defaults and fallback call-type registration. Five further checks passed against a fresh scratch database in 209.00 seconds. They covered the fallback counters, embedding failure accounting, retrieval fallback and a course change that takes effect and reverts. The preview scratch database was dropped.

Serial batch twelve passed all 43 branch tests and all 38 pinned-base tests. Batch thirteen passed all 47 tests on each tree. Batch fourteen finished with 20 passes and 28 skips on each tree.

Batch fifteen reached its 12-minute limit on both trees. It logged 43 passes on the branch and 7 on the pinned base. Both runs hit the same five flagging fixture errors because their scratch database names lacked the `funda_test` prefix. The final replay used fresh scratch databases with that prefix. Section 11 accounts for the remaining test IDs.

Batch sixteen finished with 193 passes on each tree and the same two study-hours edit failures. Both tests still read the removed SQLite `World.path` attribute.

Batch seventeen finished with 105 passes and 3 skips on the branch, and 99 passes and 1 skip on the pinned base. The tracing-off test failed on both trees because it ran before the first fixture created the scratch database. The final replay ran it after loading the scratch schema. The pinned-base collection found 1,028 test IDs and queued 89 without recorded outcomes for serial retries.

The first pinned-base retry group finished with five passes and three assessment-replay failures. All three accessed `World.path`. The branch retry reproduced all three.

The pinned-base flagging and tracing replay finished with 8 passes and 1 skip after creating the expected scratch database and loading its schema. Three pinned-base retry groups rejected selected speech test IDs because the harness normalized backslashes inside the parameters. The corrected harness normalizes only the file path. A separate pinned-base speech replay covered the 24 missing IDs. Branch batch eighteen passed all 3 tests and collected 1,093 test IDs. The branch queued 46 IDs for serial retries and replayed flagging and tracing separately.

The integration base advanced again to `695cb3a9`. The detached merge preview resolved one conflict in `course_changes.py`. It uses the base's shared `refresh_readers()` for both course changes and reset, with T103's removal of the obsolete ingest cache call. The preview preserved the tracked bank, graph, KB and seed trees byte-for-byte. All 75 incoming Python files parsed. Section 12 records the focused checks on its successor.

## 11. Completed API comparison

Ran 18 scheduled branch batches and 17 pinned-base batches serially. The comparison used the T103 code at `a97bb2d0` and the unchanged `pre-t103/base` at `a25d2c3f`. Checked the final logs against independent pytest collections on each tree. Replays supplied terminal outcomes for every collected ID, including the remaining speech cases after the retry harness was corrected. Module-level skips excluded by pytest collection are outside these per-ID totals.

| API result | T103 branch | Pinned base |
| --- | ---: | ---: |
| Collected and accounted for | 1,093 | 1,028 |
| Passed | 1,050 | 986 |
| Failed | 16 | 17 |
| Expected failures | 18 | 18 |
| Skipped | 9 | 7 |

The 16 branch failures all failed on the pinned base. The additional pinned-base failure is the guide fallback `COVERED` error, which passed on the branch. All five flagging fixture errors cleared on both trees when replayed with the expected scratch database name. The tracing-off test passed on both trees after the test fixture prepared the scratch schema. The base speech replay passed all 35 tests. All three score-replay failures from the first retry group matched the `World.path` error on both trees.

## 12. Integration base refresh

The next integration tip, `082b1d03`, added an architecture-document conflict to the course-change conflict from `695cb3a9`. The detached preview kept the base's architecture rewrite and moved the T103 review-status note into Engine and data. The course-change resolution kept the shared `refresh_readers()` and removed the stale `locate._index.clear()` call. The bank, graph, KB and seed trees matched the release branch byte-for-byte. The retrieval port and evaluator sources matched the prior preview.

All 153 incoming Python files parsed. Five smoke checks passed, covering the v38 manifest, Plux defaults, show-cards startup and the model-effort override. The scratch database run passed 10 checks, including course apply/revert, course-change log reset, retrieval fallback and Postgres card progress. The full reset test reported `{'public.p1_degraded': (1, 0)}` in its before/after row-count comparison. The detached `082b1d03` base replay ran the same seven cases through the full reset check. Six passed and the full reset check reproduced the exact assertion. The primary API comparison in section 11 used the original pinned base, `a25d2c3f`.

Merge commit `fa84ba80` took `082b1d03` into `wbs/4.2-stream4-release`. Its tree matched the tested preview apart from this audit. Verified that the temporary API and merge-preview worktrees and scratch databases from this task were removed. Verified the original environment file, the shared `work/` junction and `kb_kbdata` are present. The Postgres service stayed up while unrelated pytest processes were running.

## Tech lead handoff

Main records the product lead's selection of bank v51 (`wbs/4.5-bank-v51` at `ed284d0d`) as the stream 4 release in `ops/handoffs/2026-12-03-product-lead-stream4-signoff.md`. The evidence below applies to the v38 candidate. The v51 merge decision remains with the tech lead.

Candidate `fa84ba80` includes bank v38, the verified seed additions and the current integration base. Every collected API test ID was accounted for. All 16 branch failures reproduced on the pinned base, and the refreshed reset telemetry failure reproduced on `082b1d03`. The full regen retains the known byte-format seed failure, while the keyed comparison verified all 199,902 rows across 96 files.

Retrieval scored **67/86 on v38 and 68/86 on the pinned base**, with zero embedding fallbacks and a gate of **72/86**. The retrieval evaluator and packaged inputs match the tested v38 candidate. A passing rerun or explicit exception would be needed to release v38. The tech lead's note and goal status review remains open in this audit.

The handoff is published on `wbs/4.2-stream4-release`. Direct posting to the Entire trail is pending because the current login lacks access to `et/funda`.
