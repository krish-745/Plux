---
part: 06
title: Measures and evals
owner: tech-pm (evals), product-lead (metrics)
read_when: "You write a metric, an eval, a benchmark, or climb a score"
depends_on: "01 §1.7; research/03a_engine_math.md; research/03b_evals_lab.md; .claude/skills/engineering/references/evals.md"
---

# 6. Measures and evals

The PS scores "success metrics" and "the evaluation process" under Product Thinking (§3), and the judges said the working prototype is primary. So measures come in two kinds: **product metrics** we can only report once real students use Plux, and **evals** we can run today on simulated students and on the build. Every target is [untested] until a run or a person measures it.

## 6.1 The metric tree

```
North star: proofs that survive their first review, per active student-week   (reported; needs real use)
├── Activation
│   ├── M-20 time to a stable first plan (minutes from sign-up)          target < 10        [untested]
│   ├── M-21 first "it found something I didn't know" moment              target < 5 min     [untested]
│   ├── M-22 time to first proof: sign-up to first Intermediate card     target < 10 min for ≥ 60% of students who claim something true
│   └── M-33 time to first evidence: sign-up to first Beginner card       target median < 3 min, every student
├── Engagement (the binding constraint, NBER w35620)
│   ├── M-23 proof-days per active week                                    report
│   ├── M-24 share of students active 4+ of the last 8 weeks (PS's "follow the plan 4+ weeks")   report
│   ├── M-25 comeback: return after a gap past the student's own lapse line (CMB-01)   report
│   └── M-25b comebacks that reach a second session within 7 days          report; one return visit isn't a habit
├── Learning quality
│   ├── M-26 calibration error (predicted vs true mastery, simulated)     target ≤ 0.15 MAE
│   ├── M-27 false Proven (true mastery < 0.8 when marked Proven)          target ≤ 5% of proofs, both cohorts
│   └── M-28 share of proofs surviving their first review                 report
├── Plan quality
│   ├── M-03 plans valid against every rule                               100%   (v0.2)
│   ├── M-04 recommendations that exist in the knowledge base             100%   (v0.2)
│   ├── M-05 mastered content reassigned                                  0      (v0.2)
│   ├── M-06 same input, same plan                                        100%   (v0.2)
│   └── M-29 oracle share on plan readiness by deadline                   bar 0.9; we expect to sit below it
└── Trust
    ├── M-30 grounded to-dos and citations (entity, date, link check out)  100%
    ├── M-31 answer keys wrong in the live bank (sampled per release)     ≤ 3% of the sample
    └── M-32 flags per hundred lessons                                    report (v0.2 M-13)
```

