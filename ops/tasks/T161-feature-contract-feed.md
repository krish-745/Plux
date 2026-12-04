---
id: T161
type: task
owner: tech-pm
status: doing
stream: 2
approver: product-lead
plan: [B-1.3]
links: [T100, T162]
assigned_by: product-lead
updated: 2026-12-04
---
# T161: Feature contract feed: every PRD v2 feature, its route and its status

**Why:** The frontend has to know every feature and whether it's built, in shadow, later or not built. `/mvp` makes zero API calls today.

**Do:**
1. One file on the base, regenerated at each window from the backend's OpenAPI plus a short hand table. For each PRD v2 feature: route, schema, status, screen.
2. Routes that don't exist yet: Notebook block and version, Studio, Board commands, Arena and modality. Each gets an owner or a phase L ticket.
3. Codex lanes may draft it; tech-pm owns it, and the product lead reviews.

**Done when:**
- Every PRD v2 feature has a row, every `/mvp` screen maps to rows, and it's regenerated at each window.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.17-contract-feed`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Note 2026-12-03 (tech-pm):** First draft on `wbs/2.17-contract-feed`: 264 of 264 PRD v2 requirements and 32 of 32 /mvp screens mapped, deterministic generator. **Product lead**: review the hand map. Regenerate per the T181 refresh rule (only when the base SHA moves).

**Note 2026-12-03 (tech-pm):** Feed regenerated on `wbs/2.17-contract-feed` at base `9deb8a30` (only the base line changed, `--check` clean; needs the pruned-image venv with fastapi>=0.110). Regenerate again after the 17:00 window if the base moves.

**Note 2026-12-04 (tech-pm), status → doing:** Feed built on `wbs/2.17-contract-feed` (264 of 264 requirements, 32 of 32 screens). **Review asked of the product lead:** check the hand map. tech-pm regenerates it at each window.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-05 (tech-pm orchestrator):** Feed regenerated at base `7622ecb5` on `wbs/2.17-feed-refresh-o` (97ed0a26; needs the repo `.venv`, fastapi 0.163; the system python's 0.103 fails).
