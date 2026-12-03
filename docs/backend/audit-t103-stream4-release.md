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

Not run: the wider `kg`, `bank` and `prototype/api` suites, and the G3, G4 and family checks, compared against the base. The machine ran out of memory.

## 5. Review status

Questions carry `trust` and the picker filters on it. Notes and goals do not carry status into Postgres. The analysis and the change that would close it are in `ARCHITECTURE.md` section 3, last rule. The tech lead reviews this seam.

## 6. Retrieval

`evals.retrieval_port` in this environment: base 62/86 hits@3, branch 59/86, bar 72. The helper's replay found the gap is two things.

- `x11` and `x12`: provider noise. The embedding call failed for those queries in the saved branch run. Fresh branch runs hit both, three times each.
- `g032`: real. Two notes that exist only on the branch (`n_csx03_50b042_9d402ccf`, `n_csx03_50b042_26a9c642`) take top-3 slots from the two expected notes, which sit at candidate positions 6 and 12 with cosines 0.69 and 0.60. Content-driven, deterministic, one row of 86.

Proposed fix (not applied; it changes ranking for the whole product, so it belongs to the retrieval owner and the tech lead): order floor-eligible notes by cosine within the note-first rule, in `prototype/api/retrieval_port.py:260-265` and the matching rule in `evals/retrieval_port/run.py:82-86`.

The 72 bar itself could not be reached or checked here because embedding calls fail intermittently (R5 in `audit-2026-12-01.md`), so both base and branch score about 60-62. Rerun on a machine with a stable provider before the merge. Expect the branch within about one row of the base.

## 7. Open before merging

- Rerun `evals.retrieval_port` with a stable provider (above).
- One-command regen: `kg/regen_all.sh` is written (scratch database, all six graphs, additive seed, vectors, gates, release, seed tests). It passes `sh -n` and `--dry-run` only. A real run needs Postgres and the embedding provider and has not been done, so run it once and check `git status` before trusting it.
- The wider test run against the base (section 4).
- The base is merged in up to `9deb8a30` (`25aa80e0`); those commits touch only `prototype/api` and `evals`. Merge again if it moves, and rerun the checks after the last merge.
- T104 (Codex v38) builds on this tree and starts after the merge.

## 8. Rollback

Merge into the base with `--no-ff` and no force. The pre-merge base SHA is recorded here: `a25d2c3f` at branch time. Reverting the merge is one `git revert -m 1 <merge commit>`. The inputs are pinned as tags `pre-t103/base`, `pre-t103/kg-v34`, `pre-t103/student` and `pre-t103/papers` on origin.
