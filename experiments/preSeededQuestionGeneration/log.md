# Pre-Seeded Question Generation — Token & Antigravity Plan Usage Log

Last updated: `2026-11-30T00:23+05:30`
Current gate: **Step 4 Pilot Complete (`x_binary_search` Track A + `dry_friction` Track B)**. Exported to `out/pilot/`. Waiting for human review of pilot outputs before Step 5 (Full Run).

---

## 0. Antigravity Plan & Session Overview

| Metric | Value | Notes |
| --- | --- | --- |
| **Antigravity Plan Users (Seats)** | **1 user** | Single Google AI Pro / Antigravity CLI subscription seat |
| **Total Sessions Launched** | **9 sessions** | 1 coordinator (`049cec2c`) + **8 fresh isolated subagent sessions** (2 Track A gen, 2 Track B adapt, 2 Track A blind solvers, 2 Track A checklist judges) |
| **Models Used** | `Gemini 4 Neon (Medium)`, `Gemini 4 Argon (High)`, `Pro` (`judge_1`) | Cross-model judge pair on Track A pilot (`pro` + `neon-medium`) |
| **Coordinator Active Tokens (In + Out)** | **701,258** | `389,629` (Steps 1–3) + `311,629` (Step 4 Pilot orchestration & web search) |
| **8 Fresh Role Subagents Payload Tokens (Prompt + Output)** | **63,409** | `12,685` Track A gen + `12,078` Track A solvers + `26,941` Track A judges + `11,705` Track B adapt *(excludes ~11k/session CLI system prompt overhead)* |
| **Pilot Bank Exported (`out/pilot/`)** | **18 verified / 6 rejected-or-repair** | Track A `x_binary_search`: **6 passed**, 2 repair, 4 rejected (100% caught hardcoded option letters!); Track B `dry_friction`: **12/12 passed** code verification |

> **How telemetry is recorded**: Exact token counts below come directly from the Antigravity session transcript (`transcript.jsonl`: `input_tokens`, `cache_read_tokens`, `output_tokens`, `model`). Batch turns that wrote or edited 2–4 cards in parallel are prorated across the cards in that turn by output byte share.

---

## 1. Per-Card Usage & Human Verification Log (`cards/<skill>.md`)

All 12 cards were drafted in 3 batches (`Steps 66, 72, 77` on `Gemini 4 Neon (Medium)`) and then verified, enriched, and approved in 4 human-review batches (`Steps 104, 110, 119, 126` on `Gemini 4 Argon (High)`).

