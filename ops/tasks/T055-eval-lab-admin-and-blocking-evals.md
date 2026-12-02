---
id: T055
type: task
owner: tech-pm
status: superseded
superseded_by: [T143]
stream: 2
feeds: [6, 5, 4, 1]
assigned_by: tech-pm
links: [04g, 06, R-002, R-272, R-050, R-051, R-013, R-053, E2, E3]
updated: 2026-12-01
---
# T055: Egress test, blocking evals and the admin eval lab

> **Superseded on 2 Dec 2026 by [T143](T143-one-eval-registry-and-bundle-on-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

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

**Delivery prerequisites and decisions** — [T054](T054-contracts-freeze-and-daily-integration.md) pin, [T041](T041-deep-goal-source-map-collection.md) policy and active portions of [T050](T050-plux-v2-agent-skeleton-and-guardrails.md)/[T052](T052-wire-the-engine-in-shadow.md)/[T084](T084-consent-isolation-deletion-and-off-record-behavior.md) as needed

**Independent blocking lab and eval reproducibility**

**Rows:** R-002 R-006 R-008 R-036 R-050 R-051 R-052 R-272 R-275 R-373. **Owner:** tech-pm; relies on runtime/agent seam owners; no UI build.
- Goal/boundary: independent code checks, explicit skips, no release confidence from a display. Reuse `prototype/api/tests/test_egress.py:14`, T005, current generator and T037 gold; the former egress check stubs completion and isn't all-call coverage. Track app/runtime egress separately from provider-bound content policy (T041).
- Paths/base: `evals/*` and `docs/architecture/*`; runtime-test path expansion via stream 7. T054, T041, T052/T084, T059; admin integration in T064. Resolve 120/30 register vs 132/30 as built with both leads; can compare a named 120-dev subset without blessing promotion, never open final held-out to choose its members.
- Check S→F: run existing egress test against isolated Postgres, assert test didn't skip, then every fake call type with browser, workers and voice modes as shipped. Deny non-provider destinations; fake-provider capture excludes restricted payload/text, positive provider/local DB control works; E2 zero stored bait and E3 zero canary hits across 3×3 real-agent fake-provider turns. `python -m evals levers` on pinned dev bar, hold all style twins invariant; R-036 1/3/7/30 clock and log across modules, inspect named PS examples; running mechanism map reports every row, failure/skip non-green. Seal final manifest hash and fail on mutation/access by app; aggregate-only reports. R-052 run same-budget ours/plain/no-model plus independent oracle with version, label denominator-zero or proxy ceiling honestly. No live spend without approved budget; no broad threshold change based on final.
- Handoff: Engineering. Exact candidate, check bundle and explicit failed/blocked rows. Fallback egress regression + structure and sealed split tooling; no fake pass for integrated privacy or live benchmarks.
