# `ai_numeric` Family Report

## Summary
- **Family:** `ai_numeric` (CS knowledge graph)
- **Generator:** [generate.py](file:///C:/Users/rahul/Downloads/funda-41-ainum/bank/families/ai_numeric/generate.py)
- **Output:** `bank/out/ai_numeric.jsonl`
- **Total items:** 120 (60 `numeric`, 60 `mcq`) across 20 skills (6 items per skill: 2 `easy`, 2 `medium`, 2 `hard`).
- **Deterministic seed:** `0`

## Counts per Skill and Band

| Skill ID | Easy | Medium | Hard | Total | Formulas / Topics |
| --- | --- | --- | --- | --- | --- |
| `x_self_attention` | 2 | 2 | 2 | 6 | $d_k = d_{\text{model}}/h$; scaled dot-product $(q \cdot k)/\sqrt{d_k}$; 2-key softmax-weighted value output |
| `x_precision_recall` | 2 | 2 | 2 | 6 | Precision $TP/(TP+FP)$, Recall $TP/(TP+FN)$, $F_1 = 2PR/(P+R)$, $F_2 = 5PR/(4P+R)$ |
| `stochastic_gradient_descent` | 2 | 2 | 2 | 6 | Single SGD step $w - \eta g$; mini-batch linear-regression gradient step; 2-step SGD with momentum |
| `prior_likelihood_posterior` | 2 | 2 | 2 | 6 | Marginal likelihood $P(E)$; Bayes posterior $P(H \mid E)$; Beta-Binomial conjugate posterior mean $(\alpha+k)/(\alpha+\beta+n)$ |
| `model_selection_criteria` | 2 | 2 | 2 | 6 | Mean CV accuracy / grid-search total fits; $\text{AIC} = 2k - 2\ell$; $\text{BIC} = k\ln(n) - 2\ell$ |
| `loss_functions` | 2 | 2 | 2 | 6 | MSE $\frac{1}{n}\sum(y_i-\hat{y}_i)^2$; binary cross-entropy; 3-class softmax categorical cross-entropy |
| `dav_simple_regression` | 2 | 2 | 2 | 6 | Residual $y-\hat{y}$; OLS intercept $\bar{y} - (S_{xy}/S_{xx})\bar{x}$; $R^2 = 1 - \text{SSE}/\text{SST}$ |
| `dav_multiple_regression` | 2 | 2 | 2 | 6 | Linear prediction $\hat{y} = b_0 + b_1 x_1 + b_2 x_2$; $\text{VIF}_j = 1/(1-R_j^2)$; Adjusted $R^2 = 1 - \frac{(1-R^2)(n-1)}{n-p-1}$ |
| `dav_logistic_regression` | 2 | 2 | 2 | 6 | Odds $p/(1-p)$; sigmoid $\sigma(w^T x + b)$; probability update from log-odds shift $\beta_1 \Delta x_1$ |
| `dav_evaluation` | 2 | 2 | 2 | 6 | Accuracy $(TP+TN)/(TP+TN+FP+FN)$; Specificity $TN/(TN+FP)$; Balanced accuracy $\frac{1}{2}(\text{Sens}+\text{Spec})$ |
| `dav_decision_trees` | 2 | 2 | 2 | 6 | Gini impurity $1-\sum p_i^2$; binary entropy $-\sum p_i\log_2 p_i$; Information Gain |
| `da_numpy_pandas` | 2 | 2 | 2 | 6 | 1D array slice sum; 2D broadcasting row sum; boolean masking after elementwise product |
| `activation_functions` | 2 | 2 | 2 | 6 | Leaky ReLU $\max(\alpha x, x)$; $\sigma(x)$ and $\tanh(x)$; derivatives $\sigma(x)(1-\sigma(x))$ and $1-\tanh^2(x)$ |
| `x_tensorflow_keras` | 2 | 2 | 2 | 6 | `Dense` trainable params $(d_{\text{in}}+1)u$; `Conv2D` output size $\lfloor(H+2p-k)/s\rfloor+1$; `Conv2D`+`GAP`+`Dense` total params |
| `x_recommender_systems_ranking` | 2 | 2 | 2 | 6 | Precision@4; Mean Reciprocal Rank (MRR); $\text{NDCG@4} = \text{DCG@4}/\text{IDCG@4}$ |
| `x_python_for_ml_pandas` | 2 | 2 | 2 | 6 | Boolean filter count; `groupby('grp')['val'].mean()['A']`; inner `pd.merge` row count |
| `least_squares_normal_equation` | 2 | 2 | 2 | 6 | $(2,2)$ entry of $X^T X$; solving $2\times 2$ normal equation $(X^T X)\hat{\beta} = X^T y$; full $\hat{\beta}_1$ from $3\times 2$ design matrix |
| `llm_finetuning` | 2 | 2 | 2 | 6 | Effective global batch size; LoRA trainable params $M r (d_{\text{in}}+d_{\text{out}})$; fp32 AdamW memory in decimal GB |
| `python_basics` | 2 | 2 | 2 | 6 | Filtered list comprehension sum; dict `.get()` frequency counting; `enumerate(zip(...), start=1)` accumulation |
| `recursion_base_and_recursive_case` | 2 | 2 | 2 | 6 | Linear recursion return value; binary tree recursion total call count; list-slicing recursion return value |
| **Total** | **40** | **40** | **40** | **120** | — |

## Candidate Skills Left Out (10 of 30)
The following candidate skills were excluded because they are primarily conceptual/recall-oriented, architectural/opinion-based, or overlap with the selected 20 skills:
- `retrieval_augmented_generation`: architectural/design trade-offs without a single unambiguous numeric key.
- `ml_definition_tasks`: conceptual taxonomy/recall.
- `generative_vs_discriminative`: conceptual comparison/recall.
- `contextual_embeddings`: conceptual representation/recall.
- `x_stemming_lemmatization`: linguistic/recall-oriented.
- `question_answering`: architectural/open-ended.
- `scikit_learn_workflow`: API workflow/best-practice recall.
- `prompt_engineering`: qualitative/conceptual.
- `x_model_serving_fastapi`: web framework/API design recall.
- `x_scikit_learn`: overlaps with `model_selection_criteria`, `dav_evaluation`, and `da_numpy_pandas`.
