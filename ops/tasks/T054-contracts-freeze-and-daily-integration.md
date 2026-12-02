---
id: T054
type: task
owner: tech-pm
status: superseded
superseded_by: [T100, T111]
stream: 2
feeds: [4, 5, 6]
assigned_by: tech-pm
links: [04h, D007, T027]
updated: 2026-12-02
---
# T054: Freeze the contracts, then merge every lane into the base three times a day

> **Superseded on 2 Dec 2026 by [T100](T100-pin-the-base-on-main.md), [T111](T111-one-green-line-at-every-window.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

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

**Candidate record (tech-pm, 2026-12-02), the fallback pin until the tech lead names the shared candidate:**
- Pinned base: `origin/wbs/2.5-prototype-1-1` at `38d630cd`. It holds the contract push `d58d21c6` and the integration merge `38d630cd`.
- Not in it, and why:
  - `e9a6d702` (`wbs/4.1-base-reconcile`, stream 4): it adds 4 prototype test failures that the base doesn't have, caused by the R-039 figure filter (tech-1 handoff, late update). A red merge gets reverted, so it waits on the leads' R-039 call (status).
  - `247c83ca` (`wbs/6.4-unified-backend`, `wbs/6.6-backend-base`): waits on the tech lead and tech-3 choosing the active backend (status).
  - GATE families: only `wbs/4.1-families-v2`, never the four `wbs/4.1-gate-*` branches. Not on origin yet.
  - `0aac00bc` (4.1 tip): comes in with the stream 4 merge, not on its own.
- Next window, once a lead says yes: start `kb-db-1`, then run only the 5 named prototype failures on the base and on the merge result (the full run ran the laptop out of memory), and run the overlap check once, saved to a file.
