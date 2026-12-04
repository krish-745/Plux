---
id: T221
type: task
owner: product-lead
status: doing
stream: 6
approver: tech-lead
links: [T216, T220, NB-09, MOCK-01, 03g]
assigned_by: product-lead
updated: 2026-12-03
---
# T221: Agent tools, prompts and YAML that expose sources: "learn this", Studio and "make me notes"

Run by: general_orch

**Why:** surfaces don't read teaching sources: no "learn this" after a mock or in Arena, Studio has no external reader (`prototype/api/studio/*`), and Notebook has no source-grounded "make me notes" (NB-09, 03:324). Agent tool contracts call everything "course notes" (`prototype/api/tools.py:82-84,258-266`).

**Do:** a `learn_this(item_id)` tool returning T216's teaching sources; a `source_passages(skill_id)` tool returning cited chunks with provenance (internal notes always; external per T220); goal YAML for Founder, Designer, Quant and UPSC naming their source sets; NB-09 drafting from cited chunks into Notebook citation blocks; Studio cases pulling Founder and Designer material.

**Check first:** tool tests (contract shape, provenance and citation present, `link`-only sources return a URL and no text) and a Plux eval case per deep goal.

**Done when:** the tests pass and the cases pass in `evals/plux/`.

**Built (3 Dec):** on `wbs/6.17-source-todos-and-tools` (`3b3dcb18`): learn_this, source_passages and make_notes on Plux and Professor, with external text behind P1_EXTERNAL_GROUNDING (off, T220). Tool descriptions were trimmed to stay under the 1,400-token budget, so the T225 cap decision now matters. Waits on the tech lead's merge.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
