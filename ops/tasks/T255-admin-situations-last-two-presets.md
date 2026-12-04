---
id: T255
type: task
owner: tech-pm
status: review
stream: 6
approver: tech-lead
links: [T059, T140, T188]
assigned_by: tech-lead
updated: 2026-12-04
---
# T255: Admin Situations: check all ten presets run, finish the last two

**Why:** On 17 Nov the Situations page ran 8 of 10 presets; 2 needed the behaviour simulator
(`ops/handoffs/2026-11-17-tech-pm-p11-console-done.md`). Nobody has recorded their status since.

**Do:**
1. Run all ten presets on the current base and list each: runs, fails, or blocked (with the reason).
2. Finish the two that need the behaviour simulator, or mark them blocked with what's missing.

**Done when:**
- A status note on this ticket lists all ten presets with their result on the current base.

**Base:** `origin/wbs/6.4-unified-backend`. Merges through the windows with the tech lead's yes (E18).

## Status note (4 Dec, tech-pm, base f1954543 of wbs/6.4-unified-backend, student S026, offline)
Pass 7: strong_honest, overclaimer, not_studying, slow, revision, repeats, hints_guesses.
Fail 1: admin_edit (plan version 30 stayed 30 after a score edit; no new version, so T7 is not firing on this base). Needs an owner.
Blocked 2: low_cgpa (no CGPA/backlog persona in the simulator, no credit-cap or backlog-within-4-weeks grader); exam_soon (T10 exam_near trigger is "named, not built", so no sprint week exists to check).
Run: pytest-style TestClient on POST /api/admin/situations/{key}/run. Nothing built; no code branch pushed.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-04 (tech-pm), status → review:** Done-when is met: the ten-preset note is above (7 pass, 1 fail, 2 blocked). Open for owners: `admin_edit` fails (no new plan version after an edit); `low_cgpa` has no simulator persona or grader; `exam_soon` has no exam-near trigger.
