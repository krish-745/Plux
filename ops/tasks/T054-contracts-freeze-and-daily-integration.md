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

**Delivery prerequisites and decisions** — **start by pinning** current candidate, close with lane receipts and [T062](T062-boot-reset-and-measure-the-actual-image-set.md) reset

**Name, freeze and attest the integration candidate**

**Rows:** Integration dependency for the whole batch; existing task, no requirements double-counted. **Owner:** tech-pm for coordination; tech lead chooses the active backend/runtime with tech-3; product lead owns frontend choice.
- Goal/boundary: one versioned student record and reachable API for independent replay; existing step-zero push `d58d21c6` and contract are reusable. Candidate inputs on 1 Dec are integration `38d630cd`, graph reconcile `e9a6d702` (tech-1 handoff), and unified backend `247c83ca`. Treat each observed result as specific to its input commit until the tech lead pins the shared candidate. Don't substitute branch-tip presence for integration acceptance.
- Paths/base: `docs/architecture/*`, release manifest/evals in stream 2; shared router and platform changes go via path owners. Amend existing contract to name runtime entrypoint, current versus planned routes, active planner/agent and reset authority, candidate/seed/bank and policy SHA, fixture inputs and typed success/empty/error/fallback/no-op. Reconcile `prototype/web` handoff with product lead without changing `/mvp`.
- Check S: fresh isolated start on named ref, load fixture and fetch student plan, route/mount assertions (proposed route can't count), run overlap check and applicable lane checks, then replay a real edit and read after reload. Compare original and post-reset state via T062; assert a stale head/contract/seed cannot satisfy a recorded replay. Record each integration window by candidate, failures, affected reruns, and acknowledgment from each path owner.
- Handoff: Engineering. Contract and candidate record unlock T056/T059/T062, no merge or push authorized by this review. Fallback pin base and smoke fixture while tech lead settles ownership/seam.
