# Mastery Engine Comparison: IRT + FSRS (Prototype 2) vs Integration Base + Fixed Review Ladder

This document provides an evidence-backed comparison between the two candidate mastery and retention architectures in this repository—**Prototype 2 (`Bayesian 3PL IRT + FSRS-6`)** and the **Pinned Integration Base (`prototype_1_3` `V7_floor_decay` + `D017` fixed review ladder)**—aligned against the Inter IIT Tech Meet 15.0 problem statement ([docs/PS.md](../../docs/PS.md)) and evaluated on the unbiased 4x synthetic learner suite ([simulated_learner_suite_4x/](simulated_learner_suite_4x/)).

---

## 1. Executive Summary & Decision Matrix

### Bottom-Line Recommendation
Adopt **Prototype 2 (`IRT + FSRS-6`)** using the tuned policy/inference parameters (`cand_s72_balanced` in [`tuned_irt_config.json`](simulated_learner_suite_4x/release/tuned_irt_config.json) or the updated cold-start defaults in [`config.py`](config.py)) as the core mastery, diagnostic, and memory engine, keeping stock FSRS `DEFAULT_WEIGHTS` and author-rated initial difficulties (`to_b`) at cold start until real student logs cross the automated calibration gates (`prior_fit_min_first = 200`, `tune_min_reviews = 1000`).

* **Why IRT + FSRS wins for PS alignment:** [docs/PS.md](../../docs/PS.md) (§2.2, §2.4, §7) evaluates *short adaptive diagnostics*, *weighing conflicting signals by reliability*, *distinguishing course completion from demonstrated skill proficiency*, *adapting to hints/retries/time/forgetting*, and *transparent mastery state*. Across `384` held-out evaluation cases (`320` learners), Tuned IRT + FSRS significantly outperforms Integration on **Final exam accuracy (`63.39%` vs `61.62%`, `+1.76%` paired delta, 95% CI `[+0.56%, +2.89%]`)**, cuts **true mastery tracking error by ~27–29% early/final (`0.154 / 0.131` vs `0.201 / 0.184` MAE)**, outputs **calibrated probabilities (`0.585` Log-Loss, `0.191` Brier)**, and brings false proofs down from `57.45%` (pre-tune baseline) to **`50.57%`**.
* **Where Integration still leads:** Integration produces higher total proof volume (`13,525` first / `7,009` genuine vs `5,367` / `2,653`) in fewer study minutes (`892.74` min vs `1,241.05` min per case) and slightly higher early **Interim** score (`63.00%` vs `62.13%`, difference `-0.89%`, not statistically significant). This speed comes primarily from its rotational item picker selecting fast MCQ/MSQ items rather than slower numeric problems chosen by unweighted Fisher information.

### PS-Aligned Decision Scorecard (`384` Evaluation Cases)

| PS Dimension ([docs/PS.md](../../docs/PS.md)) | Cold-Start Tuned IRT + FSRS (`config.py`) | Dev-Tuned IRT + FSRS (`cand_s72_balanced`) | Integration Base (`V7_floor_decay` + `D017`) | Decision Winner |
| :--- | :---: | :---: | :---: | :--- |
| **End-of-Journey Proficiency** (§2.4 Final Accuracy) | `63.20%` (`+1.58%` sig.) | **`63.39%`** (`+1.76%` sig.) | `61.62%` | **IRT + FSRS** |
| **Mid-Course Readiness** (§2.4 Interim Accuracy) | `61.23%` | `62.13%` (`-0.89%`, n.s.) | **`63.00%`** | **Slight edge Integration** |
| **Delayed Retention** (post-gap exam) | `64.73%` | **`65.13%`** | `64.69%` | **Tie** (`~0.4%`, n.s.) |
| **True Mastery Tracking MAE ↓** (§2.2, §2.4 Adapt) | **`0.147`** / `0.142` / `0.162` | `0.154` / **`0.131`** / **`0.146`** | `0.201` / `0.184` / `0.147` | **IRT + FSRS** |
| **Calibrated `P(correct)` & Uncertainty** (§2.2, §2.5, §7) | `0.588` LogLoss / `0.191` Brier | **`0.585`** LogLoss / **`0.191`** Brier | `null` (not probabilistic) | **IRT + FSRS** |
| **False Proof Rate ↓** (§2.4 Course vs Proficiency) | `59.04%` (`3,363` genuine) | `50.57%` (`2,653` genuine) | **`48.18%`** (`7,009` genuine) | **Integration** (with Tuned IRT close) |
| **Study Time Efficiency ↓** (§2.3 Weekly Time) | `1,205 min` / case | `1,241 min` / case | **`893 min`** / case | **Integration** |

