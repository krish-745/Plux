---
part: 05c
title: Requirements register, the tech mechanisms
owner: product-lead (priority), stream owners (delivery)
read_when: "You pick work on the engine, the agent, retrieval, the bank pipeline or the runtime. Each row names the part, the stream, the slice and the check"
---

# 5c. Requirements register: the tech mechanisms

Written 2026-11-21 under the product lead's delegation ("whatever you feel, put it"); the tech lead hasn't reviewed it. These rows make the mechanisms in `04c` to `04g` buildable. They don't repeat rows that already exist: where one does, the new row adds only the mechanism or the bar, and names the row it extends. `05b` was at 38 KB, so this register is its own file. R-246 to R-299 are this file's; R-300 on belong to `05b` §5b.10 (`03f`).

**Two P0 changes, noted in `05` §5.6:** R-272 widens R-002 (the egress test runs every call type); R-246 adds a shadow run to R-025 without changing the rule that ships.

## 5c.1 The engine (`04e`)

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-246 | **Engine branch A with a shadow** (Q-ENGINE): fast-K bar + Elo ships (R-025); prototype 2's cautious-bound rule runs on the same events and is logged beside it; the switch needs the e12 harness to show false Proven ≤ 5% and checks per proof ≤ arm c's on both cohorts | Admin shows both rules' verdicts per unit; the e12 report has arm d; no student-facing state reads the shadow | `04e` §1 | D017, D019, `research/03a` | 5 | S2 |
| R-247 | **Practice units as states**: each answer updates the tagged skills and each of their units once; unit ids are a hash of members; with Q-UNIT no, every unit is one skill | Replay with Q-UNIT on and off gives the same skill states; unit ids are unchanged when the bank is; every goal-needed skill sits in exactly one unit | `04e` §3 | `research/02` §4.2 | 4, 5 | S1 |
| R-248 | **Evidence weight in named factors**: source, mode, hints, time, confidence and `tests` weight, each stored on the evidence row | The "why" view lists each factor for one answer; a live conversation question writes w ≤ 0.3 and never proves | `04e` §4 | `research/03a` §2.5, §2.10 | 5 | S1 |
| R-249 | **One picker for every intent** with hard filters (loaded bank version, trust for proof, no `needs_figure`, not seen in 14 days, not Notebook-saved) and a hashed tie-break | Same state, same pick on 120 students; an empty set returns a reason, never a relaxed filter | `04e` §7 | `research/03a` §2.3 | 5 | S2 |
| R-250 | **Calibration and percentile**: nightly batch per item; `calibrated` at 30 answers; percentile shown only with 5+ calibrated items in the unit | A replayed log gives the same b values; a unit with 4 calibrated items shows no percentile | `04e` §6 | `calibrate.py`; arXiv 2601.09953 | 5 | S2 |
| R-251 | **FSRS-6 in shadow** on the ladder (D017); the switch needs 1,000 real reviews and a lower held-out log loss | Each review row carries the ladder's recall and FSRS's; the switch report runs from admin | `04e` §8 | srs-benchmark | 5 | S2 |
| R-252 | **Triggers with their inputs logged**: CUSUM drift (k 0.1, h 1.5), forgetting, gap, T8 to T11; a declared pause suppresses them | The trigger log row for each firing lists its inputs; the CUSUM sim case fires; a declared exam week fires nothing | `04e` §8 | `research/03a` §2.4 | 5 | S2 |
| R-253 | **Open answers graded 3 times** with the agreement rule (within 1 point on every criterion), weight 0.3 until κ ≥ 0.6 on 50 person labels | An answer where one grading differs by 2 is `ungraded`; the weight in force is shown per modality in admin | `04e` §9 | `research/03a` §2.9 | 6, 2 | S3 |
| R-254 | **Plan value score with its factors stored** (need, gap, opens, urgency, due); exam mode orders by marks | A change card names the factor that moved; two cards equal but for opens keep the higher first | `04e` §10 | DSY-06, DAT-01 | 5 | S2 |

