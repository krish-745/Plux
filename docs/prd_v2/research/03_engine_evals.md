# PRD v2 research, track 3: the engine, the admin lab and the eval hill-climb (index)

Status: research for PRD v2, 2026-11-19. Nothing here is decided. It builds on prototype 2 (`experiments/prototype_2/` on `wbs/5.1-research`), D015 to D019, I-501 to I-505 and the T020 runs, and adds outside research. Numbers come from repo decisions, insights or cited sources. Anything else is marked [untested].

Updated 2026-11-19 evening: the brief's revised version (challenge every number, be verbose enough for auto mode, proactive outside to-dos) and the 20 interviews, read with the product lead's go-ahead, are folded in.

| File | Holds |
| --- | --- |
| `03_engine_evals.md` (this) | Summary, interview evidence, decisions, requirements, questions, sources |
| `03a_engine_math.md` | What exists; the core math v2 (difficulty, levels, selection, calibration, signals, bites, drop-off, points, modalities, bank, outside work, to-dos, goal change, irregular weeks); the engine build map |
| `03b_evals_lab.md` | The admin lab, synthetic students, eval suites, unseen sets, the red team loop, Langfuse, the model benchmark, the north star, tuning sweeps, the evals build map |

## 0. The short version

1. **Keep prototype 2's engine as the core** (one ability per skill with uncertainty, memory, nightly calibration, exact replay). v2 adds layers; it does not replace it.
2. **The question bank is the limit, not the math** (D019: 61 to 64% of goal topics have no quick question). Every proposal states the questions per skill it needs.
3. **Levels = difficulty band × question format × conditions.** That gives "mastery by question type" a checkable meaning.
4. **Calibration means the plan stopped changing**, not a precise estimate. Twelve questions cannot make a goal precise (I-501).
5. **About 25 new signals per answer and session**; a one-tap confidence rating first.
6. **The admin page becomes a lab** listing every lever with the direction it should move the plan, and that list becomes a code-checked eval. It is what judges will do.
7. **The "GAN-like" loop is red team, system, referee**, with code as the default referee, a sealed held-out set and a mis-specified simulated cohort.
8. **Benchmark 12 model cells plus two baselines** (same model with no engine; engine with no model), after probing each cell.
9. **North star: the share of an all-knowing oracle's result we reach.** We never reach 100%, so there is always headroom.

## Interview evidence for the engine and evals

20 interviews (students across CS, AI, maths and computing, economics, electronics, civil, mechanical and physics; second to fourth year). Counts are this track's reading, paraphrased, with no names. Product and psychology findings are track 1's.

