---
id: T234
type: task
owner: tech-1
status: done
stream: 4
links: [T126, T123, T196]
assigned_by: tech-pm
updated: 2026-12-04
---
# T234: Fix the 21 prerequisite links people judged not sensible

**Why:** The G-EDGE human check on bank v55 (T123 via T196) fails for two programmes: Economics 41 of 50 sensible and Mechanical 38 of 50, against a bar of 45. CSE (45) and AI & DS (49) pass. tech-pm and the product lead labelled every link together (joint labels, `wbs/2.30-label-review`, `evals/t123/v55/g_edge_labels.csv`).

**The 21 links judged not sensible** (from → needs first):

| Programme | From | Needs first | Note |
| --- | --- | --- | --- |
| Economics | `c_pass_by_reference` | `c_pass_by_value` |  |
| Economics | `circular_linked_list` | `singly_linked_list` |  |
| Economics | `three_phase_circuits` | `ac_power` |  |
| Economics | `prospect_value_function` | `risk_aversion_concave_utility` |  |
| Economics | `inertia_tensor_principal_axes` | `eigenvalues_eigenvectors` |  |
| Economics | `nonlinear_pricing_tariffs` | `monopoly_profit_maximisation` |  |
| Economics | `projections_vanishing_points` | `transforms_3d` |  |
| Economics | `singly_linked_list` | `c_struct_pointers` |  |
| Economics | `c_scope_lifetime` | `c_function_definition_call` |  |
| Mechanical | `exact_equations_integrating_factor` | `separable_linear_first_order` |  |
| Mechanical | `circular_queue` | `c_1d_arrays` |  |
| Mechanical | `quasi_static_rollover_rigid` | `equilibrium_equations` |  |
| Mechanical | `vapour_compression_cop` | `enthalpy_definition` |  |
| Mechanical | `bolted_joint_external_load` | `normal_shear_stress` |  |
| Mechanical | `c_struct_arrays_nesting` | `c_struct_basics` |  |
| Mechanical | `recursion_base_and_recursive_case` | `c_if_else` |  |
| Mechanical | `traction_limited_acceleration` | `dry_friction` |  |
| Mechanical | `persuasion_negotiation` | `advanced_vocabulary` |  |
| Mechanical | `fem_lmm_pm_incompressibility` | `fem_velocity_pressure_formulation` |  |
| Mechanical | `aliasing_anti_aliasing` | `sampling_rate_nyquist` |  |
| Mechanical | `cfd_governing_equations_boundary_conditions` | `differential_mass_momentum` |  |

**Do:**
1. For each link, drop it, reverse it or replace it in the programme graph (T126).
2. Several Economics links are CS or circuits skills reached through shared graphs. Check why they're in the Economics sample at all.
3. Cut the next bank release and rerun `LLM_FAKE=1 python -m evals.data_quality --release <new release> --out-dir evals/t123/<version>`. A fresh 50-link sample per programme then needs a person's review.

**Done when:**
- The 21 links are fixed in the graphs, and the next G-EDGE sample passes for Economics and Mechanical.

**Close-out 2026-12-04 (tech-1):** The 21 rejected links are absent from both rebuilt programme graphs. Bank v56 and its evidence are on `wbs/4.5-t234-eval-release` at `493f3d56`; the release is not yet on main. The joint review returned in T247 matches all 200 sampled rows and the pinned source SHA: Economics 50/50 and Mechanical 50/50 pass the 45/50 bar; CSE and AI & DS also score 50/50. Labels: `ops/handoffs/2026-12-04-tech-pm-t247-v56-g-edge-labels.csv`. DQ-11 passes; DQ-10, DQ-13 and DQ-14 fail and remain separate data-quality work. See D023 for the sampler decision.
