---
date: 2026-11-12
handle: tech-pm
stream: 2
branch: wbs/2.2-harness
task: T005, T010 X00
feeds: [3, 4, 5, 6, 7]
---
# Handoff: eval harness, events.yaml and simulator X00

## What changed
- `wbs/2.2-harness` (pushed, linked to trail #5). It stacks on `wbs/2.1-synthetic-profiles` and renames 2.1's ids (journey `product` to `founder`, two cards) to match the engine sample, so 2.1 must not merge alone.
- `python -m evals` runs the students check, sim-1 validity (nine checks, all pass), the `events.yaml` check and the 13 measures. Exit 1 only on a stream-2 failure. Results go to `evals/out/results.json`.
- `evals/events.yaml`: ADP-01..11 with tiers. 12 actions are `tier_source: PRD`, each with a quoted table phrase; 7 are `proposed`. Every fixture has a `must` predicate that is checked. ADP-07 and ADP-10 are `weak`, because N01 has no elective or exam field.
- M-07 (needs `ENGINE_PATH` set to a checkout of `wbs/5.1-research`): `diagnose("gaps")` gives 4 questions, usable 37% vs a 16% baseline, on 15 one-leaf cards, engine 54f24cc.
- On main: T005 set to doing, an X00 status note on T010, and the stream 2 row in `status.md`.

## Half-done
- Trail findings are not posted. The active Entire login (`in.auth.entire.io`) has no access to et/funda. Post M-07 on trail #3 and X00 status on #5 once the login is fixed. The text is in `evals/README.md`.
- The recovery validity check sits at 0.821 against a bar of 0.8, which is fragile.

## Next
- Product lead: confirm the 7 proposed tiers. Leads: say which next-step rule stands (D009 or HOME-09). Tech-2 and tech-lead: agree the "usable diagnosis" definition (0.15).
- Tech-2 before the 17 Nov freeze: do the experiments need prerequisite links or leaf-level truth in the simulator? Asked in T010, no separate task filed.
- T005 remainder: move the gold sets out of `kb/src/kb/eval/` (with tech-3); the CSE data-quality report.
- T003: remove the old Co-Authored-By lines from history. About 10 old commits still fail `scripts/anonymity-check.sh`.
