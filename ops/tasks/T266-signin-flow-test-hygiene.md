---
id: T266
type: task
owner: tech-3
status: open
stream: 7
approver: tech-lead
links: [T259, T260, T261, T262]
assigned_by: tech-3
updated: 2026-12-05
---
# T266: Sign-in, one flow across screens, test hygiene

**Why:** The first draft wires each screen alone. The student id comes from `?sid=`, then `localStorage funda.sid`, then the default S028 (`frontend/src/api/client.ts`): there is no sign-in. Screens don't link to each other.

**Do:**
1. Agree how a student is chosen (sign-in or picker) with the product lead and tech lead; replace the S028 default.
2. Link the flow: onboarding finish, then Today, Plan, Arena, Talk, all on the new student.
3. Clean the shared dev DB: test runs on 5 Dec made students U0001 to U0005 and used S028's mock (reset clears them).
4. Four tests fail before this work and still fail: `mvp/persist.test.ts` x2, `bot/motion-lock.test.ts`, `riffs/onboarding/v4/copy.test.ts` (needs `scripts/copy-lint.py` in the frontend's repo path). Fix or file to their owners.

**Done when:** a new student onboards and lands on their own Today, Plan and Arena with no URL edits; the frontend suite is green.

**Base:** `wbs/3.14-integration` (unified backend + V2 frontend, first-draft wiring done 5 Dec). Frontend paths are stream 1 (product lead): agree screen changes with the product lead. Lane reports: `/tmp/integ/reports/` on tech-3's machine; reviews by Opus and Gemini Neon. Codex wrote frontend code for this draft (user call, overriding the orchestrate rule).
