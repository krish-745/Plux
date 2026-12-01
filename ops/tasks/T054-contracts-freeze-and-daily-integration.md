---
id: T054
type: task
owner: tech-pm
status: doing
stream: 2
feeds: [4, 5, 6]
assigned_by: tech-pm
links: [04h, D007, T027]
updated: 2026-12-01
---
# T054: Freeze the contracts, then merge every lane into the base three times a day

Own plan: `ops/handoffs/2026-12-01-tech-pm-own-tracks.md`.

**Do:** commit the base's uncommitted work selectively; write `docs/architecture/v2-contracts-2026-12-01.md` from `prototype/web/lib/api.ts`, `use-api.ts` and `04h-contracts.md`; run merge windows at about 3, 6 and 9 hours; build and check Docker for amd64 and arm64.

**Done when:**
- The contract file lists every lane's endpoints and schemas, and the three owners have read it.
- Each window ends with `scripts/overlap-check.sh` clean, the lane tests passing and one smoke run of the app; a red merge is reverted.
- The final window: a clean-clone `docker compose up` works, the images are under 5 GB, LiteLLM is pinned by hash, Langfuse is off, and `scripts/anonymity-check.sh` passes or its blocker (the old `Co-Authored-By` commits) is with the tech lead.

## PRD v2 delivery check

**Name, freeze and attest the integration candidate**

**Rows:** Integration dependency for the whole batch. **Owner:** tech-pm coordinates. The tech lead and tech-3 choose the active backend. The product lead selected `frontend/` and `/mvp` in `1d15af5d`.
- Goal and boundary. Use one versioned student record and a reachable API for independent replay. The step-zero push `d58d21c6` and HTTP contract are reusable. Use the [candidate replay](../handoffs/2026-12-01-prd-v2-delivery-tracker.md#interrupted-comparison-and-recovery) to compare `247c83ca` with the recovered runtime. The tech lead still owns the shared runtime decision.
- Paths and contract. In `docs/architecture/*`, record the chosen runtime entry point, active planner, agent, reset authority, committed seed and bank revisions, learner identity and typed responses. Include success, empty, error, fallback and no-op states. Identify how the server resolves a signed-in learner or a synthetic demo fixture and where the admin boundary is enforced. `prototype/web` remains a reference for HTTP payloads. T065 owns the judged `/mvp` binding.
- Check S: fresh isolated start on named ref, load fixture and fetch student plan, route/mount assertions (proposed route can't count), run overlap check and applicable lane checks, then replay a real edit and read after reload. Compare original and post-reset state via T062; assert a stale head/contract/seed cannot satisfy a recorded replay. Record each integration window by candidate, failures, affected reruns, and acknowledgment from each path owner.
- Handoff: Engineering. Contract and candidate record unlock T056/T059/T062, no merge or push authorized by this review. Fallback pin base and smoke fixture while tech lead settles ownership/seam.

## Candidate decision for the tech lead and runtime owner

Review Entire branch `codex/prd-v2-verified-runtime` at `2904cc38` as the shared backend candidate. The FastAPI entry point is `prototype.api.main:app`. Prototype 1 writes the active plan and D019 evidence ledger to SQLite. PostgreSQL supplies the graph, bank and supporting runtime tables. Engine 2 observes the answer stream in shadow. The admin reset rebuilds the synthetic learner store and clears the prototype runtime tables against the loaded bank.

The [delivery tracker](../handoffs/2026-12-01-prd-v2-delivery-tracker.md#interrupted-comparison-and-recovery) records the route comparison, clean PostgreSQL replay and Adobe receipts. The recovered candidate includes the previously missing Quant, return check and planner routes. The tech lead and tech-3 need to record the selected commit, release bank and graph snapshot, reset authority and learner identity binding. The candidate currently resolves learners by the request path's learner ID and the tested OpenAPI lists 108 operations and declares no authentication scheme. Select and document the student and admin boundary before enabling the judged client binding.

## Academic data decisions

- **Cases 2 and 3.** T033 records tech-3 as the source owner and tech-1 as the seed loader. T057 records the active assignment as open. The tech lead and product lead need to confirm the active owner and date. The source owner must verify the applicable programme, official source, effective term, credit and slot boundaries, and the CGPA comparator and precision before tech-1 loads the rows. [T033](T033-minors-rules-online-credit.md)
- **Case 4.** T057 records tech-1 as the data owner. The remaining input is a cited term offering that differs from curriculum placement, with the affected programme and terms. Tech-2 and tech-pm can then replay the persisted update against outstanding plans and completed credit. [T057](T057-adobe-cases-data-behind-the-plan.md) [T059](T059-adobe-cases-eight-case-suite-and-split-screen.md)
- **Case 1.** T056 records tech-2 as the planner owner. The hours-only PATCH, persisted plan and independent verifier are covered. The runtime has no scheduled-exam field or exam-near hook in the weekly planner. The required-load fixture needs a persisted exam and mandatory-study source, and a shortfall result. Runtime `2dd50704` supplies the persisted per-card deferral cost. [T056](T056-adobe-cases-planner-and-engine-behaviour.md) [T059](T059-adobe-cases-eight-case-suite-and-split-screen.md)