---

## 2. Architectural & Algorithmic Comparison

| Component | Prototype 2 (`IRT + FSRS-6`) | Integration Base (`V7_floor_decay` + `D017`) |
| :--- | :--- | :--- |
| **Source Code** | [`experiments/prototype_2/`](README.md) (`config.py`, `belief.py`, `memory.py`, `mastery.py`, `prior.py`, `evidence.py`, `diagnostic.py`, `engine.py`) | Pinned archive `9deb8a30` (`experiments/prototype_1_3`: `kt_engine.py`, `kt_variants.py`, `normalizer.py`, `settings.py`, `micro.py`) |
| **Ability / Belief Representation** | Continuous 3-Parameter Logistic (3PL) Bayesian Gaussian posterior `N(theta, var)` per skill; marginalizes variance for predictive probabilities (`marginalize_var = True`). | Beta grade buckets `(alpha, beta)` + discrete 2-state HMM `p_mastery` + parallel Elo tracker `elo_theta` (`ELO_K = 0.4`). |
| **Cold-Start Priors** | Precision-weighted Gaussian combiner over course grades (`rho_grade = 0.5`), programme compulsory pass assumptions (`pi_taken = 0.9`), asymmetric tested prerequisites (`rho_pre_down = 0.6`, `rho_pre_up = 0.2`), onboarding spreading (`spread_hops = 3`), and learner self-level (`rho_self_area`, `rho_self_all`), plus optional self-claims (`claims_pull`). | Uses `max` (or weighted) course grade blended 50/50 with `cohort_mean`, or `self_declared_skills` scaled directly into initial `(alpha, beta)` with `P_L_DEFAULT = 0.55`. |
| **Diagnostic & Adaptive Selection** | `Diagnostic` selects goal/prerequisite skills with highest goal-weighted uncertainty `w_goal * var_eff` (claimed skills first) and picks the item maximizing **3PL Fisher information** (`belief.grad_info`). | `micro.bridge` rotates through unexcluded skill questions in catalogue order (`review_pick = "rotate"` in `d017`). |
| **Evidence & Signal Weighting** | Distinguishes first attempts vs retries (`retry_weight = 0.25`, `retry_decay = 0.5`, `choice_retry_factor = 0.5`), nudge vs step hints (`0.7`, `0.4`), `solution_reveal` (`w = 0`), `not_covered` (`w = 1, c = 0`), rapid wrong clicks (`time/expected < 0.15 -> w = 0`), slow decay (`exp(-slow_gamma * (r - slow_ratio))`), and guessing floors by format/option count (`c_open = 0.02`, `c_msq = 0.10`, `c_mcq = 1/n`). Assisted successes trigger a 24h follow-up before granting memory credit. | `normalize_signal` blends raw score, retries+hints (`exp(-0.15 * max(0, attempts - 1))`), slow-time penalty (`exp(-0.10 * max(0, ratio - 1.5))`), and rapid guess (`ratio < 0.15` and `< 50` -> `w *= 0.30`) into one `(y_eff, w)` event; revealed items produce no scored event in `LadderArm4x`. |
| **Forgetting & Memory Decay** | **FSRS-6** per-(student, skill) memory state `(s, d)` with power-law recall `R(t)`; uncertainty widens via `var_eff = min(var_max, var + forget_kappa * (1 - R))` and predicted mastery/probability attenuates via `theta_eff = theta - forget_theta_beta * (1 - R)`. | **`V7_floor_decay`**: exponential decay with `half_life_days = 60.0` toward retained floor `floor = 0.30` and `UNLEARNED_P = 0.20`, projected at read time (`project_state_at`). *(Note: `settings.py` flags `floor=0.30` & `half_life_days=60.0` as heuristic assumptions matched to sim-1).* |
| **Graduation ("Proven") Rule** | Lower confidence bound mastery `sigmoid(a_ref * (theta_eff - lcb_z * sqrt(var) - b_ref)) >= proven_bar`, `len(passed_items) >= proven_min_items`, and `not last_was_miss`. | `d017` `bar_elo`: `assessments_taken >= 3`, `len(passed_items) >= 2`, `consecutive_misses == 0`, and `sigmoid(elo_theta) >= 0.85` (`ELO_PROVEN`). |
| **Review Scheduling** | Adaptive FSRS interval for `desired_retention`, reset/pushed dynamically by review grade (`Again`, `Hard`, `Good`, `Easy`) and 24h follow-up checks after assisted passes. | **Fixed D017 Ladder**: `(1, 3, 7, 14, 30, 60, 120)` days; passes climb `review_k + 1`, fails under `d017` re-run gates and reset `review_k = 0`. |
| **Online Self-Calibration** | Built-in batch jobs behind held-out improvement guards: `calibrate.py` (item `b`), `tuner.py` (FSRS weights + per-student scale, `>= 1000` reviews), `prior_fit.py` (priors, `>= 200` first answers). | Seed-time `calibrate()` once; no online joint probability/forgetting self-calibration loop. |

