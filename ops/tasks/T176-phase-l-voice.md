---
id: T176
type: task
owner: tech-3
status: open
stream: 3
approver: tech-lead
plan: [L.6]
replaces: [T053]
assigned_by: product-lead
updated: 2026-12-02
---
# T176: Phase L: voice

**Why:** PLAN L.6. E14: no voice-container or speech-model work until the tech lead brings it back. An STT harness was pushed on 2 Dec (`3.1-kb-ingest`); it waits behind E14. The organisers said on 2 Dec that an open-source speech model packaged in the Docker image is allowed (`docs/organiser-answers.md`); it counts toward the 5 GB image. The tech lead weighs that in deciding E14.

**Do:**
1. When the tech lead lifts E14, follow old T053's offline rules: baked weights, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, the same guard and claim checks as typed turns, and egress with voice on and off.

**Done when:**
- The tech lead lifts E14 with a §6 row, then the offline egress test passes with voice on.

Outside the core, still built (N3, D022). It runs on its own branch behind a flag, off by default, and never changes a core path without the path owner's yes. It merges after the core gate is green, with the tech lead's yes. The product lead sets the order.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T053 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
