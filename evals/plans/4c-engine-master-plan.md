# The 4C engine master plan: engine, personalisation, adaptation, mastery

Stream 2 (tech-pm), written 2026-11-14 on `wbs/2.2-harness`. **Status: PROPOSED.** Every pick here is a recommendation; the tech lead decides architecture, models and evals, the product lead decides anything the student sees, and both decide scope (CLAUDE.md, "Escalate early").

**What this file is.** One plan for how the engine (box 4C in `docs/architecture/architecture_overview_v1.md`) turns into the three rubric lines that carry 45% of the score: Personalisation, Adaptation and Mastery Evaluation (`docs/PS.md` section 7, 15% each). For each decision it lists several ways to do it, compares them, says which experiment settles it, and which eval case checks it.

**What it is built on.** It links rather than copies:

| Source | Where | What it gives this plan |
| --- | --- | --- |
| The pipeline in detail | `experiments/prototype_1/full_pipeline_detailed.md` (main), cited below as **FP §n** | What is BUILT, PROTOTYPE, AGREED, PROPOSED; every measured number |
| D009 | `ops/decisions/D009-backend-workflow.md` | The engine function names and EXP slots. The authority |
| T010 | `ops/tasks/T010-strategy-experiments.md` | The experiment IDs (R1, A1 to A6, P1 to P3, M1, D1, D2), dates and report format. **This plan uses only those IDs.** New arms sit under an existing ID and are marked `NEW ARM` |
| Architecture v1 | `docs/architecture/` on `wbs/2.3-architecture-v1`, especially `ProfessorTurn_integration_v1.md` §4 and `deep/3-learning-planning-adaptation.md` | The engine records, interim functions and the event flow |
| The harness | `evals/` on this branch: `README.md`, `measures.py` (M-01 to M-13), `events.yaml` (ADP-01 to ADP-11), `sim/`, `cohort/DESIGN.md` | What we can measure today, and what we can't |
| Web research | Section 12, with a verification status on each source | The comparison arms |

Labels follow FP: `BUILT`, `PROTOTYPE`, `AGREED`, `PROPOSED`, `NOT BUILT`. A number without a source says `untested`.

---

## 0. The short version

1. **The chain is one loop, not four boxes.** The engine holds the student's evidence and the rules. Personalisation reads them into a first plan. Adaptation changes the plan when evidence or the student changes. Mastery decides what the evidence proves, which feeds the next personalisation. If mastery is wrong, the other two are wrong with it. So the one number the whole chain is judged on is the **false-Proven rate** (FP §6.4: about 8% of "proven" topics are under the goal's 0.70 and about 35% under the harness bar of 0.8). Fix that first.
2. **How we stand out.** Most teams will ship an LLM that writes a plan and calls it personalised. Our edge is that every claim the buddy makes is checked, and we can show it: plans checked twice by code that shares nothing (FP §4.7), proof states with a stated error rate, adaptation that names its trade-off in numbers, and a scoreboard of strategies we compared and the ones we threw away. "We tried five mastery models; here is why this one won" is a story no chatbot team can tell.
3. **The picks, if T010 confirms them** (section 9 has the full matrix):

| Slot | Recommended default | Strongest challenger to run against it |
| --- | --- | --- |
| R1 plan | CP-SAT over pruned candidates (BUILT) | LLM proposes, CP-SAT repairs (NEW ARM) |
| A1 mastery | Beta-Bernoulli per leaf with item difficulty, gated by a lower credible bound, plus the PRD bar | BKT (pyBKT) and the KT engine variants V0 to V6 |
| A2 review timing | FSRS with default parameters | Half-life regression; fixed Leitner |
| A3 diagnosis | Elo-adaptive with a fixed stop rule repaired | IRT max-information; graph-aware (knowledge-space fringe) |
| A4 re-plan | Rule-triggered local patch, then `check` | Minimum-disruption CP-SAT (churn penalty) |
| A5 teaching approach | Fixed rule | Thompson bandit over approaches (ZPDES-style) |
| A6 struggle | PRD protocol (STR-03) | Plus hints, time and rapid-guess signals; wheel-spinning at 10 attempts |
| M1 open grading | Code where a key exists; rubric checklist otherwise | 3-vote with a stability check |
| P1 to P3 | Student card + tools on demand; extract and read back; templates + LLM reason + claim check | Their simpler baselines |

4. **What I trust least.** That sim-1 can rank A1 and A3 strategies honestly. sim-1 has no prerequisite links and no leaf-level truth (`evals/README.md`, "Known limits"), and any strategy whose model resembles the simulator's gets an unfair edge. Section 3.3 proposes sim-2 and a cross-simulator check for this reason.

> **In plain words:** This is the whole plan in a few lines. The four parts (engine, plan, adapt, mastery) are really one loop, and each feeds the next. The biggest problem today is that the system sometimes says a student has proven a skill when they haven't, so that gets fixed first. We stand out by showing that every answer the buddy gives has been checked, not by having a nicer chatbot. The table is our best guess for each choice, and the experiments will confirm or overturn it. The part we trust least is our simulated students.

---

## 1. Product thinking: why this chain, in this order

### 1.1 The user problem

The product lead's own statement of the problem is in `docs/product/why.md` and wins over this paragraph. What follows is this plan's reading of it, **untested** until the interview rounds confirm it.

A student knows where they want to go (a software role, research, civil services, a startup) and does not know which courses, in which order, inside which rules, will get them there, or whether what they already did counts. Today they piece it together from seniors, the curriculum PDF and guesswork. The PS personas (`docs/PS.md` Appendix A) and ours (`docs/product/students.md`: Riya, Kabir, Meher) all share one failure: **they cannot tell what they really know**. A grade in a course two years ago, a claim in an interview, and a practice score are treated as the same thing.

So the order is:

| Step | The student's question | What the engine must answer | Rubric line |
| --- | --- | --- | --- |
| Engine | "Is any of this true?" | Rules as data, evidence with a weight, one clock | Data & KB (15%), Engineering (10%) |
| Personalisation | "What should my plan be?" | A valid plan for *this* student's evidence, goal and hours, citing real course codes | Personalisation (15%) |
| Adaptation | "Something changed. Now what?" | A changed plan, the trade-off in numbers, the best valid option when the request is impossible | Adaptation (15%) |
| Mastery | "Did I actually learn it?" | A proof state from tested evidence, with a short adaptive check | Mastery (15%) |

Mastery is last in the student's story and first in the build, because it is the input to both of the others.

### 1.2 Principles every option below must keep

These come from FP §1 and D009 §5. An option that breaks one is ruled out, however well it scores.

1. **The LLM proposes, code checks, the student decides.** No model computes eligibility, credits, a keyed grade, a schedule or a mastery state.
2. **Proof over claims.** A claim never makes anything Proven (FP §4.3, §6.6).
3. **Every plan is checked twice** by code that shares nothing with the planner.
4. **Same input, same output.** Seeds fixed, canonical JSON, temperature 0.
5. **Works without the model.** Every flow has a template or rule fallback.
6. **The student can see and override.** Every change carries a reason; overrides are logged as signals (`evals/events.yaml` change fields).

### 1.3 Success, measured

The north star is M-01, readiness gained per student per week (`evals/measures.py`). The rubric-facing measures and their bars:

| Measure | Bar | Status today |
| --- | --- | --- |
| M-03 plans valid against every rule | 100% | not wired (needs `plan()` + `check()` on main) |
| M-04 recommendations that exist in the KB | 100% | not wired |
| M-05 mastered content reassigned | 0 | not wired |
| M-06 same input, same plan | 100% | not wired; FP §4.5 shows byte-identical SHA-256 across processes |
| M-07 questions to a usable diagnosis | ≤ 12 | median 4, usable 37% vs 16% baseline (M-07, engine 54f24cc) |
| M-08 same answer, same grade | 10 of 10 | not wired (needs M1) |
| M-09 events producing a change with a reason | 11 of 11 | not wired (needs `adapt()`); cases ready in `events.yaml` |

This plan adds three measures that the rubric asks about and nothing measures yet. They are `NEW` and extend the product doc's 13 measures (`docs/product/measures-risks-decisions.md` §13), so both PS leads accept or reject them:

