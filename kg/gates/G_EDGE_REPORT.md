# G-EDGE report

50 random direct `requires` edges per programme (seed 230); the bar is 45 sensible (PRD v2 03e §4, R-230).

| Programme | Checked | Sensible | Wrong | Status |
| --- | --- | --- | --- | --- |
| cse | 50 | 49 | 1 | pass |
| aids | 50 | 43 | 7 | fail |
| me | 50 | 50 | 0 | pass |
| econ | 50 | 49 | 1 | pass |

## Wrong edges

- cse: `lambda_calculus` (Lambda calculus basics: abstraction, application, beta reduction) requires `functions_discrete` (Injective, surjective, bijective functions and composition): lambda calculus needs functions and composition, not injectivity or surjectivity
- aids: `e_communication` (Email and electronic communication) requires `business_letters` (Business letters, notices, agendas and minutes): email writing does not need business letters first; same-unit order, not a prerequisite
- aids: `research_proposals_abstracts` (Writing research proposals and abstracts) requires `project_reports` (Writing project reports): proposals and reports are parallel writing skills; course order, not a prerequisite
- aids: `pca` (Principal component analysis) requires `dimensionality_reduction_intro` (Dimensionality reduction with PCA): same concept: PCA and 'dimensionality reduction with PCA' are one skill (duplicate node)
- aids: `np_hard` (NP-hard problems and how they differ from NP-complete) requires `travelling_salesman` (Travelling salesman problem): TSP is an example of an NP-hard problem, not a prerequisite for the NP-hard vs NP-complete distinction
- aids: `pattern_matching_adts` (Algebraic data types and pattern matching) requires `higher_order_functions` (Higher-order functions: map, filter, fold): pattern matching on algebraic data types does not need higher-order functions
- aids: `random_walk_embeddings` (Random-walk embeddings: DeepWalk and node2vec) requires `matrix_factorization_embeddings` (Matrix-factorisation embeddings): DeepWalk and node2vec are taught without matrix-factorisation embeddings
- aids: `immutability_purity` (Immutability, purity and referential transparency) requires `higher_order_functions` (Higher-order functions: map, filter, fold): immutability and purity do not need higher-order functions
- econ: `dav_evaluation` (Evaluation parameters for classifiers) requires `dav_logistic_regression` (Logistic regression): classifier metrics (precision, recall, ROC) do not need logistic regression