---

## 3. Parameter Tuning Summary & What Changed

Tuning was performed **strictly on the `192`-case development split** (via [`tune_4x.py`](simulated_learner_suite_4x/tune_4x.py) and controlled dev ablations), keeping the `384`-case evaluation split completely held out.

### Key Findings During Tuning
1. **Why the earlier tuned model failed proof throughput:** Hard-shrinking format discriminations (`a_by_format = {0.35..0.625}`), lowering `a_ref = 0.7154`, and stacking `lcb_z = 0.95` + `proven_min_items = 3` + fitted `calibrated_b` pushed the effective proof bar too high (`467` first proofs, `217` genuine) and forced `46.18` questions/genuine skill.
2. **Stock FSRS vs `fit_pooled` in closed loop:** Because `engine/fsrs.py` `fit_pooled` evaluates pass/fail recall assuming `GUESS=0.25, SLIP=0.05` (~90% baseline mastery), raw practice logs with challenging numeric questions caused `fit_pooled` to shrink initial FSRS stability to its `0.25x` lower bound (`w[2] = 0.577` days vs `2.3065` days default). In full closed-loop evaluation, keeping stock `DEFAULT_WEIGHTS` prevented artificial `recall` collapse between multi-day study sessions and improved accuracy, MAE, Log-Loss, and proof precision.
3. **Why `sigma_pop` / `var_max` vs `max_step` + `forget_kappa` matter:** With `sigma_pop = 1.0, var_max = 1.0` and `forget_kappa = 1.0`, uncertainty jumped back toward `1.0` between sessions, allowing noisy step spikes to prematurely graduate skills or keep false proofs high.
   * In **[`config.py`](config.py)** (cold-start defaults), `sigma_pop = 1.0` and `var_max = 1.0` were preserved so all `122` existing unit and Postgres integration tests pass unmodified; tuning `max_step`, `forget_kappa`, `forget_theta_beta`, `process_noise`, `marginalize_var`, `desired_retention`, `proven_bar`, and `proven_min_items` cut Final MAE from `0.1851` to **`0.1418`** and held-out Log-Loss from `0.6418` to **`0.5879`**.
   * In **[`tuned_irt_config.json`](simulated_learner_suite_4x/release/tuned_irt_config.json)** (`cand_s72_balanced`), additionally tightening the prior scale (`sigma_pop = 0.72`, `var_max = 0.5184`) and setting `lcb_z = 0.80` dropped false proofs further to **`50.57%`** while achieving **`63.39%` Final accuracy**, **`0.1311` Final MAE**, and **`0.1457` Delayed MAE**.

### Parameter Comparison Table

| Parameter | Pre-Tune Baseline | Cold-Start Tuned ([`config.py`](config.py)) | Dev-Tuned Improved (`cand_s72_balanced`) | Role |
| :--- | :---: | :---: | :---: | :--- |
| `sigma_pop` / `var_max` | `1.0` / `1.0` | `1.0` / `1.0` | **`0.72` / `0.5184`** | Population ability spread & uncertainty ceiling |
| `var_floor_prior` / `diag_stop_var` | `0.35` / `0.65` | `0.35` / `0.65` | **`0.23` / `0.34`** | Proportional prior floor & diagnostic stopping variance |
| `process_noise` | `0.045` | **`0.030`** | `0.045` | Per-answer ability drift variance |
| `max_step` | `2.0` | **`0.60`** | `2.0` | Max single-answer `theta` jump |
| `forget_kappa` | `1.0` | **`0.45`** | `1.0` | Weight of `(1 - R)` variance inflation |
| `forget_theta_beta` | `0.0` | **`0.85`** | **`0.85`** | Mean mastery/probability attenuation under forgetting |
| `marginalize_var` | `False` | **`True`** | **`True`** | Probit-normal variance marginalization in predictions |
| `desired_retention` | `0.90` | **`0.86`** | **`0.86`** | Target recall for FSRS review scheduling |
| `lcb_z` | `0.674` | `0.674` | **`0.80`** | Confidence penalty factor in `meets_proof` |
| `proven_bar` | `0.80` | **`0.81`** | `0.80` | Minimum LCB mastery probability for `Proven` |
| `proven_min_items` | `2` | **`3`** | **`3`** | Distinct items required before `Proven` |
| `fsrs_weights` | Dev `fit_pooled` | **`DEFAULT_WEIGHTS`** | **`DEFAULT_WEIGHTS`** | Initial stability `w[2]` = `2.31d` vs `0.58d` |
| `calibrated_b` / format overrides | None | None | **None** | Zero synthetic item leakage; cold-start safe |