| # | Skill ID | Card Size (Chars / Words / Card Tokens) | Draft Tokens (`Neon Medium`: In / Cache / Out) | Human Verification Tokens (`Argon High`: In / Cache / Out) | Total Card Tokens (In + Out / With Cache) | Plan Users / Turns | Status & Human-Touch Verification Fixes Applied |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `x_binary_search` | 7,034 c / 1,297 w / **1,758 tok** | 674 / 25,330 / 1,960 | 1,350 / 69,450 / 2,958 | **6,942** (`101,722` w/ cache) | 1 user / 2 turns | **Approved**. Added worked trace for duplicates (`lower_bound`, `upper_bound`, frequency) and explicit rotated-array sorted-half inequalities. |
| 2 | `x_binary_search_on_answer` | 6,495 c / 1,173 w / **1,624 tok** | 674 / 25,330 / 1,810 | 1,350 / 69,451 / 2,959 | **6,793** (`101,574` w/ cache) | 1 user / 2 turns | **Approved**. Added exact integer ceiling formula `(p + k - 1) // k` and complete max-min (`TTT...FFF`) router placement trace. |
| 3 | `x_quick_sort` | 7,065 c / 1,210 w / **1,766 tok** | 674 / 25,330 / 2,018 | 1,629 / 35,400 / 1,354 | **5,675** (`66,405` w/ cache) | 1 user / 2 turns | **Approved**. Added step-by-step Hoare partition trace (pointer stops & swap count) and 3-way Dutch National Flag partition code. |
| 4 | `x_promises_async_await` | 7,156 c / 991 w / **1,789 tok** | 674 / 25,331 / 2,140 | 1,629 / 35,400 / 980 | **5,423** (`66,154` w/ cache) | 1 user / 2 turns | **Approved**. Added `AbortController` (`AbortError`), `.finally` throw override, thenable assimilation, and branched vs chained `.catch` pitfall. |
| 5 | `x_event_loop` | 7,023 c / 960 w / **1,756 tok** | 2,082 / 26,004 / 1,840 | 1,630 / 35,401 / 1,180 | **6,732** (`68,137` w/ cache) | 1 user / 2 turns | **Approved**. Added full 8-step interleaved `async`/`await` + `new Promise` + `setTimeout` execution trace in `[c6]`. |
| 6 | `x_dom_manipulation` | 6,892 c / 878 w / **1,723 tok** | 2,082 / 26,004 / 1,880 | 1,630 / 35,401 / 840 | **6,432** (`67,837` w/ cache) | 1 user / 2 turns | **Approved**. Added `dataset` camelCase mapping (`data-user-id` -> `dataset.userId`), attribute vs live property (`input.value`), and `replaceChild`/`replaceWith`. |
| 7 | `x_javascript_and_dom_events` | 7,086 c / 911 w / **1,772 tok** | 2,082 / 26,005 / 1,858 | 1,795 / 49,373 / 980 | **6,715** (`82,093` w/ cache) | 1 user / 2 turns | **Approved**. Added `CustomEvent` (`detail`, default `bubbles: false`), `event.isTrusted`, and listener snapshot behavior when adding listeners mid-dispatch. |
| 8 | `matrix_operations` | 6,283 c / 1,172 w / **1,571 tok** | 2,082 / 26,005 / 1,450 | 1,796 / 49,374 / 1,120 | **6,448** (`81,827` w/ cache) | 1 user / 2 turns | **Approved**. Added special matrix powers (idempotent, involutory, nilpotent), rank-1 outer product power `(u v^T)^k = (tr A)^{k-1} A`, and symmetric product rules. |
| 9 | `truss_method_of_joints` | 7,304 c / 1,236 w / **1,826 tok** | 1,837 / 28,086 / 2,265 | 1,796 / 49,374 / 1,044 | **6,942** (`84,402` w/ cache) | 1 user / 2 turns | **Approved**. Fixed conversational self-correction slip in `[c5]` worked example and added Pratt-truss cascading zero-force elimination walkthrough in `[c6]`. |
| 10 | `normal_shear_stress` | 6,581 c / 1,215 w / **1,645 tok** | 1,837 / 28,087 / 1,920 | 1,308 / 51,169 / 1,040 | **6,105** (`85,361` w/ cache) | 1 user / 2 turns | **Approved**. Added punching shear formula `tau = P / (pi d t)` and worked 30-degree oblique-plane normal & shear stress example. |
| 11 | `dry_friction` | 7,351 c / 1,331 w / **1,838 tok** | 1,838 / 28,087 / 2,210 | 1,308 / 51,170 / 828 | **6,184** (`85,441` w/ cache) | 1 user / 2 turns | **Approved**. Added worked two-block stack numerical analysis comparing slip Mode 1 (`P = 30 N` at AB) vs Mode 2 (`P = 60 N` at floor). |
| 12 | `area_moment_of_inertia` | 7,046 c / 1,292 w / **1,762 tok** | 1,838 / 28,087 / 2,180 | 1,308 / 51,170 / 940 | **6,266** (`85,523` w/ cache) | 1 user / 2 turns | **Approved**. Added complete numeric composite centroid (`Y_bar = 65 mm`) and parallel-axis `I_bar_x` calculation for an unsymmetric T-beam. |
| **Total** | **12 Cards** | **83,316 c / 13,666 w / 20,830 tok** | **18,374 / 317,686 / 23,531** | **18,529 / 582,133 / 16,227** | **76,661** (`976,480` w/ cache) | **1 user / 7 batched turns** | **12 / 12 Approved & Verified (`test_all_12_skill_cards_valid_and_clean` PASS)** |

---

## 2. Per-Skill Set Cumulative Token & Session Ledger

