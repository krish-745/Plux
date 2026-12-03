# G-EDGE report

50 random direct `requires` edges per programme (seed 231); the bar is 45 sensible (PRD v2 03e §4, R-230).

| Programme | Checked | Sensible | Wrong | Status |
| --- | --- | --- | --- | --- |
| cse | 50 | 48 | 2 | pass |
| aids | 50 | 49 | 1 | pass |
| me | 50 | 48 | 2 | pass |
| econ | 50 | 48 | 2 | pass |

Round 1 (seed 230, 2026-12-01): cse 49, aids 43 (fail), me 50, econ 49 sensible of 50. Its 9 wrong edges were
removed from the course files (lambda calculus, two writing skills, PCA's duplicate, NP-hard's TSP example,
two functional-programming links, DeepWalk's matrix factorisation, classifier metrics' logistic regression).
Round 2 is a fresh sample, so fixing round 1's finds cannot pass the gate by itself.
Verdicts are a first pass by tech-1's agent session; tech-1 confirms them. Round 2's wrong edges below stay in the
graph until then (removing them changes the sample).

## Wrong edges

- cse: `nfv` (Network function virtualisation) requires `sdn` (Software-defined networking: control and data plane separation): NFV does not need SDN; related topics, not a prerequisite
- cse: `project_reports` (Writing project reports) requires `summarisation_precis` (Summarisation and précis writing): project reports do not need precis writing first; course order, not a prerequisite
- aids: `oltp_vs_olap` (Data warehouse vs. operational database: OLTP vs. OLAP) requires `db_architecture` (Three-schema architecture and data independence): the OLTP vs OLAP distinction does not need the three-schema architecture
- me: `process_selection_assembly` (Choosing subtractive or additive processes and assembling parts) requires `weld_joint_types` (Butt, lap and corner joints in low-carbon steel): choosing subtractive or additive processes does not need welded joint types
- me: `ds_dbscan` (DBSCAN) requires `ds_kmeans` (k-means): DBSCAN is taught without k-means; separate clustering methods
- econ: `scanline_vsd` (Scan-line visible-surface detection) requires `back_face_culling` (Back-face removal): scan-line visible-surface detection does not need back-face removal
- econ: `investment_present_value` (The investment decision: present value of returns against cost) requires `is_curve_goods_market` (IS curve: equilibrium in the goods market): backwards: the IS curve builds on the investment decision, not the reverse
