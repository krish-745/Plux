# Handoff: tech-pm's own tracks for the one-day build (tech-pm, 2026-12-01)

Plan: `2026-12-01-tech-pm-one-day-plan.md`. Stream 2 (truth). Paths: `evals/*` (except `evals/plux/*`, which this ops commit maps to stream 6), `docs/architecture/*`, `kb/src/kb/eval/*`. Trail #5. Tasks: T054 (contracts and integration), T055 (eval lab, admin and blocking evals).

## Green line (P0 rows marked G for you in the plan), and nothing else counts as green for you
R-001 clean-clone start, R-002 egress test, R-003 tested model in `.env.example`, R-004 LiteLLM pinned by hash, R-006 150 students with hidden keys, R-008 style never changes the plan, R-007 and R-036 verified on the base (they exist in the admin), R-013 determinism on 150 (with tech-2), R-050 lever suite, R-051 held-out seal. Plus: step zero, the contract file, the three merge windows and Docker (T054).

## Ladder (after green)
R-052 baselines and oracle share, R-053 judge presets, R-054 README and video (the last window), the admin eval-lab screens, the Professor gold-set rerun, frontend wiring, the claim-validator set review. tech-pm is the bottleneck in this plan, so use Haiku subagents for reading, diff review and test runs.

## Track A: first hour
1. **Step zero.** The base `wbs/2.5-prototype-1-1` has uncommitted work. Look at each file before staging. Do not sweep in `.claude/settings.json`, `.entire/settings.json`, `evals/out/*` or the untracked `frontend/`, `docs/blueprint/`, `evals/cohort/` without deciding on each. Push the branch so the others can start.
   Then, in the same step, merge `wbs/2.2-cohort-150` (1 conflict, `evals/__main__.py`) and `wbs/5.1-research` (3 conflicts) into the base. The base has neither the 132-student cohort nor `experiments/prototype_2/`, and tech-2's first runs need both. Push again, and tell tech-2 the base is ready.
2. **Contract freeze.** Write `docs/architecture/v2-contracts-2026-12-01.md`. It lists **endpoints only**: for each lane, the path, request, response and error shape, taken from what the screens call today (`prototype/web/lib/api.ts`, `use-api.ts`) and the lane handoffs. Tool schemas, the result shape and tables stay in `04h-contracts.md`, the one source of truth; the contract file points to it, never copies. Where the frontend needs something no lane builds, name the owner. When it is up, put a line in each task file (T050, T051, T052) so the owners see it when they open a session.
3. **Clock times.** Write W1, W2 and W3 as real clock times at the top of the plan handoff.
4. **Rename the clash.** Ask tech-3 to renumber their T042 (Plux evals) to T049. Their file, their commit.

## Track B: integration (T054), at W1, W2 and W3
- Merge order: data and docs (tech-1), engine (tech-2), agent (tech-3), admin and evals (you). Run `scripts/overlap-check.sh`, the lane tests and one smoke run each time. Revert a merge that turns the base red, and tell the owner.
- Trial merges into the base today: `6.2` and `1.3` clean; `2.2` one conflict (`evals/__main__.py`); `5.1` three; `6.1` four; `6.3` two (`ops/streams.yaml` and `.gitignore`); `4.1` fifty-nine (mostly `seed_data/`, tech-1 reconciles it first); `3.1`, `3.5` and `6.5` seventy-five to seventy-seven each (never merge whole; `evals/plux` and the `professor/` modules come by path).
- Review each lane's diff before merging: owned paths only, the egress rule, no model name in code, no keys.
- W3: clean-clone `docker compose up` for amd64 and arm64 (04g §5 builds both, so either reading of the platform rule passes), the image size against the 5 GB limit, LiteLLM pinned by hash, Langfuse off with no keys, `scripts/anonymity-check.sh`. Docker was tech-3's stream 7; tech-3 is on the agent today, so it is yours until a lead says otherwise.
- The old `Co-Authored-By` lines in five commits on main fail the anonymity check. Rewriting main's history is the tech lead's call; ask once, and do not rewrite on your own.

## Track C: evals and admin (T055)
Order: (1) the egress test for every call type (R-002, R-272, a hard constraint, blocking, no code exists today); (2) the harness the others build to: E2 no-creep and E3 forget (blocking), then the lever suite (R-050), determinism on 150 (R-013), the held-out seal (R-051); then the ladder items above.
- Fake mode by default. `--live` model runs only with the tech lead's budget yes.
- The live simulation writes to the real student record. Add a clear undo and a "this changes the real record" label before any demo.

## Track D: frontend wiring (small, ongoing)
As each lane's endpoint lands, check that the screen calling it still works against the contract file, so final integration has no surprises. The holo-card and design-prototype ports wait until after green.

## Cut list
The Board and trail rows (R-037, R-043, R-044, R-045) are in nobody's day, and voice, S3 memory and the talk and roleplay lanes go first from the ladder. Send the product lead this list at W2, not at the end.

## Also today: Adobe's eight use cases (T059)
The eight-case suite and the split screen are green for you, and R-053 moves from the ladder to green. Read `2026-12-01-tech-pm-adobe-eight-use-cases.md` and task T059. Put the suite after the egress test and the lever suite in Track C.

## Paste this into your session

```
I am tech-pm. Run the team-ops start. Then read ops/handoffs/2026-12-01-tech-pm-one-day-plan.md and ops/handoffs/2026-12-01-tech-pm-own-tracks.md on origin/main, and tasks T054 and T055 in ops/tasks/. Stream 2 paths only. Order: look at the uncommitted work on wbs/2.5-prototype-1-1 and commit it selectively, then write docs/architecture/v2-contracts-2026-12-01.md (endpoints only; 04h stays the source for schemas and tables), then set the W1, W2 and W3 clock times and run the merge windows. One worktree per track. Send reading, diff review and test runs to Haiku subagents. Run /advisor opus now and before each merge window and before the final one. Fake mode by default, no live model spend without the tech lead's yes. Never paste keys, student data or names; no Co-Authored-By lines.
```
