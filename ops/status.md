---
id: status
type: status
updated: 2026-12-04
---
# Status

The one live snapshot of where we are. Agents update it in place when a number or a stage changes; history lives in Git.

> **Sprint mode today (3 Dec, until 22:00 IST):** finish every PRD v2 ticket today, working fast and cheap. Rules: top of `CLAUDE.md`. Refining starts 4 Dec.

## 4 Dec: what landed today

On the base (`wbs/6.4-unified-backend`), and on main through this release:
- base bdc7dc3d: quant mock forms restored (3a8b83c2 had removed them; release-backed build_form is the follow-up for the bank owner).
- base 72bc3330: bank v52/v53 merged (tech-1's recut + T125 questions, release rebuilt; see reports/BANK-V53.md).
- T225 tool cap: done (74ae3d47).
- T228 Plux retrieval and memory: done (68aed5e5).
- T151 cut-over switch: done (45f2a7e3). `PLUX_CUTOVER` is on in compose, so the web app talks to the agent.
- T151 cut-over actions: landed (665a4086). The agent's plan changes get the Change card, a typed "go ahead" or "no" answers it, and the agent's shows reach the web app as actions.
- Agent parity for practice, `/btw` and role play (AG-practice): landed (b20b5d33). No ticket of its own.
- Agent deadlines (P0-agent-deadlines): landed (f9087539). No ticket of its own.
- Adobe infeasible-limit fix: done. The first fix (7fc0821b), then the general one (f98e0ffa): any credit limit that leaves no plan is refused, and the lowest workable limit is computed. No ticket of its own.
- T033 rules: the tables landed on the base (fa240808). Still doing: T199, then the twin and PER-01 read the cut-off from a row.
- T120 alignment: done (679f1a33).
- T112 egress: done (f8b82610).
- The end-to-end journey test (`test_e2e_journey.py`) passes on the agent path: step 7, a plan change by chat, now runs on the fake model with a scripted agent (e00038bc).
- T161 contract feed: regenerated on the base (61f54d15).
- T145/T190 labels: the joint labels are merged and G-EDGE AI&DS passes; T190 ships 406 of 494 drafts (843304a5).
- T191 readiness crosswalk: runs on bank v55 (a178d4d0).
- Known test gap: 8 eval tests call the `git` binary, which the test image lacks, so they fail there with FileNotFoundError. On a dev machine they pass.
- T183 survey summary: on the base (0112954b), with the survey's impact on PRD v2 and real vs synthetic deltas for DQ-16. The usefulness check still needs people to run it.
- Board demo: a one-page demo of the generative Board on the real agent (`demo/board-1page`, `/demo/board` behind `FUNDA_DEMO_BOARD=1`). For the tech lead to try; not for the product.

## Health check 4 Dec

From a full test run on the base (679f1a33). The bank activation finding is on T104 and the retrieval test finding is on T123.
- **Quant-mock output missing:** `bank/mocks/out/quant_form_1.json` isn't in the checkout, so 12 tests fail with FileNotFoundError: `test_quant_mock`, `test_programme_goal_matrix` and `test_learner_runtime`. One cause: the generated file needs to be tracked or built in the test image. No ticket owns it yet.
- **Fixed (903d4263):** the privacy receipt eval now gives the Professor a separate fact, so the single shared Forget really runs, and it checks that the other fact stays. The no-floor leak test stubs `_cosines` with its two-argument signature. `test_cutover_receipt` and `test_llm_leaks` should pass again.
- **Not traced yet:**
  - `test_pg_graph`: after an admin edits a course's credits, the next plan's semesters differ from what the test expects.
  - `test_sources`: the economics seed returns an empty list.
  - `test_s6_flags`: 5 tests error during setup; these may come from the same bank activation gap as T104.

## Knowledge graph data decision

On 2026-12-03, the product lead confirmed that all data for the final product knowledge graph has already been obtained and no more data will be collected. Continue knowledge graph and deep-goal work with the available data; do not wait for T124, a new approved source list, or further collection. Existing source, licence and privacy restrictions still apply. See T124 and T126.

**Update, 3 Dec evening (product lead):** two more zips that had been collected earlier but never handed over arrived today and are in scope: `More Data V2(External)` (Quant, UPSC, GATE core branches; licence per file) and `More Data(Internal)` (about 600 teaching files: notes, slides, tutorials, past papers). Still no *new* collection. Use them selectively (gap report §7). tech-1's V2 intake on `wbs/4.1-knowledge-graphs` is the base for T213 and T214, so don't redo it. Internal copyrighted books are `internal_only` and never ship. Gap report: `ops/handoffs/2026-12-03-external-material-gap.md`; tickets T211-T224.

## Phase

```yaml
submission_deadline: 2026-12-06
phase: core          # PRD v2 (docs/prd_v2/) is the target; prototype 1.1 is frozen history
integration_base: origin/wbs/6.4-unified-backend   # D021; the line ops/branches.md carries
freeze: by readiness # D022: each part freezes when its gate is green; the submission gate passes by 6 Dec
```

- **Truth, in order:** PS and the organisers' answers and end-term guidelines (`docs/organiser-answers.md`, 2 Dec) → the tech lead's `docs/backend/DECISIONS.md` (with its dated §6 rows) and `PLAN.md` on the base → D021 and D022 → PRD v2 → tickets. A dated decision beats an older doc line until the doc catches up (T182).
- **Tickets:** T100 and up, written on 2 Dec to match the tech lead's register. Older tickets are marked superseded and point to their replacements.
- **Branches:** `ops/branches.md` names the base and every live branch, by stream. Read it before you branch; run `scripts/base-check.sh` before your first commit.

## Freeze gates (D022)

| Part | Gate | Ticket | Now |
| --- | --- | --- | --- |
| Architecture | ARCHITECTURE and PLAN cover the whole project, memory first; a seam for every phase L item | T149 (tech lead, highest) | Audit running 2 Dec |
| Backend | Merge gate (PLAN §3.1) and cut-over gate (ARCHITECTURE §4.9) green on the base | T101, T150, T151 | Base at `a25d2c3f`: Merge-1 took prototype 1.1 and the Codex line on 2 Dec; gate checks B-1.6 to B-1.9 open |
| Data | One stream 4 release on the base: seed parity, gates, manifest | T103, T104 | The base has Codex's bank v37; tech-1's v34 line is separate; seed parity fails (27,188 vs 28,917). **Reserved: bank v56 = ext Quant release** (T217, `wbs/4.10-quant-serve`, ext_orch, 3 Dec); nobody else cuts a v56 |
| Evals | One registry and bundle on the base, failing closed | T143, T109 | Codex's evals are on the base (Merge-1); T089 and T090 still outside; one lever hides NOT_IMPLEMENTED under PASS |
| Frontend | Wires frozen, every screen on routes, Vitest green | T160, T162, T163 | `/mvp` on sample data, zero API calls, 3 Vitest failures |
| Submission | PLAN §3.3 | T157, T158, T159 | — |

## Workstreams

Set by D007. One owner per stream; paths in `ops/streams.yaml`; branches `wbs/<stream>.<package>-<slug>`.

| WBS | Stream | Owner | Today (2 Dec) | Tickets |
| --- | --- | --- | --- | --- |
| 1 | Product and UI | product-lead | Frontend with Claude; engine, data and eval hill climbs through Codex lanes; stream 5 build; phase L order; the data behind every feature; the submission pack | Frontend: T113, T160, T162–T164. Engine (stream 5): T107, T130–T139, T165–T167, T198, T199. Data and evals: T104, T123, T142, T144, T145, T185, T190–T197. Phase L: T170, T171, T173–T175, T178, T179. Team and PS: T180, T182–T184, T187 |
| 2 | Truth (evals, integration) | tech-pm | Pin the base on main, port the harnesses, settle the Codex leftovers, one green line, the Adobe suite, the contract feed, the PS journey bundle | T100, T109–T112, T140, T141, T143, T157, T161, T181, T188 |
| 3 | Sources and the agent | tech-3 | Port the Plux skeleton onto the base, then paths and tools; one source path | T108, T124, T150, T172, T176 |
| 4 | Graph and retrieval | tech-1 | One stream 4 release on the base, `ground()` on the base | T103, T105 (with tech lead), T106, T120, T121, T125, T126 |
| 5 | Algorithms | product-lead runs the build (Codex); tech-2 is companion | tech-2 owns no tickets: tests the loop, the maths and the data on `wbs/5.lab-*` branches that never merge, and proposes changes ([brief](handoffs/2026-12-02-tech-2-companion.md)). The orchestrator surfaces findings | T107, T130–T139, T144 (product-lead); tech-2 reviews |
| 6 | Backend and Plux sign-off | tech-lead | Finalise the architecture, memory first ([T149](tasks/T149-finalise-the-whole-architecture-memory-first.md), highest); close the merge gate after Merge-1; approvals at each window | T149, T101, T102, T105, T151–T156, T158, T159, T177, T186 |
| 7 | Runtime and platform | tech-3 (PLAN gives harden to tech-pm) | Image, egress, both architectures | T157 (tech-pm), T112 |

## Ambition levels

Pick a level per stream on purpose. The mistake is mixing them: polishing motion (level 3) while the basics still sometimes break (level 1).

| Level | Name | What it means here | Mindset | You know you're here when |
| --- | --- | --- | --- | --- |
| 1 | Floor | Meets every PS requirement and runs on a clean machine | **Make it work.** Cut anything not required; boring tech; no polish | `docker compose up` works, the core journey runs for one goal, every hard-constraint box is ticked |
| 2 | Contender | Correct and evidenced; a judge can't find a hole | **Make it right.** Evals, sources, edge cases, real student evidence behind every feature | Evals green on all profiles; 20+ coded interviews; every fact traceable |
| 3 | Winner | One memorable moment per rubric line; the story lands in 4 minutes | **Make it unforgettable.** Taste, motion, narrative; ruthless editing of the demo | Strangers remember a specific moment a day later; a usability test with 5+ students is smooth |
| 4 | Beyond | Adobe could imagine piloting it | **Make it matter.** Distribution, fit, a credible next step | A judge asks "what would it take to run this with real students?" |

## Counts

| What | Count |
| --- | --- |
| Interviews coded | 0 |
| Survey responses | 97 received, 92 usable |

## Open questions

Settled since the last snapshot, so removed: the active backend (N1, D021, Merge-1), Q-ENGINE (N5, Merge-2), T090 live spend (N4: not approved), voice (E14), the one-day cut list (N3 and D022), the date freeze (D022), engine2 shadow (Merge-4: off), O3 (tech-3 took T033), the 5 GB cap (organisers, 2 Dec: total image size under 5 GB; seed data and volumes extra, about 2 GB soft; T157). On 2 Dec the product lead also settled O8, D014, D016, D018, the student's meaning of "Proven" and the Mechanical-software case, and approved the PS audit's PRD changes, new-course processing as P0 among them (`docs/prd_v2/10b-decisions-2026-12-02.md`).

| Question | Owner | Meanwhile |
| --- | --- | --- |
| New-course processing is P0 (product lead, 2 Dec; PRD `10b` P1, R-379): the backend seam for adding a mapped or unmapped course, used by the next question | tech-lead with tech-1 | T106, T186 |
| PRD `10b` changes that touch the backend: proof by code only (P2, matches E8), reset clears admin edits (P7), the next request reads the edit (P8) | tech-lead | Tickets follow `10b`; a §6 row where DECISIONS differs |
| Reset: F10 keeps `p1_course_changes` across a reset; the organisers say a reset clears admin changes, user history and conversations | tech-lead | T153 builds the organisers' reading; a §6 row updates F10 |
| Voice: the organisers allow an open-source speech model inside the image (counts toward 5 GB); E14 still defers voice | tech-lead | E14 holds until a §6 row; T176 |
| Tool rounds: E2 says up to 4 tool rounds; the code allows 4 model calls (3 tool rounds plus forced text) | tech-lead | T149 states one |
| R-039 figure rule, and whether it's 4 or 5 regression tests | tech-lead with tech-1 | T105 |
| The tool set: tech-3's line moved to 14 typed tools (`check_change` into `propose_change(dry_run)`) and caps of 17; 04h and F7/E17 say 12 | tech-lead | 12 stand on the base; T149 A3 |
| The four Codex branches Merge-1 left out (B-1.10) | tech-lead | T110 packets |
| O4: the Advanced-level conflict (T045) | tech-lead | Levels as 04e §5–6; packet in T136 |
| D019 (the proof rule) | tech-lead and tech-2 (the student's meaning of "Proven" is settled: PRD `10b` D5) | D017 live (F4, Merge-3: Codex's D019 default failed the false-Proven bar); packet in T136 |
| API port 8001 isn't bound to localhost | tech-lead | T112 |
| D008 sign-off (how ideas reach the PRD) | tech-lead | Product lead said yes 12 Nov |
| O1 migration chain, O5 old `Co-Authored-By` history, O7 claim lexicon, O9 key rotation | tech-lead | DECISIONS §4 |
