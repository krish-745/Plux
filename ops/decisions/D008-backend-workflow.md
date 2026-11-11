---
id: D008
type: decision
date: 2026-11-11
owner: tech-lead
status: proposed (tech-lead signs off; slots marked EXP are settled by T010 on 2026-11-17)
evidence: docs/product.md sections 4, 8, 9; D001-D007; ops/handoffs/2026-11-11-product-lead-branch-reorg.md
---

# D008: The backend workflow

**Problem.** D007 gives every stream an owner, but nothing says how the streams' parts run together for one student. `wbs/5.1-research` has built a planner on its own stack, which differs from D001 and D005. Without one picture, each stream will build to its own.

**Decision.** One backend in five layers, three shared records and one event bus. The LLM proposes, code checks, and the student decides (`docs/product.md` principle 3). Where the best strategy isn't known yet, the slot is marked **EXP**, and T010 decides it by experiment.

## 1. The five layers

```
 OFFLINE BUILD (streams 3, 4)                         EVAL (stream 2)
 sources → registry → extract/OCR (D006)              simulator + gold sets + events.yaml
   → catalogue + rules as data → kg/*.json (reviewed)    gates every merge (trail findings)
   → build.py → Postgres: AGE graph + pgvector + FTS        ▲
   → question bank + tags + item difficulty                 │ runs against everything below
                     │ read-only at runtime                 │
 ┌───────────────────▼──────────────────────────────────────┴──────────────┐
 │ ONE POSTGRES (stream 7 runs it; each stream owns its tables)             │
 │  institute KG · student store · Evidence · Change · Fact · events        │
 └──────▲───────────────────────────▲──────────────────────────▲───────────┘
        │                           │                          │
 PROFESSOR TURN (stream 6)    ENGINE (stream 5)           WORKERS (5, 6, 7)
 guard → route → context →    pure functions, no LLM:     poll events:
 handler → validate → reply   check · plan · next_step ·  evidence→mastery→adapt
 (scene/components) → events  diagnose · update_mastery · session_end→memory
 LLM only via the gateway     adapt · forecast · fork     review clock · kb_changed→re-check
```

| Layer | Owner | Runs | Does |
|---|---|---|---|
| Offline build | 3, then 4 | Before shipping; again on admin edits | Turns raw files into the institute KG, the question bank and the retrieval index. Never at runtime |
| Store | 7 | Always | One Postgres 16 with AGE and pgvector (D005). Shared records in section 2 |
| Professor turn | 6 | Each student message or Board action | The only place a student's words reach an LLM |
| Engine | 5 | Called by the turn and the workers | Deterministic. Same state in, same result out |
| Workers | 5, 6, 7 | Background, on events | Everything that shouldn't make the student wait |
| Eval | 2 | Every merge and nightly | Simulator, gold sets, the 8.5 event script, plan validity |

## 2. Shared records and events (the only seams)

Streams meet only at the three records in `docs/product.md` 9.1, plus one `events` table. No stream writes another stream's tables.

| Record | Written by | Read by |
|---|---|---|
| **Evidence** | Engine (`record_evidence`), after a check is graded | Mastery, adaptation, You |
| **Change** | Engine (`adapt`); the turn only through `propose_change` | Desk, Plan, change cards |
| **Fact** | Turn (memory), after validation and read-back for constraints | Context assembly, planner |
| **events** | Anyone, append-only | Workers |

Events: `evidence_recorded`, `mastery_changed`, `goal_changed`, `constraint_added`, `hours_changed`, `grade_entered`, `step_skipped`, `session_ended`, `exam_near`, `kb_changed`, `review_due`. The full list with expected changes is `evals/events.yaml` (T005).

## 3. The Professor turn (stream 6)

1. **Guard**: injection, off-topic, academic integrity. Rules first, then a classifier.
2. **Route**: intent (learn, answer a check, ask why, change the plan, side question, chat). If confidence is low, ask a clarifying question.
3. **Context**: a short **student card** (goal, journeys, constraints, weak cards, open changes) is always included. Everything else is fetched by tool when needed: evidence, plan, KB passages, past sessions. The layout is set by **EXP P1**.
4. **Handler**: calls engine functions. It never computes a count, eligibility, a schedule or a grade with a key itself.
5. **Validate**: claim check (every code or number in the reply exists in the record it cites); the rule checker for any proposed change.
6. **Reply**: scene or components for the Board and the dock (schema in T008), plus citations. After a side question, return to the plan.
7. **Emit events.**

