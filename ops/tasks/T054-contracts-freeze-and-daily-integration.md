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
- Handoff: Engineering. Contract and candidate record unlock T056/T059/T062, no merge or push authorized by this review. (1 Dec history: the fallback pin base and smoke fixture while the tech lead settled ownership; settled by D021, see the candidate record below.)

**Candidate record (tech-pm, 2 Dec 2026, replaces the 1 Dec fallback pin):**
- Pinned base: `origin/wbs/6.4-unified-backend` at `a25d2c3f53f5b73e2b8be684c9fd482cf0d7a693` ([D021](../decisions/D021-one-backend-base.md)). The tech lead chose it; Merge-1 took prototype 1.1 and the Codex line into it. There is no prototype fallback: `wbs/2.5-prototype-1-1` (`38d630cd`) is frozen history, and `scripts/base-check.sh` fails a branch that carries it without the base.
- Contract file: `docs/architecture/v2-contracts-2026-12-01.md` has been on the base since Merge-1. The version re-pinned to this SHA, with every route the base serves listed by lane, is on `wbs/2.9-pin-base` ([T100](T100-pin-the-base-on-main.md)) and lands at the next window with the tech lead's yes.
- Still open on the base, not part of this pin: the merge gate B-1.6 to B-1.9 ([T101](T101-merge-prototype-1-1-into-the-base.md)), Plux routes ([T108](T108-port-the-plux-skeleton-onto-the-base.md)), the stream 4 release ([T103](T103-one-stream-4-release-on-the-base.md)).
- Next pin: when the base moves, change the SHA here and in the contract file's `Base:` line. Run `git rev-parse origin/wbs/6.4-unified-backend` first.
