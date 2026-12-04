---
id: T179
type: task
owner: product-lead
status: doing
stream: 1
replaces: [T040]
links: [T124, T126, T195, T196]
assigned_by: product-lead
updated: 2026-12-03
---
# T179: Deep-goal content packs and human labels

**Built (3 Dec):** pushed on `wbs/1.20-deep-goal-packs` c0ef8e2d. Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge; people for the prove cards that need a viva or a kappa rubric (named in kg/packs/cards.yaml).

**Why:** The six deep goals need content and human labels (old T040). Sources come only through T124's approved manifest.

**Do:**
1. Content packs per deep goal, with human labels from people.
2. Close or defer the seven learning-source gaps: Quant linear algebra and mental arithmetic, Designer laws of UX, Founder investor round, UPSC CSAT and interview, MS research and SOP.
3. Reconcile the 20 authored notes with the map's 30, and the Quant and GATE forms with v37 (the released GATE forms fail their format check).
4. Studio and role-play assets are [T195](T195-studio-role-play-and-viva-assets.md); labels are [T196](T196-human-label-sprint.md).

**Done when:**
- Each pack lists its sources from the manifest and its labels.
- Every goal card has a dated, usable learn source and a prove source, or an explicit defer.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Added 2 Dec (product lead, PRD `10b`):** content packs follow D7 and R-388: open licences the PS allows only; UPSC, GATE and NIOS stay links; our mocks copy the format, never the text.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T040 (kept for history, marked superseded).

3 Dec: built on wbs/1.20-deep-goal-packs 9c6d05b9: six packs, 42 cards, 11 notes filled; Quant and GATE fully covered; deferrals listed in kg/packs/README.md (await the T124 manifest); label slots empty for people.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