This table rolls up all token and session usage per skill across both tracks (Cards + Gold Test Items + Track A Gen/Solve/Judge + Track B Scraping/Adapt). Currently populated through **Step 3 (Cards + 24 Gold Items)**; columns for Steps 4–5 will be updated as each skill runs.

| # | Skill ID | Area / Lane | Card Tokens (In+Out) | Gold Test Items (2/skill, In+Out) | Track A Gen Tokens | Track A Judge & Solver Tokens | Track B Scraping Tokens | Track B Adapt Tokens | Cumulative Skill Tokens (In+Out) | Sessions / Plan Users |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `x_binary_search` | DSA / ext | 6,942 | 2,960 | **12,685** *(2 sessions)* | **39,019** *(4 sessions)* | 0 *(pending)* | 0 *(pending)* | **61,606** | 6 fresh + 1 coord / 1 user |
| 2 | `x_binary_search_on_answer` | DSA / ext | 6,793 | 2,960 | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | **9,753** | 1 shared / 1 user |
| 3 | `x_quick_sort` | DSA / ext | 5,675 | 2,960 | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | **8,635** | 1 shared / 1 user |
| 4 | `x_promises_async_await` | JS / ext | 5,423 | 2,960 | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | **8,383** | 1 shared / 1 user |
| 5 | `x_event_loop` | JS / ext | 6,732 | 2,960 | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | **9,692** | 1 shared / 1 user |
| 6 | `x_dom_manipulation` | JS / ext | 6,432 | 2,960 | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | **9,392** | 1 shared / 1 user |
| 7 | `x_javascript_and_dom_events` | JS / ext | 6,715 | 2,960 | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | **9,675** | 1 shared / 1 user |
| 8 | `matrix_operations` | Maths / int | 6,448 | 2,961 | **5,200** *(1 session, 4 items)* | **20,435** *(4 sessions)* | 0 *(pending)* | 0 *(pending)* | **35,044** | 5 fresh + 1 coord / 1 user |
| 9 | `truss_method_of_joints` | Mech / int | 6,942 | 2,961 | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | **9,903** | 1 shared / 1 user |
| 10 | `normal_shear_stress` | Mech / int | 6,105 | 2,961 | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | 0 *(pending)* | **9,066** | 1 shared / 1 user |
| 11 | `dry_friction` | Mech / int | 6,184 | 2,961 | 0 *(pending)* | 0 *(pending)* | **~6,800** *(3 web searches)* | **11,705** *(2 sessions)* | **27,650** | 2 fresh + 1 coord / 1 user |
| 12 | `area_moment_of_inertia` | Mech / int | 6,266 | 2,960 | **5,668** *(1 session, 4 items)* | **21,932** *(4 sessions)* | 0 *(pending)* | 0 *(pending)* | **36,826** | 5 fresh + 1 coord / 1 user |
| **Total** | **12 Skills** | — | **76,661** | **35,524** | **23,553** | **81,386** | **~6,800** | **11,705** | **235,625** | **19 sessions / 1 user** |

---

## 3. Question Generation Usage Log (`generator`, `repair`, Track B `adapt`)

Tracks every question-writing LLM call. So far, only the **24 hand-written gold test items** (`tests/gold_items.json`, 2 per skill) have been generated to verify the test suite (`Step 1`). Track A `gen` and Track B `adapt` calls are `0` until you say to proceed.

