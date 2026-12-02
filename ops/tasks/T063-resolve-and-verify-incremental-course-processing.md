---
id: T063
type: task
owner: null
status: superseded
superseded_by: [T106]
stream: 7
feeds: []
assigned_by: product-lead
links: [T054, T062]
updated: 2026-12-01
---
# T063: Resolve and verify incremental course processing

> **Superseded on 2 Dec 2026 by [T106](T106-port-the-course-skill-mapper-onto-the-base-pipeline.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Delivery prerequisites and decisions** — Product lead hold vs endterm; tech lead owner/seam; [T054](T054-contracts-freeze-and-daily-integration.md) pin and [T062](T062-boot-reset-and-measure-the-actual-image-set.md) reset boundary, Adobe 4 independent

**Rows:** Endterm Q-NEWCOURSE (outside the R register). **Owner:** UNASSIGNED pending product-lead hold/scope ruling and tech-lead runtime owner.
- Goal/boundary: a published course or material change refreshes only affected catalogue, graph/search and plans; never confuses “unmapped” with parsed. Reuse `9ca0000c:prototype/api/course_changes.py` and its tests, already present on `247c83ca`; no duplicate build or whole-branch merge justified by this ticket. Code validates diffs/refresh and permissions; any tagging suggestion is verified and source-allowed.
- Paths/base: owning runtime adapter on T054 and graph helpers through T034 owner. T062 decides bench reset vs judge reset; case 4 proceeds independently in T056. Product lead reconciles explicit hold vs endterm must-have; tech lead selects reuse path and failure/rollback stance. No new scope or merge until approved.
- Check B→S: run `pytest prototype/api/tests/test_course_changes.py` on branch with isolated DB, then replay same preview/apply/reload/revert against approved adapter if reopened. Verify one changed course only, source/edges/vectors or word fallback, affected plans checked and unaffected plan hashes stable; invalid batch writes nothing; failed follow-up honest and restart retry idempotent. Test trusted source, unmapped source and provider unavailable independently.
- Handoff: Data/Adaptation. Report branch/current behavior separately, and effect of omission to T093. Fallback produce path-by-path overlap + no-write fixture without integrating expansion.
