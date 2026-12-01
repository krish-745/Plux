# Founder numeric family

81 questions: 30 numeric and 51 multiple choice. All numbers and keys are generated locally with exact fractions; numeric answers request exact values with zero tolerance. The fixed seed shuffles MCQ choices. Difficulty is a template-level heuristic, not calibrated against student responses.

| Skill | Easy | Medium | Hard |
| --- | ---: | ---: | ---: |
| fnd_pre_post_money_valuation | 2 | 2 | 2 |
| fnd_cap_tables | 2 | 2 | 2 |
| fnd_term_sheets_dilution | 2 | 2 | 2 |
| fnd_term_sheets_safes | 2 | 2 | 2 |
| fnd_convertible_notes | 2 | 2 | 2 |
| fnd_term_sheets_vesting | 2 | 2 | 2 |
| fnd_top_down_sizing | 2 | 2 | 2 |
| fnd_sanity_checking_an_estimate | 2 | 3 | 2 |
| fnd_referral_loops | 2 | 3 | 2 |
| fnd_van_westendorp_survey | 2 | 2 | 2 |
| fnd_pricing_models_freemium_subscription_usage | 2 | 2 | 2 |
| fnd_fake_door_tests | 2 | 2 | 2 |
| fnd_north_star_metric | 2 | 2 | 2 |
| fnd_vanity_vs_actionable_metrics | 2 | 3 | 2 |

Cap-table items test both cap tables and dilution, so skill counts overlap. The remaining items test one skill each.

Formulas and assumptions:

- Post-money is pre-money plus investment; new investor ownership is investment divided by post-money. Share price is pre-money divided by existing shares.
- Issuance adds shares to the denominator. Pool top-ups are explicitly pre-money; amounts and round issuances are specified in shares.
- Conversion uses the lower stated cap or discounted price. Simple note interest is principal times annual rate times years; shares equal accrued balance divided by conversion price. Ownership uses the explicitly stated final share count.
- Vesting is zero before the 12-month cliff, then grant times completed months divided by 48.
- TAM is population times annual price; SAM and SOM multiply by the stated reachable and capture shares. Input sensitivity holds the other input constant.
- Referral coefficient is invitations times conversion; cycle populations use powers of that coefficient. A coefficient below one shrinks successive generations.
- Survey questions use the specified crossing points for the acceptable endpoints and optimal price point. Pricing sums the specified paid tiers or base and excess-usage charges. Fake-door CTR is clicks divided by impressions.
- Dashboard keys follow the stated outcome definition and numbers.

Left out: taxes, transaction fees, pro-rata rights, more complex conversion-cap definitions, compounding interest, and survey sampling uncertainty. These cases use the explicit simplified terms in each stem; difficulty labels have not been validated with learners.
