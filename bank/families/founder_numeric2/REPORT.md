# `founder_numeric2` Family Report

## Summary
- **Graph:** `founder`
- **Total items:** 228 (19 skills x 12 items each)
- **Format mix:** Mixed MCQ and numeric items per skill; 4 options per MCQ with rotating key slots A-D and named `distractor_reasons`.
- **Difficulty bands:** 76 easy (raw 4-7), 76 medium (raw 8-11), 76 hard (raw 12-16); 4 items per band per skill.

## Skills Included (19) and Formulas

| Skill ID | Count (E/M/H) | Formulas / Rules Used | Independent Verification |
| --- | --- | --- | --- |
| `fnd_kano_model` | 12 (4/4/4) | Kano 5x5 evaluation table (`M/O/A/I/R/Q`) and Better `(A+O)/(A+O+M+I)` / Worse `-(O+M)/(A+O+M+I)` | Table lookup vs rule classifier; `Fraction` vs float |
| `fnd_prioritising_moscow` | 12 (4/4/4) | MoSCoW capacity packing (`M > S > C`, excluding `W`) and 60-20-20 Must-have budget limit | Sorted greedy vs category-by-category pack |
| `fnd_willingness_to_pay` | 12 (4/4/4) | Van Westendorp OPP linear interpolation (`Too Cheap == Too Expensive`) and profit-maximizing price `(P-MC)*N` | `Fraction` t-interp vs slope-intercept; index vs key max |
| `fnd_forces_of_progress_push_pull_anxiety_habit` | 12 (4/4/4) | JTBD switch rule `(Push + Pull) - (Anxiety + Habit) > threshold` and min Anxiety reduction | Grouped forces vs linear sum / iterative search |
| `fnd_channel_selection` | 12 (4/4/4) | Multi-stage channel CAC `Spend / (Leads * r1 * r2)` and net contribution `LTV - CAC` | Stage count vs `CPL/(r1*r2)` |
| `fnd_jtbd_framework` | 12 (4/4/4) | Ulwick JTBD Opportunity Score `Importance + max(Importance - Satisfaction, 0)` on outcome tables | Max-gap formula vs piecewise check / index-max |
| `fnd_cold_outreach` | 12 (4/4/4) | Cold email funnel `Sent * (1 - bounce) * reply * book * close` and volume ceiling for `K` deals | `Fraction` funnel vs integer-pct / ceiling search |
| `fnd_traction_story` | 12 (4/4/4) | Compound MoM MRR growth, SaaS Quick Ratio `(New+Exp)/(Churn+Cont)`, and NRR | Power formula vs monthly loop; `Fraction` vs float |
| `fnd_market_segmentation` | 12 (4/4/4) | 4-gate segmentation viability (`Homogeneous`, `Accessible`, `TAM >= min`, `LTV/CAC >= 3x`) and qualifying gross profit | 4-gate filter vs De Morgan `Fraction` sum |
| `fnd_picking_a_segment_personas` | 12 (4/4/4) | Beachhead persona EV `Buyers * WinRate * Margin` with max sales-cycle constraint | Filtered max vs `Fraction` loop |
| `fnd_a_first_version_onboarding` | 12 (4/4/4) | 3-step onboarding activation product and friction-removal vs step-boost lift comparison | `Fraction` product vs float / gain comparison |
| `fnd_pain_vs_nice_to_have` | 12 (4/4/4) | Hair-on-fire pain gate (`Freq * Cost >= threshold AND EasyWorkaround=No`) and annual pain cost | 2-condition filter vs 12-month sum |
| `fnd_competing_alternatives` | 12 (4/4/4) | Coverage-gated minimum TCO (`12-mo cost + switching cost`) and net first-year savings vs manual spreadsheet | `TCO_old - TCO_new` vs `delta_mo*12 - switch` |
| `fnd_scoping_an_mvp` | 12 (4/4/4) | Lean MVP rule: include only `TestsHypothesis=Yes AND ManualWorkaround=No`; cut non-core or concierge-replaceable | 2-condition filter vs De Morgan cut sum |
| `fnd_prioritising_roadmaps` | 12 (4/4/4) | WSJF (`Cost of Delay / Duration`) sequencing to minimize total delay cost | WSJF sort vs all `n!` permutations |
| `fnd_riskiest_assumption` | 12 (4/4/4) | Expected net savings of testing `P(false)*Loss - Cost` and risk score `Impact * (1 - Confidence)` | Expected loss vs decision tree |
| `fnd_assumption_mapping` | 12 (4/4/4) | 2x2 Assumption Map `'Test Now'` rule (`Importance >= 4 AND Evidence <= 2`) count and test days | Conjunction filter vs De Morgan filter |
| `fnd_early_adopters` | 12 (4/4/4) | Early-adopter scorecard (`AcutePain`, `ActiveWorkaround`, `AcceptsBeta`, `BudgetAuthority`) and qualifying seat sum | 4-signal rule vs De Morgan seat sum |
| `fnd_content_and_seo` | 12 (4/4/4) | Amortized SEO CAC `Cost / (Vol * CTR * signup * paid * months)` and break-even vs paid CAC | Total customer division vs monthly cost/cust |

## Skills Skipped from List B (23) and Reasons
All skipped skills are qualitative, narrative, judgement-based, or lack a concept-specific computable rule on stem data:
- `fnd_a_first_version_iterating`: Removed — iterating on v1 is qualitative hypothesis/learning loop craft; compounding percentage lifts is generic arithmetic rather than v1 iteration.
- `fnd_shipping_fast`: Removed — shipping fast is about scope and cycle-time discipline; multiplying weeks saved by weekly revenue is generic arithmetic.
- `fnd_problem_solution_fit`: Removed — the Sean Ellis 40% "Very disappointed" test measures product-market fit, not problem-solution fit; PSF itself is qualitative discovery.
- `fnd_follow_ups`: Removed — follow-up cadence and persistence are qualitative sales craft; `1 - prod(1 - r_i)` is generic probability.
- `fnd_clickable_mockups_figma`, `fnd_no_code_tools`, `fnd_paper_prototypes`: Tooling and prototyping fidelity craft (qualitative/tool recall).
- `fnd_collecting_feedback`, `fnd_open_ended_questions`, `fnd_recruiting_interviewees`, `fnd_the_mom_test`, `fnd_synthesis_and_affinity_mapping`: Qualitative user-research and interview methodology.
- `fnd_common_investor_questions`, `fnd_handling_q_and_a`, `fnd_pitch_deck_structure`, `fnd_pitching_storytelling`, `fnd_pitching_to_a_panel`, `fnd_problem_solution_traction_slides`: Pitching narrative, slide structure, and live Q&A judgement.
- `fnd_saying_no`: Qualitative strategic judgement without a numeric decision formula.
- `fnd_doing_things_that_don_t_scale`, `fnd_getting_users_communities`: Qualitative early-traction tactics and community building.
- `fnd_job_statements`: Qualitative framing syntax (quantitative JTBD opportunity scoring is covered in `fnd_jtbd_framework`, and switching forces in `fnd_forces_of_progress_push_pull_anxiety_habit`).
- `fnd_mvp_types_landing_page_concierge_wizard_of_oz`: MVP pattern classification/recall without computable stem data.

## Dropped at tech-1 review (2026-12-01)

Questions whose stem makes up its own pass/fail rule, so the answer needs no knowledge of the concept.

Skills: fnd_market_segmentation, fnd_early_adopters, fnd_scoping_an_mvp, fnd_pain_vs_nice_to_have, fnd_competing_alternatives. Counts above that include them are superseded.