- **M-14 false-Proven rate:** share of Proven cards whose hidden mastery is under the bar. Target ≤ 5% (untested; the prototype is at 8% vs the goal level, FP §6.4).
- **M-15 checks to Proven:** median assessed items from first attempt to Proven, for students whose hidden mastery is above the bar. Lower is better; this is the over-practice side of M-14 (Pelánek & Řihák 2017, section 12).
- **M-16 churn per event:** courses or steps moved per adaptation event that the event did not require. Lower is better ("without redundant content", PS section 7).

### 1.4 What judges will see (the demo story)

The PS asks to "show the same persona's plan after a strong versus a weak mid-semester quiz" (section 7, "Demonstrating adaptation"). Our version of that moment, built on the experiments below. **A proposal for the product lead**, who owns the demo script (`docs/product/demo-and-rubric.md`) and what each screen shows; the scoreboard and a visible "checked twice" mark are new screens nobody has agreed to:

1. Riya's plan v1, every course code clickable to its source, with "checked twice" visible.
2. A weak quiz: plan v2 inserts a prerequisite card, says why, and says what it costs ("about 45 minutes; 3 checks"), from FP §8.3.
3. A strong quiz: v2' skips the proven part instead, and nothing she has proven is reassigned (M-05 = 0).
4. She asks for something impossible: the buddy names the exact rule and offers the nearest valid plan (QuickXPlain, FP §4.6).
5. **The scoreboard:** one screen showing the T010 results, the strategies that lost, and the false-Proven rate. This is the slide that separates us from teams with a chatbot.

> **In plain words:** Why are we building this, and in this order? Students can't tell what they really know: an old grade, a claim and a practice score all look the same to them. So we build the 'did they really learn it' part first, even though students meet it last. Six rules apply to every option, such as "the AI suggests, the code checks". We measure success with the team's numbered measures, and we added three new ones. The demo idea is to show the same student's plan change after a good quiz and after a bad one, and then show the scoreboard of options we tried and rejected.

---

## 2. Rubric phrase to experiment: coverage

Every phrase the rubric uses for our three lines, and what settles it. A phrase with no experiment is a finding.

| Rubric phrase (PS section 7) | Settled by | Eval or case | Gap |
| --- | --- | --- | --- |
| "reflect the student's skills, gaps, goal and preferences" | R1, P3 | P3's "same goal, different evidence, visibly different plans" | Needs a plan-diff metric (section 5.1) |
| "weighing evidence by its reliability" | A1 | Evidence-weight ablation (section 7.1) | **No experiment today.** A1 ranks models, not weights. Add the ablation |
| "valid against all constraints" | R1, `check` | M-03, perturbation tests (FP §4.7) | Ordinance caps live only in the prototype (FP §8.4) |
| "realistic for the semester calendar and weekly time" | R1 | Hours cap; ADP-04, ADP-06 | Study hours vs class hours was mis-parsed in 28 messages (`evals/README.md`, parser finding) |
| "only courses that exist in the knowledge base, citing course codes" | R1, closed-world guard | M-04; the `CSX99` probe | The keyword parser misses 2-digit alias codes (parser finding) |
| "change the plan over multiple semesters" | A4 | ADP-05, ADP-08, rolling horizon (FP §4.8) | `replan()` has no caller outside tests (FP §4.8) |
| "behaviour, goal changes, interest–evidence mismatch and student overrides" | A4, A6 | ADP-02 to 04, 07, 08, 09 | T4 exists only in the prototype (FP §8.5) |
| "explain the trade-offs" | P3, A4 | Change record fields `readiness_before/after`, `dates_before/after` | Readiness needs `forecast`, not built |
| "say clearly when a request is not possible and offer the best valid option" | R1 | QuickXPlain minimality test (FP §4.6) | Explanation quality is judged by nobody yet; add a human-labelled set (section 5.1) |
| "toward the goal efficiently, without redundant content" | A4, A1 | M-05, M-16 (new) | M-16 is new |
| "determine whether the target skill was acquired" | A1 | M-14 (new), error vs hidden truth | The 35% under the harness bar (FP §6.4) |
| "diagnostic short and adaptive" | A3 | M-07 | The stop rule always fires at 4 on one-leaf cards (M-07) |
| "generated questions and grading reliable" | M1, D2 | M-08; item validity checks | **No experiment for generated questions.** Add a generated-item verifier (section 7.4) |
| "mastery based on tested evidence" | A1 | "claims never prove" property test | Test exists for the card roll-up (FP §6.6); add it to the harness |

Three rubric phrases have no experiment today: evidence weights, generated-question reliability, and the plan-diff metric. Sections 5.1, 7.1 and 7.4 add them.

> **In plain words:** We went through every sentence the judges use to score our three areas and asked which experiment answers it. Three sentences had no experiment: how we weigh evidence, whether AI-written questions are reliable, and whether different students really get different plans. We added an experiment for each.

---

## 3. The engine foundation (4C)

### 3.1 What exists

The engine is the set of pure functions in D009 §4. FP §2.3 and `ProfessorTurn_integration_v1.md` §4 list them. Today:

| Function | State | Where |
| --- | --- | --- |
| `card_state`, `readiness` | BUILT on samples | `engine/cards.py` |
| `next_step` | BUILT | `engine/next_step.py` |
| `diagnose` | BUILT (Elo) | `engine/diagnose.py` |
| `check` | BUILT, wraps the app validator | `engine/check.py` → `app/validator/check.py` |
| `plan` | BUILT in `app/planner`; second CP-SAT in `prototype_1/macro.py` | FP §4.5, §8.4 |
| `update_mastery`, `schedule_review`, `adapt`, `struggle`, `forecast`, `fork` | NOT BUILT (interim proposals in `ProfessorTurn_integration_v1.md` §4.3) | |

### 3.2 Invariants the engine must keep, as tests

Each of these is an eval case or a property test, not a sentence in a doc. Most come from FP §8 and the 19 code-tied cases that `evals/cohort/DESIGN.md` ("Design changes", behaviour axes) proposes for cohort v2. Those are suspected bugs to turn into fixtures, not confirmed ones.

| Invariant | Test shape | Exists? |
| --- | --- | --- |
| A claim never makes a card Proven | Property: any evidence list of only `claim`/`weak` gives `you_said_so` at most | Engine test yes; harness no |
| Two items on one leaf can't prove a 16-leaf card | Fixture | Listed in cohort DESIGN |
| A plan that fails `check` is never stored | Perturbation per violation kind | Yes (FP §4.7) |
| Same seed, same history | 27 seeded walks, every command (FP §8.9) | Yes, prototype |
| Admin no-op edit + replay is byte-identical | Frozen calibration (FP §6.2) | Yes, prototype |
| Engine imports without DB libraries | Import test | **No.** `engine` pulls SQLAlchemy through `check` (FP §10) |
| Rapid-guess discount applies to right answers too | Fixture | Listed as a suspected case in cohort DESIGN |
| Half credits survive the plan schema | Fixture (10 of 63 students broke, FP §8.4) | Fixed in prototype; T014 for the schema |
| A routine gate never opens on a failed latest result | Fixture: two 88% exercises then a 35% quiz (FP §6.4) | **No.** It opens today |

### 3.3 The harness: where each experiment can run

The column that decides the schedule.

| Needs | Experiments | Status |
| --- | --- | --- |
| **sim-1 today** (card-level truth, forgetting, hints, misconceptions, 12 items per card) | A1 on one-leaf cards, A2, A3 on one-leaf cards, A5, A6, M-07 | Usable; freezes 2026-11-17 |
| **sim-2** (prerequisite links, leaf truth) | A1 on graph-backed cards, A3 graph-aware arm, A4 RA4KT vs baseline, M-14 on real cards | NOT BUILT. Spec below |
| **Rules and catalogue only, no student model** | R1, `check`, M-03 to M-06, A4 validity and churn | Runnable once `plan()` is on main |
| **An LLM key and a call budget** | R1 LLM arms, P1 to P3, M1, D1, D2, parser LLM arm | Blocked: needs a key and budget from the leads (FP §14 item 12) |
| **Real students** | Learning gain, M-02, M-10 to M-12 | Hallway tests; `product` skill `references/research.md` |

