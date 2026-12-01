# `ai_numeric2` Family Report

## Summary
- **Family:** `ai_numeric2` (CS knowledge graph)
- **Generator:** [generate.py](file:///C:/Users/rahul/Downloads/funda-41-ainum/bank/families/ai_numeric2/generate.py)
- **Output:** `bank/out/ai_numeric2.jsonl`
- **Total items:** 120 (60 `numeric`, 60 `mcq`) across 20 skills (6 items per skill: 2 `easy`, 2 `medium`, 2 `hard`).
- **Deterministic seed:** `0`

## Counts per Skill and Band

| Skill ID | Easy | Medium | Hard | Total | Formulas / Topics |
| --- | --- | --- | --- | --- | --- |
| `x_missing_values` | 2 | 2 | 2 | 6 | Mean imputation; `dropna(thresh=2)` row count; group-wise mean imputation + overall mean |
| `x_hyperparameter_tuning_grid_random_bayesian` | 2 | 2 | 2 | 6 | Grid search total fits; random search hit probability $1-(1-q)^N$; 3-rung successive halving config-epochs |
| `x_gradient_descent` | 2 | 2 | 2 | 6 | 1D quadratic GD step; 2D squared-loss step; 2-step GD on quadratic |
| `x_gpu_utilization` | 2 | 2 | 2 | 6 | Arithmetic intensity (FLOPs/byte); MFU percentage; roofline attainable TFLOPS/s |
| `x_dl_frameworks_pytorch` | 2 | 2 | 2 | 6 | `view(k, -1)` inferred shape; `nn.Linear` param count; accumulated `.grad` without `zero_grad()` |
| `x_distributed_training_ddp` | 2 | 2 | 2 | 6 | Global batch size; Ring-AllReduce volume $2\frac{N-1}{N}S$; gradient-accumulated amortized step time |
| `x_cross_validation` | 2 | 2 | 2 | 6 | Train split size $N(k-1)/k$; stratified fold positive count; nested CV total fits |
| `x_collaborative_filtering` | 2 | 2 | 2 | 6 | Latent dot product $u\cdot v$; user cosine similarity; mean-centered user-based CF prediction |
| `x_cnns_convolutions` | 2 | 2 | 2 | 6 | 1D valid conv length $N-K+1$; 2D output size $\lfloor(H+2p-k)/s\rfloor+1$; $2\times 2$ patch conv + bias |
| `x_bias_detection` | 2 | 2 | 2 | 6 | Demographic Parity difference; Disparate Impact ratio; Equal Opportunity TPR gap |
| `word_embeddings` | 2 | 2 | 2 | 6 | Embedding table params $|V|\times d$; cosine similarity; analogy vector $b-a+c$ Euclidean distance |
| `weight_penalties` | 2 | 2 | 2 | 6 | $L_1$ and $L_\infty$ norms; $L_2$-regularized loss; weight-decay GD step |
| `vanishing_exploding_gradients` | 2 | 2 | 2 | 6 | Xavier uniform bound $\sqrt{6/(n_{\text{in}}+n_{\text{out}})}$; He normal std $\sqrt{2/n_{\text{in}}}$; $L$-layer gradient scaling $r^L g_0$ |
| `ts_feature_windows` | 2 | 2 | 2 | 6 | Sliding window count $T-W-H+1$; causal rolling mean; strided window count $\lfloor(T-W-H)/S\rfloor+1$ |
| `tokenization_bpe` | 2 | 2 | 2 | 6 | BPE vocabulary size $V_0 + M$; corpus token count after ordered merges; most frequent pair count |
| `tfidf_vectors` | 2 | 2 | 2 | 6 | Normalized $\text{TF}$; $\text{IDF} = \ln(N/df)$; full $\text{TF-IDF}$ product |
| `text_classification_methods` | 2 | 2 | 2 | 6 | Laplace-smoothed NB likelihood; linear SVM margin $2/\|w\|_2$; NB log-joint score |
| `split_criteria` | 2 | 2 | 2 | 6 | 3-class Gini impurity; weighted binary split Gini; 3-class Gini gain |
| `spark_sql_dataframes` | 2 | 2 | 2 | 6 | `filter().count()`; `groupBy().sum()`; SQL `SELECT AVG(...) WHERE ...` |
| `span_linear_independence` | 2 | 2 | 2 | 6 | $2\times 2$ determinant; linear dependence scalar $k$; rank of 3 vectors in $\mathbb{R}^3$ |
| **Total** | **40** | **40** | **40** | **120** | — |

## Candidate Skills Left Out (20 of 40)
The following candidate skills were excluded because they are primarily conceptual/recall-oriented, tooling/workflow-based, or overlap with the selected 20 skills:
- `version_control_git`: CLI workflow/recall-oriented.
- `ai_ml_dl_ds_relations`: conceptual taxonomy/recall.
- `x_model_choice`: qualitative/architectural trade-offs.
- `x_llm_evaluation_benchmarks`: benchmark recall/conceptual.
- `x_instruction_tuning`: conceptual/design-oriented.
- `x_inference_optimization_vllm`: systems/conceptual recall.
- `x_image_classification`: overlaps with `x_cnns_convolutions` and `dav_evaluation`.
- `x_feature_importance`: conceptual/method comparison.
- `x_data_collection`: process/qualitative.
- `x_annotation_tools`: tooling/workflow recall.
- `x_agent_frameworks_langchain_llamaindex`: framework/API recall.
- `x_ad_click_prediction`: domain-specific/overlaps with `dav_logistic_regression`.
- `ts_neural_models`: architectural/conceptual.
- `transfer_learning_vision`: conceptual/design-oriented.
- `tokenization_normalization`: linguistic/rule recall.
- `text_tokenization`: overlaps with `tokenization_bpe`.
- `text_cleaning`: regex/qualitative data-cleaning rules.
- `spark_mllib`: API/pipeline recall.
- `spark_core_rdds`: overlaps with `spark_sql_dataframes`.
- `spark`: overlaps with `spark_sql_dataframes`.
