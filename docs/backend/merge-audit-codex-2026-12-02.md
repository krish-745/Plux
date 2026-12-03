# Merge audit: codex/prd-v2-eval-stack into wbs/6.4-unified-backend (2 Dec 2026)

The merge commit is `4acbef08`, on branch `wbs/6.4-merge-codex`. 6.4 itself is unchanged until the merge passes its
tests (see "Next"). This file records what 6.4 was before, what it is now, and every call made in the merge.

## 1. Before and after

| | Before (6.4 at `a084a0de`) | After (`4acbef08`) |
| --- | --- | --- |
| Engine | `experiments/prototype_1_3`, Postgres `engine` schema | Same engine, plus codex's engine changes ported into it (§3) |
| Routes | 6.4's (lab, threads, memory, proposals, plan log, nudges, course changes, `/api/models`) | 6.4's routes plus codex's: livesim, quant mock, gate mock, levels, loop, levers, engine2, ground; 93 routes |
| App tables | 6.4's `p1_*`, `engine`, `llm` | Plus codex's `p1_outside_checks`, `p1_sim_batches`, `p1_week_log`, `p1_quant_mock`, `p1_gate_mock`, livesim and outside |
| Model gateway (T008), memory, context, threads, proposals, jobs | 6.4's | Unchanged: 6.4's |
| Question bank, graph releases and gates, seed data | 6.4's | codex's newer versions (bank v37, kg releases and gates, seed_data) |
| Students and evals | 63 seed students, 6.4's evals | Plus codex's cohort (`evals/students`, about 600 files), invariants, metamorphic, bank readiness, proof quality |
| Student web app | 6.4's | 6.4's (codex's restyle not taken) |

**Size of the change** (6.4 before → after), by area:

| Area | Files | Lines added / removed |
| --- | --- | --- |
| `evals/students` | 596 | +93,303 / −961 |
| `kg/releases` | 9 | +124,639 / 0 |
| `experiments/t020` | 63 | +17,981 / 0 |
| `experiments/prototype_1` | 61 | +13,675 / −29 |
| `prototype/api` | 92 | +10,691 / −303 |
| `seed_data` | 28 | +10,282 / −2,325 |
| `bank` | 98 | +9,981 / −205 |
| `docs/architecture` | 22 | +5,032 / 0 |
| `kg/cs` | 7 | +3,412 / −36,990 |
| `kg/gates` | 13 | +2,701 / −20 |
| `engine`, `app/planner`, `experiments/prototype_2`, `experiments/prototype_1_3` | 70 | +4,749 / −89 |
| Everything else (ops, tests, scripts, web, other evals) | about 270 | about +15,000 |

In all, about 1,318 files and +320,000 / −42,000 lines. Most of it is data: student profiles, graph releases, the bank.

## 2. What was merged

- **Merged:** `codex/prd-v2-eval-stack` (412 commits not on main or 6.4). It already contains every other codex
  branch except the four below.
- **Not merged:**
  - `codex/prd-v2-learning-loop`'s ~500 unreviewed question drafts;
  - `codex/prd-v2-source-intake`;
  - `codex/prd-v2-delivery-tracker`;
  - `codex/team-ops-branch-discovery`.

## 3. How it was merged, and the calls made

**Method.** 6.4 had copied `prototype/` from `wbs/2.5` on 21 Nov instead of branching from it, so 160 files showed as
"added on both sides". Each was merged three ways against the version of that file in codex's history closest to
6.4's copy. One shared base for all of them would have silently dropped 2.5 work that 6.4 never took (livesim). 147
merged cleanly, and 13 were resolved by hand.

**Engine (the biggest call).** 6.4 runs `experiments/prototype_1_3` (decision N5); codex had changed
`experiments/prototype_1`.
- codex's engine changes were ported onto `prototype_1_3`, same method, imports renamed. Ported: `transcript_rules.py`
  and its test, AssessmentProof, the trusted fast-K gate, unpassed prerequisites first, verify's compulsory-course
  check, and the macro, micro, kt_engine, kt_variants, narrate, realdata, schemas, settings and event_store changes.
- `orchestrator.reject_course`: codex's version kept. It does everything 6.4's did and also refuses dropping a backlog
  or compulsory core course.
- Not brought back: files 6.4 had deliberately removed (viewer build, fuzz_macro, kg3_count, two old tests, old docs).
- Every runtime, test and eval import of `experiments.prototype_1` now points at `prototype_1_3`.

**File by file (the 13 resolved by hand and the notable merges):**

| File | Kept |
| --- | --- |
| `prototype/api/db.py` | Both: 6.4's tables and migrations, plus codex's new tables and schemas |
| `prototype/api/engine.py` | 6.4's (Postgres via pgshim, no SQLite file), with codex's AssessmentProof |
| `prototype/api/main.py` | Both route sets. Goal change: 6.4's path (change log, undo, "Still true?" on memories) plus codex's 422 for an unknown goal and its blocked answer when no plan exists. **engine2 shadow: off by default** (codex had it on), per decision F5 |
| `prototype/api/retrieve.py` | codex's (stricter economics match), with the "through the model door" note restored |
| `prototype/api/mock.py` | 6.4's (it already had codex's "only server-gradable" rule) |
| `prototype/api/tests/test_egress.py` | codex's stronger outbound guard, set up for 6.4's no-key rule (T008) |
| `evals/suites.py` | Both |
| `prototype/web` (6 files) | 6.4's; codex's restyle of the plan, You and shell screens not taken; one missing import added |
| `.gitignore` | Cleaned: codex's side carried conflict markers from an old merge |
| Bank, graph releases and gates, seed data, evals, ops, onboarding, programmes, goal graphs, outside, gate mock, quant mock, engine2 | codex's, merged cleanly |

