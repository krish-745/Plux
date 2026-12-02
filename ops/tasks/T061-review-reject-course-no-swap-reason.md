---
id: T061
type: task
owner: tech-2
status: superseded
superseded_by: [T101]
stream: 5
feeds: [2]
assigned_by: tech-pm
links: [R-050, T055]
updated: 2026-12-01
---
# T061: Review tech-pm's small change to reject_course

> **Superseded on 2 Dec 2026 by [T101](T101-merge-prototype-1-1-into-the-base.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

With a yes from tech-pm's session lead, tech-pm changed stream 5 code on `wbs/2.6-reject-course-reason`: when a rejected course gets no replacement, `reject_course` (`experiments/prototype_1/orchestrator.py`) now says why no course fits and what the student loses (`delta["no_swap"]`), instead of dropping it silently. Found by the lever suite (R-050) on S011 and S014.

**Done when:** tech-2 has read the diff and either keeps it, edits it, or reverts it, before W2 (21:00). It merges into the base at W1 (18:30) unless tech-2 says no first.

## Note from tech-pm, 2026-12-01 (after the change)

Merged into the base as 8963c3dd. Lever suite now: removed course 96/96. Please check two things: (1) the no-swap reason is a generic sentence ("prerequisites or free credits block a swap"); nobody proved that is the real cause for S011 (CSX09) and S014 (CSX08), and the plan came out one course shorter, so a solver miss is still possible; (2) `no_swap` is on the returned delta only, not on the delta saved to the store. Correction: that `test_real_data.py` IDE failure was not pre-existing. tech-pm's 5.1 merge (ddaf05d3) took 5.1's side of `orchestrator.py` and `verify.py` whole and dropped the base's `register`, `_dept` and `_ide_violations`. Fixed in 38d630cd, which keeps both sides; please glance at `reject_course`, where both sets of checks are now kept.

## PRD v2 delivery check

**Delivery prerequisites and decisions** — existing merge and review of actual persisted no-swap reason, supplies [T056](T056-adobe-cases-planner-and-engine-behaviour.md)/[T058](T058-adobe-cases-explanations-and-infeasible-reply.md)

**Review and persist the actual rejected-course reason**

**Rows:** No primary R-row; supports R-013/R-050 and PS adaptation override. **Owner:** tech-2, recorded; tech-pm supplies original failure fixtures.
- Goal/boundary: a rejected recommendation is retained with a verified alternative or the actual reason no swap fits. Code checks constraints and persists reason; model only explains.
- Paths/base: `38d630cd:experiments/prototype_1/orchestrator.py` and verifier, then named T054 active planner. The T061 note documents `8963c3dd`, generic cause, unsaved `no_swap` and corrected IDE merge regression; preserve existing owner's review and timing, do not auto-close.
- Check B→S: rerun R-050 removed-course 96 applicable and candidate verifier/IDE regression. For the two synthetic failures named in T061, enumerate feasible swaps from actual fixtures; test one real constraint block, one valid alternative and timeout/unknown not described as proved impossibility. Confirm exact reason and preserved rejection read back after reload, goal switch and no-op; stale proposal cannot silently restore it.
- Handoff: Adaptation. Owner accepts, edits or reverts via normal workflow after replay and gives relevant reason hashes to T056/T058/T059. Fallback run tiny oracle and persisted-read fixture without assuming the merged fix passed.
