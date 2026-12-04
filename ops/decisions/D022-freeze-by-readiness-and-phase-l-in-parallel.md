---
id: D022
type: decision
owner: product-lead
status: agreed
stream: 1
feeds: [2, 3, 4, 5, 6, 7]
links: [D008, D021, T149, T163, T170, T171, T172, T173, T174, T175, T176, T177]
updated: 2026-12-02
---
# D022: parts freeze when they're ready; phase L is built beside the core

**Agreed on 2 Dec by the product lead and the tech lead.** It replaces F11's date freeze and changes how PLAN phase L runs. The tech lead records it as a dated row in `docs/backend/DECISIONS.md` §6 on the base ([T149](../tasks/T149-finalise-the-whole-architecture-memory-first.md)); until that row lands, this file is the record.

## The decision

1. **Freeze by readiness, not by date.** Each part freezes when its gate is green, not at a fixed hour:
   - **Backend:** the merge gate (PLAN §3.1) and the cut-over gate (ARCHITECTURE §4.9) are green on the base.
   - **Data:** one stream 4 release on the base with seed parity, its gates run and a release manifest ([T103](../tasks/T103-one-stream-4-release-on-the-base.md)).
   - **Evals:** one registry and one result bundle on the base, failing closed ([T143](../tasks/T143-one-eval-registry-and-bundle-on-the-base.md)).
   - **Frontend:** wires frozen, every screen reading the backend, its tests green ([T163](../tasks/T163-freeze-the-frontend-when-its-gate-is-green.md)).

   The submission gate (PLAN §3.3) still has to pass by 6 Dec. PLAN §4's daily lines stay as targets, not triggers.

2. **Phase L sits outside the core and is still built.** N3 and §5 already said "not cut". L items are built now, in parallel, on their own branches, under three rules:
   - An L branch never changes a path the core gate depends on without the path owner's yes (D007).
   - An L item runs behind its own flag, off by default, and merges into the base after the core gate is green, with the tech lead's yes (E18).
   - The product lead sets the order (N3, D008).

3. **Voice stays under E14** until the tech lead brings it back ([T176](../tasks/T176-phase-l-voice.md)).

## Why

- A date freeze stops work that's ready and lets work that isn't ready slip through. A gate is the real test.
- Codex lanes and the product lead have capacity now. L work on separate branches doesn't compete with the core for the merge windows.
- The PS judges the whole product, and Board runtime, to-dos, talk and role-play and Studio are in PRD v2.

## What changes

- F11 reads: "Each part freezes when its gate is green; the submission gate must pass by 6 Dec."
- PLAN phase L reads: "Built in parallel off the core gate, behind flags; merges after the core gate is green, with the tech lead's yes."
- The architecture defines a seam for every L item now, not later ([T149](../tasks/T149-finalise-the-whole-architecture-memory-first.md)).
- More branches to track: [T181](../tasks/T181-nobody-works-blind.md) keeps `ops/branches.md` current.