| Batch / Call ID | Track & Role | Skill(s) | Levels & Types | Model | Fresh Sessions / Plan Users | Input Tokens | Cache-Read Tokens | Output Tokens | Items Produced / Passed Code Check | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `gold_test_seed` | Test Suite (`gold_items.json`) | All 12 skills (2 per skill) | L3/L5/L7/L10 (MCQ, MSQ, Numeric, T/F) | `Gemini 4 Neon (Medium)` | 1 shared / 1 user | 19,705 | 67,605 | 15,819 | 24 / 24 passed (`100%`) | **Done** (Step 60) |
| `gen_A_x_binary_search_L3_L5` | Track A `generator` (`da5bff91`) | `x_binary_search` | L3 + L5 (MCQ, Numeric, T/F) | `Gemini 4 Neon (Medium)` | 1 fresh / 1 user | 3,516 | — | 2,264 | 6 / 6 passed code check (4 passed judge, 2 rejected for hardcoded option letter) | **Done (Pilot)** |
| `gen_A_x_binary_search_L7_L10` | Track A `generator` (`bcc5b935`) | `x_binary_search` | L7 + L10 (MSQ, Numeric, T/F) | `Gemini 4 Neon (Medium)` | 1 fresh / 1 user | 3,516 | — | 3,389 | 6 / 6 passed code check (2 passed judge, 2 repair, 2 rejected for hardcoded option letter) | **Done (Pilot)** |
| `adapt_B_dry_friction_L3_L5` | Track B `adapt` (`5a817299`) | `dry_friction` | L3 + L5 (MCQ, Numeric, T/F) | `Gemini 4 Neon (Medium)` | 1 fresh / 1 user | 2,907 | — | 2,676 | **6 / 6 passed** `verify_code.py` | **Done (Pilot)** |
| `adapt_B_dry_friction_L7_L10` | Track B `adapt` (`780cf298`) | `dry_friction` | L7 + L10 (MSQ, Numeric, T/F) | `Gemini 4 Neon (Medium)` | 1 fresh / 1 user | 2,924 | — | 3,198 | **6 / 6 passed** `verify_code.py` | **Done (Pilot)** |
| `gen_A_remaining_11_skills` | Track A `generator` (22 calls) | Skills #2–#12 | L3+L5 & L7+L10 (132 slots) | *Pending* | 0 / 1 user | 0 | 0 | 0 | 0 / 132 target | **Pending Step 5** |
| `adapt_B_remaining_11_skills` | Track B `adapt` (22 calls) | Remaining 11 skills | 6 items per call (132 slots) | *Pending* | 0 / 1 user | 0 | 0 | 0 | 0 / 132 target | **Pending Step 5** |
| **Total Generation** | — | — | — | — | **4 fresh + 1 shared / 1 user** | **32,568** | **67,605** | **27,346** | **24 gold + 24 pilot candidates (18 verified)** | **Pilot Done** |

---

## 4. LLM-as-a-Judge & Blind Solver Usage Log (Track A Verification)

Tracks every blind solver and checklist judge call for Track A (`config/roles.json`). Each call will run in a **fresh isolated session** once Track A generation begins.

| Role ID | Role Purpose | Configured Model Family | Fresh Sessions Used / Budgeted | Plan Users | Input Tokens Used | Cache-Read Tokens Used | Output Tokens Used | Budgeted Tokens (`PLAN.md`) | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `solver_1` | Blind Solver #1 (`2fb052fa`, options permuted, no key/spans) | `Gemini 4 Neon (Medium)` | 1 / ~22 batches | 1 user | 4,779 | — | 1,284 | ~0.9M in / ~0.15M out | **Pilot Done (12/12 match)** |
| `solver_2` | Blind Solver #2 (`239f33ca`, distinct permutation) | `Gemini 4 Neon (Medium)` | 1 / ~22 batches | 1 user | 4,779 | — | 1,236 | ~0.9M in / ~0.15M out | **Pilot Done (12/12 match)** |
| `solver_3` | Tie-Breaker Blind Solver (only on 1–1 split) | `gemini-pro` | 0 / ~3 batches | 1 user | 0 | 0 | 0 | ~0.1M in / ~0.02M out | **0 splits in pilot** |
| `judge_1` | Checklist Judge #1 (`b49f0be1`, 7 criteria permuted) | `Pro` | 1 / ~25 batches | 1 user | 7,578 | — | 6,861 | ~1.2M in / ~0.22M out | **Pilot Done (12 items reviewed)** |
| `judge_2` | Checklist Judge #2 (`0ab5e8e3`, distinct permutation) | `Gemini 4 Neon (Medium)` | 1 / ~25 batches | 1 user | 7,578 | — | 4,924 | ~1.2M in / ~0.22M out | **Pilot Done (12 items reviewed)** |
| `judge_3` | Tie-Breaker Checklist Judge (only on 1–1 criterion split) | `gemini-pro` | 0 / ~5 batches | 1 user | 0 | 0 | 0 | ~0.2M in / ~0.04M out | **0 splits in pilot (100% inter-judge agreement!)** |
| `escalator` | Senior Reviewer (only on 2–1 hard criterion split, high thinking) | `strongest` | 0 / ~5 calls | 1 user | 0 | 0 | 0 | ~0.1M in / ~0.03M out | **0 hard splits in pilot** |
| **Total Judge + Solver** | — | — | **4 / ~107 sessions** | **1 user** | **24,714** | — | **14,305** | **~4.6M in / ~0.83M out** | **Pilot Done (39,019 payload tokens)** |

