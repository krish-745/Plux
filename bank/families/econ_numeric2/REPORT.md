# econ_numeric2

Seed 0 produces 144 items: 96 numeric and 48 MCQ. Counts include each tagged skill, so shared items count for both.

| Skill | Easy | Medium | Hard |
|---|---:|---:|---:|
| externalities_inefficiency | 3 | 3 | 3 |
| garch_model | 3 | 3 | 3 |
| simple_regression_ols | 3 | 3 | 3 |
| chi_square_distribution | 3 | 3 | 3 |
| fixed_effects_within | 3 | 3 | 3 |
| simplex_method | 3 | 3 | 3 |
| subgame_perfect_equilibrium | 3 | 3 | 3 |
| bayesian_nash_equilibrium | 3 | 3 | 3 |
| vcg_mechanism | 3 | 3 | 3 |
| gini_inequality_measure | 3 | 3 | 3 |
| gdp_three_approaches | 3 | 3 | 3 |
| government_budget_constraint | 3 | 3 | 3 |
| aggregate_demand_curve | 3 | 3 | 3 |
| foreign_exchange_demand_supply | 3 | 3 | 3 |
| production_function | 3 | 3 | 4 |
| diminishing_marginal_product | 3 | 4 | 5 |

Formulas and methods: marginal benefit equals private or social marginal cost; externality loss is a triangle. GARCH uses its variance recursion and stationary variance. OLS uses centered sums; variance tests use squared deviations. Fixed effects use within deviations and dummy-variable normal equations. Simplex uses the most negative objective coefficient and minimum ratio. Games use backward induction or type-contingent best responses. VCG uses the Clarke pivot externality. Gini uses trapezoidal Lorenz-curve area. GDP sums expenditures, incomes or value added. Debt ratios use next-period GDP and the primary balance. Keynesian output solves the spending identity; currency equilibrium equates demand and supply. Production items use derivatives and differences in total output.

The test suite independently re-solves 27 published questions in externalities, GARCH and OLS, verifies every item and the per-skill spread, and reruns the writer to check identical bytes. The generator also checks its computed answers against a second calculation. No requested skill is omitted.
