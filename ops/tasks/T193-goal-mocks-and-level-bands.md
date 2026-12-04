---
id: T193
type: task
owner: product-lead
status: doing
stream: 5
approver: tech-lead
links: [T136, T138, T192]
assigned_by: product-lead
updated: 2026-12-03
---
# T193: Goal-format mocks and level-band receipts

**Built (3 Dec):** pushed on `wbs/5.33-t193-engine-on-bank` cfe216df, `wbs/5.47-canvas-range-grading` 4110b45b, `wbs/4.5-bank-v55` ad0d660a. Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** Only Quant and GATE have mock forms (three each), and the released GATE forms fail their format check. Levels need two distinct items per band and two hard passes for Advanced, but the 1–10 to 4–16 band mapping is untested.

**Do:**
1. Map each declared goal to its mock blueprint (PRD `02` and `03g`) and build forms from checked items, graded on the server.
2. Write band-count receipts per goal unit and replay the distinct-pass and Advanced rules. A band without supply shows no level.
3. The band mapping and the Advanced rule go into the decision packet ([T136](T136-decision-packet-for-levels-proof-and-review-timing.md)).

**Done when:**
- Each goal has a form matching its blueprint with every item keyed; band receipts exist per unit; no level is shown without supporting items.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/5.22-goal-mocks`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