> **Note on Track B Judge Usage**: Track B uses **0 LLM judge tokens** (`verify_code.py` runs `safe_eval`, `python3`, and `node` + fake DOM stub locally in `< 0.4s`).

---

## 5. Scraping / Public Reference Discovery Usage Log (Track B `find_refs`)

Tracks dev-time web search and browser reference collection for Track B (`prompts/find_refs.md`). Per `AGENTS.md` Rule 3, no scraping code is committed and raw fetched snippets are saved only under `work/raw_refs/` (gitignored).

| Skill ID | Target Sources (`config/sources.json`) | Web / Browser Sessions Used | Plan Users | Input Tokens (Search/Page Context) | Output Tokens (Extracted Ref JSON) | Candidate References Logged | Raw Files in `work/raw_refs/` | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `x_binary_search` | Open Data Structures (CC BY), MIT OCW, GATE CS PYQ, LeetCode/GFG | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 4/5** |
| `x_binary_search_on_answer` | Open Data Structures, MIT OCW, GATE CS PYQ, LeetCode/GFG | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `x_quick_sort` | Open Data Structures (CC BY), MIT OCW, NPTEL, GATE CS PYQ | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `x_promises_async_await` | MDN Web Docs (CC BY-SA 2.5) | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `x_event_loop` | MDN Web Docs (CC BY-SA 2.5), HTML Living Standard | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `x_dom_manipulation` | MDN Web Docs (CC BY-SA 2.5) | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `x_javascript_and_dom_events` | MDN Web Docs (CC BY-SA 2.5) | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `matrix_operations` | MIT OCW 18.06 (CC BY-NC-SA), OpenStax, NPTEL, GATE PYQ | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `truss_method_of_joints` | NPTEL Engineering Mechanics (CC BY-SA), OpenStax, GATE ME/CE PYQ | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `normal_shear_stress` | NPTEL Strength of Materials (CC BY-SA), GATE ME/CE & ESE PYQ | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| `dry_friction` | OpenStax University Physics Vol 1 (CC BY 4.0), NPTEL, GATE ME PYQ | **3 web searches** | 1 user | ~5,400 | ~1,400 | **12 / 12 refs** | `work/raw_refs/dry_friction.json` | **Done (Pilot)** |
| `area_moment_of_inertia` | NPTEL Engineering Mechanics (CC BY-SA), OpenStax, GATE ME/CE PYQ | 0 / 4 | 1 user | 0 | 0 | 0 / 16–20 | 0 | **Pending Step 5** |
| **Total Scraping / Find** | — | **3 web searches / ~48 planned** | **1 user** | **~5,400** *(est. ~1.5M)* | **~1,400** *(est. ~0.08M)* | **12 / ~200 refs** | **1 file** | **Pilot Done** |

---

## 7. Step 4 Pilot Findings & New Mutants Added

1. **Pilot Bug #1 -> New Mutant (`hardcoded_option_letter`)**: All 4 Track A MCQs referenced option letters (`"option A"`, `"B is wrong"`) inside `solution_steps`. Once `shuffle_options` and judge permutations reordered options, both independent judges (`judge_1` on `Pro` and `judge_2` on `Neon Medium`) unanimously rejected all 4 items on `solution: no`!
   - **Action taken**: Added `check_solution_option_letters()` to `verify_code.py` and `qgen_cli.py`, added `test_mutant_hardcoded_option_letter_in_solution` to `tests/test_pipeline.py` (20/20 tests passing), and updated `prompts/static.md` Rule 9 to forbid letter references in `solution_steps`.
