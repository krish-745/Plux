---
date: 2026-11-13
handle: tech-pm
stream: 2
branch: wbs/2.3-architecture-v1
task: none
feeds: [1, 3, 4, 5, 6, 7]
---
# Handoff: Professor turn (4B) wiring and integration docs

## What changed
- **UI merged into the harness branch:** I merged `origin/wbs/1.1-ui-prototype` into `wbs/2.2-harness` (75a1931), so the frontend runs from that branch.
- **Three docs pushed to `wbs/2.3-architecture-v1`** (86589c5):
  - **`docs/architecture/ProfessorTurn_v1_wiring.md`:** how the frontend plugs into 4B. It covers the frontend hooks, the naming gaps between the frontend and the engine, the wider Q10 picture, the Board and dock gaps, and a build order.
  - **`docs/architecture/ProfessorTurn_integration_v1.md`:** 4B against every layer:
    - 4A Knowledge: tables, retrieval, and the read API it needs;
    - 4C Engine: function logic, missing functions, interim stand-ins;
    - the LLM gateway and the tables 4B needs;
    - the seven steps wired to functions, with four worked flows;
    - six id lists, the named students across layers, evals and PS-gate risks;
    - 15 drift rows and the slice-1 build order.
  - **`docs/architecture/ProfessorTurn_v1.md`:** pointers to both, Q10 split into two goals, six new open questions, and the 4A and 4C labels fixed.

## Half-done
- **Nothing is decided.** The drift rows (integration §13) and wiring §8's questions need their owners.
- **Unchecked facts:** facts the integration doc marks "reported" came from read-only survey agents. Nobody re-checked them.

## Next
1. **Q10 first.** The tech lead and product lead decide it, then the per-ask skill map in the T008 scene schema (integration drift 15).
2. **File tasks to their owners:**
   - one id list (streams 5 and 1);
   - the 4A read API and misconceptions (stream 4);
   - the Mechanical catalogue (stream 3);
   - one gateway (stream 6);
   - the 4B tables (stream 7).
3. **Proposed check:** a `predev` guard in `frontend/package.json`. A branch switch to `main` today left `frontend/` with no `app/`, and `pnpm dev` failed with an unclear error. File it to stream 1.
