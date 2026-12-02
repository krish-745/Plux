---
id: T055
type: task
owner: tech-pm
status: open
stream: 2
feeds: [6, 5, 4, 1]
assigned_by: tech-pm
links: [04g, 06, R-002, R-272, R-050, R-051, R-013, R-053, E2, E3]
updated: 2026-12-01
---
# T055: Egress test, blocking evals and the admin eval lab

Own plan: `ops/handoffs/2026-12-01-tech-pm-own-tracks.md`.

**Do, in order:** the egress test for every call type (R-002, R-272); the E2 no-creep and E3 forget checks (blocking); the lever suite, determinism on 150 and the held-out seal (R-050, R-013, R-051); review tech-3's claim-validator set in `evals/plux`; admin eval-lab screens (hidden students, model grid, results, Langfuse link); judge presets (R-053); rerun the Professor gold set.

**Done when:**
- The egress test fails if any call reaches a host other than the provider, and passes on the merged base.
- E2 finds 0 stored bait facts and E3 finds 0 canary hits across 3 by 3 runs, against tech-3's agent.
- The lever suite passes on 120 dev students and the held-out hash is in the repo.
- The admin eval lab shows a run and its result; the live simulation has an undo and a label that it changes the real record.
- All of this runs in fake mode with no key; live model runs only with the tech lead's yes.


## Note from tech-pm, 2026-12-01

"120 dev students" is out of date: the dev set is 132 (63 frozen + 69 from cohort 150) and the held-out set is 30, sealed in `evals/students/HELDOUT.sha256`. The lever suite and the invariants run on the 132.

## PRD v2 delivery check

**Independent blocking lab and eval reproducibility**

**Rows:** R-002 R-006 R-008 R-036 R-050 R-051 R-052 R-272 R-275 R-373. **Owner:** tech-pm; relies on runtime/agent seam owners; no UI build.
- Goal/boundary: independent code checks, explicit skips, no release confidence from a display. Reuse `prototype/api/tests/test_egress.py:14`, T005, current generator and T037 gold; the former egress check stubs completion and isn't all-call coverage. Track app/runtime egress separately from provider-bound content policy (T041).
- Paths/base: `evals/*` and `docs/architecture/*`; runtime-test path expansion via stream 7. T054, T041, T052/T084, T059; admin integration in T064. Resolve 120/30 register vs 132/30 as built with both leads; can compare a named 120-dev subset without blessing promotion, never open final held-out to choose its members.
- Check S→F: run existing egress test against isolated Postgres, assert test didn't skip, then every fake call type with browser, workers and voice modes as shipped. Deny non-provider destinations; fake-provider capture excludes restricted payload/text, positive provider/local DB control works; E2 zero stored bait and E3 zero canary hits across 3×3 real-agent fake-provider turns. `python -m evals levers` on pinned dev bar, hold all style twins invariant; R-036 1/3/7/30 clock and log across modules, inspect named PS examples; running mechanism map reports every row, failure/skip non-green. Seal final manifest hash and fail on mutation/access by app; aggregate-only reports. R-052 run same-budget ours/plain/no-model plus independent oracle with version, label denominator-zero or proxy ceiling honestly. No live spend without approved budget; no broad threshold change based on final.
- Handoff: Engineering. Exact candidate, check bundle and explicit failed/blocked rows. Fallback egress regression + structure and sealed split tooling; no fake pass for integrated privacy or live benchmarks.

## Data-quality audit on bank candidates

Run `python -m evals data_quality` against the same seed and bank manifest used by the candidate. Archive its exit status, report, per-unit denominators and exact item queues. Compare releases on the fixed ≥0.7 Software and AI skill sets and show new three-question units per goal alongside the absolute coverage. The report may mark coverage measurement as passed while coverage still misses the R-027 target. Carry unresolved human-review, sourcing and release conditions forward with T035 and T057.
## R-025 and R-170 development proof replay, 2026-12-02

The development accuracy verdict is **fail**. The published backend at `2904cc38` ran all 792 combinations of 132 development profiles, three seeds and two simulator variants for eight simulated weeks. The command was `python -m evals.proof_quality` in fake mode, using isolated PostgreSQL databases and temporary SQLite state. The [aggregate receipt](../handoffs/2026-12-02-false-proven-development.json) records the exact seeds, inputs and per-seed counts. The 30 held-out profiles remain sealed.

| Simulator | Seed | Live D019 false proofs / proofs | Engine 2 shadow false proofs / scored proofs |
| --- | ---: | ---: | ---: |
| sim-1 | 0 | 42/75 (56.0%) | 46/72 (63.9%) |
| sim-1 | 1 | 40/79 (50.6%) | 46/75 (61.3%) |
| sim-1 | 2 | 44/79 (55.7%) | 45/75 (60.0%) |
| sim-1 | All three | 126/233 (54.1%) | 137/222 (61.7%) |
| sim1b | 0 | 7/19 (36.8%) | 19/28 (67.9%) |
| sim1b | 1 | 4/18 (22.2%) | 22/30 (73.3%) |
| sim1b | 2 | 6/16 (37.5%) | 22/26 (84.6%) |
| sim1b | All three | 17/53 (32.1%) | 63/84 (75.0%) |

A proof is false when simulated mastery is below 0.80 immediately after the first proof-generating answer. The live rule drives the plan. The shadow rule observes the same ordered evidence and uses mean member truth for grouped units. The evaluation uses answers to gradable items issued at the start of each week and calls the production post-grade path. A synchronous control matched Engine 2’s persisted unit states after all 28 tested blocks. Shadow included 0 proofs whose grouped truth could not be scored.

There were 0 blocked profile replays and 0 rejected plan writes. The final independent verifier flagged 53 stored plans against the advanced end-of-run clock. That check compares the most recent saved plan with the later projected state. The aggregate report exposes those findings separately. The check counts also use different denominators. Live D019 counts submitted diagnostics. The shadow count includes diagnostics with positive evidence weight.

One development counterexample replayed twice. The live estimator proved a topic after nine distinct strong passes while simulated mastery was 0.714. The candidate initializes the live calibration without item-specific difficulty values. The proof result warrants reviewing that calibration and the exposure rule on development data before any held-out run.