| What students said or showed | Count | What it means for the engine or evals |
| --- | --- | --- |
| Their goal changed clearly since joining | 9 of 20 (2 more narrowed it) | Goal switch is a core lever: mastery carries over by skill, readiness is recomputed, re-diagnosis fires on the new goal only (03a 2.13); a metamorphic relation per switch (03b 3.3) |
| Named a second or fallback goal | 6 of 20 | Fallback goal is a first-class profile lever; plan shares time across skills both goals need |
| Did zero goal practice in the previous week, because of an internship, a club or a competition | 4 of 20 | Irregular weeks are normal: calendar-aware load, weekly targets, planned pauses never read as drop-off (03a 2.14) |
| Measured progress by outside practice-site counts or contest ratings | 7 of 20 | Outside ratings become priors, volume becomes a weak claim, outside steps return as checks (03a 2.11) |
| Had not taken a mock for their target (of the 7 whose answer was recorded) | 6 of 7; most planned to start one or two months before | Timed mocks start early and small, and are the gateway to the Hard level (03a 2.2, 2.9) |
| Showed a gap on a quick fundamentals question despite heavy outside practice (of 4 asked) | 2 of 4 | Volume is not breadth: claims and counts never prove; the quick check is what moves mastery |
| Turn to AI chat first when stuck | 6 of 20 (2 take a break, 1 asks friends or seniors) | Proof must be unseen and done alone (CARD-09); fast, perfect answers on hard questions get a second check rather than full weight [untested rule] |
| Hold a grade target (one called theirs very hard to reach) | 6 of 20 | A grade target is a lever; course mastery feeds the academic part of the plan, not only the career goal |
| Said their institute courses did not help their goal directly | 4 of 20 | Show the link from a course skill to the goal in each "why" (the goal graph's `needs` edges) |
| Preferred videos (3), books or text (3), or "depends on the topic" (2) | 8 who said | Format preference is a lever for resources and to-dos, not for checks |
| Start online courses and stop | 1 said so outright | Drop-off risk and bite length (03a 2.6, 2.7) |

## Recommended decisions

1. Build v2 on prototype 2's engine, not prototype 1's. It already has calibration, replay and one ability per skill.
2. Define levels as band × format × conditions, with Intermediate equal to today's Proven. Mastery by question type then means something checkable.
3. Show percentile difficulty only on skills with enough calibrated questions. Select questions by target chance, not percentile, which is unstable on thin skills.
4. Measure calibration by stable decisions (TTC), not precision, because 12 questions cannot make a goal precise (I-501).
5. Re-diagnose on triggers (forgetting, CUSUM drift, new evidence, long gap), with 3-question mini-checks, so a diagnostic is never a one-off.
6. Add the confidence tap first among new signals: one tap, four evidence cases, a metacognition score.
7. Keep D018's micro-topic for mastery, and deliver it in personal bites of about 5 minutes. This squares D018 with the brief.
8. Pay points × (2 − P) for proof, so harder proof pays more and easy grinding pays nothing extra; hints, packs and streaks follow the gamification track.
9. Route mastery modalities by a goal-blueprint table, with voice interviews and role plays capped as evidence until their judge is calibrated.
10. Make the metamorphic lever suite the main eval. It is code-checked and mirrors what judges will do.
11. Hold out a mis-specified student cohort, so the hill-climb is not circular.
12. Run the red team, system and referee loop with code as the default referee and shrinking of failing cases.
13. Probe all 12 model cells first, then benchmark with a plain-model baseline to show our lift on the same model.
14. Set the oracle-share north star at 0.9, so there is always headroom.
15. Leave review scheduling on the D017 ladder until real reviews exist: prototype 2 reads recall from the ladder's bucket level and logs FSRS in shadow (I-505).

16. Outside contest ratings act as priors and volume claims as weak claims, because interviews showed heavy outside practice alongside gaps in fundamentals.
17. Proactive outside to-dos are ranked by code (readiness gain per hour × urgency × fit) and only phrased by the model, so they stay deterministic and explainable.
18. A goal switch keeps every proof and recomputes readiness, because 9 of 20 students had changed goals.
19. Every number in 03a is a starting point, swept in the lab on both cohorts and confirmed on held-out before it changes (03b 3.9).

## Requirements

| ID | Priority | Requirement | Acceptance criterion a judge could check |
| --- | --- | --- | --- |
| ENG-01 | P0 | Every answer updates the skill's ability and uncertainty deterministically | Replay the answer log from the admin page: the stored states match exactly |
| ENG-02 | P0 | Next question picked by target chance per intent | In the admin page, a stronger simulated student on the same card gets a harder question than a weaker one |
| ENG-03 | P0 | No skill shows Proven or a level without the questions that level needs | A skill with 0 or 1 questions shows "not checkable yet", never Proven |
| ENG-04 | P1 | Beginner, intermediate and hard levels per skill, with a push to the next | A student passing two easy questions shows Beginner and is offered a harder question; Hard appears only after a timed or mock item |
| ENG-05 | P0 | Diagnostic of 12 questions or fewer gives a first plan | A new student answers 12 or fewer and gets a plan; TTC is shown in the lab |
| ENG-06 | P1 | Re-diagnosis on triggers | Advancing 30 days in the time machine triggers a mini-check on faded goal skills |
| ENG-07 | P1 | Confidence tap recorded and used | Answering right but "not sure" gives a smaller mastery change than "sure", visible in the student's evidence |
| ENG-08 | P1 | Bite length adapts per student | After two abandoned sessions, the next session's bites are shorter |
| ENG-09 | P1 | Drop-off risk score with a logged intervention | A simulated student idle for 3 days gets a smaller first step and a freeze, with the reason shown |
| ENG-10 | P1 | Points pay more for harder proof; each item pays once | Passing a low-chance question earns more than a high-chance one; re-answering pays nothing |
| ENG-11 | P1 | Modalities offered per goal | A UPSC-goal student is offered a timed mock and an interview; an SDE student a coding mock and an interview |
| ENG-12 | P1 | Generated questions verified and down-weighted until calibrated | The Content tab lists each generated question's verification and weight; none is a proof question while uncalibrated |
| ENG-13 | P1 | Proactive to-dos outside the product, from the goal graph | The Plan shows 1 to 3 outside to-dos, each with a reason and a return check; the same state gives the same list |
| ENG-14 | P0 | A goal switch keeps proofs and shows what carried over | Switching an SDE student to an AI goal in the admin page keeps every proven skill and shows the carried-over share |
| ENG-15 | P1 | Calendar-aware load and planned pauses | Marking a competition week as busy lowers that week's load and raises no drop-off flag |
| LAB-01 | P0 | Every profile lever editable in the admin page, and the plan updates | Changing hours, a score, a course or a goal shows a plan diff with reasons within seconds |
| LAB-02 | P0 | Time machine and event injection | Advancing a week or injecting a weak check changes mastery and the plan, with the trigger named |
| LAB-03 | P1 | Engine and model levers, with a model and effort picker | Switching the Professor to another model or effort in the admin page changes the model named in the trace |
| LAB-04 | P1 | Judge presets | One click runs each brief scenario and shows the before and after plan |
| EVL-01 | P0 | Metamorphic lever suite | `python -m evals` reports every lever relation passing on all synthetic students |
| EVL-02 | P0 | Two simulated cohorts, one mis-specified | The engine accuracy report shows both cohorts side by side |
| EVL-03 | P1 | Sealed held-out set | The repo holds the held-out hash; the runner prints aggregate scores only |
| EVL-04 | P1 | Red team, system and referee loop with shrinking | A round log lists generated cases, failures, shrunk cases and the regression tests added |
| EVL-05 | P1 | LLM judge used only after agreement with people | The judge's κ against human labels is reported next to every judge score |
| EVL-06 | P1 | 12-cell benchmark with plain-model and no-model baselines | The README table shows quality, latency and cost per cell and the lift over the plain model |
| EVL-07 | P2 | Oracle-share north star reported per release | The eval report shows oracle share per suite with its date |
| EVL-08 | P1 | Langfuse runs and scores per suite, off in the shipped build | With no keys, the egress test passes; with keys, each run appears as an experiment with scores |
| EVL-09 | P1 | Tuning sweeps on both cohorts, confirmed on held-out | The sweep report lists each setting's range, chosen value and held-out result |

## Questions for the person

1. Levels: is it right that Intermediate is exactly today's Proven, with Beginner and Hard added around it where the bank allows?
2. Which proof rule runs in the demo while the bank is thin (D019): fast-K bar + Elo (recommended there) or the V7 gate with "checked once" wording?
3. Synthetic students: is 120 the right count (60 kept, 30 from interviews, 30 adversarial)?
4. Can the product show cohort percentiles ("ahead of 70% on this skill"), or does that cut against the calm tone?
5. May the red team use Sol at high effort for generation? It is the costliest cell (about 17 to 20 times Luna's price per token).

## Sources

Repo (read via git on 2026-11-19):
- `experiments/prototype_2/ARCHITECTURE.md`, `ONBOARDING.md`, `config.py` (`wbs/5.1-research`)
- `engine/ADAPTIVE_DIFFICULTY.md`, `experiments/t020/T020-results.md`, `experiments/retention/REPORT.md` (`wbs/5.1-research`)
- `ops/decisions/D015`, `D017`, `D018`, `D019`; `ops/insights/I-501`, `I-502`, `I-503`, `I-505` (origin/main)
- `docs/product/systems.md` (CARD, PTS, PACE, STR), `docs/product/surfaces.md` (ADM), `docs/product/measures-risks-decisions.md` (M-02, M-07)
- `evals/README.md`, `evals/students/` (`wbs/2.2-harness`, `wbs/2.1-synthetic-profiles`); `kg/SCHEMA.md` (`wbs/4.1-skill-graph`)
- The Professor live spec (LLM_v2, sections 2, 14, 15) and the mvp_v2 brief, both supplied with this task
- `.claude/skills/engineering/references/evals.md`
- `prototype/api/admin.py`, `admin_edit.py` (`wbs/2.5-prototype-1-1`); `frontend/src/admin-test/` (`wbs/6.1-integration`)
- `05_gamification_copy.md` in this folder (hints, packs, streaks)
- The 20 student interviews (counts and paraphrase only) and the revised mvp_v2 brief, supplied with this task

Outside:
- Wilson, Shenhav, Straccia, Cohen (2019). The Eighty Five Percent Rule for optimal learning. Nature Communications 10:4646. https://doi.org/10.1038/s41467-019-12552-4
- van der Linden (2007). A hierarchical framework for modeling speed and accuracy on test items. Psychometrika 72.
- Butterfield, Metcalfe (2001). Errors committed with high confidence are hypercorrected. JEP: Learning, Memory, and Cognition 27(6).
- Guo, Kim, Rubin (2014). How video production affects student engagement. L@S. https://up.csail.mit.edu/other-pubs/las2014-pguo-engagement.pdf
- Taylor, Veeramachaneni, O'Reilly (2014). Likely to stop? Predicting stopout in MOOCs. https://arxiv.org/abs/1408.3382
- Gollwitzer, Sheeran (2006). Implementation intentions and goal achievement: a meta-analysis. Advances in Experimental Social Psychology 38.
- Brunmair, Richter (2019). Similarity matters: a meta-analysis of interleaved learning. Psychological Bulletin. https://pubmed.ncbi.nlm.nih.gov/31556629/
- Practice tests and test anxiety, meta-analysis (2023). Educational Psychology Review. https://link.springer.com/article/10.1007/s10648-023-09801-w
- Math Academy pedagogy and FIRe. https://mathacademy.com/pedagogy ; https://www.justinmath.com/individualized-spaced-repetition-in-hierarchical-knowledge-structures
- Perez et al. (2022). Red Teaming Language Models with Language Models. https://arxiv.org/abs/2202.03286
- Kiela et al. (2021). Dynabench. https://arxiv.org/abs/2104.14337
- Li et al. (2024). AutoBencher. https://arxiv.org/abs/2407.08351
- Shankar et al. (2024). Who Validates the Validators? https://arxiv.org/abs/2404.12272
- Lu, Wang (2024). Generative Students. https://arxiv.org/abs/2405.11591
- Maurya et al. (2024). MRBench, unifying AI tutor evaluation. https://arxiv.org/abs/2412.09416
- BEA 2025 shared task on tutor feedback. https://arxiv.org/pdf/2507.10579
- LLM difficulty rating, pairwise vs absolute (2026). https://www.alphaxiv.org/abs/2605.18562
- Langfuse docs: self-hosting, experiments, LLM-as-a-judge, annotation queues. https://langfuse.com/self-hosting ; https://langfuse.com/docs/evaluation/core-concepts
- OpenAI API pricing (GPT-5.6 Sol, Terra, Luna). https://developers.openai.com/api/docs/pricing
- LiteLLM OpenAI provider (reasoning_effort values and handling with tools). https://docs.litellm.ai/docs/providers/openai
