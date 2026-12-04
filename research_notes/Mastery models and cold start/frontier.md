# Recent cold-start research and product options

## What does recent research say about a new item bank?

### Takeaway

Start with deliberately overlapping, low-stakes responses, then add adaptivity once the first reference difficulty estimates are stable. Item selection optimized for practice alone can starve the items most in need of data.

### Cited Findings

- Zhang, Yuan, Zhang and Li (October 2026) explicitly studied an initially uncalibrated bank, with no pre-calibrated anchor and joint Elo-based ability and item updates. In their Study 2 simulations, fully adaptive assignment increased exposure imbalance and parameter errors when different items measured different dimensions (between-item structure). A later adaptive phase following random exposure was preferable in that condition. Their within-item multidimensional simulations behaved differently. The real-data demonstration was a retrospective agreement comparison on 32 items, not a live A/B or deployment test. The authors assume equal item discrimination and explicitly describe their manipulated findings as a simulation proof of concept. [Frontiers in Psychology, full article](https://doi.org/10.3389/fpsyg.2026.1849155)
- Pang and He (November 2026) found four posterior/KL-based designs beat a Fisher-information baseline early in multidimensional calibration simulations. A KL-first, Fisher-later design recovered parameters best in the semi-real analysis. Their design uses operational items to estimate ability before inserting candidate items. Their experimental thresholds and simulated item counts do not transfer directly to Funda. Their paper describes initial random assignment followed by adaptive assignment as common in calibration studies. [Psychometrika, full article](https://doi.org/10.1017/psy.2026.10154)
- Ertuna, Glas and Atar (2026) compared Fisher and D-optimal pretest assignment with fixed-ability and EM estimators in a simulated operational-item-plus-pretest setting. The best estimator or assignment rule depends on which parameter and sample size matter. This provides a rationale for retaining a simple random baseline as we consider information-based assignment. [Educational and Psychological Measurement, full article](https://doi.org/10.1177/00131644261478843)
- Jewsbury et al. (September 2026 AIME-Con accepted preprint) retrospectively compared Bayesian linking and aggregation with a pooled fit on a large operational Duolingo English Test dataset. On converged items the correlation for posterior mean difficulty was .998, with RMSE .129 relative to the pooled model. Low-exposure items showed residual under-dispersion: posterior SD ratio .91 for difficulty. Useful as evidence for versioning and checking uncertainty at scale, while the paper uses feature-conditioned priors and existing operational data. [Duolingo authors' preprint](https://arxiv.org/abs/2609.13590)
- Nydick et al.'s SPICE (May 2026 preprint) is a Bayesian multidimensional explanatory IRT model and MCMC engine for large, sparse linked item-person matrices. It is a future option when the bank has much more scale, not required to start. [SPICE authors' preprint](https://arxiv.org/abs/2605.21782)

### Inferences

- Bootstrap baseline: within a narrow content-verified skill, give students small overlapping blocks of questions with verified keys, randomly or exposure-balanced within each eligible block. Keep the person–item graph connected, with shared questions across blocks. Collect first independent attempts before hints, repeat exposure, or feedback where feasible. Fit a regularized Rasch/1PL model jointly from the pooled responses, or a difficulty-only IRT model with fixed format-level guess rates and one fixed slope. Explicitly identify the scale (e.g. fixed slope and centered item difficulty or reference ability); overlap gives comparability but does not by itself set scale origin. Starting every item near the same neutral value with broad uncertainty is weak regularization, not creating item-similarity groups. Restrict the initial calibration to a short window or account for skill progression, repeated exposure, and time: a static person ability over a whole learning semester mixes learning with item difficulty. Once pilot items are stable against holdouts, keep some as versioned operational references. A common-item design is useful, though the Elo paper shows that known anchors need not exist at initial collection.
- After the pilot, add a capped provisional practice slot among already relevant skill-matched, key-verified questions. Initially randomize or prioritize underexposure while logging exposure and the policy, then test information-based ordering using an item's uncertainty and the student's reliable pre-item ability range. High uncertainty by itself gives no guarantee of informative responses, particularly if all learners have similar ability or the item is extreme. In a plain 1PL, item information peaks near 50% predicted success, while full-service practice can continue to target the existing 75%; a capped slot keeps this tradeoff measurable.
- Promote specific item versions when there are enough independent learners and informative coverage, posterior precision, stable behavior across batches, and calibrated held-out predictions. Test time shifts and item-by-cohort misfit, and reset or review estimates when content or its key changes. Item promotion to routine practice and validation for independent Proven evidence are separate decisions. Preserve FSRS and the existing evidence authority. Choose gates from data and sample budget instead of universal thresholds.

### Gaps

- There is no verified sample size or posterior standard error threshold for the team's item bank. Operational deployment evidence on the same university curriculum, skill sparsity, and review schedule is still needed.

## How much can recent learner cold-start or hybrid models help?

### Takeaway

Recent results reward clean validation and lightweight alternatives, with no universal winner. Learner cold start and item cold start need separate test slices and typically separate interventions.

### Cited Findings

- Pavlik and Eglington (EDM 2025) used forward-chaining validation on Cloze, MATHia, and blocked/interleaved fractions data. Recency, decayed success/failure, and log success features reached near peak performance with under 5% of data in their analysis and beat BKT and Elo with as little as 2%. They did not compare against neural KT, and the feature uses historical skill statistics. For MATHia they modeled knowledge components rather than unique question steps. This is an inexpensive prediction baseline, not validation of individual new-item difficulty. [Evolutionary Features for Mitigating Cold Starts in Logistic Knowledge Tracing](https://educationaldatamining.org/EDM2025/proceedings/2025.EDM.short-papers.177/index.html)
- Yamkovenko et al. (EDM 2025) used real previously logged sixth-grade responses and found SAKT .77 AUC, LSTM .79, and its static IRT .74 on the late-response comparison. Specificity was below .50 for all three in this comparison. Neural predictions on separate held-out students strengthened over roughly 10–20 responses and were sensitive to response noise and order. The dense late-response comparison is distinct from the neural early response analysis. This is offline evidence, and it directly counters a universal IRT victory. [Practical Evaluation of Deep Knowledge Tracing Models](https://educationaldatamining.org/EDM2025/proceedings/2025.EDM.industry-papers.46/)
- Zhang et al. (2026 FoundationalASSIST replication) report first practice-opportunity AUC .635 DKT/.633 DKVMN vs .482 BKT/.498 PFA across four studied skills, with differences concentrated in the first two opportunities. It is a student-disjoint offline experiment, not a fixed-item IRT comparison or a test of a wholly new bank. Evaluate per opportunity, per format, and per skill. [SafeInsights case study, preprint](https://arxiv.org/abs/2606.11004)
- Bhattacharjee and Wayllace (2026 preprint) meta-train a network initialization for one or two updates on unseen learners. They evaluate questions 3–10 and 11–15 on held-out learners in three ASSISTments datasets and report higher early accuracy than the tested KT baselines in nearly all tested conditions. It needs historical training and evaluates learner warmup, not evidence-free item difficulty or deployment. [MAML-KT preprint](https://arxiv.org/abs/2603.00137)

### Inferences

- Keep an uncertain, neutral initial IRT learner state, and use trustworthy anchor items or a short fixed evidence-first entry path to refine it. The fixed entry path and calibrated picker are a policy hybrid, without an extra mastery model. An item model varies item difficulty independently of the learner count; the progression can become adaptive skill by skill. Only allow optional grade/self-report/neighbor skill signals to gently steer routing and validate them separately, as predictive priors are not proof.
- As a benchmark, compare the current IRT against a small logistic trace using decayed successes and failures, or BKT/PFA for early guidance with a fixed panel. A confidence-gated mixture can combine predicted probabilities on the same fresh reference items. It shouldn't mix IRT latent theta with BKT mastery probabilities or count an answer twice as two independent observations. BKT/IRT emissions make sense as a later research branch if useful evidence supports distinctly modeling learning state and item difficulty by task, and after the item data collection issue is resolved.
- Evaluate held-out learners, questions, and later time windows separately. The new-question split must withhold item responses from the fit initially. Measure early-window Brier/log loss, calibration/reliability by skill and format, fresh practice success and coverage, qualification error and coverage, time burden, and delayed unaided transfer. A next-answer AUC win does not establish mastery or transfer. A time-forward/learner-disjoint first-pass replay can use existing logs, but an old policy rarely covers questions it never picked. Test exposure policies with a limited randomized pilot for those cells.

### Gaps

- Most studies above cover middle school platforms or testing and do not establish learning gains for this product. An institution-specific deployment needs fresh and delayed independent tasks rather than relying on aggregate AUC.

## What can actually be reused in the current prototype?

### Takeaway

The first build should add low-stakes calibration traffic, item metadata, and a release gate around machinery that already exists.

### Cited Findings

- Prototype 2 already fits difficulty via a bounded Newton batch update with a Gaussian prior on its previous or seeded difficulty, using independent recall rows, pre-response learner ability, and learner uncertainty. It stores item posterior variance and the number of observations and applies a whole-bank mean-shift constraint relative to the seeds. [Item batch update](/home/sarvesh/funda-interiit/experiments/prototype_2/calibrate.py:47) [Stored calibration and events](/home/sarvesh/funda-interiit/experiments/prototype_2/store.py:119)
- Unified's constructor takes difficulty overrides, and its picker uses the active ItemBank estimate. That map is just question-to-difficulty, so the active picker does not receive item-parameter variance. The checked-in benchmark preset sends null, and the prototype falls back to ranks. Unified's standalone predict_prob currently builds params directly from the supplied authored difficulty, while _pick explicitly overrides b from ItemBank. This divergence matters if evaluating predictions with a future calibrated preset. [Unified constructor](/home/sarvesh/funda-interiit/experiments/unified_loop/pipeline.py:69) [Predict versus pick](/home/sarvesh/funda-interiit/experiments/unified_loop/pipeline.py:167) [Benchmark preset](/home/sarvesh/funda-interiit/experiments/prototype_2/simulated_learner_suite_4x/release/tuned_irt_config.json:113)
- Unified separates IRT selection, FSRS memory/reviews, and integration proof. Its reported final and delayed simulation comparisons keep reserved assessment responses out of training and show substantial distinctions between final score, first proof counts, and false proof. [Unified documentation](/home/sarvesh/funda-interiit/experiments/unified_loop/README.md:1)

### Inferences

- Reuse existing logger, fitter, and versioning once a scale is established. The current anchor function is normalization against authored seeds rather than a set of empirically stable questions. During the pilot, a joint offline fit or frozen anchor-only ability estimate prevents item quality and learner weakness from becoming self-confirming. After calibration, make scoring and question selection consume the same snapshot containing status, difficulty, variance, response coverage, and version. As an incremental path, include item variance in the predicted success distribution or bound promotion from it. Report item fit for items whose challenges come from flawed tags or grading rather than difficulty.
- Keep the existing proof rule fixed in the first comparison. Use practice-only provisional items and explicitly avoid their feedback influencing the independent proof or authoritative learner estimates during the pilot. Capture their first-answer calibration value separately. Later test downweighting or propagating uncertainty in low-stakes ability updates.

### Gaps

- The above are design and validation options. The implementation, live exposure policy, and effects on retention have not been tested in this task.