---

## 4. Benchmark Environment & Verification Status

### 4x Synthetic Suite Scale ([`coverage_summary.json`](simulated_learner_suite_4x/release/coverage_summary.json))
* **Knowledge Graph Region:** `4` L0 goals (`goal_ai_engineer`, `goal_gate_cs`, `goal_quant`, `goal_software_engineer`), `8` L1 courses (`CSX02`, `CSX03`, `CSX06`, `CSX07`, `CSX09`, `CSX11`, `CSX16`, `CSX19`), `58` L2 macro-topics, `160` prerequisite-closed L3 skills.
* **Question Bank:** `5,760` items (`2,880` practice + `2,880` disjoint holdout; difficulty `1..10`; formats `numeric`, `mcq`, `msq`).
* **Cohort & Telemetry:** `480` learners (`160` development / `320` evaluation) across `576` study cases (`192` development / `384` evaluation), spanning all `15` independent cognitive archetypes, `249,961` opportunities, `478,353` events, and shared weekly review cap (`REVIEW_CAP_PER_WEEK = 8`).
* **Held-out True Mastery Bar:** `TRUE_BAR = 0.80` (true unaided probability on a canonical medium `difficulty = 5.5` L3 item just before proof).

### Verification After Final Edits
* `DATABASE_URL=postgresql://funda:funda@127.0.0.1:5434/funda .venv/bin/python -m pytest experiments/prototype_2/tests/ experiments/prototype_2/simulated_learner_suite_4x/tests/test_suite_4x.py -q` → **`127 passed in 116.26s`** (`122` core/Postgres tests + `5` 4x suite tests including `validate_release`).

---

## 5. Complete Evaluation Metrics (`384` Evaluation Cases)

All metrics below come directly from [`benchmark_final_evaluation.json`](simulated_learner_suite_4x/release/benchmark_final_evaluation.json).

### 5.1 Checkpoint Assessment Accuracy & Status Breakdown

| Checkpoint | Metric | Pre-Tune Baseline | Cold-Start Tuned (`Config()`) | Dev-Tuned Improved (`cand_s72_balanced`) | Integration Base + Fixed Ladder |
| --- | --- | ---: | ---: | ---: | ---: |
| **Baseline** | Assigned / Attempted / Correct | `4,790` / `3,773` / `1,480` | `4,790` / `3,773` / `1,480` | `4,790` / `3,773` / `1,480` | `4,790` / `3,773` / `1,480` |
| | Accuracy (attempted) | `39.23%` (`0.3923`) | `39.23%` (`0.3923`) | `39.23%` (`0.3923`) | `39.23%` (`0.3923`) |
| | Correct per assigned | `30.90%` (`0.3090`) | `30.90%` (`0.3090`) | `30.90%` (`0.3090`) | `30.90%` (`0.3090`) |
| **Interim** | Assigned / Attempted / Correct | `6,418` / `6,083` / `3,723` | `6,418` / `6,085` / `3,726` | `6,418` / `6,086` / `3,781` | `6,418` / `6,092` / `3,838` |
| | Accuracy (attempted) | `61.20%` (`0.6120`) | `61.23%` (`0.6123`) | `62.13%` (`0.6213`) | **`63.00%`** (`0.6300`) |
| | Correct per assigned | `58.01%` (`0.5801`) | `58.06%` (`0.5806`) | `58.91%` (`0.5891`) | **`59.80%`** (`0.5980`) |
| | Unattempted (`never_opened` / `skipped` / `not_covered`) | `324` / `10` / `1` | `324` / `8` / `1` | `324` / `7` / `1` | `324` / `2` / `0` |
| **Final** | Assigned / Attempted / Correct | `7,999` / `7,909` / `4,951` | `7,999` / `7,907` / `4,997` | `7,999` / `7,907` / `5,012` | `7,999` / `7,905` / `4,871` |
| | Accuracy (attempted) | `62.60%` (`0.6260`) | `63.20%` (`0.6320`) | **`63.39%`** (`0.6339`) | `61.62%` (`0.6162`) |
| | Correct per assigned | `61.90%` (`0.6190`) | `62.47%` (`0.6247`) | **`62.66%`** (`0.6266`) | `60.90%` (`0.6090`) |
| | Unattempted (`never_opened` / `skipped`) | `90` / `0` | `90` / `2` | `90` / `2` | `90` / `4` |
| **Delayed** | Assigned / Attempted / Correct | `5,650` / `5,310` / `3,475` | `5,650` / `5,311` / `3,438` | `5,650` / `5,311` / `3,459` | `5,650` / `5,310` / `3,435` |
| | Accuracy (attempted) | **`65.44%`** (`0.6544`) | `64.73%` (`0.6473`) | `65.13%` (`0.6513`) | `64.69%` (`0.6469`) |
| | Correct per assigned | **`61.50%`** (`0.6150`) | `60.85%` (`0.6085`) | `61.22%` (`0.6122`) | `60.80%` (`0.6080`) |
| | Unattempted (`never_opened` / `skipped`) | `337` / `3` | `337` / `2` | `337` / `2` | `337` / `3` |

