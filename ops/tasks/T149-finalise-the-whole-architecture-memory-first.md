---
id: T149
type: task
owner: tech-lead
status: done
stream: 6
priority: highest
approver: product-lead
plan: [B-0.3, B-2d.*]
links: [D021, D022, T161, T182]
assigned_by: product-lead
updated: 2026-12-03
---
# T149: Finalise the architecture of the whole project, memory first

**Why:** Top priority for the tech lead. Every lane builds from ARCHITECTURE.md and PLAN.md. Since the 1 Dec freeze, the base has changed (memory search on, five-path turn, T010 rows), D022 makes phase L parallel, and the frontend needs every feature as a route. The plan can't honestly say 100% until the architecture covers the whole project.

**Do:**
1. **Memory and context first.** Close every memory item below, so ARCHITECTURE and PLAN say memory is 100% designed and built, or name what's left with an owner.
2. **Then the rest of the whole project:** the agent turn, engine and data, the frontend as a window, evals, runtime, and a seam for each phase L item (D022).
3. Write D022 as a dated §6 row (freeze by readiness, phase L in parallel). Update F11 and PLAN phase L.
4. Fold in the drift the audit found. ARCHITECTURE and PLAN follow DECISIONS; PRD lines that differ go to [T182](T182-prd-v2-catches-up-with-the-tech-leads-register.md).
5. The items, from the 2 Dec audit (reports in the product lead's handoff). Each names a decision to record or a section to write:
   *Memory and context (first)*
   - **M1.** Context budget: publish the 04i block sizes (their maxima add up past 50K), the per-path subsets, the output reserve and a fixed shrink order. Say plainly that it replaces the old 8K envelope. Refresh memory on committed changes.
   - **M2.** Blocks 6, 7 and 3b: dated top 3–5 old turns on refer-back, never forgotten or off-record text; the per-question-type inputs for block 7; the session goal (3b) as a code proposal checked against the plan.
   - **M3.** Summary: eight headings, limits, exact dates and promises, a safe fallback, and true source spans. Pick a rolling summary or segments that keep provenance. Today the fallback scrub checks only `BLOCKED`.
   - **M4.** The four horizons (episode, confusion, life, follow-up, arc): a writer, reader and expiry for each; typed dates and TTLs; caps; ≤5 checked skill ids; consent for sensitive categories (today they're refused).
   - **M5.** Numbered corrections (I-602): confirm in chat or verify against exactly one unlocked fact; how pending corrections affect replies; what wins between edits, pins and engine facts.
   - **M6.** Follow-ups and the weekly arc: consented, dated, picked up once; the weekly first-open rebuild; the due order (exam, promise, to-do, life event, landmark). Flagged Board, to-do, milestone, talk and role-play use the same lifecycle.
   - **M7.** Forget and off the record: invalidate every derivative before saying done (turn text, old log snapshots, sibling rows, notes, vectors, summaries, cards, the arc, traces). Fence jobs against resurrection. Off the record deletes on exit or 30 minutes idle and leaves no extraction. Pass the KNW-34/35 canary across every store.
   - **M8.** Plux memory on the Postgres store: `remember` through the gate with turn provenance, `recall` scoped to the student, `forget` cascades; commit, abort and receipt timing. Reconcile the 04h limits (40/120/600) with the store's (60/150/600).
   - **M9.** Make the N10, F3 and §6 rows and PLAN match the live defaults (0.35, 0.65, 150 ms). The switch sweep starts at 0.70 (`evals/memory_switch/run.py:51`), so add 0.65. Decide whether the fully Hindi probe set gates the cut-over.

   *The agent turn*
   - **A1.** Separate the response paths A–E from the permission lanes (main, side, talk, off the record, role-play, system). Give each its tools, writes, latency and budget. Talk and role-play get flagged phase L seams. Say whether off the record is core.
   - **A2.** Define a round. The code allows 4 model calls (3 tool rounds plus a forced answer, `professor.py:1225`); ARCHITECTURE, 04c and 04i say 4 tool rounds. Pick one and set the tool-call ceiling.
   - **A3.** Complete the 12-tool table: strict arguments, the six error codes, a per-lane allowlist, each tool's staged write, and what an untrusted turn removes: every write tool, `remember` included (E17), unless a signed §6 row changes it. An untrusted side turn gets a test.
   - **A4.** The atomic write set per path (profile, check session, memory, proposal, recall metadata, jobs). Path D stays the only path with the tool loop and the ledger (§6, 1 Dec); whether a side turn may write is a §6 decision, not a default. Does a model fallback roll back the turn? Settle A2's round count before eval fixtures lock.
   - **A5.** Close O7: the claim lexicon, stop list, entity matching and four claim kinds, with the 95/100 and ≤2% bar on one validator entry point.
   - **A6.** A per-call table: timeout, retry, effort, input and output caps, fallback. Finish B-2d.3. Show the 500-call cap as built and the 300K-per-student cap as not built.
   - **A7.** One default model and exact provider id (E10 says Terra; the PRD picker says Luna). How the start-up probe gates tools, schemas, effort and the picker.
   - **A8.** Keep the five-group cut-over gate as a checklist with receipts; define route forwarding and the phase L merge gate.

   *Engine and data*
   - **E1.** One plan-change contract for every entry point (student tap through `_ui_change` after Merge-5, proposal approval, admin, evidence): preview, independent verify, save, audit and version, readback. §7's "only through proposals" is no longer true. The Adobe eight prove the five invariants.
   - **E2.** Keep feasible, infeasible and unknown or timeout apart through conflict minimisation (`is_feasible` turns a timeout into infeasible). Typed results for a missing CGPA (stored as 0.0 and still cut by `min_cgpa`, [T132](T132-unknown-cgpa-is-not-zero.md)), missing rules ("not published") and a request past the last term (today an empty plan saves as `status: plan`).
   - **E3.** State D017's proof rule and replay inputs, what a unit is, how levels and readiness relate to proof, and whether the 0.7 mastery cutoff is a separate rule. PRD 04e still recommends D019 ([T182](T182-prd-v2-catches-up-with-the-tech-leads-register.md)). Settle B-2c.4.
   - **E4.** The route inventory the merge added (goal switch, progress, levels, coverage, levers, engine2, ground, outside checks, livesim, mocks): owner, admin- or eval-only or student-facing, and which frontend logic each replaces (B-1.11).
   - **E5.** One release identity binding the graph export, bank manifest, vector model and coverage, seed and loader, with one producer and compatibility checks. v37 is the base today; unreviewed drafts stay out (Merge-7).
   - **E6.** Reset: which tables are kept, replayed or emptied, proven by row counts and a plan hash after edits, a course change and chat (B-1.5). Settle O1: one migration chain.
   - **E7.** Reconcile F8 (uploads later) with D022: the note-upload and source-intake seam, flag, storage, reset owner and gate. `kb/migrations/015_uploads.sql` exists; source intake isn't merged.

   *The whole project*
   - **W1.** Frontend as a window: a feature → route → status table (onboarding, Today and Plan, Board, Arena, Notebook, You, Dock, Admin and eval lab, Studio). A typed contract feed, plus a query and replay path for every action, with its owner. Decide whether 04h or an ARCHITECTURE manifest generates the types.
   - **W2.** Evals: one registry and bundle command that fails closed, a sealed held-out runner that gives out only aggregates, and the feed the eval lab reads. Keep code checks apart from calibrated judges.
   - **W3.** Runtime: the API's listen and published address (port 8001), Compose services, both architectures, what counts toward 5 GB (database, speech), egress per call type, and a voice-on test.
   - **W4.** Board commands: a typed command source, answers computed on the server, lints, repair and the stock fallback, replay, a flag. The browser renders and never decides an answer or writes evidence.
   - **W5.** Proactive to-dos: triggers, seed tables and validity fields, route, states (proposed, accepted, skipped, returned), flag. They stay proposed and never invent entities.
   - **W6.** Talk and role-play: flagged lane contracts, the local voice service under E14, fallback, the LiteLLM boundary. Role-play gets no plan-write tools.
   - **W7.** Studio: the Arena seam, workspace, artifact and report-card storage, the Notebook link, the E8 open-work recipe. An open rubric can't give Proven until its κ gate passes; only the engine applies evidence.
   - **W8.** Milestones: storage, trigger, query, edits and replay; how they fit the semester and week plans and the exam calendar without touching proof.
   - **W9.** F8 note uploads: route, metadata, ingestion and checks, ownership, retention, indexing, flag. Uploads never skip the source checks or send papers or student data out.
   - **W10.** The phase L "4–8 workers": job consumers or agent workers? Cap, lease, retry, owned tables, flag, write scope. They use the same validators and ledger, and never touch plan, proof or sealed evals directly.
   - **W11.** Swap the whole-document "Frozen v1.0" for D022's per-part gates (backend, data, evals, frontend), each with an owner, a command and a pass rule. The Plux cut-over stays a sub-gate.

**Done when:**
- ARCHITECTURE.md covers every row of the item list, or marks it decided-later with an owner.
- PLAN.md has a B-id for every build item and a seam for each L item.
- DECISIONS §6 has the D022 row and a row for each decision the list asks for.
- A fresh reader can find each PRD v2 feature's home in ARCHITECTURE (checked against [T161](T161-feature-contract-feed.md)'s feed).

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

## Notes

- 2026-12-03 tech-3 (from T108, Plux on the base, branch `wbs/3.6-plux-on-base`): three things for the register. (1) A6: 04g names the side call `side`; the base registry names it `side_question`. Plux uses `side_question` so the door accepts it. Pick one and have the PRD or the registry follow. (2) M4 and M8: 04h's `memory.TYPES` is 8 types; the base's `prototype/api/memory.py` has 4, so Plux's `remember` offers only those 4 until you decide. No eval case needs the other 4 yet. (3) `prototype/api/tests/test_egress.py` fails on the untouched base (`a25d2c3f`), along with 16 other tests in the engine and levers files. Same list with and without the Plux branch.

## Status note (3 Dec)
- Architecture v1.1 final. Merged 58c7ae9a (wbs/6.25-architecture-final). Left: nothing.
