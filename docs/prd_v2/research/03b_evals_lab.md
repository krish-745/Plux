# PRD v2 research, track 3b: evals, the admin lab and the hill-climb

Part of track 3. The index, interview evidence, decisions, requirements, questions and sources are in `03_engine_evals.md`; the engine math is in `03a_engine_math.md`. Numbers come from repo decisions, insights or cited sources; anything else is marked [untested].

## 3. Evals, the admin lab and the hill-climb

### 3.1 The admin page as a lab

Judges "may create or modify student profiles within your declared programme" and "change supported data, such as assessment scores, available study time, course availability or goals, and check whether the system updates its advice" (the judges' answer in the brief). So every lever a judge might touch should be in the admin page, with what it should do.

| Tab | Levers (each with type, range and default) |
| --- | --- |
| Profile (what the student says or the institute records) | Programme, branch, year, semester; course grades and backlogs; CGPA (derived, shown); electives taken and slots left; credit headroom; goal(s), certainty, deadline, fallback goal; hours per week and a weekly calendar; exam dates; language (English, Hinglish, Hindi); voice on or off; pace and support dials (PACE); modality preferences; claims per skill; interests; outside work; AI-use stance; motivation; AI-anxiety level |
| Behaviour (hidden truth, simulated students only) | True ability per skill; learning rate; forgetting half-life; slip and guess; claim bias; no-show chance per day; session tolerance; hint habit; confidence calibration; rapid-guess habit |
| Time and events (ADM-04) | Advance a day, week or semester; inject a weak or strong check, a grade, a mock result, a goal change, fewer hours, a moved or cancelled course, an exam date |
| Engine | Every `p2_config` constant; target P per intent; level band edges; proof rule (D019 options); review scheduler (ladder or FSRS); revision share; bite length rules; drop-off weights; points multipliers |
| Model | Model and effort per call type (Luna, Terra, Sol × none to high); the model picker the brief asks for |
| Content | Questions per skill per band; questions marked proposed vs calibrated; templates; bank coverage per goal |
| Runs | Run an eval suite on a cohort; compare two configs side by side; a link to each Langfuse trace |

**Already built (1.1 and 6.1):** profile, score, course and question edits with an audit log; fast-forward; twins; situations; checks run; coverage; a model picker. **New in v2:** the Behaviour and Engine tabs, effort per call type, the expected-direction column, and Runs with config compare.

Every edit (and every database-viewer edit, through the trigger the platform floor already requires) re-runs the student's engine and plan and shows a diff with reasons. ADM-02's impact preview ("this affects 12 plans") applies to engine and model levers too.

**Judge presets** (extend 1.1's situations). One-click scenarios built from the brief's own list: weaker test score, fewer hours, course dropped, goal switched, semester advanced, student outside our programmes. Each shows what changed in the plan and why. These double as the demo script.

### 3.2 Synthetic students: 120, built as levers

The brief asks for 100 to 150. Today there are 63. Grow to 120 [untested exact count]:
- 60 existing (keep, frozen as sim-1 history).
- 30 coded from interviews: one per distinct situation, paraphrased, no personal details, each a combination of lever values.
- 30 adversarial, found by the red team (3.5) and kept once they caught a real failure.

Each student is a point in the lever space of 3.1, with hidden truth. Pairwise coverage across the profile levers stays at 99% or above (the 2.1 generator already measures it).

**Avoid a circular hill.** Today's simulated students answer through the same 3PL curve the engine assumes (ONBOARDING §7). An engine tuned on them can look perfect for the wrong reason. Hold out a second cohort that answers through a different model: slip-and-guess knowledge states (BKT-like), learning during the test, and some students played by an LLM. Lu and Wang (2024) found GPT-4 simulated students correlated with real students on question difficulty at r = 0.72. Any engine claim must hold on both cohorts.

### 3.3 Eval suites

Code checks first, everywhere (the evals.md verifier ladder; LLM_v2 §14: "no model grades a model" for agent outcomes).

| Suite | What it checks | Verifier | Starting bar |
| --- | --- | --- | --- |
| Engine accuracy | Mastery error vs truth; false-Proven; levels correct; TTC; review catches faded skills | Code, both cohorts | False-Proven ≤ 5% on both cohorts [untested]; others reported |
| Metamorphic (lever) | For each lever and change, the plan moves the right way: fewer hours → lower weekly load, or a stated infeasibility with options; a better grade → fewer checks on that course; a nearer exam → sprint pace; a goal switch → readiness recomputed and mastered skills kept | Code: a relation per lever | 100% of relations hold on all 120 students |
| Invariants | The scorecard's 10 hard gates (plan valid, KB-only, mastered not reassigned, re-run same, claims never prove, works without a model and others) | Code | All pass (exists, proposed) |
| Professor | Explain, clarify, outside-KB, injection, leak, side-return, memory, plan-change (LLM_v2 §14: 30 cases, pass 3 of 3 runs) | Code on outcomes | As LLM_v2 |
| Tutor quality | Mistake identification, guidance, actionability, no answer leak (the MRBench dimensions; BEA 2025 found guidance the hardest) | LLM judge, calibrated (3.5) | Report only until the judge agrees with people |
| Bank | Questions per skill per band; keys verified; generated vs calibrated | Code | 3 quick questions on ≥ 60% of demo goal topics (D019's switch-back point) |
| Latency and cost | First sentence p50 under 2 s, p95 under 4 s (LLM_v2 §2); cost per turn | Code | As stated |

The metamorphic suite is the centrepiece. It needs no gold answers (only the expected direction), it covers exactly what judges do, and every new lever adds one relation.

### 3.4 Test sets the system has not seen

Three tiers, so a climbing agent cannot overfit:

| Tier | Who sees it | Rule |
| --- | --- | --- |
| Dev | Claude Code while climbing | Free to inspect |
| Held-out | Nobody while climbing. A script reports aggregate scores only. | Stored outside the repo; a hash in the repo proves it did not change. Opened only to confirm a climb, at most once a day [untested]. The harness already plans a second-seed cohort with opaque ids (`evals/cohort/DESIGN.md`) |
| Fresh | Generated each round by the red team, then retired | Never reused as dev, so it measures generalisation |

A climb counts only if the held-out score rises too. Dev up with held-out flat means overfitting: revert.

### 3.5 The red team, system and referee loop

The brief's "GAN-like but not GAN". Roles:

1. **Red team (generator).** GPT-5.6 Sol at high effort writes students, event sequences and student messages meant to break the system. It is told which suites passed last round and which levers are under-covered. Every output must validate against the profile schema and stay inside the declared programmes, or it is discarded.
2. **System under test.** The current build at its default config (Luna, low).
3. **Referee.** Code first: the metamorphic relations, invariants, leak and number checks. An LLM judge only for tutor quality, using a different tier or effort from the system, with a fixed rubric. Its votes count only after it agrees with human labels on a held-out set (Cohen's κ ≥ 0.6 on about 50 labelled replies [untested]; EvalGen (Shankar et al. 2024) shows grading criteria drift, so re-label each month).
4. **Curator.** Dedupes cases, then **shrinks** each failing case to the smallest lever set that still fails, like property-based testing's shrinking: "fails when hours < 4 and goal deadline < 6 weeks". Shrunk cases go into dev as regression tests.
5. **Climber.** Claude Code reads the shrunk failures and Langfuse traces, changes the engine, prompts or config, and re-runs dev then held-out.

**Keep headroom by rating the cases too.** Fit the same IRT the engine uses to the eval cases: each case gets a difficulty from how often system versions pass it. Retire cases every version passes, and point the red team at the hard band. This keeps the set from saturating, the "always headroom" the brief wants.

**Guards against fooling ourselves:** held-out never seen; the judge never shares a config with the system; a cap of 8 rounds before a person looks (as evals.md); judge-scored gains must also show on a code-scored suite; the generator cannot edit the referee. Red-teaming language models with language models (Perez et al. 2022), Dynabench's rounds (Kiela et al. 2021) and AutoBencher (2024) all use this shape; our difference is a code referee as the default.

### 3.6 Langfuse, within D015

D015 holds: self-hosted on the team network, off without keys, no keys in the submission, no prompt text by default, synthetic data only when content is on.

| Object | Use |
| --- | --- |
| Dataset per suite and tier | Dev and fresh cases uploaded. Held-out stays outside Langfuse, and only its aggregate scores go in. |
| Experiment run | One per (build commit, config version, model, effort) |
| Scores | Every code check is a boolean or numeric score; judge scores are named `judge.*` so they never mix with code scores |
| Trace tags | Config version, item version, FSRS version (already in every log row), model, effort, student cohort |
| Score fetch | A small script pulls a run's scores by REST API, so Claude Code can climb without the UI |

Missing today: no live server, and nothing in app code attaches scores. Those two are the first tasks.

### 3.7 The benchmark: 12 cells and two baselines

The judges test on GPT-5.x, and every team uses the same models. Official prices per 1M tokens in and out: Luna $0.20/$1.20, Terra $2/$12, Sol $4/$20 (OpenAI pricing page, fetched 2026-11-19).

**Step zero: probe every cell.** Make one call per model and effort through the pinned LiteLLM, with tools and without. Record what is accepted. LiteLLM's docs describe special handling of `reasoning_effort` when tools are present (dropped on newer GPT-5 models, or routed to the Responses API), and GPT-5.6's accepted effort values are unconfirmed. Which applies is unknown until the probe. If effort is dropped, the effort axis collapses on tool turns.

**Matrix:** {Luna, Terra, Sol} × {none, low, medium, high}, for each call type (Professor turn, onboarding parse, question generation, open-answer grading, red team, judge).

**Two baselines, run on the same suites:**
- **Plain model:** the same GPT-5.6 cell with the profile and notes pasted into one prompt, no engine. This is roughly what a weaker competing entry is. The gap between it and us is our lift, shown per suite.
- **No model:** the engine alone (the `works_without_model` gate). It shows what the deterministic core carries by itself.

**Report:** the quality, latency and cost frontier per call type; defaults chosen per call type (Luna low is the stated product default); and the claim we want to make: "every cell meets the bar", so the product works on whatever GPT-5.x setting the judges pick.

### 3.8 A north star with headroom

The brief wants a target set so high that even our own approach does not reach it. Use the share of the oracle's gain we capture: an oracle planner that knows each simulated student's true ability.

oracle share = (ours − baseline) / (oracle − baseline), on the same students and budget

- Engine: correct skip/learn/locked decisions, false-Proven, proven skills per study hour that survive their first review.
- Plan: goal readiness reached by the deadline.
- Bar: 0.9 of the oracle [untested]. We expect to sit well below it, so every round has room to climb.

Product north star (needs real users, reported not targeted): **proofs that survive their first review, per active student-week.** It joins learning (proof), retention (it survived) and engagement (they came back).


### 3.9 Finding the maxima: tuning sweeps

The brief asks us not to anchor on any number. Each setting below starts at a guess and is swept in the lab on both simulated cohorts (3.2), on dev, then confirmed on held-out. A setting changes only if held-out improves and no hard gate breaks.

| Setting | Start | Sweep | Objective | Guard |
| --- | --- | --- | --- | --- |
| Practice target P | 0.75 | 0.60–0.90, step 0.05 | Skills proven per study hour that survive their first review | False-Proven ≤ 5% |
| Proven bar and cautious z | 0.80, 0.674 | 0.70–0.90; z 0.5–1.0 | Correct skip/learn/locked decisions | False-Proven ≤ 5% |
| Level cuts | b_ref ± 1 | ± 0.5 to ± 1.5 | Agreement of levels with true ability bands | Intermediate = Proven |
| Process noise | 0.045 | 0.01–0.10 | Mastery error on learning students | Error on non-learners does not rise |
| Hint factor | 0.7 | 0.5–0.9 | Mastery error on hint-heavy students | Hinted students still reach Proven |
| Diagnostic budget | 12 | 6–15 | TTC and decision accuracy | M-07 |
| Bite length rules | 5 min, ±1 | 3–12 | Bites finished per week (simulated tolerance) | Minutes per proof does not rise |
| Revision share | 10% | 5–30% | Exam mark 45 days after term (I-505's measure) | Topics learned do not fall |
| Drop-off weights | set by hand | logistic fit once real data exists | AUC on the next week's stop | Interventions logged |
| Points multiplier | (2 − P) | (1 + k(1 − P)), k 0.5–2 | Spread of points between easy and hard proof | No grind path |

Two rules keep this honest: sweep results are reported with both cohorts and all three seeds, and a value picked after looking at a sweep is marked in-sample (as I-501 does) until a fresh run confirms it.

### 3.10 Build map for evals

| Piece | Where | Shape |
| --- | --- | --- |
| Lever catalogue | `evals/levers.yaml` | One entry per lever: id, tab, type, range, default, owner, the requirement it tests |
| Metamorphic relations | `evals/metamorphic/relations.yaml` and `runner.py` | Per relation: lever, change, the plan field to read, the expected direction or bound, and the students it applies to |
| Second cohort | `evals/students/cohort_b/` | Same profile schema; answers from a slip-and-guess model, learning during tests, and a share of LLM-played students |
| Held-out runner | `evals/heldout.py` | Reads a path outside the repo, checks its hash against `evals/heldout.sha256`, prints aggregates only |
| Red team | `evals/redteam/` | `generate.py` (schema-validated cases), `shrink.py` (smallest failing lever set), `rounds.md` (the log) |
| Case ratings | `evals/case_irt.py` | Fits a difficulty per eval case from pass history; lists saturated cases to retire |
| Model probe | `evals/models/probe.py` | One call per model × effort × (tools on/off); writes the accepted matrix |
| Score fetch | `evals/langfuse_scores.py` | Pulls a run's scores by REST API for a climbing agent |

Example relation, as it would sit in `relations.yaml`:

```yaml
- id: MR-hours-down
  lever: profile.constraints.hours_per_week
  change: {multiply: 0.5}
  read: plan.week.minutes_total
  expect: {direction: down, or: plan.infeasible_with_options}
  applies_to: all
  requirement: LAB-01
```
