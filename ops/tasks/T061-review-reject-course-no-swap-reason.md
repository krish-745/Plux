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

## Note from tech-pm, 2026-12-01 (after the change)

Merged into the base as 8963c3dd. Lever suite now: removed course 96/96. Please check two things: (1) the no-swap reason is a generic sentence ("prerequisites or free credits block a swap"); nobody proved that is the real cause for S011 (CSX09) and S014 (CSX08), and the plan came out one course shorter, so a solver miss is still possible; (2) `no_swap` is on the returned delta only, not on the delta saved to the store. Also seen: `test_real_data.py::test_ide_never_comes_from_the_students_own_department` fails on the base before this change.
