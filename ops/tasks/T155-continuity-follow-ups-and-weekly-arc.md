---
id: T155
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-3
replaces: [T085]
assigned_by: product-lead
updated: 2026-12-02
---
# T155: Continuity, consented follow-ups and the weekly arc

**Why:** 03f's horizons: in-turn, session, 14-day and long-running, with typed expiry.

**Do:**
1. Build durable memory horizons, dated follow-ups the student agreed to, and a weekly-arc rebuild on the base's memory store (old T085).
2. If the tech lead puts this outside the core, it moves to phase L under D022.

**Done when:**
- The no-creep and forget evals stay at 0 ([T141](T141-no-creep-and-forget-evals.md)), and a follow-up fires only with consent.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T085 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
