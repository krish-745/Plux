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