**Kept from 6.4 on purpose:**
- the proof rule preset stays `d017` (codex moved to `d019`, whose replays failed the false-Proven bar; F4 keeps D019
  open);
- no SQLite engine file or data-directory writes come back;
- untouched 6.4 modules: modeldoor (the T008 gateway), memory, context, threads, proposals, jobs, nudges, forget,
  copilot, tools, stream, open_marks, course_changes, lab, pgshim, planlog, degraded, speech and voice, `docs/backend`;
- the tracker's claim that `wbs/2.5` or `codex/prd-v2-verified-runtime` is the base is not taken (decision N1: 6.4 is).

## 4. Checked

- No unmerged files, no conflict markers, no SQLite files tracked.
- The merged app imports, with 93 routes, in a fresh environment built from `requirements.lock`.
- The 1 Dec credit-limit fix (`onboarding.nearest_headroom`) survived.
- Every AI call type in the merged app is in the gateway's call list, so none is blocked.
- Only the gateway, plus kb's offline graph-building and ingest tools, talk to LiteLLM directly.

## 5. Not yet checked, and risks

- **Tests:** `pytest prototype/api/tests` and the `prototype_1_3` tests were running at the time of writing.
- **Not run yet:** `evals.behaviour`, `evals.memory`, `evals.journey`, the Adobe eight-case suite, and the web type
  check.
- **Risks:**
  - codex tests now pointed at `prototype_1_3` may expect codex-only engine behaviour; the test run will show it;
  - the new seed rows' 768-size vectors are unchecked;
  - codex's onboarding changes merged cleanly but haven't been read by hand against 6.4's blocked reply and best
    credit limit.

## 6. Next

1. Finish the test run; fix anything red on `wbs/6.4-merge-codex`.
2. Run behaviour, memory, journey and the Adobe cases.
3. Move 6.4 forward to the merge. 6.4 is the merge's first parent, so this is a fast-forward with no new conflicts.
   Then push, with the tech lead's yes.
