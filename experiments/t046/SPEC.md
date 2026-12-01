# T046 review timing on simulated students

Freeze this protocol before running any arm. The question is how many reviews each policy buys and how often a card remains retrievable between them. All results come from simulated students. Cards enter after a common successful assessment. False Proven belongs to the separate T046 proof experiment and is unmeasured here.

## Independent review of I-505

| Design choice | Consequence for the comparison |
| --- | --- |
| Hidden growth | Each pass multiplies stability, even in the flat condition. A lapse cuts stability to 30% with a floor. The ladder likewise advances on passes and resets on a lapse. Frequent early reviews can therefore buy compound growth. Shifting the curve from exponential to power-law leaves this shared update in place. See `experiments/retention/memory.py:18-26`, `experiments/retention/memory.py:33-38` and `experiments/t020/schedulers.py:12-25`. |
| Gaps available for fitting | Both pilot fits used ladder histories. With all cards starting together, exact due-day service, discrete rungs and 120 days of follow-up, long gaps require a long success streak and the largest rung cannot mature. This limits which responses can inform extrapolation. A separate 1–60 day probe also showed little loss separation, so gap coverage alone does not explain the fitted arm's loss. See `experiments/retention/cohort_exps.py:16-22`, `experiments/retention/memory.py:202-225` and `experiments/retention/REPORT.md:67`. |
| Calibration and scoring | The ladder bucket and one hidden curve share the power law anchored at 0.90. Measuring on the due date originally reduced the bucket forecast to a constant. The corrected card-day metric still scored **after** each review, giving a full-recall day to every review performed. That rewards the busier arm. The strict 0.85 threshold was selected after 0.70 saturated. See `experiments/retention/memory.py:15-26`, `experiments/retention/memory.py:41-53`, `experiments/retention/memory.py:218-231` and `experiments/retention/REPORT.md:29-31`. |

## Students, cards and hidden recall

- Use only the direct YAML files in the read-only cohort checkout's `evals/students/hidden/` (63) and `evals/students/cohort150/hidden/` (69). Allowlist those two globs. Read only ID, `sim.half_life_days`, `pace` and `real_hours_per_week`. Require 132 unique IDs and positive numeric inputs. Use anonymous indices internally and publish aggregates only.
- Seeds **46, 146, 246**. Per seed and student, draw one multiplier with natural log distributed as Normal(0, 0.20²). Multiply the profile half-life by it to get H, in days. For each card draw an independent multiplier with log distributed as Normal(0, 0.35²), giving h = H × card multiplier. Freeze draws across arms. Use 24 calibration cards and 24 distinct scored cards per student.
- Each card has two trace strengths, x and y. A first successful assessment sets (x,y) = (2.4, 0.8). Over g elapsed days multiply x by 2^(−g/(h/6)) and y by 2^(−g/h). Hidden retrieval probability is p = 1 − exp(−x−y). These are two independently decaying contributions from past practice. The half-lives stay fixed across reviews. Neither scheduler supplies parameters or state to the generator.
- At a review draw retrieval with probability p. A retrieved answer passes with probability 0.95 and a forgotten one passes with probability 0.25. Show corrective feedback every time. Add 1.4 to x and add 0.85 to y after actual retrieval or 0.30 after failed retrieval. A lucky guess still receives the failed-retrieval increment. Only the actual day, card and observed pass/fail reach the schedulers.
- Use named NumPy PCG64 streams from SeedSequence keyed by seed, stable student index (sorted ID), phase and draw type. Key card effects by card, calendar by day and answer uniforms by card and actual day. A skipped review cannot consume another card's or another arm's draw. The generator and the assessor use the same pre-review p.

## Common history and calendar

- Before evaluation, collect one protocol-driven log per student/seed. Initialize the 24 calibration cards at day −180. Give each three reviews. Split a seeded permutation of the cards into three equal groups. Rotate the gap bins [1,7], [8,21], [28,56] by group, so every card gets one gap in each bin. Draw integer days uniformly within each bin, counting from the preceding actual event. This prescheduled calibration exercise is common to all arms and finishes before day 0. Report its 72 reviews/student separately as a cost of obtaining a personal fit.
- Initialize all 24 scored cards on day 0. Evaluate days **1–168** inclusive (24 weeks). At the start of each day score every card, including missed days, before any answers or feedback. No card retires. Each arm then offers its own due queue under the same attendance and capacity constraints.
- Assume 10% of weekly hours for revision and two minutes per review at pace 1. Weekly slots B = floor(60 × hours × 0.10 × pace / 2). Day j of each week (1–7) gets floor(jB/7) − floor((j−1)B/7) slots. Each day is independently missed with probability 0.15. Add one 14-day holiday per student/seed starting on a uniform integer day from 43 to 99. Missed slots expire. Serve overdue cards oldest due date first, then card index. Carry unserved cards forward and compute the next due date from the **actual** review. Log proposed and actual gaps separately.

## Five timing policies

All intervals are integer days. FSRS uses target recall 0.90 and a first Good on day 0. Later passes are Good (3) and failures Again (1). Every arm receives the same observation format.

