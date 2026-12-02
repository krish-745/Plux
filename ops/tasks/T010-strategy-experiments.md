---
id: T010
type: task
owner: tech-lead
status: done
stream: 2
feeds: [4, 5, 6]
assigned_by: tech-lead
links: [D009, D007, docs/product.md]
updated: 2026-12-02
---
# T010: Strategy experiments that settle D009's EXP slots

Every slot marked **EXP** in D009 gets an experiment: at least 3 strategies (one the simplest baseline), the same harness, fixed seeds, one-page report. The tech lead picks the winners on 2026-11-17, and D009 is updated with them.

## Rules

- Run on stream 2's harness (X00). The numbers come from simulated students with known hidden ability; LLM-played students are used only for conversation tests.
- A strategy wins only on the metrics in its row. Record tokens, p50 latency and the effort to ship.
- "It didn't help" is a finding. Write it up.
- Work on your stream's `wbs/` branch. Each report goes to `ops/insights/I-Xnn-<slug>.md` and is posted on your stream's trail as `entire trail finding`.

## Report (one page)

`Question · Strategies · Setup (harness version, seed, n, model) · Results table · Cost · 3 worst cases · Recommendation + confidence · What changes in D009 or docs/product.md`

## Experiments

| ID | Owner | Question | Strategies | Wins on |
|---|---|---|---|---|
| X00 | tech-pm | Harness and simulator (gate for all others) | Parametric students (hidden ability, forgetting, hint use, confidence bias); misconceptions must persist after one correction | Simulator passes the validity checks; one command prints the `docs/product.md` 13 measures |
| R1 | tech-2 | First plan | LLM only · shortlist + `check` + LLM repair loop · CP-SAT over pruned candidates (planner phases 4–6, already built) | 100% valid; same input, same plan; latency; quality of the "not possible" explanation |
| A1 | tech-2 | Proof-state moves | PRD bar · BKT · Elo/IRT · PRD bar gated by a probability | Error vs hidden truth; false-Proven rate; checks to Proven |
| A2 | tech-2 | Review timing | Fixed intervals · SM-2 · FSRS · half-life regression | Reviews per card at 90% retention; missed decays |
| A3 | tech-2 | Diagnosis in 12 questions or fewer | Fixed 10 · Elo-adaptive · IRT max-information · graph-aware (a miss lowers belief in prerequisites) | Questions to a usable picture; its accuracy |
| A4 | tech-2 | Re-planning after an event | Full re-plan · rule-triggered local patch · minimum-disruption solver | 11/11 events produce a change; validity; churn |
| A6 | tech-2 | Detecting struggle | PRD protocol · plus hints, time and confidence · learned detector | Detection lead time; false alarms |
| A5 | tech-lead | Teaching approach (tier 0) | Fixed · plain Thompson bandit · contextual bandit | Unseen-variant pass rate |
| P1 | tech-lead | Context per call | Full history · rolling summary · student card + tools on demand | Facts used correctly; contradictions; tokens |
| P2 | tech-lead | Facts from conversation | Every turn · at session end · extract + read back | Precision and recall; false constraints |
| P3 | tech-lead | "Why" explanations | Free LLM · templates + LLM reason · plus claim check | Claim-check pass rate; same goal and different evidence give visibly different plans |
| M1 | tech-lead | Open-answer grading | One call · rubric checklist · 3-vote · code where a key exists | Same answer, same grade 10/10; agreement with hand grades |
| D1 | tech-1 | Tagging questions and notes to skills | LLM zero-shot · embedding kNN · graph candidates then LLM pick (stream 5's phase 3 code as baseline) | Precision and recall on 100 hand-labelled items |
| D2 | tech-1 | Difficulty of new items | LLM estimate · embedding regression · none (Elo learns it) | Correlation with simulated truth; feeds A3 |

## X00 status (tech-pm, 2026-11-12)

Usable on `wbs/2.2-harness`: `python -m evals` runs simulator sim-1 (all nine validity checks pass) and prints the 13 measures. Simulator design, limits and bars are in `evals/README.md`. sim-1 freezes on 17 Nov. Before then, tech-2: do the A-experiments need prerequisite links between cards, or truth at the leaf level? sim-1 has neither.

## Dates

| When | What |
|---|---|
| 12 Nov, midday | X00 usable (a minimal version is fine) |
| 12–15 Nov | Runs |
| 15 Nov, 23:00 | All reports in `ops/insights/` |
| 16 Nov | Tech-lead review; reruns where results are unclear |
| 17 Nov | Winners written into D009; slice 1 builds on them |

**Done when** every EXP slot in D009 names a winner (or "baseline, no clear winner") with a link to its report.

## Closed (tech-lead, 2026-12-02)

The tech lead's five rows are settled; reports in `ops/insights/`, runners and raw results on `wbs/6.4-unified-backend`
(`evals/t010/`, `evals/t010/results/`). All on `gpt-5.6-terra`, synthetic students, about $1.30 in all.

| Row | Result | Report |
| --- | --- | --- |
| P1 context per call | Keep as built: recent turns word for word + running summary. 0.94 correct, no stale answers, 40% of full history's tokens; a memory card alone 0.50 | I-602 |
| P2 facts from conversation | Keep as built: save on the turn + summary candidates at close. Together recall 1.00, no false facts | I-601 |
| P3 "why" explanations | Keep as built: code template + one model sentence + claim check. 40 of 40 passed, nothing invented | I-603 |
| M1 open-answer grading | Code only, E8 stands (tech lead's call). The recipe needs more accepted phrasings and a lower stuffing cap; check against team-marked answers | I-604 |
| A5 teaching approach | Not run (no approaches to compare yet); keep the fixed approach, revisit with real usage logs | I-605 |

The other owners' rows (R1, A1-A4, A6 for tech-2; D1, D2 for tech-1) are theirs and are not covered by this close.