**sim-2, proposed (tech-pm builds it; tech-2 says what A-experiments need before 17 Nov):**

- Leaf-level hidden mastery, drawn per card and spread across its leaves.
- Prerequisite transfer: learning a leaf raises the learning rate of its dependents in proportion to the prerequisite's mastery (the "outer fringe" idea of knowledge-space theory).
- Keep sim-1's answer model (probit) so no T010 strategy shares the simulator's model (`evals/README.md`).
- **Cross-simulator check.** Rank every A1 and A3 strategy on two simulators with different answer models (probit sim-1/2, and a BKT-style generator). A strategy that wins on one and loses on the other has learned the simulator, not the student. This is the "robust evaluation matrix" idea (Doroudi, Aleven & Brunskill 2017, section 12). Cohort v2 already plans the same guard for the graph: truth is generated on a perturbed copy (noisy `tests` weights, dropped `requires`), so a strategy that reads the clean graph can't win by sharing the generator's structure (`evals/cohort/DESIGN.md`, "Perturbed-graph truth"). sim-2 should reuse it. v1's 63 students stay frozen until T010 ends.

**What simulation can't claim.** Simulated students test the machinery, never learning (engineering skill, "Evals"). LLM-played students are worse than they look: they drop planted misconceptions after one correction (arXiv 2605.12748) and show "competency bias" towards correct answers (BEAGLE, arXiv 2602.13280). We use them for conversation tests only, as T010 says.

> **In plain words:** This is what the engine already has and what is missing. There is a list of things the engine must never get wrong, and each one should be an automatic test. Then a table of which experiments can run on our fake students today, which need a better simulator (sim-2), which need an AI key, and which need real students. And a warning: fake students can test our machinery, but they can never prove that anyone learned.

---

## 4. The four end-to-end pipelines to compare

Individual T010 slots pick winners one at a time. Judges see the whole chain. So, beside the slot experiments, run the full chain in four configurations on the same students, events and seeds, and show the results side by side. Each one is a coherent design someone could defend.

| | **P-A Rules** (the floor) | **P-B Classic** (recommended) | **P-C Frontier** | **P-D LLM-led** (the strawman most teams build) |
| --- | --- | --- | --- | --- |
| Parse | Keyword parser | LLM to a closed enum schema + clarifying question | P-B + ambiguity-type first (AT-CoT) | LLM free text |
| Plan | Greedy by goal weight + `check` | CP-SAT + QuickXPlain + `check` | P-B + minimum-disruption objective + LLM repair proposals checked by CP-SAT | LLM writes the plan; `check` rejects; retry |
| Mastery | PRD bar only | Beta-Bernoulli + item difficulty + PRD bar gated by lcb | KT engine V6 or BKT + conformal interval | LLM reads history and says "mastered" |
| Diagnose | Fixed 10 items | Elo-adaptive, stop rule fixed | IRT max-information + graph-aware belief | LLM picks questions |
| Review | Fixed intervals | FSRS default params | FSRS + per-student fit when ≥ N reviews | None |
| Adapt | Full re-plan on every event | Rule-triggered local patch + `check` | P-B + bandit over teaching approach + struggle detector | LLM rewrites the plan |
| LLM calls per plan | 0 | 3 (FP §4.10) | 3 to 5 | 5 to 15 (untested) |

**Score each on:** M-03 to M-07, M-09, M-14 to M-16, tokens, p50 latency, and rerun stability. P-D exists only to measure the gap; it never ships, because it breaks principle 1. A measured "an LLM-led plan was valid X% of the time; ours, 100%" is the strongest single slide we can make.

**What it costs.** Not nothing. P-A runs with no key once `plan()` and `check()` reach main. P-B and P-C need `update_mastery` and `adapt` (not built), and their LLM stages need a key. P-D needs a key and a call budget. So the full four-way run is a slice-2 job (by 23 Nov). P-D's planning stage is the same as R1-a, so R1 pays for that part.

> **In plain words:** Instead of only comparing single parts, we also run the whole system four ways: rules only, our recommended classic setup, a cutting-edge setup, and an "AI does everything" setup. The last one is what most teams will build. We run it only to measure how often it breaks the rules, and it never ships. This needs more code first, so it is a job for the 23 Nov round.

---

## 5. Personalisation

### 5.1 R1: the first plan

**The decision:** which courses, in which term, for this student, inside every rule.

