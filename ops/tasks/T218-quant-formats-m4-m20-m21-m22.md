---
id: T218
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
links: [T217, T039, T173, M4, M20, M21, M22, MOCK-01]
assigned_by: product-lead
updated: 2026-12-03
---
# T218: Quant formats: GRE quant mock (M4), Arena sprint (M21), Studio market making and proofs (M20, M22)

Run by: general_orch

**Why:** the Quant mock blueprint exists (`bank/mocks/blueprints/goal_quant.json`), but no GRE quant paper uses the 100-item selector (`bank/families/gre_quant/select.py`), M21 lives only inside the mock, and M20 and M22 aren't standalone Studio tasks (gap report 2026-12-03, gap 5; 03g:63-65, :91; 03:96).

**Do:** add a GRE quant blueprint and route for M4 and a quant-interview format; serve the M21 80-in-8 sprint as an Arena pool; publish M20 market-making scenarios and M22 proof problems as Studio tasks; after any mock, show each wrong item's teaching source from T216 (MOCK-01). Wire the Quant defaults (03g:91) through goal YAML and config, the planner and the to-do generator.

**Check first:** API tests for each format (blueprint shape, timing, grading), and the full Quant journey and cohort150 quant cards in `evals/students/` run end to end.

**Done when:** those tests and cards pass on the integration branch.

**Product lead's answers (3 Dec):**
- M20 market-making results **count toward mastery**, like the other formats.
- The GRE section-2 bands are accepted: easy under 5, medium 5 to 8, hard 9 and up (ours, not ETS's; label them as our estimate).
- Built on `wbs/5.36-quant-formats` (local, 104 offline tests, then 258 after merging 5.27); DB checks are queued until Docker is back.

**Built (3 Dec):** on `wbs/5.36-quant-formats` (`cdacc43a`, pushed, carries 5.27 `2c7e2a47`): GRE mock, Arena M21, Studio M20/M22 with M20 counting toward mastery, MOCK-01; Plux tests 242 pass. Waits on the DB checks in the queue, then the tech lead's merge.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