**Guardrails** (v0.2 M-13, kept): the share of next steps the student chose over the suggested one (autonomy), the share of sessions ending in a check (Plux mustn't become a reading app), and flags per hundred lessons. **Not success measures:** streak length and time in app.

## 6.2 Starting numbers we already have

| Fact | Number | Source |
| --- | --- | --- |
| Code-only route latency | today p50 65 ms; semester plan 16 ms; practice submit with a re-plan 0.4 s | I-503 A29 |
| Model-written replies | 1.5 to 3.8 s | I-503 A30 |
| Image size | 2.36 GB of 5 GB | I-503 A5 |
| Goal topics with no quick question | 61% Software, 64% AI | D019 |
| Software goal-needed skills at R3 (2+ gradable in the practice unit) | 55%; AI 42% | `research/02` §3.2 |
| Stored answer keys, stratified model-checked sample | About 1% wrong keys; about 9% not usable as they are (missing figure or context, ambiguous, broken): about 15% of past-paper items, about 3% of generated items | `research/02` §5.4 and `research/02_answer_keys/`, 19 Nov |
| Proof rules on simulated students | V7 gate: 19 to 33 false Proven per run; bar + Elo: 0 but 16.5 to 17.1 checks per proof; fast-K: 0 to 5 false, 8.8 to 10.4 checks | D019 (e12) |

## 6.3 Eval suites

Code checks first, everywhere. A model grades a model only for tutor quality, and only after it agrees with people (κ ≥ 0.6 on about 50 labelled replies). It never marks a student's open answer (E8) (`research/03b` §3.5).

| Suite | Checks | Verifier | Bar | Req |
| --- | --- | --- | --- | --- |
| **Metamorphic levers** (the centrepiece) | For every lever and change, the plan moves the right way: fewer hours → lower weekly load or a stated infeasibility with options; a better score on a prerequisite → that card proven only when the threshold is crossed on independent evidence, and the dependent card earlier when an earlier slot is eligible (both no-op cases tested); a removed course → a valid swap with the trade-off; a goal switch → readiness recomputed, mastered skills kept; a nearer exam → sprint | Code, one relation per lever in `evals/metamorphic/relations.yaml` | 100% on all 120 dev students | R-050 |
| Invariants | Plan valid, knowledge-base only, nothing mastered reassigned, re-run same, claims never prove, works without a model, style twins identical | Code | All pass | R-008, R-013 |
| Engine accuracy | Mastery error vs hidden truth, false Proven, levels correct, time to a stable plan, reviews catch faded skills | Code, on two cohorts (one mis-specified) | M-26, M-27 | R-025, R-170 |
| Plux turns | Explain, clarify, outside the knowledge base, injection, leak, side-and-return, memory, plan change (LLM_v2 §14: 30 cases, pass 3 of 3 runs) | Code on outcomes | As LLM_v2 | R-010, R-011 |
| Continuity and memory | Long-horizon continuity over simulated weeks, no-creep, forget really forgets, feels like a mentor (E1 to E4) | Code plus fresh-eyes | `03f` §8 | R-300 to R-339 |
| Persona | Consistency, abuse, sycophancy, dependence, disclosure, moods (the never-list blocks a merge) | Code plus the blind fresh-eyes reviewer | `03b` §8 | R-041, R-123, R-198 |
| **Economy** | 70 simulated days for the daily, irregular, lapsed and crammer patterns: points a week, points per check, tier timing, comeback earnings, nobody gains by leaving | Code | ECO-14 (`03d` §2) | R-194, R-195 |
| Comebacks | The lapse line per pattern; re-entry never shows a missed-day count or backlog; due reviews spread | Code, on the lapsed and irregular students | CMB-01 to CMB-03 | R-195 |
| Board | Validity, fallback, time to first beat, pointer precision, no answers in the bundle, taste | Code plus fresh-eyes | `04b` A.7 | R-043 to R-045 |
| To-dos | Grounded, eligible, stale, relevant | Code plus a rating set | `04b` B.6 | R-038, R-125 |
| Bank | Questions per unit per band; keys verified; sampled error | Code plus a human sample | M-31; R3 for deep goals | R-026, R-027, R-131 |
| Voice | Word error on the team's 30-sentence set, first audio latency, barge-in | Code | `05b` R-100 to R-102 | R-100 |
| Latency and cost | First sentence p50 under 2 s, p95 under 4 s; cost per turn by call type | Code from traces | As stated | R-042 |

## 6.4 Benchmarks: same model, three systems, twelve cells

Every team is judged on the same GPT-5.x family, so our claim must be **lift on the same model**, not a better model.

- **Step zero, probe every cell.** One call per model × effort × tools on or off through the pinned LiteLLM; record what's accepted. LiteLLM's docs say `reasoning_effort` can be dropped on newer GPT-5 models when tools are present; if that holds, the effort axis collapses for tool turns and the matrix shrinks (`research/03b` §3.7).
- **The grid:** {Luna, Terra, Sol} × {none, low, medium, high}, per call type (Plux turn, onboarding parse, scene writing, question generation, open-answer feedback, red team, judge).
- **Four systems on the same suites:** ours; **plain model** (the same cell with profile and notes in one prompt, no engine); **no model** (our engine alone); **rule-aware baseline** (catalogue retrieval, the rules and a plain heuristic ranker, R-389). Fixtures are frozen before tuning, and failures are published with the comparator inputs.
- **Report:** a quality, latency and cost frontier per call type; the default per call type; the lift over the plain model per suite. The claim we want: *every cell meets the bar*, so Plux works on whatever GPT-5.x setting a judge picks.
- **Prices.** The evals thread read Luna $0.20 in / $1.20 out per million tokens, Terra $2 / $12, Sol $4 / $20 from OpenAI's pricing page on 19 Nov; the voice thread found sources that disagree. Re-check on the pricing page before any price goes in the README. Either way, Sol at high effort is the costliest cell; use it for the red team only (Q-SOL).

## 6.5 The loop that climbs: red team, system, referee

The brief's "like a GAN, but not a GAN" (`research/03b` §3.5):

1. **Red team** (Sol, high effort) writes students, event sequences and messages meant to break the system, told which suites passed and which levers are under-covered. Output must validate against the profile schema and stay in the declared scope.
2. **System under test**: the build with the Terra default (E10).
3. **Referee**: code first (relations, invariants, leak and number checks); a calibrated judge only for tutor quality, never sharing a config with the system.
4. **Curator**: dedupes, then **shrinks** each failure to the smallest lever set that still fails. Shrunk cases become dev regression tests.
5. **Climber**: Claude Code reads shrunk failures and traces (through the dev MCP server, R-175), changes engine, prompts or config, re-runs dev, then held-out.

**Three tiers of test data:** dev (free to inspect), held-out (aggregates only, hash in the repo, opened at most once a day), fresh (generated each round, then retired). **A climb counts only if held-out rises too.** Cases every version passes are retired so the set never saturates (each case gets an IRT difficulty from its pass history). Cap of 8 rounds before a person looks.

## 6.6 Langfuse, within D015

Self-hosted on the team network, off without keys, no keys in the submission, no prompt text by default, synthetic data only when content is on (D015).

| Object | Use |
| --- | --- |
| Dataset per suite and tier | Dev and fresh cases; held-out stays outside Langfuse, only its aggregates go in |
| Experiment run | One per build commit × config version × model × effort |
| Scores | Every code check as a boolean or number; judge scores named `judge.*` so they never mix with code scores |
| Trace tags | Config version, bank version, persona version, model, effort, cohort |
| Score fetch | A script pulls a run's scores by API so Claude Code can climb without the UI |

## 6.7 Tuning sweeps: finding the maxima

The brief: don't anchor on any number. Each setting starts at a guess and is swept on both cohorts, three seeds, dev then held-out. A value changes only when held-out improves and no hard gate breaks. Values picked after looking at a sweep are marked in-sample until a fresh run confirms them.

| Setting | Start | Sweep | Objective | Guard |
| --- | --- | --- | --- | --- |
| Practice target (chance of a right answer) | 0.75 | 0.60 to 0.90 | Proofs per study hour that survive their first review | False Proven ≤ 5% |
| Proven bar, cautious z | 0.80, 0.674 | 0.70 to 0.90; 0.5 to 1.0 | Correct skip, learn and locked decisions | False Proven ≤ 5% |
| Level band cuts on the raw score (`04e` §5) | 4–7, 8–11, 12–16 | each cut ± 2 | Agreement with true ability bands | Intermediate = Proven |
| Diagnostic budget | 8 (rapid fire) | 3 to 15 | Time to a stable plan, decision accuracy | M-07 |
| Bite length | 5 min | 3 to 12 | Bites finished per week | Minutes per proof doesn't rise |
| Revision share | 10% | 5 to 30% | Exam mark 45 days after term (I-505) | Topics learned don't fall |
| Points multiplier | 2 − P | 1 + k(1 − P), k 0.5 to 2 | Spread between easy and hard proof | No grind path |
| Pack thresholds | 2/3, 4/7, 12/30 proof-days | ± 1 | A daily persona fills 100% of packs, an irregular one about 70% | Nothing paid for logins |
| Deck length | 3 to 5 cards | 2 to 7 | Deck completion and next-day return | Never over 15 minutes |
| Calibration display | after 20 swipes | 10 to 50 | Stability of the shown ratio | Feeds the loop only after 50 |
| Confidence weight, right but not sure (`04e` §4) | 0.6 | 0.3 to 0.9 | Calibration MAE (M-26) | False Proven ≤ 5% |
| Fast-K schedule (D019 arm c) | 0.4·(2 / (1 + 0.15n) + 0.5) | b 0.05 to 0.3 | Checks per proof | False Proven ≤ 5% |
| CUSUM k, h (`04e` §8) | 0.1, 1.5 | k 0.05 to 0.2; h 1 to 3 | Lead time on a true drop | Under 1 false alarm per 100 answers |
| Opens weight in plan value (`04e` §10) | 0.5 | 0 to 1 | Readiness by deadline (M-29) | Plan valid (M-03) |
| Claim-validator stop list (`04c` §6) | Names under 4 characters plus a list | Add or drop names | Catch rate on planted claims | False-block ≤ 2% |
| G6 duplicate cut (`04f` §4) | Cosine 0.92 | 0.85 to 0.97 | Duplicates caught on the fixture | Real distinct items kept |

## 6.8 How we'll test with people

- **Hallway tests**, 5 students per round (v0.2 testing cadence): onboarding to first proof, a mock, a Board lesson, Just talk. Measures M-20 to M-22 and the avatar question (R-124).
- **Third interview round** (Q-INT): about 10 students covering first-years, a current backlog, a design hopeful and 2 or 3 more UPSC aspirants; plus four new questions (how streaks or apps made you feel, when and on what device you study, a 3-item AI-worry check, what you'd need to see before paying for coaching).
- **Quantitative survey [new, 2026-11-29]** (R-353, T036). A short anonymous form shared by the product lead's team. Internal target N ≥ 60 in 3 days (ours, not an organiser rule; the report shows the observed n, recruitment and limits). It gives the marginals the profiles are checked against (year, branch, goal family, weekly hours, CGPA band, study tools, interest-vs-evidence and goal-change rates), the `survey_summary.pdf` the guidelines ask for, and the baseline for DQ-16. The 30 interviews stay the qualitative half; the summary reports both, as counts.
- Everything a person says goes into `ops/insights/` as counts and paraphrase, never names.

## 6.9 Every mechanism and its eval

The done test for the tech side: each mechanism in `04c` to `04g` has an eval here, run by `python -m evals mechanisms` (R-275), code-checked unless the row says otherwise. Agent rows pass only when all 3 runs pass (pass^3, the tau-bench consistency measure, arXiv 2406.12045; R-276). Bars marked * are [untested] first guesses; the ratchet raises any bar met twice.

| Mechanism | Part | Eval | Bar | Tier |
| --- | --- | --- | --- | --- |
| Engine replay | `04e` §2 | Rebuild state from logs | Exact | Dev |
| Proof rule and shadow | `04e` §1 | e12, arms c and d, 3 seeds, 2 cohorts | False Proven ≤ 5% | Dev, then held-out |
| Calibration | `04e` §2, §6 | Predicted P against hidden truth | MAE ≤ 0.15 (M-26) | Dev, held-out |
| Practice units | `04e` §3 | Membership and id stability | 100% | Build |
| Evidence factors | `04e` §4 | Metamorphic relations on weights | All pass | Dev |
| Levels | `04e` §5 | Intermediate = Proven; Advanced needs timed or interleaved | 100% | Dev |
| Picker | `04e` §7 | Determinism and filters | 100% | Dev |
| Reviews and triggers | `04e` §8 | Jump, pause and drift cases | All pass | Dev |
| Open-answer marking (code recipe) | `04e` §9 | Agreement with 20 to 30 team-marked answers per kind | Checked before the thresholds freeze (E8, M1) | People |
| Plan value | `04e` §10 | Opens ordering; no dependent before its prerequisite | 100% | Dev |
| Lanes | `04c` §2 | 20 lane cases | 100%, pass^3 | Dev |
| Tool choice | `04c` §3 | 36 tool cases plus 12 no-tool | ≥ 34 of 36, pass^3 | Dev, fresh |
| `explain_path` | `04c` §3 | 20 path cases | 100% | Dev |
| Frontier | `04c` §4 | Longest seed profile | Block 2 ≤ 1,500 tokens | Build |
| Claim validator | `04c` §6 | 100 planted claims, 200 good sentences | Catch ≥ 95, false-block ≤ 2%* | Dev |
| Role play | `04c` §2 | 10 briefs × 3 adversarial students | In role, no score shown, caps hold, pass^3 | Dev, red team |
| Untrusted turns | `04c` §7 | Injection set | Zero writes | Dev, red team |
| Graph-first retrieval | `04d` §2 | I-405's questions, grown to 100 | Skill recall@5 ≥ 92.9, note recall@5 ≥ 88.1 | Dev |
| Frontier fuse | `04d` §2 | With and without a frontier | No loss beyond one question on frontier-free | Dev |
| Edge regression | `04d` §9 | 300+ `covers` cases | Note recall@10 ≥ 0.9* | Build |
| Fallback | `04d` §2 | 10 off-graph questions | All logged and said | Dev |
| Memory by graph | `04d` §5 | 10 cases at 3 ages | 9 of 10 at every age | Dev |
| Graph isolation | `04d` §1 | Cross-programme queries | 0 rows leak | Build |
| Families | `04f` §2 | Pinned seeds; solve against check | 100% | Build |
| Gates | `04f` §4 | Planted-fault fixture | As R-266 | Build |
| Release | `04f` §5 | Rebuild | Byte-identical | Build |
| Coverage | `04f` §9 | Deep-goal units at 3+ machine-checked | 100% by 29 Nov (R-027) | Build |
| Call registry | `04g` §1 | Calls outside the registry | 0 | Build |
| Egress | `04g` §4 | Every call type, voice on | 0 outside hosts | CI |
| Degraded modes | `04g` §6 | Each dependency down | As the table, no error text | CI |
| Latency and cost | `04g` §2, §3 | Traces on the 120 dev students | Within budgets* | Dev |
| `start_modality` | `04c` §3 | 12 cases across MOD-11 goals | Offers only what the table or the student allows, pass^3 | Dev |
| Disagree (AGT-05) | `04c` §3 | 15 weak plans with code-flagged concerns | 15 of 15 named, pass^3 | Dev |
| Persona block size | `04c` §5 | Token count | 1b ≤ 600; 1 + 1b ≥ 1,024 | Build |
| Tool schema size | `04h` §3 | Serialised tool list | ≤ 1,400 tokens* | Build |
| Pace, signals, edge doubt | `04e` §10b | Abandon, pause and flat-edge cases | All pass | Dev |
| Distractor tags | `04f` §3 | Every `signals` id is a direct prerequisite | 100% | Build |
| Generation queue | `04f` §3 | Top 50 are empty or thin units with dependents | 100% | Build |
| Fast lane | `04f` §5b | Planted wrong keys | None reach `machine-checked` | Build |
| Breaker and cache | `04g` §1 | 5 failures in 60 s; a repeated scene call | Breaker opens; cache hit | CI |
| Daily cap | `04g` §3 | A student pushed past the cap | Code-led replies with the cap line | CI |
| Interest vs evidence | `02` §2.4b | 8 one-lever twins, 2 invariance twins, 1 override (IVE-01 to IVE-06) | 11 of 11, pass^3; copy lint 0 trait or group words | Dev, held-out |
| Multi-semester | `02` §2.6 | 3-semester runs for 20 dev students incl. 10 goal drifters; plan valid at every boundary; mastered skills kept on a goal switch; every change has a reason | 100%* | Dev |
| Studio and open work | `03g` §6 | Planted-flaw, hidden-fact, AX scripted runs, market game, item families, agreement on code-marked open work (E8, M1) | As `03g` §6 | Dev, People |
| Data quality suite | `06` §6.10 | DQ-01 to DQ-16 on the release seed | As §6.10 | Build |
| Timestamp citations | `04d` §4 | 50-claim gold set (KG-13 in `research/02b`) | 90% of shown timestamps in the gold segment | Dev, when transcripts exist |

**Coverage lint** (part of R-275): a test reads every `Evals` table in `04c` to `04h` and fails when a row has no row here.

## 6.10 The data quality report [new, 2026-11-29]

The guidelines ask for a `data_quality_report` and a schema that show "how its accuracy and completeness were checked". The bar is current best practice, not "we checked it". Owner: stream 2 (tech-pm) for the suite. The **human-verified sample audit is owned by the product lead** (T035), done before submission.

**Shape.**
- A one-page scorecard comes first, then the table of checks with pass rate, bar and status, then known issues with an owner, then a changelog. This follows the Data Cards Playbook's "Ask and Audit" structure (Pushkarna et al., FAccT 2022, arXiv 2204.01075, *seen*).
- A machine-readable manifest: Croissant JSON-LD, plus Croissant-RAI for the synthetic profiles (MLCommons, arXiv 2403.19546 and 2407.16883, *seen*).
- Headings use ISO/IEC 25012's dimension names. The standard sets no thresholds, so the bars below are ours (*lead*).
- Accuracy is reported from **stratified samples with Wilson 95% intervals** where we sample (DQ-07), and as a full check where the set is small (DQ-06). Stratified sampling cuts annotation cost by 60 to 80% (Gao et al., PVLDB 2019, arXiv 1907.09657, *seen*).
- Where a model labels, its agreement with people is reported as Cohen's κ with a confusion matrix and abstentions, never as raw agreement.

| ID | Dimension | Check | Bar* |
| --- | --- | --- | --- |
| DQ-01 | Validity | Every course, rule and minor row passes the JSON Schema (enums for mode and type) | 100% |
| DQ-02 | Integrity | Course codes unique; prerequisite and slot codes resolve | 0 failures |
| DQ-03 | Integrity | Prerequisite graph acyclic (Tarjan SCC; SHACL can't express it) | 0 cycles |
| DQ-04 | Consistency | Credits, title and semester agree across curriculum PDF, course page and graph | 100%, exceptions listed |
| DQ-05 | Consistency | A prerequisite is offered in an earlier term under the institute's offering policy (same parity is only a first check) | 100% or listed |
| DQ-06 | Accuracy | **Human check of every rule value** against its quoted clause (about 30, T033 and T035). This is a census, not a sample (30 of 30 would only give a Wilson lower bound of 0.89) | 100% verified |
| DQ-07 | Accuracy | **Human audit** of about 150 stratified course→skill and goal→skill edges, plus the frozen judge-facing skills (53 listed, KG-07; T035) | Wilson lower bound ≥ 0.85 |
| DQ-08 | Accuracy | The model tagger against DQ-07's sample | κ ≥ 0.6 |
| DQ-09 | Accuracy | Answer keys: two blind solvers agree with the key (G3, `04f`) | ≥ 95% on released items |
| DQ-10 | Completeness | Per declared programme: courses with syllabus, objectives, credits, prerequisites and type | ≥ 95% core; electives reported |
| DQ-11 | Completeness | Goal skills with 2 or more gradable, released questions | Reported per goal; Software and AI first |
| DQ-12 | Completeness | The four rules the guidelines name (credit limit, minor eligibility, online credit, prerequisite) present, or marked "not published" | 4 of 4 |
| DQ-13 | Currentness | Every source carries `as_of`; the catalogue matches the current semester | 100% |
| DQ-14 | Traceability | Facts with a source and a page or row (the `sources.csv` rule, `10` §10.1c) | 100% |
| DQ-15 | Bank hygiene | Near-duplicate items (cosine ≥ 0.9 at 768) and items needing a missing figure | < 2% duplicates; figure items not released |
| DQ-16 | Profiles | Every PS edge case in 2 or more profiles; ≥ 80% plannable; no interview-anchored profile matches its interviewee on more than k = 2 quasi-identifiers (stated in the report); marginals within range of the survey (R-353) | All pass |

**Left out on purpose, and said under known limits:**
- Item difficulty and discrimination statistics, because they need real student responses.
- Membership-inference tests, which don't fit profiles generated from levers. DQ-16's re-identification check covers the real risk.

Bars marked * are first guesses; the ratchet raises any bar met twice.

