# BKT review and IRT hybrid benchmark audit

## What the review and theoretical paper support

### Takeaway

The 2024 review supports evaluating independent mastery evidence as a separate outcome. The 2018 theory paper explains a formal connection between BKT and IRT.

### Cited Findings

- Šarić-Grgić, Grubišić and Gašpar (2024) use PRISMA to review BKT enhancements. Their abstract reports that enhanced BKT generally beat vanilla BKT at predicting student answers and only a few studies correlated estimated mastery with post-test knowledge. EM was the usual parameter-estimation method. Cite the publisher and use the corrected author names. [UMUAI review](https://doi.org/10.1007/s11257-023-09389-4)
- Separate direct support for risks of local minima and semantically degenerate BKT parameters comes from the EDM 2024 paper *Parametric Constraints for Bayesian Knowledge Tracing from First Principles*. The authors derive constraints and a constrained fitting procedure. [EDM paper](https://educationaldatamining.org/EDM2024/proceedings/2024.EDM-long-papers.2/index.html)
- Doroudi and Brunskill distinguish practical or semantic degeneracy from structural identifiability. They show BKT is identifiable under mild model conditions and demonstrate that semantic degeneracy can still arise under model misspecification. [EDM 2017 paper](https://files.eric.ed.gov/fulltext/ED596611.pdf)
- Deonovic et al. (2018) show how the stationary distribution of the BKT state and observed responses relates to IRT, with BKT designed for longitudinal learning data and conventional IRT for cross-sectional measurement. The authors state at the end of their introduction that the contribution is theoretical, without a proposed new statistical model or fitting algorithm. [Behaviormetrika full text](https://doi.org/10.1007/s41237-018-0070-z)

### Inferences

- Evaluate correctness prediction and genuine mastery separately, and require a fresh unaided post-test or transfer check for the latter. [UMUAI review](https://doi.org/10.1007/s11257-023-09389-4)

### Gaps

- The full review is subscriber-only at the publisher. Its abstract verifies post-tests and the widespread use of EM, with no detail establishing that those post-tests were all independent transfer or that the review specifically discussed local minima. Cite the separate EDM paper for the latter.

## What the pyBKT numbers mean

### Takeaway

The supplied 0.74 and 0.85 AUC numbers are from Bulut et al.'s tutorial with 587 unique Cognitive Tutor students. Their base figure is in-sample, and their separately reported comparison modestly favors BKT over static 1PL in that example.

### Cited Findings

- Bulut, Shin, Yildirim-Erbasli, Gorgun and Pardos (2023), *Psych* 5(3), 770–786, §4.3, fit standard BKT to Cognitive Tutor plotting skills. The reported whole-data fit is AUC 0.74, RMSE 0.45, 67% accuracy, without a train/test split. The enhanced variant reports AUC 0.85, RMSE 0.39, 78% accuracy after allowing forgetting, different guess/slip parameters and different learning rates. The authors show per-skill three-fold RMSE for standard BKT separately. The two headline metrics are an illustration of model fit, without a matched held-out comparison in that paragraph. [Bulut et al., §4.3](https://www.mdpi.com/2624-8611/5/3/770)
- Bulut et al. §4.4 separately report average classification performance of 0.73 for BKT and 0.71 for 1PL IRT, alongside skill-level differences. The article calls this classification performance. Use that language, or classification accuracy if needed as supported by the figure and paper, rather than substituting AUC. [Bulut et al., §4.4](https://www.mdpi.com/2624-8611/5/3/770)
- Badrinath, Wang and Pardos are the authors of the separate EDM 2021 pyBKT library paper. Its §5 replication reports 0.76 AUC for basic BKT and 0.83 with forgetting on ASSISTments 2009–10, corresponding to 0.73 and 0.83 in Khajah et al.'s earlier results. In one other replication, item-template guess/slip effects improved mean AUC by 0.01932 across the ten most answered ASSISTments skills, with roughly 1,000 responses per template in this dataset. [EDM 2021 paper](https://files.eric.ed.gov/fulltext/ED615610.pdf#page=6)

### Inferences

- BKT comparisons should include a reasonable variant with forgetting, or at minimum report clearly whether retention is already held fixed through FSRS. The effects of extra item parameters in data-rich templates say little about cold items with unknown similarity. [EDM 2021 paper](https://files.eric.ed.gov/fulltext/ED615610.pdf#page=6)

### Gaps

- The tutorial does not establish a 0.11 AUC held-out gain, a causal contribution for any individual variant component, or an IRT superiority claim. §4.4 uses conventional 1PL, so its comparison cannot settle the current dynamic Bayesian IRT plus FSRS question.

## What the modern BKT hybrid validates

### Takeaway

Khajah (2024) provides a concrete hybrid comparator whose held-out-student response predictions are often competitive with DKT. Its benchmarks do not settle initial-session performance or how to learn calibrated difficulty for an unseen bank.

### Cited Findings

- The JEDM paper keeps the BKT latent mastery state and introduces problem and learner effects, including multidimensional ability inferred without fitting individual test learners' parameters. It also tests a separate learned skill-discovery extension. Five-fold student-stratified cross-validation predicts responses of held-out students, with pooled AUC across the whole test set, not an early-attempt-only metric. The DKT/absolute-best comparators are taken from Gervet et al. (2020). [Khajah JEDM article](https://jedm.educationaldatamining.org/index.php/JEDM/article/view/642), [full text, §§3.2, 4, 4.4](https://files.eric.ed.gov/fulltext/EJ1430505.pdf)
- The best BKT extensions come within 0.04 AUC-ROC of the best model on seven of eight datasets. Concrete Appendix A4 examples (BKT / multidimensional BKT+IRT / best DKT / absolute best) are ASSISTments09 0.71 / 0.75 / 0.76 / 0.77, Statics 0.70 / 0.81 / 0.83 / 0.83, and exception ASSISTments17 0.64 / 0.70 / 0.77 / 0.77. On Spanish, item/learner BKT variant attains 0.86 versus DKT 0.83 and best overall 0.86. [Full text, Appendix Table A4](https://files.eric.ed.gov/fulltext/EJ1430505.pdf#page=45)
- The hybrid starts an unseen problem's guess/slip offsets at zero and falls back to its knowledge-component parameters, which is a known-skill default. Most splits feature very few unseen-item test trials. For example, 25.86% of Algebra05 test trials were unseen-item trials, 0.98% for ASSISTments09, 0.18% for ASSISTments17, and zero for Statics and Spanish. [Full text, §3.2 and dataset Table 2](https://files.eric.ed.gov/fulltext/EJ1430505.pdf)
- An adjacent research check is Yuan et al.'s October 2026 preprint. It shows mathematically how shifts or rescalings in estimated ability can be absorbed by item parameters without changing predicted responses. It tests recovery in simulations and agreement to offline IRT references on TIMSS and EdNet. Effects are especially clear for discrimination and option slopes, under representations and orderings studied. [ArXiv preprint](https://arxiv.org/abs/2610.30211)

### Inferences

- Keep BKT+IRT as a potential later comparator when data support its additional parameters. Cold-start eval should hold out learners and items separately and jointly, and report the first few observations. Fit difficulty only or keep guessing/discrimination fixed or shared until enough authentic data, then validate item estimates separately from AUC. [Khajah JEDM benchmark](https://jedm.educationaldatamining.org/index.php/JEDM/article/view/642), [Yuan et al. preprint](https://arxiv.org/abs/2610.30211)

### Gaps

- These results do not compare the hybrid to Funda's dynamic Bayesian IRT or show improved transfer mastery. The 2026 work is a preprint and no product impact should be implied.
