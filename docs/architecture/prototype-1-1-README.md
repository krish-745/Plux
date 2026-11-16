# Prototype 1.1 plan: where to start reading

Branch `wbs/2.5-prototype-1-1`, stream 2 (tech-pm). Plan state as of 16 Nov. Nothing in Parts 3–6 is built yet. Part 2 (onboarding, diagnostic, evals) is built.

## Read in this order

| # | File | What it holds |
| --- | --- | --- |
| 1 | `prototype-1-1-plan.md` | The main plan. Part 1: prototype 1 against the PS. Part 2: onboarding, diagnostic and evals (built). Part 3: retrieval, RAG and sources (R0–R8, E5–E8). Verification list |
| 2 | `prototype-1-1-part4-behaviour.md` | Adapting to each student's behaviour: event capture (P0), the test panel (P1), numbers that adapt per student (P2), triggers (P3), mastery and retention (P4), onboarding v2 (P5) |
| 3 | `prototype-1-1-part5-admin-and-testing.md` | The admin console: cohort grid across all five graphs, student journeys, fast-forward, automated test suites, T020 status, **the whole release in one order with the proposed cut line** |
| 4 | `prototype-1-1-part6-llm-and-context.md` | tech-3's model door, context, memory and Professor gold eval; section F lists the lines it changes in Parts 3–5 |
| 5 | `prototype-1-1-part7-full-retrieval.md` | **Read this before reviewing the order.** Full retrieval (S0–S6, hybrid, RAG, page citations) is core; the 4.1 re-sync (now at 3f11a8f2, new migration 009); fresh-clone rules for vectors; ME scope; the core and after-core lists; slice targets for 23 Nov, 29 Nov and 4 Dec |

| 6 | `prototype-1-1-part8-review-and-revised-order.md` | **The review of all of the above (17 Nov), and the order now in force (section F).** Where the plan is weak, what other learning products do (with links), the PS line by line as Covered, Partial or Missing, one student through four moments, what the product team needs from the console, the order with acceptance criteria, and edge cases |

**Decided 17 Nov (tech-pm):** Part 8's order replaces Part 7's. Hybrid search waits for its own sweep. The Mechanical planner (C0) stays after core.

Part 4 also gained P6 on 17 Nov: what the student sees for each behaviour.

## Source documents (copied unchanged, for reference)

| File | From |
| --- | --- |
| `kg-retrieval-plan.md` | tech-1's retrieval plan (`wbs/4.1-knowledge-graphs` at 00ae118) |
| `kg-retrieval-plan-hybrid-update.md` | tech-1's 16 Nov update to hybrid search (item 3 missing as shared) |
| `adaptive-difficulty.md` | tech-2's adaptive difficulty proposal |
| `retention-pipeline.md` | tech-2's retention and revision pipeline |

Not in git: tech-2's `Engine-Loop-Improvements.pdf`, which Part 4 summarises with its labels.

## Decisions still open

| Question | Who |
| --- | --- |
| Test panel before Part 3, or after? | tech-pm |
| D019: which proof rule (V7, `d017`, fast-K) | tech-pm + tech lead |
| Move the prototype to tech-2's `i502` preset | tech-pm |
| Core is about 19 days for one person against about 14. tech-1 builds S0–S2 and S5–S6 in parallel, or something moves after core (Part 7) | tech-pm, with tech-1 |
| Nightly scheduled test run (spends tokens with the judge on) | tech-pm |
| Take tech-3's model door, context and memory now, or wait for 6.1 | tech lead |
| Embedding model: OpenAI `-large` (tech-1) vs local MiniLM (tech-3's D002) | tech lead |
| Judge model for the LLM grader | tech lead |
| One world per programme (C0), and ME goals | tech-2, tech-1, product lead |
| Levels shown to students, auto-archive, thinking fold, panel ships | product lead |
| Langfuse lab out of events-only mode | tech-3 |
| A Mechanical student with a software goal (the PRD's lead student). Default for speed: C0 stays after core and the demo leads with a CSE student. Other choice: bring C0 forward, about 2 days in stream 5's code | both leads, with tech-2 |
| Part 8's S1–S6 and Part 4's P6 (what the student sees), through D008 | product lead |
| Owners and dates for the 10 PS lines that are in no part (Part 8, section C) | both leads |

## Known facts checked on 16 Nov

- The prototype runs `d017` by default (`prototype/api/config.py:60`).
- Every real LiteLLM call with retries fails in the prototype image (`tenacity` missing). The one-line fix is in R0.
- `prototype/api/db.py` loads only the `cs` seed, and the 4.1 loader needs `common` first. The stack won't seed until R0.
- The lab's Langfuse is events-only, so there are no dataset runs.
