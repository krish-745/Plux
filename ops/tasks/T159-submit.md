---
id: T159
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-pm
plan: [B-4.1, B-4.2, B-4.3]
replaces: [T003, T093]
assigned_by: product-lead
updated: 2026-12-02
---
# T159: Submit

**Why:** PLAN phase 4. The anonymity history question is O5.

**Do:**
1. `scripts/anonymity-check.sh` passes; settle O5 (old T003).
2. Tech-pm tags the submission snapshot from the base.
3. Push and merge to main with the tech lead's yes.

**Done when:**
- The submission gate (PLAN §3.3) passes and the snapshot is tagged.
- The candidate names which web app Compose serves and its commit: 6.4's pages (Merge-6) unless an approved cut-over to `/mvp` ([T113](T113-land-the-frontend-on-main.md), [T162](T162-wire-mvp-to-the-backend.md)) is signed. The demo video and UX document show that same app.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T003, T093 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