### 5.2 Paired Accuracy Deltas (`[95% Bootstrap CI]`, Learner-Clustered)

Positive delta indicates the first arm scored higher; **bold** indicates the 95% CI excludes `0`.

| Comparison | Checkpoint | `all_assigned` Delta `[95% CI]` (`n`) | `both_attempted` Delta `[95% CI]` (`n`) |
| --- | --- | --- | --- |
| **Cold-Start Tuned − Integration** | Baseline | `0.0000` `[0.0000, 0.0000]` (`4,790`) | `0.0000` `[0.0000, 0.0000]` (`3,773`) |
| | Interim | **`-0.0175`** `[-0.0303, -0.0046]` (`6,418`) | **`-0.0181`** `[-0.0310, -0.0058]` (`6,085`) |
| | Final | **`+0.0158`** `[+0.0043, +0.0272]` (`7,999`) | **`+0.0159`** `[+0.0051, +0.0271]` (`7,903`) |
| | Delayed | `+0.0005` `[-0.0117, +0.0108]` (`5,650`) | `+0.0008` `[-0.0117, +0.0128]` (`5,308`) |
| **Dev-Tuned Improved − Integration** | Baseline | `0.0000` `[0.0000, 0.0000]` (`4,790`) | `0.0000` `[0.0000, 0.0000]` (`3,773`) |
| | Interim | `-0.0089` `[-0.0207, +0.0037]` (`6,418`) | `-0.0090` `[-0.0218, +0.0035]` (`6,086`) |
| | Final | **`+0.0176`** `[+0.0056, +0.0289]` (`7,999`) | **`+0.0177`** `[+0.0047, +0.0293]` (`7,903`) |
| | Delayed | `+0.0042` `[-0.0090, +0.0165]` (`5,650`) | `+0.0043` `[-0.0095, +0.0172]` (`5,308`) |
| **Pre-Tune Baseline − Integration** | Interim | **`-0.0179`** `[-0.0299, -0.0050]` (`6,418`) | **`-0.0186`** `[-0.0317, -0.0051]` (`6,083`) |
| | Final | `+0.0100` `[-0.0018, +0.0221]` (`7,999`) | `+0.0100` `[-0.0021, +0.0213]` (`7,905`) |
| | Delayed | `+0.0071` `[-0.0049, +0.0179]` (`5,650`) | `+0.0075` `[-0.0045, +0.0195]` (`5,307`) |
| **Dev-Tuned Improved − Pre-Tune Baseline** | Interim | `+0.0090` `[-0.0043, +0.0207]` (`6,418`) | `+0.0092` `[-0.0033, +0.0220]` (`6,082`) |
| | Final | `+0.0076` `[-0.0048, +0.0196]` (`7,999`) | `+0.0077` `[-0.0050, +0.0192]` (`7,907`) |
| | Delayed | `-0.0028` `[-0.0141, +0.0082]` (`5,650`) | `-0.0030` `[-0.0158, +0.0088]` (`5,309`) |

