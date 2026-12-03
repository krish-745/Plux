# T150 receipt: Plux paths, the 12 tools, the validator and the ledger

Branch `wbs/3.6-plux-on-base`, on top of `wbs/6.4-unified-backend`. Built by tech-3 on 3 Dec. Not pushed yet.

Plux now runs on the shared backend's real stores. Code labels every message with a path, the 12 tools read and write real data, one validator checks every sentence, and a turn's writes all land together or not at all. It stays at 12 tools until the tech lead rules on T149 A3.

## The five numbers

| What T150 asked for | Result | Check |
| --- | --- | --- |
| Path picking: 20 of 20, with no model calls | 24 of 24 on their path, 0 model calls | `evals.plux` paths suite, `test_guard_paths.py` |
| The 12 tool schemas, each with its refusal | 12 schemas in 1,397 of 1,400 tokens; every tool has a test for its happy case and its refusal | `test_tools_ported.py`, `test_tools_new.py`, `test_tools_base.py`, `evals.plux` budgets |
| Validator: at least 95 of 100 planted claims caught, at most 4 of 200 good ones blocked | All four kinds: 141 of 145 caught (97%), 0 of 245 blocked. Prerequisite alone: 96 of 100, 0 of 200 | `evals.plux` claim_validator |
| No write tools on an untrusted turn | Lanes 20 of 20 and untrusted 27 of 27, each passing 3 runs out of 3. `remember`, `start_check` and `start_modality` are now off too (E17) | `evals.plux` lanes and untrusted |
| A failure part-way through a turn leaves nothing behind | 0 turn rows, 0 cards, 0 memories, 0 jobs after a failure injected once all four were written | `test_ledger_base.py` on Postgres |

Adobe case 8 also goes through Plux now. A goal switch that can't fit says "it can't fit the total credit limit for semesters 3 to 8. Nothing was changed." No card gets made.

## What ran

- Plux tests: 137 of 137.
- `evals.plux` code tier: 8 pass, 2 only decided live, 1 fail. The fail is `memory_context`, which scores the model's own words, so the code tier can't pass it. It was failing before T150 too.
- `evals.privacy`: all five gates pass.
- Backend tests near what changed (context blocks, why notes, off the record, claims, guard, part 4 changes, levers): 66 pass and 3 fail. All three are lever tests (`test_levers_router.py`), and they fail the same way on a clean checkout of `wbs/6.4-unified-backend`. They were broken before this branch.
- Not run: the live tier (the $4 key ran out on 2 Dec) and the full backend suite (over an hour).

## Where this differs from the plan or PRD v2

The tech lead should look at these:

1. **Paths label messages; they don't route them (G-1).** DECISIONS §6 says every typed message goes to one agent. T150 asks for a path picker. `paths.pick()` labels each message A to E in code. Taps and a typed yes or no on an open card are handled in code (path A). Every other typed message goes to the one agent, and the label only adds context. Tech-3 made this call on 3 Dec.
2. **Some change kinds aren't supported here.** Kinds that exist only in 04h come back as `unsupported` on this backend. `revert` stays with the Undo button.
3. **`update_profile` never edits the record by itself.** A new value for hours or the goal becomes a change card, or it's blocked with the nearest value that works.
4. **`start_check` only shows the question.** It writes nothing. `start_modality` runs the M4 mock only.
5. **Plux cards are marked `student_request`.**
6. **The prerequisite claim check is off in the app until the word list (O7) is signed.** It turns on with `CLAIM_CHECK=1`. The proposal to sign is in `docs/backend/plux-O7-claim-lexicon-2026-12-03.md`. The rows for the three new claim kinds were generated from the rules, so they show the wiring works. They don't test paraphrases. The tech lead's O7 entry asked tech-3 to review the word list. That review changed `prototype/api/claims.py` and took the shared 580-sentence set (`evals.claims`) from 77% caught to 97.5%, with 0.6% wrongly blocked. On the held-out half it's 96.6% and 0%.
7. **Blocked replies use today's `blocked_by` shape (B-2a.9).** B-2c.3 isn't done. When it lands, `plux/explain.py` is the one file to change.
8. **3b is proposed fresh each turn.** Plux has no threads yet, and `session_goal.ensure` needs one.
9. **Ownership.** `ops/streams.yaml` puts `prototype/api/plux/*` under stream 6, but T150 says stream 3.
10. **Memory types.** The backend has 4 memory types. 04h has 8. This is already on T149.
11. **Files outside Plux changed.** `prototype/api/professor.py` now imports the guard and `CLAIMS_DONE` from Plux, so the old route keeps working. The O7 review changed the tech lead's `prototype/api/claims.py` and `prototype/api/tests/test_claims.py`. It's still off in the app until they sign.

## Commits

`223ec43b` (merge the backend in), `1b049c3c` (guard and paths), `8493922a` (paths A, B, C and E), `ade40d46` (6 ported tools), `006af064` (6 new tools), `e70c4b40` (validator), `f6084a06` (ledger), `96a24512` (context blocks), `5ae428e3` (blocked explanations).
