---
id: T307
type: task
owner: tech-lead
status: open
stream: 6
approver: tech-lead
links: [T308]
assigned_by: tech-3
updated: 2026-12-06
---
# T307: Check free text before it's saved

**Seen:** onboarding's pass line takes anything. "goonnn" and "linkdin stalking" both went onto the pass ("On your pass").

**Cause (v2-final c60151c8):** onboarding v4 only trims the "about" line to 120 characters (`frontend/src/riffs/onboarding/v4/Flow.tsx`, the about step). The server's `save_about` (`prototype/api/onboarding_v4.py`) saves it as it is, and the model then writes the pass from it.

**Done when:**
- Every free-text answer is checked on the server: a minimum length, a gibberish check and a safety screen.
- Plux asks again instead of saving a rejected answer (the copy is the product lead's).
- A test covers "goonnn".
