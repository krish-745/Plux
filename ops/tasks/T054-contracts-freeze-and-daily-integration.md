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

