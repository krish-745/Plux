---
id: T191
type: task
owner: product-lead
status: doing
stream: 1
approver: tech-pm
links: [T161, T164, T170]
assigned_by: product-lead
updated: 2026-12-03
---
# T191: Feature readiness: one crosswalk from every feature to its data

**Built (3 Dec):** pushed on `wbs/1.18-feature-readiness` 8508e85e. Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** Every feature should feel complete, not just have a screen. The 2 Dec audit rated almost every feature thin: assets exist, but no table joins goal cards, skills, notes, scenes, questions and sources, and the frontend's sample cards don't match base skill ids.

**Do:**
1. Generate one crosswalk from the pinned release: goal card → skill or topic → note → scene → questions (by trust tier and band) → source. Explicit rows for gaps.
2. Per feature (onboarding, Today and Plan, Board, Arena, Notebook, You, Dock, Studio, deep goals, phase L), list its assets with count against need, quality (machine-checked, person-checked, unchecked) and the AI part, and give it a verdict: complete, thin or empty.
3. Decide the stock scene count: PRD and old T073 say 10, `/mvp` has 17 ([T170](T170-phase-l-board-runtime.md)).
4. Rerun at each merge window; the admin lab shows it ([T164](T164-admin-and-eval-lab-reads-the-bundle.md)).

**Done when:**
- One command rebuilds the crosswalk from the release; every feature has a verdict with counts; each gap names a ticket.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Added 2 Dec (product lead, PRD `10b`):** each surface feature reports a measured outcome with n: the Board (transfer to an unseen item), voice (transcript parity with text), Studio (criterion-level receipts), the economy (return to a due skill), the character (students find the evidence and the next step) (R-390). Nothing is cut; a feature without an outcome gets a ticket.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/1.18-feature-readiness`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
