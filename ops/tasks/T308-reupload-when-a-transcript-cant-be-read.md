---
id: T308
type: task
owner: product-lead
status: open
stream: 1
approver: product-lead
links: [T205, T312]
assigned_by: tech-3
updated: 2026-12-06
---
# T308: Re-upload when a transcript can't be read

**Seen:** "I couldn't read that file. Type your CGPA instead, or skip." There's no way to try another file.

**Cause (v2-final c60151c8):** onboarding v4 reads the file after finish. On a failed or empty read, `readTranscript` (`frontend/src/riffs/onboarding/v4/Flow.tsx`) only offers Type CGPA or Skip. The failed read seen in testing was probably the old, invalid model key, so the read itself needs a fresh try.

**Done when:**
- A failed read offers **Upload another file**, Type CGPA and Skip, and says why it failed in plain words.
- A real transcript image reads with the current key (tech lead checks the read; counts only, no grades in the session).
