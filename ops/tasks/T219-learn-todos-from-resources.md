---
id: T219
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
links: [T212, T216, DAT-10, 04b, OUT-01]
assigned_by: product-lead
updated: 2026-12-03
---
# T219: Learn to-dos and outside practice drawn from resources

Run by: general_orch

**Why:** to-dos can show verified catalogue rows (`prototype/api/todos.py:133-146`) but fall back to a 30-minute default step when nothing matches (`engine2/fit_band.py:53-56`); there are no "5 problems from set X" or "lecture 7, 12:30-24:10" steps (04b:141-209, DAT-10, OUT-01..16).

**Do:** generate Learn to-dos by graph edges from the resources on a skill (chapter and page range from T212 chunks; video segment where timestamps exist), and outside-practice steps from pset and exercise sources with their solutions (V2 psets carry them), respecting the resource-style preference (03:232). No step for a `link`-only source without its URL.

**Check first:** an engine test: for a Founder, a Designer and a Quant skill with no notes, the to-do generator returns a sourced Learn step and a sourced practice step, never the default.

**Done when:** the test passes and `evals/` to-do eval shows the share of default steps falling for the deep-goal cards.

**Built (3 Dec):** on `wbs/6.17-source-todos-and-tools` (`3b3dcb18`, pushed, carries 5.27): Learn and practice to-dos drawn from resources with chapter, page and timestamps. Waits on the DB checks and the tech lead's merge.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