### 5.3 Mastery Tracking Error, Probability Calibration & Proofs

| Metric | Pre-Tune Baseline | Cold-Start Tuned (`Config()`) | Dev-Tuned Improved (`cand_s72_balanced`) | Integration Base + Fixed Ladder |
| --- | ---: | ---: | ---: | ---: |
| **Interim Mastery MAE** (lower better) | `0.1667` | **`0.1474`** | `0.1541` | `0.2006` |
| **Final Mastery MAE** (lower better) | `0.1851` | `0.1418` | **`0.1311`** | `0.1844` |
| **Delayed Mastery MAE** (lower better) | `0.2188` | `0.1620` | **`0.1457`** | `0.1470` |
| **Held-out Log-Loss** (lower better) | `0.6418` | `0.5879` | **`0.5852`** | `null` |
| **Held-out Brier Score** (lower better) | `0.2003` | `0.1908` | **`0.1907`** | `null` |
| **First proofs** (`proofs.first`) | `10,067` | `8,210` | `5,367` | `13,525` |
| **Genuine proofs** (`proofs.genuine`) | `4,284` | `3,363` | `2,653` | `7,009` |
| **False proofs** (`proofs.false`) | `5,783` | `4,847` | `2,714` | `6,516` |
| **False proof rate** (`proofs.false_rate`) | `57.45%` | `59.04%` | `50.57%` | **`48.18%`** |
| **Interim `checkpoint_proof`** (`known` / `proven` / `genuine`) | `302` / `3,552` / `77` | `415` / `2,531` / `86` | `567` / `1,368` / `71` | `720` / `5,612` / `62` |
| **Final `checkpoint_proof`** (`known` / `proven` / `genuine`) | `184` / `9,135` / `109` | `236` / `7,263` / `137` | `391` / `4,702` / `114` | `372` / `13,265` / `48` |
| **Delayed `checkpoint_proof`** (`known` / `proven` / `genuine`) | `0` / `9,135` / `0` | `0` / `7,263` / `0` | `0` / `4,702` / `0` | `0` / `13,265` / `0` |

### 5.4 Question Load, Study Time & Cost per Genuine Skill

| Metric | Pre-Tune Baseline | Cold-Start Tuned (`Config()`) | Dev-Tuned Improved (`cand_s72_balanced`) | Integration Base + Fixed Ladder |
| --- | ---: | ---: | ---: | ---: |
| **Questions shown / case** (`presentations_per_case`) | `1,289.45` | `1,372.98` | `1,482.26` | `1,628.72` |
| **Submissions incl. retries / case** (`submissions_per_case`) | `1,798.52` | `1,905.66` | `2,027.48` | `2,081.48` |
| **Due review questions / case** (`due_presentations_per_case`) | `75.89` | `75.88` | `75.87` | **`46.52`** |
| **Study minutes / case** (`study_minutes_per_case`) | `1,135.21` | `1,204.97` | `1,241.05` | **`892.74`** |
| **Questions / genuine skill** (`presentations_per_genuine`) | `30.59` | `33.69` | `39.35` | `33.55` |
| **Attempts / genuine skill** (`attempts_per_genuine`) | `40.90` | `44.42` | `50.99` | `43.48` |
| **Study minutes / genuine skill** (`minutes_per_genuine`) | `22.42` | `24.38` | `27.73` | **`20.64`** |
| **Days / genuine skill** (`days_per_genuine`) | `33.50` | `34.28` | `37.45` | **`32.68`** |

---

## 6. Deployment Guidance & Next Engineering Opportunity

1. **Cold-start launch configuration:** The tuned `cand_s72_balanced` and updated `config.py` settings both require **zero synthetic item difficulties or synthetic FSRS weights**, relying solely on author-assigned question difficulty (`to_b`), stock `DEFAULT_WEIGHTS`, and clean inference/graduation rules. Wait for real student logs to unlock `prior_fit.py` (`>= 200` first answers), `calibrate.py`, and `tuner.py` (`>= 1000` reviews).
2. **Next high-leverage improvement for IRT + FSRS:** Integration spends less time (`893` min vs `1,241` min) primarily because `micro.bridge` mixes fast MCQs/MSQs while `Diagnostic._best_question` maximizes raw Fisher information without normalizing by expected question duration (`info / expected_time_s`), causing IRT + FSRS to select mostly slower open-ended (`numeric`) questions. Weighting question selection by **information per expected minute** would close the study-time gap while keeping IRT + FSRS's accuracy and tracking advantages.
