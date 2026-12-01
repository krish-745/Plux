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