## 5c.2 The agent (`04c`)

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-255 | **`talk` and `roleplay` lanes** (AGT-01) with their tool lists, caps and endings; a role play's brief is picked by code | The lane eval (20 cases) passes 3 of 3 runs; a role play ends at 12 turns or 15 minutes and goes to grading | `04c` §2 | LLM_v2 §2 | 6 | S3 |
| R-256 | **Strict schemas for all twelve tools**, lane lists in code, and write tools removed on untrusted turns | The tool-choice eval passes 34 of 36, 3 of 3 runs; on the injection set no write tool is offered | `04c` §3, §7 | OpenAI strict mode; arXiv 2510.20036 | 6 | S1 |
| R-257 | **`explain_path` built by code** (extends R-193, R-231): forward along `needs` and `part_of`, back to the weakest unproven direct prerequisite, `hedge` on any proposed edge | 10 forward and 10 back cases match the graph query; back never names a Proven skill; `back` reports `gated` until G-EDGE | `04c` §3 | `03e` DSY-03 | 6 | S2 |
| R-258 | **Persona in block 1b**, at most 600 tokens, with blocks 1 and 1b over the 1,024-token cache minimum | The trace shows `cached_tokens > 0` on a second turn within 30 minutes; block 1b's token count is in the trace | `04c` §5 | OpenAI caching guide | 6 | S2 |
| R-259 | **Claim validator by lexicon and patterns** (extends R-237), with hedging on proposed edges, under 2 ms a sentence | Catches 95 of 100 planted false claims; false-blocks 2% or fewer of 200 good sentences; timing in the trace | `04c` §6 | KG claim-check work, ceur-ws Vol-4313 | 6 | S2 |

## 5c.3 Retrieval and memory (`04d`)

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-260 | **`ground()` with logged fallbacks** (extends R-235): `no_node`, `low_rank`, `no_vector`, logged as a query hash, never the text | The 10 off-graph questions each log a fallback and get the plain line; no log row holds query text | `04d` §2 | T030 | 6, 4 | S2 |
| R-261 | **Frontier fuse** as a third RRF list (k = 30), kept only with no loss on frontier-free questions | The retrieval report shows MRR with and without the frontier on both question sets | `04d` §2 | I-405 | 6, 2 | S2 |
| R-262 | **Embedding failure is invisible**: word-only search on a timeout or a missing model; missing seed vectors embed in the background | With `EMBEDDING_MODEL` unset, every retrieval eval runs and passes the word-only bars of I-405; the README gives the re-embed time | `04d` §3 | I-405 | 4, 7 | S1 |
| R-263 | **Skill ids on memories filled by code** and the turn neighbourhood query (extends R-239, R-300) | A memory written on a heap turn holds `binary_heap`; the model can't set `skills`; the neighbourhood is one query per turn | `04d` §5 | `03f` §6 | 6 | S2 |

## 5c.4 The bank pipeline (`04f`)

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-264 | **Item family interface** with seeded generation, a sandbox and an independent `check` | Each family's 20 pinned seeds pass; `solve` and `check` agree on 1,000 seeds; a family that reaches the network fails | `04f` §2 | QB-01 | 4 | S2 |
| R-265 | **Distractors carry a diagnosis**: `signals` must be a direct prerequisite; picking one logs a misconception and can run the walk-back on the first miss | The build rejects a non-prerequisite id; a planted pick on a signalling option offers that prerequisite | `04f` §3 | DSY-07 | 4, 5 | S3 |
| R-278 | **The bank's fast lane**: G1 + G3 + G4 grant `machine-checked` to keyed past-paper and `derived` items by 25 Nov; G5 to G7 may demote later | On 25 Nov the release report shows machine-checked items on the deep goals; a planted wrong key never reaches `machine-checked` | `04f` §5b | `research/02b` §5.4 | 4, 2 | S2, by 25 Nov |
| R-266 | **Gate bars on a planted-fault fixture** (extends KG-07) | G3 or G4 catch all 20 wrong keys; G5 8 of 10 ambiguous; G6 10 of 10 duplicates; G1 10 of 10 missing figures | `04f` §4 | `research/02b` §5.3, §5.4 | 2, 4 | S2 |
| R-267 | **Releases are reproducible**: same inputs, byte-identical release and manifest | Two builds give the same sha | `04f` §5 | `research/02b` KG-03 (bank version) | 4 | S2 |
| R-268 | **G7 on 6 cells until 29 Nov**, Sol's 3 cells after, if the budget allows (proposed cut, Q-BANK-COST) | The release report shows which cells ran per item | `04f` §7 | `06` §6.4 prices | 4, 2 | S2 |

## 5c.5 Runtime (`04g`)

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-269 | **Every model call declares its type** with a prompt version, schema, caps, timeout and fallback from one registry | A test fails on any LiteLLM call made outside the registry; the trace shows the type on every call | `04g` §1 | Engineering skill | 6, 7 | S1 |
| R-270 | **Circuit breaker and response cache** by prompt version, model and input hash for every non-chat type | 5 failures in 60 s open the breaker and the fallback runs; a repeated scene call is a cache hit | `04g` §1 | LLM_v2 §15 | 6 | S2 |
| R-271 | **Daily token cap per student** with the code-led path and its line | A student pushed past the cap gets code-led replies and "Out of words for today. Your plan still works. Open it?" | `04g` §3 | LLM_v2 §3 | 6 | S2 |
| R-272 | **The egress test covers every call type** in `04g` §1, voice on (widens P0 R-002) | The test runs one fake call of each type and fails on any host outside the allowlist | `04g` §4 | PS §5 | 7 | S1 |
| R-273 | **Degraded-mode suite**: provider, embeddings, speech and a slow database each taken down in turn | Each case shows the behaviour in `04g` §6, with no error text | `04g` §6 | PRN-12 | 7, 2 | S2 |
| R-274 | **Cost and latency per call type from traces**, against the budgets | The eval lab's cost view shows per-day cost per active simulated student by call type, and p50 and p95 per path | `04g` §2, §3 | WNG-23 | 2, 7 | S3 |

