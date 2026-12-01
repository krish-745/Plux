---
id: T061
type: task
owner: tech-2
status: open
stream: 5
feeds: [2]
assigned_by: tech-pm
links: [R-050, T055]
updated: 2026-12-01
---
# T061: Review tech-pm's small change to reject_course

With a yes from tech-pm's session lead, tech-pm changed stream 5 code on `wbs/2.6-reject-course-reason`: when a rejected course gets no replacement, `reject_course` (`experiments/prototype_1/orchestrator.py`) now says why no course fits and what the student loses (`delta["no_swap"]`), instead of dropping it silently. Found by the lever suite (R-050) on S011 and S014.

**Done when:** tech-2 has read the diff and either keeps it, edits it, or reverts it, before W2 (21:00). It merges into the base at W1 (18:30) unless tech-2 says no first.
