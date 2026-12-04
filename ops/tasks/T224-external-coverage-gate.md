---
id: T224
type: task
owner: product-lead
status: doing
stream: 2
approver: tech-lead
links: [T093, T124, T211, T216, KG-02, PS-6]
assigned_by: product-lead
updated: 2026-12-03
---
# T224: External-coverage gate (PS §6 completeness number)

Run by: general_orch

**Why:** PS §6 (`docs/PS.md`, line 229) asks for the data we collected from institute and open sources, cited, with a completeness check. Today nothing counts how much of the data zips reached the product (gap report 2026-12-03, gap 2). `evals/source_coverage.py` exists but nothing gates on external coverage.

**Do:** extend T191's readiness crosswalk (`evals/readiness/` on `wbs/2.31-readiness-v55`) rather than starting a new report: add external-coverage rows that print, per graph and per zip folder (both External zips and the V2 `_index/manifest.csv`): files in the zip → held in `kg/<g>/ext/sources.json` (by sha256, after T211) → linked to ≥ 1 skill → text indexed (after T212) → licence recorded. Also per graph and item source: share of bank items with a teaching source by provenance (`internal`, `external_by_skill`, `external_by_search`) from T216. Write a JSON receipt the submission (T093/T159) can cite.

**Check first:** `evals/test_external_coverage.py` on a 10-file fixture zip index and a 3-graph fixture: asserts each funnel count and that a held file without a licence fails the gate.

**Done when:** the gate runs on the integration branch, prints before numbers today (cs, design, founder only; me, econ, common 0), fails on any held file without a licence, and its JSON receipt is listed in the submission data list.

**Built (3 Dec):** on `wbs/2.32-external-coverage-gate` (`7505c228`, pushed, carries 5.27): the external-coverage gate and its offline tests. The DB numbers wait for Docker.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
