---
id: T312
type: task
owner: product-lead
status: open
stream: 1
approver: product-lead
links: [T308]
assigned_by: tech-3
updated: 2026-12-06
---
# T312: Show progress while the plan is built

**Seen:** after "Build the plan", only "Plux is writing" shows for a long time.

**Cause (v2-final c60151c8):** in onboarding v4 (`frontend/src/riffs/onboarding/v4/Flow.tsx`), finishing (`finishLive`, where the model writes the pass, up to 30 s) and the transcript read (`readTranscript`) both run before the loader starts. The loader then plays after the work is done, on a fixed timer.

**Done when:**
- The loader starts the moment "Build the plan" is tapped.
- Each step ticks when the server finishes it: save, pass, transcript, plan (tech lead confirms the server can report each step).