The harness pattern this follows: always-loaded memory stays small and the rest is fetched on demand; rules live in code (hooks), not prompts; autonomy tiers 0–3 work like permission modes, and tier 2 is "propose, then wait for yes".

## 4. The engine (stream 5)

Function names are fixed here; signatures come from T007.

| Function | Input → output | Strategy |
|---|---|---|
| `check(plan)` | plan → violations | Rules as data from stream 3. Fixed: pure code. The independent validator (planner phase 6) is the reference |
| `plan(student)` | student → plan | **EXP R1** (default: the CP-SAT planner over pruned candidates, with minimal conflict sets and verified repairs, planner phases 4–5; the LLM only parses goals and writes reasons) |
| `next_step(student, minutes)` | → one step | Fixed rule: review due > struggling prerequisite > lead journey's next core card |
| `diagnose(card)` / test-out | answers → belief | **EXP A3** (default: Elo-adaptive) |
| `update_mastery(evidence)` | → card belief and proof state | **EXP A1** (default: PRD bar, gated by a mastery probability) |
| `schedule_review(card)` | → due date | **EXP A2** (default: FSRS-style) |
| `adapt(event)` | → Change records | **EXP A4** (default: rule-triggered local patch → `check`) |
| `struggle(student, card)` | → step down or continue | **EXP A6** (default: PRD 8.5 protocol) |
| `forecast(student)` / `fork(student)` | → readiness by date | Monte Carlo over the mastery model |

Evidence is recorded per leaf skill and rolled up to cards (T007 default).

## 5. Who may decide what

| Decision | LLM | Code | Student |
|---|---|---|---|
| Course eligibility, credits, prerequisites, schedule | — | ✓ | — |
| Grade on a keyed question | — | ✓ | — |
| Grade on an open answer | proposes (rubric, **EXP M1**) | stability check; low confidence → no update | can contest |
| Which courses or cards to suggest | picks from a code-made shortlist | `check` | approves at tier 2 |
| Teaching approach for a step (tier 0) | writes the lesson | picks the approach (**EXP A5**) | can flip support |
| Facts about the student | extracts (**EXP P2**) | validates; constraints read back | confirms or deletes |
| "Why" text | writes the reason sentence (**EXP P3**) | fills every fact from the record | — |

## 6. Reconciling the branches (tech-lead calls)

| Conflict | Call |
|---|---|
| D005 AGE vs NetworkX on `wbs/5.1-research` | **Postgres + AGE is the store of record.** The engine may load a NetworkX snapshot from Postgres at start-up and on `kb_changed` as a read cache. Both branches keep working |
| Raw SQL migrations (`kb/`) vs Alembic (`app/`) | **One migration chain, Alembic, owned by stream 7.** The `kb/migrations/*.sql` files become Alembic revisions that run raw SQL |
| Two LLM wrappers (`kb/src/kb/llm.py`, `app/llm/client.py`) | **One gateway at `app/llm/`** (stream 6, T008). It takes over `kb`'s retries and cache and keeps `LITELLM_LOCAL_MODEL_COST_MAP=True`. `kb` imports it |
| Two app roots (`kb/`, `app/`) | **`app/` is the runtime** (FastAPI). **`kb/` is the offline build package**; it never ships in the runtime image |
| Score-threshold mastery on `wbs/5.1-research` | Kept as the interim implementation behind `update_mastery` until A1 reports |
| Question tagging in both stream 4 (D004) and stream 5 (planner phase 3) | **Stream 4 owns the tagging pipeline.** Stream 5's phase 3 code moves to stream 4 or becomes its baseline in EXP D1 |

## 7. Build order (matches `docs/product.md` 10.2)

| Slice | Date | Backend needed |
|---|---|---|
| 1. One card, proven | 17 Nov | KG for one journey; question bank for 1 card; turn (guard, route, context); `record_evidence`, `update_mastery`, `next_step`; gateway |
| 2. One week, adapted | 23 Nov | events + workers; `adapt` for the 11 events; `check`; change cards; memory |
| 3. One semester, converged | 29 Nov | `plan` with the solver; calendar; sprints; `forecast`; the Fork; reviews |
| 4. Three students, one admin | 4 Dec | admin edit → `kb_changed` → re-check; time machine; Docker under 5 GB; egress test |

## Consequences

- Each EXP slot ships its default until T010 reports. Swapping a strategy changes no interface.
- Nothing outside stream 6 calls an LLM except through the gateway; the CI egress test (stream 7) enforces it.
- A merge that drops plan validity, rerun stability or same-answer-same-grade below target is blocked by stream 2.