2. **Pilot Bug #2 (Prompt Schema Alias)**: Without an explicit option-key skeleton in `prompts/generate.md` and `prompts/adapt.md`, models emitted `correct` / `is_correct` instead of `is_key`, and `solution` / `skill_id` instead of `solution_steps` / `skill`.
   - **Action taken**: Updated `prompts/generate.md` and `prompts/adapt.md` with exact required JSON keys.
3. **Pilot Quality Catches by Judges (100% inter-judge agreement!)**:
   - `qg_e78be32a4978fc51` (Level 10 Numeric): flagged for `repair` (`soft_clear_stem`) because `"before target = 61 is found"` is off-by-one ambiguous (`3` vs `4` probes).
   - `qg_03b602ec81c9eb96` (Level 7 T/F): flagged for `repair` (`soft_band_fit`) because it tested Level 3 recall rather than Level 7 analysis.
4. **Track A vs Track B Pilot Efficiency**:
   - **Track A (`x_binary_search`)**: 6 fresh sessions (`51,704` payload tokens) -> 6 passed directly, 2 repairable, 4 caught for option-letter hardcoding (now prevented at 0-token code check).
   - **Track B (`dry_friction`)**: 2 fresh sessions + 3 web searches (`18,505` tokens, **0 LLM judge tokens**) -> **12/12 verified** by `verify_code.py` (`safe_eval`, Python execution, open-source quotes, licence/attribution checks).

---

## 8. Non-CSE Track A Verification (`area_moment_of_inertia` + `matrix_operations`)

Run after prompt & mutant hardening (10 fresh isolated subagent sessions: 2 gen + 4 blind solvers + 4 cross-model checklist judges `Pro` + `Neon Medium`). Exported to `out/pilot_non_cse/`.

| Skill | Area | Code Checks | Blind Solvers ×2 | Checklist Judges ×2 | Final Verdict | Payload Tokens (Gen / Solvers / Judges / Total) |
| --- | --- | --- | --- | --- | --- | --- |
| `area_moment_of_inertia` | Mech (`MEX04`) | **4/4** passed (1st try) | **4/4** agreed (0 splits) | **4/4** unanimous pass | **4 verified** | `5,668` / `8,505` / `13,427` / **`27,600`** (5 fresh sessions) |
| `matrix_operations` | Maths (`MAX01`) | **4/4** passed (1st try) | **4/4** agreed (0 splits) | **3/4** pass, **1/4** `repair` (`soft_band_fit`, unanimous) | **3 verified**, 1 repair | `5,200` / `7,826` / `12,609` / **`25,635`** (5 fresh sessions) |
| **Total Non-CSE Track A** | — | **8/8 (100%)** | **8/8 (100%)** | **7/8 pass, 1/8 repair, 0 rejected (100% inter-judge agreement)** | **7 verified, 1 repair** | **`53,235`** across **10 fresh sessions** (1 plan user) |

---

## 6. Infrastructure & Test Suite Overhead Log (Steps 1–2)

For completeness, here is the remaining token usage from this session spent reading repository files (`app/qgen/`, `kg/`, `prototype/api/qgen_bank.py`) and writing the orchestrator (`qgen_cli.py`, `verify_code.py`, configs, schemas, prompts, unit tests):

| Activity | Steps | Model | Input Tokens | Cache-Read Tokens | Output Tokens |
| --- | --- | --- | --- | --- | --- |
| Repo inspection (`PLAN.md`, `app/qgen/*`, `kg/*`, `qgen_bank.py`) | 1–28 | `Gemini 4 Neon (Medium)` | 50,587 | 175,848 | 3,146 |
| Configs, schemas, prompts, `AGENTS.md`, `README.md` | 31–49 | `Gemini 4 Neon (Medium)` | 15,566 | 219,846 | 13,530 |
| `verify_code.py` + `qgen_cli.py` + CLI debugging | 56, 82–94 | `Gemini 4 Neon (Medium)` | 41,797 | 712,316 | 24,335 |
| Card audit & telemetry extraction scripts | 96–102, 134 | `Gemini 4 Argon (High)` | 145,394 | 430,626 | 3,012 |
