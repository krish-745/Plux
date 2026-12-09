# Resolved facts (origin/v2-final @ e7b82252)

1. Mastery "proof" threshold: no 0.75 or 80%. Proof is a count rule, not a score cut.
- engine/types.py:34-37: `Bar` default = two strong passes on different items, at least one an unseen variant done alone (docs/product.md 8.1).
- engine/cards.py:124-129 `_bar_met`: `len(items) >= min_strong and any(e.unseen and e.alone ...)`. Proof words: engine/types.py:15 (not_started, you_said_so, practising, proven, review_due).
- Legacy only: app/student_state.py:10 `MASTERED = 0.7` (quiz score, legacy planner, not the card proof).
- Frontend display weights: frontend/src/base/journey.ts:50 `PROOF_VALUE` (practising 0.4, fading 0.7, proven 1).

2. Off-notes answer: BOTH exist, but only the label is wired in the UI.
- Label: frontend/src/agent/LiveReply.tsx:100 `fromModel` = done, not fallback, lane main, cites is an empty array; line 126 renders "Not from your notes".
- Reply text "I have no notes on that": only in evals/ outputs and tests (evals/out/side_questions.json:428; evals/side_questions/run.py:30). Not in app/ code.
- Frontend empty state: frontend/src/base/ds/States.tsx:142 "Nothing in our notes on that yet. Ask it another way?" (static UI).
- Backend retrieval: docs only (docs/prd_v2/04d-retrieval-and-memory.md:45 `no_node`/`low_rank`/`no_vector`; docs/backend/diagrams/03-retrieval.svg:135). No `passages()`/fallback code found in app/ or engine/.

3. Notebook store in backend: NO.
- git grep "notebook" in app/, engine/, backend/: zero hits.
- Frontend only: frontend/src/wires/screens/notebook-parts.tsx:482 "Keyword match on sample data".
- Feature contract: docs/architecture/feature-contract-feed.md:137 R-178 "Save to Notebook" = "not built".

4. Input safety: a client-side fixed-reply guard, not a backend filter. Nothing is sent to the model.
- frontend/src/mvp/dock.ts:184-185: DISTRESS and HARASS regexes. Guard runs at :192-205.
- Distress (:193-196): fixed reply "This needs a person, not a study plan..."; sets quietUntil = now + 24h (no continuity line for 24h). Shows HELP: campus counselling centre; Tele-MANAS 14416 (:186-190). Rendered by frontend/src/mvp/DockMore.tsx:22.
- Harassment (:197-203): 1st hit = "That's not okay. I'm here for your plan." (flag only). 2nd hit = turn ended ("I'm ending this turn here. It's logged for the team.") and abuseLogged += 1.
- No refusal of study questions; no backend guard. The qgen `UnsafeExpr` (app/qgen/checks.py:53) is about arithmetic expressions, not safety.

5. Knowledge graph.
- Node = a Topic (has children) or a Skill (leaf, no children). Fields per node in graph.json: id, name, source (`syllabus` | `inferred`), course_id, is_leaf. Source JSON fields: id (snake_case, unique), name, source, children (topic) or absent (leaf), ref (reuses a node), requires (leaf only).
- Edge = `part_of` (course/topic -> parent) or `requires` (skill -> prerequisite skill, may cross courses). Course-level `requires` edges: app/graph/store.py:5,76 (`prereq_kind`).
- Spec: experiments/knowledge_graphs/kg/SCHEMA.md ("Model" and "Source files").
- Course for the figure: CSX21 Machine Learning, experiments/knowledge_graphs/kg/cs/cse/courses/CSX21.json. 28 leaf skills, 38 requires edges (some point outside the course).
  Leaves, parent topic, in-course prerequisites:
  - supervised_vs_unsupervised (not listed as a leaf here; a prerequisite of ml_definition_tasks)
  - ml_definition_tasks <- supervised_vs_unsupervised (Understanding ML)
  - semi_supervised_learning (Understanding ML)
  - bias_variance_decomposition <- overfitting_underfitting, expectation_variance (Learning to generalise)
  - regularization_l1_l2 <- overfitting_underfitting, linear_regression (Learning to generalise)
  - least_squares_normal_equation <- linear_regression_intro, matrix_inverse (Linear regression)
  - linear_regression_gradient_descent <- linear_regression_intro, gradient_descent (Linear regression)
  - nonlinear_regression <- least_squares_normal_equation (Regression)
  - sigmoid_log_loss <- logistic_regression_intro, maximum_likelihood (Logistic regression)
  - softmax_multiclass <- sigmoid_log_loss (Logistic regression)
  - knn (Classification); bayes_classifier <- naive_bayes_ai, pmf_pdf (Classification)
  - split_criteria <- decision_tree_id3 (Decision trees); tree_pruning <- split_criteria, overfitting_underfitting
  - random_forest <- tree_pruning, bagging (Classification)
  - max_margin_classifier <- constrained_optimization_kkt; soft_margin_svm <- max_margin_classifier; kernel_trick <- soft_margin_svm (SVM)
  - kmeans_algorithm <- kmeans_intro; kmeans_init_choosing_k, kmedoids, hierarchical_clustering, cluster_evaluation <- kmeans_algorithm
  - pca <- dimensionality_reduction_intro, diagonalization; lda_fisher <- pca; feature_selection_methods (Data reduction)
  - bagging <- decision_tree_id3, sampling_distributions; boosting <- bagging; stacking_voting <- bagging (Ensemble)