| Arm | Idea | Source | CPU, cost | Expected weakness |
| --- | --- | --- | --- | --- |
| R1-a LLM only (T010) | The model writes the plan; `check` grades it | — | 1 to 3 calls; tokens scale with catalogue | Invents codes, breaks caps; no proof of infeasibility |
| R1-b Shortlist + `check` + LLM repair loop (T010) | Code shortlists eligible courses; LLM picks; `check` rejects; LLM repairs | Common agent pattern | 2 to 6 calls | Loops; no optimality; nondeterministic |
| R1-c CP-SAT over pruned candidates (T010, **BUILT**) | Booleans per (course, term), rules as assumption literals, weighted objective, QuickXPlain on infeasible | FP §4.4 to §4.7; OR-Tools | 0 calls; ms (the prototype's `macro.py` re-solves in 1.4 ms, FP §8.9; `app/planner` is untimed) | Objective weights hand-set; plans can look samey |
| R1-d **NEW ARM** LLM proposes preferences, CP-SAT decides | LLM turns soft free text ("I like hands-on courses") into objective weights within bounds; CP-SAT solves | Multi-objective planning (FaiREO, arXiv 2109.05931) | +1 call | Weight drift between reruns; must cache |
| R1-e **NEW ARM** Diverse top-k | CP-SAT returns the best plan plus 2 alternatives that differ by ≥ 2 courses (no-good cuts), each with its trade-off | Standard CP technique | 3 solves | More to explain; UI must stay simple |

**Recommendation:** R1-c as the default (already built). Run R1-e because it serves "explain the trade-offs" and makes the Fork screen real. Run R1-a so the gap is measured (pipeline P-D).

**Which `plan()`?** Two CP-SAT models exist (`app/planner` and `prototype_1/macro.py`). FP §15 leaves the choice to R1. Recommendation: `app/planner` (validator, QuickXPlain, versions, tests), and port the prototype's ordinance caps, half credits and DE-as-elective fix into it. Cost: a day of tech-2's time. Untested.

**Metrics:** M-03, M-04, M-06 at 100%; p50 latency; tokens; and two new ones:
- **Plan sensitivity:** for pairs of students with the same goal and different evidence, the share of pairs whose plans differ. P3 already asks for this. Target: every pair whose proven-skill sets differ by a course's worth of skills gets a different plan.
- **Infeasibility explanation quality:** 30 impossible requests from the layer-4 messages, each explanation rated by two people (names the rule, offers a valid option, no invented code). Report Cohen's kappa; a judge LLM is trusted only after agreeing with 20+ human labels (engineering skill).

**The parse stage (inside R1, no separate T010 ID).** The keyword parser scores 42 of 87 exact, rule recall 0.43 (`evals/README.md`). Arms: keyword (built) · LLM to enum schema with one retry then a clarifying question (built, `app/llm/parse.py`) · **NEW ARM** predict the ambiguity type first, then ask (AT-CoT, arXiv 2504.12113). LLMs rarely ask clarifying questions unless prompted to judge ambiguity first (CLAMBER, arXiv 2405.12063; arXiv 2605.25284), which is why the third arm exists. Metrics: exact parse on the 87 gold messages, clarify precision and recall on the 39 that should ask, false rules (a rule that loosens the institute's never passes; FP §4.1).

**Engineering, to do it perfectly:**
- Fix the three parser causes first (2-digit alias codes, loose aliases, study hours vs class hours). Each is a failing case in `parse_eval.py` today.
- Cache LLM parses by (prompt version, model, input hash). Parse once; plan many times.
- The solver's objective weights move to one versioned `Weights` object logged with each plan, so a plan can be replayed with its weights.

### 5.2 P1, P2, P3: context, facts, "why"

These are the tech lead's (T010). Summary of arms and the one thing to add:

| ID | Arms (T010) | Add | Metric |
| --- | --- | --- | --- |
| P1 context per call | full history · rolling summary · student card + tools on demand | **NEW ARM** tiered memory (MemGPT-style: core block always in, archive by tool; arXiv 2310.08560) is the same as arm 3 with eviction rules; test eviction on 20 planted facts across sessions | Facts used correctly; contradictions; tokens |
| P2 facts from conversation | every turn · session end · extract + read back | Nothing; extract + read back is the PS-safe default (constraints read back, FP §5) | Precision, recall, false constraints |
| P3 "why" text | free LLM · templates + LLM reason · plus claim check | Check numbers too: the prototype's narration check catches invented codes but not wrong numbers (FP §8.8). The app's `check_text` checks both (FP §4.9); use it | Claim-check pass rate; sensitivity (above) |

**Product why.** Explanations build trust only when they are scrutable and true (Tintarev & Masthoff, section 12). A wrong number in a "why" costs more trust than no "why" at all, so the template fallback stays.

### 5.3 D1 and D2: tags and item difficulty

D1 (tagging) and D2 (difficulty of new items) feed every mastery number: a wrong tag puts evidence on the wrong leaf. They are stream 4's. Only one addition: run A1 on the `noisy_tags` graph variant at 5%, 10% and 20% (`experiments/kg/`, FP §9), so we know how fast M-14 degrades when tags are wrong. That sets D1's precision bar from a consequence, not a guess.

> **In plain words:** This is how the first plan gets made. There are five ways to build it. We keep the solver we already have, and we test two upgrades: offering a couple of alternative plans, and letting the AI turn soft wishes ("I like hands-on courses") into preferences that the solver respects. We also fix the step that reads the student's goal, which today gets only about half the messages exactly right. What the AI sees, what it remembers and how it explains belong to the tech lead; we only added a few checks there. Wrong topic tags quietly poison the mastery numbers, so we measure how much.

---

## 6. Adaptation

### 6.1 A4: re-planning after an event

**The decision:** when an event lands, what changes, at which tier, with what reason.

| Arm | Idea | Source | Cost | Expected weakness |
| --- | --- | --- | --- | --- |
| A4-a Full re-plan (T010) | Every event re-solves everything | — | ms per solve | High churn: courses move that the event did not touch |
| A4-b Rule-triggered local patch + `check` (T010 default) | One rule per ADP case; T1 to T7 triggers (FP §8.2) | Prototype | µs to ms | Rules can miss interactions between two events |
| A4-c Minimum-disruption solver (T010) | CP-SAT with a penalty for each change from the current plan (minimal perturbation) | Standard replanning practice | ms | Penalty weight is one more constant to set |
| A4-d **NEW ARM** RA4KT-style counterfactual remediation for T2 | Pick the smallest set of prerequisites whose improvement lifts the target past a bar | FP §8.3; the closest published work is KTCF (arXiv 2601.09156, AAAI 2026). **"RA4KT" was not found in any search**; check what spec A cites before naming it in judge-facing text | µs | FP §8.3: picks the same prerequisites as the baseline except near the target, on one scenario |
| A4-e **NEW ARM** Knowledge-space fringe | Remediate only the inner fringe (unproven prerequisites directly below the failure); new work only from the outer fringe | Doignon & Falmagne (section 12) | µs | Needs reviewed prerequisite edges |

**Recommendation:** A4-b as the default with A4-c as its macro layer (the prototype already splits micro and macro, FP §8.1). A4-d stays only if it beats A4-b on sim-2 across a sweep of `beta_link` and target closeness. If it doesn't, write it up as "didn't help" (T010 rules) and drop it; it costs us an explanation we can't defend in Q&A.

**Metrics:** M-09 11 of 11; M-03 after every event; M-16 churn; and for T2, **checks to recover** (assessed items until the target card is back to Practising or Proven) on sim-2.

**The 11 cases** (`evals/events.yaml`): ADP-01 strong check · 02 weak check, repeated misses · 03 slow progress, heavy hints · 04 steps not done · 05 grades entered · 06 hours change · 07 course rejected · 08 goal changed · 09 interest and evidence diverge · 10 exam near · 11 admin edits the catalogue. Every Change record must fill all 11 `change_fields`. ADP-07 and ADP-10 fixtures are `weak` (N01 has no recommended elective or exam date); fix the fixtures before scoring.

**Engineering:**
- One compose step builds every plan, so a live event, an admin edit and a replay give the same plan (FP §8.1). Keep it when porting to `engine/adapt`.
- Events carry the KG and rule versions in force, so a replay reproduces the result (`deep/3` §9 envelope).
- T2 fires on about 40% of events on real data (FP §8.2). Before A4 is scored, A6 must set the threshold; otherwise A4 measures noise.

### 6.2 A6: detecting struggle

| Arm | Idea | Source |
| --- | --- | --- |
| A6-a PRD protocol (T010 default) | STR-03: no three right in a row within ten attempts means step down | `docs/product/systems.md` |
| A6-b plus hints, time and confidence (T010) | Add hint share, time ratio, confidence gap | sim-1 models hints and confidence |
| A6-c learned detector (T010) | Logistic regression on the same features | — |
| A6-d **NEW ARM** wheel-spinning | Flag after 10 attempts without mastery | Beck & Gong, AIED 2013 (section 12) |
| A6-e **NEW ARM** effort filter first | Remove rapid guesses (response time under a threshold) before any struggle rule | Wise 2017 (section 12); FP §6.3 already down-weights them |

**Drift to settle first:** the engine flags `struggling` at 2 fails in the last 3; STR-03 says something else (`ProfessorTurn_integration_v1.md` §4.3). A6 picks one; the leads confirm.

**Metrics:** detection lead time (attempts between hidden struggle onset and the flag), false alarms per 100 attempts. sim-1 is enough.

### 6.3 A5: teaching approach (tier 0)

| Arm | Idea | Source |
| --- | --- | --- |
| A5-a Fixed | One approach per stage | — |
| A5-b Thompson bandit (T010) | Beta posterior per approach on unseen-variant pass | Standard |
| A5-c Contextual bandit (T010) | Features: support level, struggle flag, prior | Standard |
| A5-d **NEW ARM** ZPDES | Bandit over activities ranked by recent learning progress, restricted to the zone of proximal development | Clement et al. JEDM 2015, arXiv 1310.3174 |
| Target for all | Aim for about 85% success on practice | Wilson et al., Nature Communications 2019. Shown for machine learners; human transfer is extrapolated, so treat it as a target to test, not a law |

**Caution from the literature:** RL and bandit policies often beat weak baselines, and simple mastery heuristics close much of the gap (Doroudi, Aleven & Brunskill 2019). So A5-a has a real chance of winning, and "fixed" winning is a good outcome: it is cheaper and explainable.

**Metric:** unseen-variant pass rate (T010). sim-1 has no teaching-approach effect, so A5 needs a simulator change or real students. **Flag for the tech lead:** as specified, A5 can't be scored on sim-1.

### 6.4 `next_step` (fixed in D009; comparison PROPOSED)

D009 fixes the order (review due > struggling prerequisite > lead journey's next core card). HOME-09 in the PRD puts a sprint deadline first and adds "the card that unblocks the most" (OQ-14). This is open between both PS leads. Offer them data instead of a debate: run both orders on sim-2 for 6 simulated weeks and report M-01 (readiness per week), reviews missed and deadlines missed. A 30-minute spike once sim-2 exists.

> **In plain words:** This is what happens when something changes. There are five ways to re-plan. The default is small rule-based fixes, plus a solver that avoids moving things that didn't need to move. The prototype's fancier remediation method must beat the simple one, or we drop it. There are five ways to spot that a student is stuck. Choosing a teaching style can't be tested on today's simulator. The order of "what to do next" differs between two documents, so we suggest settling it with data instead of an argument.

---

## 7. Mastery

### 7.1 A1: proof-state moves

**The decision:** from a stream of graded evidence, what does the student know, how sure are we, and is it Proven.

| Arm | Idea | Source (section 12) | Data needs | Fits small data, CPU? |
| --- | --- | --- | --- | --- |
| A1-a PRD bar (T010) | 2 strong passes, distinct items, one unseen and alone (FP §6.6) | PRD 8.1 | none | Yes; no uncertainty, can't forget |
| A1-b BKT (T010) | 2-state HMM: learn, guess, slip | Corbett & Anderson 1995; pyBKT | Hundreds of responses per skill to fit; use fixed priors otherwise | Yes |
| A1-c Elo / IRT (T010) | Ability minus item difficulty, online | Pelánek 2016 | Works online from few answers | Yes |
| A1-d PRD bar gated by a probability (T010 default) | A1-a plus P(mastered) ≥ threshold | D009 | as the gate's model | Yes |
| A1-e **NEW ARM** Beta-Bernoulli per leaf + Rasch difficulty, gated on a lower credible bound | Conjugate posterior; Proven needs the bar **and** lcb ≥ goal level − margin | Standard conjugate model; item difficulty as in Elo/Rasch (Pelánek 2016). (simpleKT, arXiv 2302.06881, is a simple attention model trained on large data, so it does not support this arm) | 5 to 10 answers (unverified) | Yes, and the bound is native |
| A1-f **NEW ARM** KT engine V0 to V6 | Beta buckets + HMM + forgetting (FP §6.2, §6.5) | Prototype | as A1-e | Yes |
| A1-g **NEW ARM** PFA or DAS3H | Logistic on success and failure counts with forgetting; multi-skill items | Pavlik 2009; Choffin et al. EDM 2019, arXiv 1905.06873 | Tens of responses per skill | Yes; needs a fit |
| Ruled out | DKT, SAKT, AKT, SAINT, GKT | Piech 2015 and others | Thousands of students | Overfit at our scale; GPU advised. LLM-based KT (NTKT arXiv 2511.02599) needs a 7B model; a 2026 EDM poster argues compact KT beats LLMs on accuracy and cost |

The data-needs column comes from a research agent's memory, not a paper; treat it as unverified.

**Licences.** pyBKT is MIT and FSRS's reference code is MIT (both unverified; check each repo's LICENSE before adding a dependency, PS section 6). Every arm here is small enough to implement from the paper in the standard library, which is what `kt_engine` already does (FP §6.2). Prefer that over a new dependency.

**Recommendation:** A1-e, gated as A1-d says, with the bar from A1-a. It is the simplest model that gives an uncertainty bound, and the bound is what lets us state a false-Proven rate. Fall back to A1-a + A1-c if A1-e's M-14 is not at least 3 points lower on both simulators.

**Why the threshold matters more than the model.** Pelánek & Řihák (UMAP 2017) found that what data the mastery decision uses, and the threshold, matter more than which learner model you pick. So A1 must report a **threshold sweep**, not one point: plot M-14 (false-Proven) against M-15 (checks to Proven) for each arm, and let the leads pick the point on the curve. That is also a product decision: a stricter bar means more checks for every student.

**Two prototype findings A1 must fix before it is scored** (FP §6.4):
1. The routine gate opens with a failed quiz as the latest result. Add "latest assessed result is not a miss" to every gate (the `routine` T3 rule already does, FP §8.3).
2. The dual gate can never be met by a student steady at the goal's own level (lcb_25 under 0.70 after 200 checks at 70%). Set the lcb bar and the goal level together, with a margin.

**Evidence-weight ablation (fills the rubric gap in section 2).** "Weighing evidence by its reliability" needs its own experiment. Run the winning A1 arm with (i) the prototype's instrument weights (quiz 1.2, exercise 1.8, project 3.3, exam 5.0; FP §6.3), (ii) all weights equal, (iii) weights fitted on sim-2. If equal weights do as well, say so; it is simpler to explain.

**Metrics:** error vs hidden truth (RMSE), calibration (ECE and Brier on predicted correctness; a model can rank well and be badly calibrated, Pelánek et al. "Better model, worse predictions"), M-14, M-15. Report per student type (overclaimer N02, serial restarter S029, no-time S043), not only the mean.

### 7.2 A3: the diagnostic, 12 questions or fewer

| Arm | Idea | Source |
| --- | --- | --- |
| A3-a Fixed 10 (T010) | Same 10 items | — |
| A3-b Elo-adaptive (T010 default, **BUILT**) | Least-seen leaf, then p nearest 0.5 (FP §6.7) | Pelánek 2016 |
| A3-c IRT max-information (T010) | Item with the most Fisher information at the current estimate; stop when the standard error is under a bar | CAT literature |
| A3-d Graph-aware (T010) | A miss lowers belief in prerequisites; a pass raises belief in what it requires | Knowledge-space theory; needs sim-2 |
| A3-e **NEW ARM** Stop on uncertainty | A3-b's item choice with A3-c's stop rule | — |

**The known failure:** on a one-leaf card the gaps stop rule always fires at 4 questions, giving a usable diagnosis in 37% of runs (M-07). A3-e tests the obvious fix. **The "usable diagnosis" definition** (belief within 0.15 of truth) is proposed and needs tech-2 and the tech lead's yes before A3 is scored.

**Metric:** questions to a usable picture, and its accuracy (M-07). Plot usable share against questions asked for each arm, 1 to 12.

**Engineering:** the prototype has one quiz item per topic; sim-1 has 12 synthetic items per card. A3-c and A3-d need real item difficulties (D2), so they run on sim-1's bank first.

### 7.3 A2: review timing

| Arm | Idea | Source |
| --- | --- | --- |
| A2-a Fixed intervals (T010) | 1, 3, 7, 14, 30 days | — |
| A2-b SM-2 (T010) | Anki's old default | — |
| A2-c FSRS (T010 default) | Stability and difficulty per card; schedule for a target retention | Ye et al. KDD 2022; open-spaced-repetition `srs-benchmark` reports FSRS-6 log loss about 0.345 vs SM-2 about 0.616 on about 10k Anki collections (secondary sources; check the repo before quoting) |
| A2-d Half-life regression (T010) | Exponential forgetting with a learned half-life | Settles & Meeder ACL 2016 |

**Caution:** FSRS's benchmark measures prediction, not learning. sim-1 forgets exponentially to a floor, close to HLR's shape, so HLR may win on sim-1 for the wrong reason. Run A2 on sim-1 and on a power-law forgetting variant, and trust only a winner of both.

**Metric:** reviews per card at 90% retention; missed decays (T010).

### 7.4 M1 and generated questions

M1 (open-answer grading, tech lead): code where a key exists · one call · rubric checklist · 3-vote. Default: code for keyed items, rubric checklist with a stability check (grade twice; disagreement means no update) for open ones (D009 §5). Bar: M-08 10 of 10, and agreement with hand grades.

**NEW (fills the rubric gap "generated questions … reliable").** Any item the LLM writes goes through a verifier before a student sees it (engineering skill, "Generate ahead, verify, cache"): the key is computed in code where possible, the item is tagged to an existing leaf, and a second call must solve it to the same key. Metric: share of generated items rejected, and share of accepted items a human finds wrong in a sample of 30. Owner: stream 6, with stream 4 for tags.

### 7.5 Roll-up to cards and journeys

Built on samples (FP §6.6). Two open product calls the A1 numbers should inform, not settle: the failing-leaf rule (a leaf whose latest result failed blocks Proven; costs one more check, catches false-Proven) and medium evidence earning half points. Report M-14 with and without the failing-leaf rule, so the product lead decides with a number.

> **In plain words:** This is how we decide whether a student really knows something. There are seven ways to track knowledge. Deep-learning models are out, because we don't have nearly enough data. Our pick is a simple probability model that also tells us how sure it is. Research says the pass bar matters more than the model, so we test many bar levels and let the leads pick the trade-off between "wrongly proven" and "too many checks". Two known bugs must be fixed first. The section also covers the short diagnostic quiz, when to schedule reviews, grading open answers, and checking AI-written questions before students see them.

---

## 8. Eval cases: what to test with which

Code checks first, LLM judges only after human agreement (engineering skill, "Evals").

| Area | Case set | Kind | Where | Runs now? |
| --- | --- | --- | --- | --- |
| Parse | 87 layer-4 messages + 24 probes, 39 should-ask | Gold labels | `evals/parse_eval.py` | Yes (keyword parser) |
| Closed world | Unknown alias codes (`CSX99`), codes in clarifications | Code check | parser + `assert_closed_world` | Partly; alias regex gap |
| Plan validity | 63 students × goals; 40 seeded random requests; perturbation per violation kind | Property + perturbation | `app/` tests | Yes in `app/`; not in harness |
| Infeasibility | 30 impossible requests | Human-rated, kappa | NEW | No |
| Determinism | Same request twice in two processes | SHA-256 | `app/` tests | Yes |
| Adaptation | ADP-01..11 fixtures, Change fields complete | Fixture + predicate | `evals/events.yaml` | Fixtures yes; `adapt()` no |
| Random walks | 27 seeded walks, every command | Property | prototype tests | Yes (prototype) |
| Mastery | sim-1 63 students; sim-2 when built; the persona edge cases (overclaimer, restarter, no-time, tests-out-of-everything S025) | Hidden truth | `evals/sim/` | sim-1 yes |
| Mastery edge cases | The 19 code-tied cases proposed for cohort v2 (`evals/cohort/DESIGN.md`, "Design changes") | Fixtures | cohort v2 | Listed; build as fixtures |
| Robustness | `no_prereqs`, `noisy_tags` graph variants | Seeded variants | `experiments/kg/` | Yes |
| Prompt injection | Strings in notes, uploads, messages | Growing set | NEW | No |
| Learning | Within-subject: 8 students, two topics, buddy vs none, pre/post/1-week retention, Hake gain | Real students | product research | No |

> **In plain words:** One table: which test set checks which part, and whether it can run today.

---

## 9. The experiment matrix, ranked

Priority: **1** moves a 15% rubric line and runs on what exists; **2** needs one build step; **3** nice to have.

| ID | Arms | Wins on | Measure | Runs on | Owner | Pri |
| --- | --- | --- | --- | --- | --- | --- |
| A1 | a, b, c, d (T010) + e, f, g (new) + weight ablation + threshold sweep | RMSE, ECE, false-Proven, checks to Proven | M-14, M-15 | sim-1 (one-leaf), sim-2 (graph) | tech-2 | 1 |
| R1 | a, b, c (T010) + d, e (new); parse arms | Validity, rerun, latency, explanation quality, sensitivity | M-03, M-04, M-06 | Rules + catalogue; LLM key for a, b, d | tech-2 | 1 |
| A4 | a, b, c (T010) + d, e (new) | 11/11, validity, churn | M-09, M-03, M-16 | Rules + sim-2 for T2 | tech-2 | 1 |
| A3 | a to d (T010) + e (new) | Questions to usable, accuracy | M-07 | sim-1; sim-2 for d | tech-2 | 1 |
| Pipelines P-A to P-D | Section 4 | All of the above | All | Needs `update_mastery`, `adapt`, a key | tech-pm | 2 |
| A6 | a, b, c (T010) + d, e (new) | Lead time, false alarms | — | sim-1 | tech-2 | 2 |
| A2 | a to d (T010), two forgetting shapes | Reviews per card at 90%, missed decays | — | sim-1 + variant | tech-2 | 2 |
| M1 + generated items | T010 arms + verifier | Same answer same grade; human agreement; reject rate | M-08 | LLM key | tech-lead | 2 |
| P1, P2, P3 | T010 arms + P1 eviction test + P3 number check | T010 | — | LLM key | tech-lead | 2 |
| D1, D2 + noisy-tag A1 | T010 arms | Precision/recall; correlation | — | Hand labels; graph variants | tech-1 | 2 |
| `next_step` order | D009 vs HOME-09 | M-01, missed reviews and deadlines | M-01 | sim-2 | tech-2, leads | 3 |
| A5 | a to c (T010) + ZPDES | Unseen-variant pass | — | Needs a teaching effect in the simulator, or real students | tech-lead | 3 |

**Report format** for every row: T010's one page (question, strategies, setup with harness version and seed, results, cost, 3 worst cases, recommendation with confidence, what changes in D009). Each report goes to `ops/insights/I-Xnn-<slug>.md`.

**Dates** (T010 and FP §12): reports due 2026-11-15 23:00; tech lead review 16 Nov; winners into D009 on 17 Nov; sim-1 freezes 17 Nov. Slices: one card proven 17 Nov, one week adapted 23 Nov, one semester converged 29 Nov, three students and one admin 4 Dec. Submission 6 Dec.

**What can actually run today.** "Runs on" above says which simulator is enough. A second question decides the schedule: does code exist to run the arm now?

| Runs today, no key | Needs code first | Needs a key |
| --- | --- | --- |
| A3 arms b, c, e (the harness already imports `engine.diagnose`) · A1 arm a (`engine/cards.py`) and arms e, f as offline functions fed by `adapters/app_rows.py`'s `prototype` target (the prototype's `kt_engine` and `kt_variants` take `EvidenceEvent`s) · A2 (four small schedulers over sim-1 review logs) · A6 arms a, b, d, e (rules over sim-1 attempt logs) · R1-c on the 63 students (`app/` tests run; harness wiring missing) | M-03 to M-06 in the harness (needs `plan()` + `check()` on main) · A4 (needs `adapt()`) · A1 arm g (needs a fit) · sim-2 | R1 arms a, b, d · parse LLM arm · P1 to P3 · M1 · D1, D2 |

**Realistic read of the dates.** FP §11 says none of the T010 reports had started as of 14 Nov, and they are due on the night of 15 Nov. Not all of this fits. Suggested cut for 15 Nov, for the tech lead to accept or change: **A3** (b, c, e) and **A1** (a, e, f, with the threshold sweep) on sim-1 one-leaf cards, and **A2**. R1 for 15 Nov is R1-c's validity and rerun numbers from `app/`'s own tests; the LLM arms wait for a key. Everything else moves to a second round before slice 2 (23 Nov), with sim-2. Nothing is dropped, only ordered.

> **In plain words:** All the experiments in one ranked table. They can't all be done by tomorrow night's deadline, so the plan says what to run now (diagnosis, mastery and review timing on the current simulator) and what moves to the 23 Nov round. Nothing is dropped, only reordered.

---

## 10. Drift found while writing this (report, not fixed)

| Where | What disagrees | Suggested fix | Owner |
| --- | --- | --- | --- |
| `next_step` order | D009 §4 vs HOME-09 (`docs/product/surfaces.md`) | Run section 6.4; leads decide | Both PS leads |
| Struggle rule | Engine `struggling` = 2 fails in last 3; STR-03 = no 3 right in a row within 10 | A6 picks; leads confirm | tech-2, product lead |
| Two mastery models | `app/student_state.py` max-ratchet vs `kt_engine` vs `engine/cards.py` PRD bar | A1 picks one; the planner reads `CardState` | tech-2 |
| Card ids | Harness `framing_a_problem` vs engine `framing_problem`; 17 of 37 harness cards have no engine card (FP §3.3) | One card list in `kg/cards.json` | product lead (list), stream 4 (topics) |
| Credit scale | `evals/cohort/DESIGN.md` line 39 says "15 to 25 graph credits (30 to 50 ordinance)"; FP §8.4 says the doubled scale is superseded, cap 28 per semester, no scale factor | Update cohort DESIGN and its check to the current ordinance | tech-pm (stream 2, mine) |
| RA4KT name | FP §8.3 and spec A in `docs/reading/adaptation_implementation.md` (on `wbs/5.1-research`) define it by its loss and its search. Spec A's open points shown there give no paper, and a web search found none by that name | tech-2 to say where the name and loss come from before any judge-facing use; if it's our own, call it that | tech-2 |
| Engine purity | `engine` imports `app` and SQLAlchemy via `check` (FP §10) | Import test; move the validator behind an interface | tech-2 |
| Two `plan()` models | `app/planner` vs `prototype_1/macro.py` | R1 names one (section 5.1) | tech-2 |

> **In plain words:** These are places where two of our documents say different things, for example two different rules for "the student is struggling". We listed each one with who should fix it. We didn't change anything ourselves.

---

## 11. Pre-mortem: it's demo day and this failed. Why?

| Failure | Cheapest prevention |
| --- | --- |
| A judge asks "how do you know she learned it?" and we have only simulator numbers | Run the 8-student within-subject study before 4 Dec; show its numbers, however small, beside the simulator's |
| The weak-quiz demo shows no change, because the gate already opened (FP §6.4 bug) | Fix the gate first; add the Riya weak-then-strong fixture to CI |
| The LLM key hits a rate limit live | Every call has a template fallback; demo runs with the key off once as rehearsal (M-06 covers rerun stability) |
| A strategy "won" on sim-1 because it shares the simulator's shape | Cross-simulator check (section 3.3) |
| An explanation states a wrong number | Use `check_text` for numbers as well as codes everywhere (section 5.2) |
| The scoreboard slide looks like self-grading | Numbers come from the harness at a commit hash; a `fresh-eyes` reviewer reads the slide blind |
| Too many experiments, none finished | The cut in section 9 |

> **In plain words:** Imagine demo day went badly. Why? Each likely cause is listed with the cheapest way to prevent it, for example rehearsing the demo once with the AI switched off.

---

## 12. Sources

Verification status: **checked** means a research agent found the paper in a web search on 2026-11-14 and confirmed it exists from search results and snippets. Nobody read an abstract page in full, let alone the paper. **Unverified** means it came from an agent's memory. Check both kinds against the paper before any judge-facing use. No number from a paper in this file has been checked against its full text.

**Mastery and knowledge tracing**
- Corbett & Anderson, "Knowledge tracing," UMUAI 1995. Unverified.
- Pelánek, "Applications of the Elo rating system in adaptive educational systems," Computers & Education 2016, doi 10.1016/j.compedu.2016.03.017. Checked.
- Pelánek & Řihák, "Experimental analysis of mastery learning criteria," UMAP 2017, doi 10.1145/3079628.3079667. Checked. The basis for the threshold sweep.
- Pelánek, Effenberger et al., "Better model, worse predictions," AIED 2021 (fi.muni.cz/~xpelanek/publications/aied21afm.pdf). Checked.
- Liu et al., pyKT, NeurIPS 2022 Datasets & Benchmarks, arXiv 2206.11460. Checked.
- Liu et al., simpleKT, arXiv 2302.06881 (2023). Checked. A simple attention-based baseline that's competitive with heavier deep KT models. It is still a trained neural model, so it supports "simple beats complex" but not "fits our data size".
- Choffin, Popineau, Bourda & Vie, DAS3H, EDM 2019, arXiv 1905.06873. Checked.
- Pavlik, Cen & Koedinger, Performance Factors Analysis, AIED 2009. Unverified.
- Piech et al., Deep Knowledge Tracing, NeurIPS 2015, arXiv 1506.05908. Linked from `references/frontier.md`.
- NTKT (KT as next-token prediction), arXiv 2511.02599 (2025). Checked.
- "Faster, cheaper, more accurate: specialised KT models outperform LLMs," EDM 2026 poster. Checked (title and abstract).

**Adaptation and scheduling**
- Settles & Meeder, "A trainable spaced repetition model for language learning," ACL 2016, doi 10.18653/v1/P16-1174. Checked.
- Ye, Su & Cao, "A stochastic shortest path algorithm for optimizing spaced repetition scheduling," KDD 2022. Unverified (title from memory). Benchmark: github.com/open-spaced-repetition/srs-benchmark; quoted log-loss figures are from secondary sources and disagree in the third decimal.
- Clement, Roy, Oudeyer & Lopes, "Multi-armed bandits for intelligent tutoring systems," JEDM 2015, arXiv 1310.3174. Checked.
- Wilson, Shenhav, Straccia & Cohen, "The eighty five percent rule for optimal learning," Nature Communications 2019, doi 10.1038/s41467-019-12552-4. Checked.
- Rafferty, Brunskill, Griffiths & Shafto, "Faster teaching via POMDP planning," Cognitive Science 2016, doi 10.1111/cogs.12290. Checked.
- Doroudi, Aleven & Brunskill, "Where's the reward? A review of RL for instructional sequencing," IJAIED 2019, doi 10.1007/s40593-019-00187-x. Checked.
- Doroudi, Aleven & Brunskill, "Robust evaluation matrix," L@S 2017. Checked (abstract).
- Doignon & Falmagne, Knowledge Spaces, Springer 1999. Unverified.
- Kim, Lee & Kim, "KTCF: actionable recourse in knowledge tracing via counterfactual explanations," AAAI 2026, arXiv 2601.09156. Checked. Closest published work to the prototype's RA4KT.
- Beck & Gong, "Wheel-spinning: students who fail to master a skill," AIED 2013. Checked.
- Wise, "Rapid-guessing behavior," Educational Measurement: Issues and Practice 2017. Checked.

**LLM tutors (why the guardrails matter)**
- Bastani et al., "Generative AI without guardrails can harm learning," PNAS 2025. Checked. Practice scores rose with an unguarded GPT; exam scores fell 17% once it was removed. This is the evidence for "the student can't get the answer without thinking."
- Wang, Ribeiro, Robinson, Loeb & Demszky, Tutor CoPilot, arXiv 2410.03017. Checked.
- LearnLM, arXiv 2412.16429. Checked (preference results, not learning gains).
- Kestin et al., AI tutor RCT in physics, Scientific Reports 2025, doi 10.1038/s41598-025-97652-6. Checked; effect size not confirmed.

**Personalisation and evaluation**
- Kuhn et al., CLAM, arXiv 2212.07769; CLAMBER, arXiv 2405.12063; Tang, Soulier & Guigue, AT-CoT, SIGIR 2025, arXiv 2504.12113; "Knowing but not showing," arXiv 2605.25284. Checked.
- Polyzou, Kalantzi & Karypis, FaiREO, arXiv 2109.05931. Checked.
- Packer et al., MemGPT, arXiv 2310.08560. Checked.
- Tintarev & Masthoff, explanations in recommender systems, 2007 and Recommender Systems Handbook 2015. Checked.
- Scarlatos et al., "Simulated students in tutoring dialogues: substance or illusion?" arXiv 2601.04025; "Towards valid student simulation with LLMs," arXiv 2601.05473; "Simulating students or sycophantic problem solving?" arXiv 2605.12748; BEAGLE, arXiv 2602.13280; Kuchibhotla et al., arXiv 2507.08232. Checked. The case against using LLM students to score learning.
- Mandel et al., offline policy evaluation for educational games, AAMAS 2014. Checked (abstract).
- Hake 1998 (normalised gain), Brooke 1996 (SUS), Nielsen & Landauer 1993. Unverified.

Each source we rely on in a report should be added to `docs/reading/learning-science.md` with its date and one line on why (frontier check, step 5).

> **In plain words:** The research papers we drew on. "Checked" only means we confirmed the paper exists. Nobody has read the full papers yet, so check one before quoting it to judges.

---

## 13. What happens next

1. The tech lead reads sections 0, 9 and 10, and says yes, no or change to the cut for 15 Nov, the three new measures (M-14 to M-16), and the new arms.
2. tech-2 answers whether A1 and A3 need sim-2 before 17 Nov (asked in T010; this plan says yes for graph-backed cards and A4's T2).
3. tech-pm (stream 2) builds sim-2 and the pipeline scoreboard, fixes the credit-scale drift in `evals/cohort/DESIGN.md`, and wires M-14 to M-16 into `evals/measures.py` as "not wired" until an engine arm exists.
4. The product lead decides the failing-leaf rule and the bar's strictness from A1's threshold sweep, and the `next_step` order with the tech lead.
5. Every T010 report also runs `python -m evals.scorecard <results.json>` (section 14) and pastes its output into the report.

> **In plain words:** Who does what next: the tech lead approves the cut and the new measures, tech-2 answers the simulator question, we build sim-2 and the scoreboard, and the product lead picks how strict the pass bar is.

---

## 14. How an option wins: gates, weights and the winner rule

Status: **PROPOSED** (tech-pm, 2026-11-14). The tech lead approves before T010 uses it, because it adds weights to T010's rule that "a strategy wins only on the metrics in its row." The numbers live in `evals/plans/scorecard.yaml`; if this section and the file disagree, the file wins. The code is `evals/scorecard.py`, with tests in `evals/tests/test_scorecard.py`.

### 14.1 Where the metrics come from

Each metric had to pass three questions, in this order:

1. **Does the PS name it?** Every metric quotes a PS section 7 phrase, or the PS section 5 split between the LLM and code. Nothing is scored that the PS doesn't ask for, except review timing, which is weighted low and says so.
2. **Is it a "must"?** If the PS says must, valid, only, or clearly, the metric becomes a **gate** (pass or fail). It is never a weight, because a weight could be traded for something else.
3. **How much does a mistake hurt the student, and does a later stage depend on it?** That sets the weight within a stage.

### 14.2 The tie-break rule (decided 2026-11-14, tech-pm: "check the PS and do accordingly")

The PS settles most cases itself. "Mastery based on tested evidence", "say clearly when a request is not possible" and "the same persona's plan after a strong versus a weak quiz" are PS lines, so they are gates. A demo-friendly option can't trade them away. The PS also scores Product Thinking (15%) on "a clear user problem" and "success measurement", which rewards the option that protects the student and can show its numbers. So:

- **The PS names it:** it's a gate or a top weight. Nothing outranks it.
- **The PS is silent:** student harm decides.
- **Demo visibility** never decides a pick. It decides how we *show* the pick. The scoreboard (section 1.4) turns an honest, slower option into the strongest slide.

### 14.3 Gates (any failure means the arm is out)

| Gate | Bar | PS line |
| --- | --- | --- |
| Plans valid against every rule | 100% | 7, "valid against all constraints" (M-03) |
| Only courses in the KB | 100% | 7, "only courses that exist in the knowledge base" (M-04) |
| Mastered content reassigned | 0 | 7, "without redundant content" (M-05) |
| Same input, same output | 100% | 7 Engineering, "consistent results on re-runs" (M-06) |
| Same answer, same grade | 10 of 10 | 7, "grading reliable" (M-08) |
| A claim never proves | always | 7, "mastery based on tested evidence" |
| Impossible request names the rule and the best valid option | always | 7, "say clearly when a request is not possible" |
| Strong vs weak quiz gives different plans | always | 7, "Demonstrating adaptation" |
| Works with the model down | always | 7 Engineering, "LLM timeouts and rate limits" |
| No LLM computes something checkable | 0 cases | 5, rule checks, credit totals and scheduling are deterministic |
| Checks to Proven over the baseline | at most +4 | tech-pm, 2026-11-14 (D017, was +2): up to 4 extra checks per card to cut false-Proven under 10% |

### 14.4 Weights within each stage (each stage sums to 100; the stages count equally, as PS section 7 does)

Decided 2026-11-14 (tech-pm): **the three stages count equally**, as in the PS.

| Stage | Metric | Weight | Why this weight |
| --- | --- | --- | --- |
| Personalisation | Plan fits this student (different evidence, different plan) | 35 | The rubric's first phrase; what "personalised" means |
| | Impossible requests handled well (human-rated) | 20 | The PS names it; a dead end is the worst moment |
| | Realistic for hours and calendar | 20 | The PS names it; study vs class hours already went wrong in 28 messages |
| | Explanation is true (codes and numbers) | 15 | A wrong number costs more trust than no reason |
| | Tokens, latency | 5 + 5 | Engineering is 10% of the rubric, and both are cheap for every arm |
| Adaptation | Right change for each of the 11 events | 30 | The PS lists the triggers |
| | Churn (unrequired moves) | 25 | "Efficiently, without redundant content" |
| | Trade-off stated in numbers | 20 | "Explain the trade-offs" |
| | Struggle lead time, false alarms | 8 + 7 | Feeds the right change; a false alarm annoys the student |
| | Overrides honoured | 10 | The PS names overrides; mostly a gate already |
| Mastery (v2) | False-Proven rate | 25 | Worst harm: the student thinks they're ready and fails the exam or interview; both other stages depend on it |
| | Correct-Proven share (proven **and** truly at the goal level) | 20 | The other half of false-Proven. Without it, "never say Proven" won (I-502: P-C proved 6% of cards and led on sim-1). Weight 20 so a large drop is a veto |
| | Reached goal at the end | 10 | "Move the student toward the goal" |
| | Lapsed days (shown Proven while truly below the bar) | 10 | Proof that's stale is as misleading as proof that's wrong |
| | Checks to Proven | 5 | Over-practice; mostly handled by the +2 gate |
| | Diagnosis usable, questions | 5 + 5 | "Short and adaptive" |
| | Calibration, error vs truth | 5 + 5 | "Weighing evidence by its reliability" |
| | Reviews per card | 5 | Keeps proof valid; the PS is silent, so low |
| | Generated questions wrong | 5 | "Generated questions … reliable" |

### 14.5 The winner rule

1. Gates first. An unreported gate makes the result **provisional**, never a pass.
2. Each metric scores against the simplest arm: the difference divided by the metric's `scale` (the gap that counts as a full point), capped at ±1. A gap inside the seed-to-seed spread scores 0, so run 3 or more seeds.
3. **Veto:** an arm at least half a point (`veto_score` −0.5) below the baseline on a metric weighted 20 or more can't win. A metric the baseline reports and the arm can't (because it never got there) scores −1, not a free pass (v2).
4. The highest positive score wins. Within 0.05 of the top, the **simplest arm** wins (Pelánek & Řihák 2017: the threshold matters more than the model). If no arm is positive: "baseline, no clear winner", which is a finding (T010).
5. **Sensitivity:** every weight is moved by ±10. If the winner changes, the verdict is "leads' call", and the report shows which weight flipped it.

**What I trust least here:** the `scale` values. They set how much a gap is worth, and I chose them by judgement (for example, 2 points of false-Proven is a full point). Section 14.5's sensitivity check catches weight choices but not scale choices. Fix: set each scale from the first real run's seed-to-seed spread.

> **In plain words:** This is how we pick a winner fairly. First come pass/fail rules taken straight from the PS: an option that breaks one is out, however good it looks. The remaining options get a score from weighted measures, and the three areas count equally, as in the PS. Differences smaller than the random noise between runs count as a tie. Near-ties go to the simpler option. If moving one weight a little changes the winner, the leads decide instead of the numbers. A script does all of this, so picking a winner is a command we run, not a debate.

---

## 15. What PS sections 5 and 6 add to this plan

Re-reading the PS showed four asks that the earlier sections didn't cover.

| PS line | What it needs from this plan | Where it goes |
| --- | --- | --- |
| 5: "justify which parts are handled by the LLM and which are computed deterministically … and how much context is passed to each call" | One table per LLM call: call type, what it decides, why not code, context passed (fields and token count), fallback. FP §5 has the decision side; **context size per call is missing everywhere** | P1's report (section 5.2) produces it. Gate `llm_computes_checkable` checks the split |
| 6.1: "the complete journey: Assess → Personalise → Learn → Practise → Adapt → Demonstrate Mastery, for at least two or three dissimilar student goals" | Every pipeline (section 4) runs on at least three dissimilar goals, not only SDE. Today only SDE and AI have topic maps; 42 of 63 students get empty plans (FP §9) | **Blocking.** Goal maps for two non-CS goals (for example higher studies and civil services) belong to stream 4 and the product lead's card list. Without them, no pipeline can be scored on the PS's own terms |
| 6.1: "any edit must trigger re-processing so the buddy reflects it immediately" | ADP-11 (admin edits the catalogue) is the eval; its replay must be byte-identical for a no-op edit (FP §6.2) | Section 6.1, gate on ADP-11 |
| 6.4: "how the student profile is represented and updated from evidence (learning), how plans are generated and validated (planning), and how each request … is handled (solving)" | The technical write-up's three parts map onto this plan's three stages. Each T010 winner's report becomes a paragraph of it | Report template: add "how this reads in the technical write-up" |

Also from section 5: the README must state the LLM the solution was tuned and tested on. So every LLM-arm report must name the model it ran on, and the R1, P and M1 winners are only winners **for that model**.

> **In plain words:** These are four things the PS asks for that the plan didn't cover yet. The biggest: the PS wants the full journey working for at least two or three very different goals, and only two goals (software and AI) have the content map they need today. Until two non-computing goals are mapped, we can't score any pipeline the way the PS asks. We also have to state how much information each AI call is given, and nothing measures that yet.
