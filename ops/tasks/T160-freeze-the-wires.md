---
id: T160
type: task
owner: product-lead
status: open
stream: 1
replaces: [T042]
assigned_by: product-lead
updated: 2026-12-02
---
# T160: Freeze the wires

**Why:** `/mvp` gets built from frozen wires. The open UI calls are still open.

**Do:**
1. Choose the app frame (icon pill, side rail or word tabs) and one variant per screen in `/wires`.
2. Settle the Q-FRONT and Q-TRAIL drift in PRD register `10`, the admin kit sign-off, and the Arena and Notebook details.
3. Fallback wiring: what each screen shows when its route is degraded.

**Done when:**
- Every `/wires` screen has one chosen variant, and the PRD register has no open frontend question.

**Frontend:** built by the product lead with Claude. Codex may research and inventory; it never writes `frontend/` code.

**Added 2 Dec (product lead, PRD `10b`):** the week plan leads with cards, each labelled with its course and topic; progress rolls up micro-topic → topic → course; a course without a syllabus stays, marked "syllabus not written yet" (D018, D4). "Proven" follows D5 (`03` MOD-08).

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Replaces:** T042 (kept for history, marked superseded).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