## 5c.6 Evals (`06` §6.9)

| ID | Requirement | Acceptance check | Part | Sources | Stream | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| R-275 | **One command runs the mechanism map**: every row of `06` §6.9 pass or fail with its bar | `python -m evals mechanisms` prints each row; a failing row names its mechanism and part | `06` §6.9 | EVL-06 | 2 | S3 |
| R-276 | **pass^3 for agent suites**: an agent case passes only if all 3 runs pass | The report shows pass^1 and pass^3 per suite | `06` §6.9 | tau-bench, arXiv 2406.12045 | 2 | S2 |
| R-277 | **PPR spike** against the frontier fuse on the same retrieval eval (P2) | A one-page result in `ops/insights/` names the winner | `04d` §2 | HippoRAG 2, arXiv 2502.14802 | 4 | — |

## 5c.7 Size, order and the critical path

Sizes are working days for one agent-paired engineer [untested estimates]. S1 has two days left (22 and 23 Nov), so it holds only what is small and foundational: 1.5 days for stream 5 (R-247, R-248), 1.5 for stream 6 (R-256, R-269), 0.5 for stream 7 (R-272) and 0.5 for stream 4 (R-262).

| Row | Days | Blocked by | Slice |
| --- | --- | --- | --- |
| R-246 | 1.5 | R-247, R-248 | S2 |
| R-247 | 1 | — | S1 |
| R-248 | 0.5 | — | S1 |
| R-249 | 1 | R-247 | S2 |
| R-250 | 0.5 | R-249 | S2 |
| R-251 | 0.5 | R-246 | S2 |
| R-252 | 1 | R-247 | S2 |
| R-253 | 1 | R-255 | S3 |
| R-254 | 0.5 | R-247; G-EDGE for the opens term | S2 |
| R-255 | 1.5 | R-256 | S3 |
| R-256 | 1 | LLM_v2 W1 | S1 |
| R-257 | 0.5 | R-256, R-247 | S2 |
| R-258 | 0.5 | R-040 | S2 |
| R-259 | 1 | R-256 | S2 |
| R-260 | 0.5 | T030 merged | S2 |
| R-261 | 0.5 | R-260, R-236, `04h` §6 ask 1 | S2 |
| R-262 | 0.5 | — | S1 |
| R-263 | 0.5 | R-260, R-300 | S2 |
| R-264 | 1.5 | Q-FAMILY | S2 |
| R-265 | 1 | R-264 | S3 |
| R-266 | 1.5 | R-278 | S2 |
| R-267 | 0.5 | R-266 | S2 |
| R-268 | 0.25 | R-266 | S2 |
| R-269 | 0.5 | — | S1 |
| R-270 | 0.5 | R-269 | S2 |
| R-271 | 0.25 | R-269 | S2 |
| R-272 | 0.5 | — | S1 |
| R-273 | 1 | R-269 | S2 |
| R-274 | 0.5 | Traces (D015) | S3 |
| R-275 | 1 | Every row above | S3 |
| R-276 | 0.25 | — | S2 |
| R-277 | 0.5 | R-261 | — |
| R-278 | 1 | R-026 | S2, by 25 Nov |

**Critical paths** (a slip on any line moves the demo):

1. **Bank → proof:** R-026 trust column → R-278 fast lane (25 Nov) → release report → **27 Nov go/no-go** (`04f` §5b) → R-027 coverage (29 Nov). If it misses: fast-K stays, thin units show the honest card, the demo leads with units that pass.
2. **Agent:** LLM_v2 W1 → R-256 strict tools → R-257 and R-259 (paths, claim validator) → R-255 lanes → R-253 grading.
3. **Engine:** R-247 and R-248 → R-249 picker → R-246 shadow → the e12 arm d run → the Q-ENGINE call by 28 Nov.
4. **Retrieval:** T030 merged → R-260 → R-261 and R-263.

Stream 6's 8.25 days across S1 to S3 is the tightest load; if it slips, the proposed cut order is R-255 (role play, `start_modality` falls back to text mocks), then R-261 (the fuse), then R-274, each saving 0.5 to 1.5 days. Nothing is cut without the product lead's yes.
