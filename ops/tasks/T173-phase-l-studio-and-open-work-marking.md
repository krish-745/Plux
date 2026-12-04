---
id: T173
type: task
owner: product-lead
status: doing
stream: 1
approver: tech-pm
plan: [L.4]
replaces: [T039, T083]
assigned_by: product-lead
updated: 2026-12-03
---
# T173: Phase L: Studio and open-work marking

**Built (3 Dec):** pushed on `wbs/5.39-t173-studio-marking` 1e5fcbac. All of it is in `wbs/5.27-engine-integration` (passes against the base's own failures only). Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge; team marks for the agreement harness.

**Why:** PLAN L.4. Open answers are marked by the fixed code recipe (E8, M1).

**Do:**
1. Studio, where students make things (old T039).
2. Wire open-work marking into mock, viva and role-play. Tune the recipe on 20–30 team-marked answers per kind first: more accepted phrasings, and a stuffing cap below the low band (§6, M1). No model grading (E8). This replaces old T083's rubric scoring.
3. Tech-pm checks agreement with the team's marks.

**Done when:**
- Agreement with team marks is recorded per kind, and no model call sets a score.

Outside the core, still built (N3, D022). It runs on its own branch behind a flag, off by default, and never changes a core path without the path owner's yes. It merges after the core gate is green, with the tech lead's yes. The product lead sets the order.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Added 2 Dec (product lead, PRD `10b`):** PRD `04e` §9 and `03g` STU-03 now match E8 (P2, R-391): a model may classify text against a reference list, code scores it, and a model's rubric reading never moves proof.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/1.17-studio`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T039, T083 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