| Arm | Next interval after the last assessment |
| --- | --- |
| Ladder | L = (1, 3, 7, 14, 30, 60, 120) days. Start at rung k = 0. Each passed review advances one rung up to k = 6. Failure resets k = 0. Use L[k]. See `engine/review.py:21` and `engine/review.py:75-87`. |
| FSRS-6 defaults | Use the explicit 21 stock weights in `engine/fsrs.py:22-23`, transcribed from py-fsrs (`experiments/t020/schedulers.py:6-9`). Use the stepwise start, review and integer interval in `experiments/prototype_2/memory.py:46-77`, with scale 1. |
| FSRS fitted per student | Fit only the personal stability scale s. Replay that student's calibration log chronologically for each s = 2^(j/4), j = −6,…,6, applying s in both recall and review updates. Minimize summed Bernoulli negative log likelihood of observed answers with pass probability 0.25 + 0.70 × FSRS recall before each answer, plus (ln s)² / (2 × 0.5²). Exclude initial assessments from loss. Break ties by smallest abs(j), then lowest j. Freeze s before day 0 and use it from the first scored due date. Publish the scale distribution and fraction at grid endpoints. |
| Guarded mix | Maintain the ladder rung on actual evidence throughout. At initialization or after any failure, schedule exactly 1 day. After a pass let F be the fitted FSRS interval and L[k] the nominal date offset. Keep the previous earned rung as the interval floor and allow up to two rungs of extension. Use clip(F, L[max(0,k−1)], L[min(6,k+2)]). FSRS may shorten the nominal interval as far as the floor. Moving a date never earns another rung. |
| One-rung limit | Same fit, rung history, floor and failure rule as the guarded mix. Change only the upper bound to L[min(6,k+1)]. At the 7-day rung, for example, the mix permits 3–30 days and this variant permits 3–14. Bounds apply to the proposed date. Attendance can delay the actual date. |

## Frozen outputs and runtime

- At each threshold t ∈ {0.85, 0.70}, report the fraction of scored card-days with start-of-day hidden p ≥ t. Denominator per student/seed/arm is 24 × 168 = 4,032. Reviews/student/week = completed scored reviews / 24 weeks, including empty weeks. Report mean values for each seed, then the equally weighted three-seed mean.
- Define fast and slow **learners** by profile learning pace before seeing outcomes. Sort by (pace, anonymous index), with 66 slower and 66 faster. Report all three metrics for each half as well as overall. Separately summarize by the lower and upper halves of H within seed (same tie rule) to distinguish fast forgetting from fast learning.
- Report paired differences (variant minus guarded mix, each policy minus ladder) on the same student/seed. Show per-seed differences and actual gap counts in 1–7, 8–21, 22–27 and ≥28 days for calibration and scored reviews. Publish actual review counts, overdue card-days and capacity utilization to explain ties under a tight budget. Label every table as simulated students.
- The complete run must finish in **under 3,600 seconds wall time on eight CPU cores**, including input, calibration, fits, all five arms and aggregation. Pure Python and NumPy. Parallelize the 396 student/seed jobs with eight processes and one numerical thread each. Fit once per job, reuse it in three arms, cache daily decay factors and accumulate counters in memory. The scored workload is 7,983,360 card-days. Record elapsed time, core count and completed jobs in the report.

## Checks to write first

| Test | Assertion |
| --- | --- |
| `test_dev_inputs` | File-open spy allows only the two direct globs for profile reads. Counts are 63 + 69, IDs unique, four fields present, split 66/66. |
| `test_trace_decay_and_feedback` | At one slow half-life y halves and x falls to 1/64. Two partial decay steps equal one combined step. With feedback p rises and stays below 1. Force a guess and a slip to check that trace updates use hidden retrieval. |
| `test_calibration_support_and_cutoff` | Each student has 24 observed gaps per prescribed bin, all before day 0. Perturb evaluation answers, future calendar or another student's history and the fitted scale stays identical. |
| `test_fsrs_replay_and_fit` | Match prototype-2 predictions, states and due dates on a fixed pass/lapse log at scales 1 and 2. Verify the chosen scale against a hand-scored likelihood grid including the penalty and tie-break. |
| `test_ladder_and_guards` | A pass streak yields every shipped rung and saturates at 120. Any failure makes both mixes due tomorrow. At k = 2, F = 1 gives 3 in both and F = 99 gives 30 versus 14. Check both end rungs. |
| `test_queue_and_pairing` | Holiday and missed days serve zero. A backlogged fixture respects slot counts and tie order. A late pass schedules from service day. Reordering arms or changing worker count leaves all per-job results identical. |
| `test_card_day_denominators` | A tiny fixture with p = 0.69, 0.70, 0.85 before feedback counts 1/3 and 2/3 at the two bars. Each full arm/seed counts 532,224 card-days. One review over two weeks gives 0.5/week. |
| `test_full_run_budget` | Time the full 132 × 3 × 5 run on eight cores, assert 1,980 scored rows before aggregation and elapsed < 3,600 s. |
