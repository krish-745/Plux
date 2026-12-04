# quant_units2: code-keyed questions

Items: 144 (12 skills x 12).

| Skill | Easy | Medium | Hard | Total |
|---|---:|---:|---:|---:|
| `centrality_measures` | 4 | 4 | 4 | 12 |
| `cascades_threshold_models` | 4 | 4 | 4 | 12 |
| `degree_correlations` | 4 | 4 | 4 | 12 |
| `degree_distributions` | 4 | 4 | 4 | 12 |
| `graph_eigenvalues` | 4 | 4 | 4 | 12 |
| `graph_laplacian` | 4 | 4 | 4 | 12 |
| `incidence_matrix` | 4 | 4 | 4 | 12 |
| `lagrangian_duality` | 4 | 4 | 4 | 12 |
| `laplacian_properties` | 4 | 4 | 4 | 12 |
| `minimax` | 4 | 4 | 4 | 12 |
| `nonconvex_optimization` | 4 | 4 | 4 | 12 |
| `groups` | 4 | 4 | 4 | 12 |

## Computations and question shapes

- `centrality_measures`: normalized closeness from cycle distances; alternate shape sums the distances.
- `cascades_threshold_models`: simultaneous threshold updates; alternate shape encodes newly active nodes as a bitmask.
- `degree_correlations`: mean opposite-endpoint degree conditional on degree class; alternate shape counts equal-degree edges.
- `degree_distributions`: infer a power-law exponent from counts at k=1,2; alternate shape predicts N(3).
- `graph_eigenvalues`: largest eigenvalue of K_n adjacency; alternate shape finds its repeated eigenvalue.
- `graph_laplacian`: algebraic connectivity of K_n; alternate shape finds the multiplicity of the nonzero eigenvalue.
- `incidence_matrix`: count signed nonzero incidence entries; alternate shape uses rank n minus connected components.
- `lagrangian_duality`: solve the LP dual objective; alternate shape identifies the dual-optimal endpoint.
- `laplacian_properties`: trace from degree sum; alternate shape uses nullity to count connected components.
- `minimax`: pure-strategy maximin from row minima; alternate shape computes pure-strategy minimax from column maxima.
- `nonconvex_optimization`: differentiate a quartic and find the smallest global minimizer; alternate shape compares stationary-point objective values.
- `groups`: order of a generated subgroup in Z_n; alternate shape computes its index using Lagrange theorem.

## Difficulty by band

Cycle sizes, complete-graph sizes, and LP inputs grow by band. The degree-correlation graphs grow from 4 to 7 to 10 nodes. Power-law exponents range from 1-2, 1-3, and 1-4 respectively.

## Reviewer changes

- Rewrote `degree_distributions` to infer and apply a power-law degree distribution.
- Rewrote `nonconvex_optimization` as continuous quartic optimization using stationary points and global value comparison.
- Removed `x_cost_optimization`: the KG leaf is only named "Cost optimization"; EOQ is too narrow to claim as a representative question for that leaf.

## Skills skipped

`x_cost_optimization` was removed for the reason above. No other assigned skill was skipped. Other entries in the task list were outside this 36-skill batch; they were not classified as recall-only or opinion-only.
