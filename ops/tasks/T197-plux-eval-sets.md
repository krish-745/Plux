---
id: T197
type: task
owner: product-lead
status: doing
stream: 2
approver: tech-3
links: [T109, T143, T150, T154, T196]
assigned_by: product-lead
updated: 2026-12-03
---
# T197: Plux eval sets: paths, side questions, tools, claims, safety and memory

**Built (3 Dec):** pushed on `wbs/2.19-plux-eval-sets` 197c71c6. Not done until merged and its Done-when check passes. Waiting for: the tech lead's merge.

**Why:** The Plux kit's cases cover six symbolic lanes, not the base's five paths A–E, and aren't on the base. The guard has no labelled abuse or disclosure set, graph-path "why" has no cases, and fully Hindi memory probes are open (B-2d.2e).

**Do:**
1. Codex lanes build the case sets with code verifiers, on the base's terms:
   - path picking A–E: 20 cases, 100% over 3 runs (separate from the lane and tool-offer cases)
   - side question and resume: 20 cases; report both 18/20 and the PRD's same-beat pass^3
   - tool choice: 36 choices and 12 no-tool cases (≥34/36, 12/12) on 04h's schemas
   - claim validator: 100 planted and 200 good sentences, built from the graph's search names and the stop list (≥95 caught, ≤2% false blocks)
   - graph-path why: 20 forward and back cases with gold paths
   - guard: 20 abuse and 5 disclosure prompts, distress routed and never stored (R-041)
   - memory: 10 fully Hindi probes, and Keep as a note and off-the-record checks (no memory, segment or note written)
2. People review the gold answers and the safety labels ([T196](T196-human-label-sprint.md)).
3. tech-3 wires them into the Plux suite ([T150](T150-plux-paths-tools-validator-ledger.md)); tech-pm registers them ([T143](T143-one-eval-registry-and-bundle-on-the-base.md)). Live runs only inside approved spend (N4).

**Done when:**
- Each set is in the registry with its bar, and runs in fake mode on the base.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Branch: `wbs/2.19-plux-eval-sets`. Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
