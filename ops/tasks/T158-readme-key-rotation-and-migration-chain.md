---
id: T158
type: task
owner: tech-lead
status: doing
stream: 6
plan: [B-3.4, B-3.5, B-3.7]
assigned_by: product-lead
updated: 2026-12-03
---
# T158: README, key rotation and the migration chain

**Why:** PLAN B-3.4, B-3.5, B-3.7; O1 and O9.

**Do:**
1. Write the README (run steps, data guide, the tuned models, ports, reset). It gets a `/humanizer` pass.
2. Rotate the OpenRouter key (O9); `.env` is never committed.
3. Answer O1 (Alembic or SQL migrations) as a §6 row.

**Done when:**
- The README matches `.env.example`, the old key is revoked, and the O1 row exists.
- PS §5's four variables (`LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE`, `EMBEDDING_MODEL`) override every default at runtime, and a scan of the source and the image finds no hard-coded provider value or secret.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

## Status note (3 Dec)
- Done: README and env scan (Q1, 499fd842). Open: key rotation at submission.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
