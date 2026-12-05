# v2-final question coverage audit

Source: `origin/v2-final` @ 553592ef, `seed_data/kg/*` (7 graphs). Date: 2026-12-06.

**Definitions**
- **L1** = course, **L2** = topic, **L3** = skill (micro-skill).
- **Any** = at least one question tests the node (checked or not). **Checked** = at least one *checked* question tests it.
- A **checked question** has a row in `kg_answer_grading` with `checked_by` set (key re-computed or independently verified by code). **Unchecked** = no such row: past papers, derived, assignment and tutorial questions, whose answers no person or check has verified. The 145 "stem" lead-in rows are not counted as questions.
- Every question is linked to an L3 skill, so L1 and L2 are covered when any skill under them is. Courses with no topics linked count as uncovered.
- Programme rows overlap (a core course is counted under every programme that takes it). The `common` graph holds first-year and IDE/HSS pool courses.
- Course types in the data are Core, DE, IDE and External. HSS electives sit under DE (econ) and IDE (common).
- Counts differ by 1 from the earlier chat tables for cs/me L2 because those rolled up skill-to-topic links through topic parents; these count topics under the course scope only.

## 1. Question totals
| Source | Questions | Checked (auto key-verified) | Unchecked | Linked to a skill | Has answer key |
|---|---|---|---|---|---|
| generated | 10981 | 10981 | 0 | 10981 | 10981 |
| pyq | 3268 | 0 | 3268 | 3268 | 1801 |
| derived | 1635 | 0 | 1635 | 1635 | 1635 |
| assignment | 756 | 0 | 756 | 756 | 273 |
| tutorial | 507 | 0 | 507 | 507 | 161 |
| **All** | **17147** | **10981 (64.0%)** | **6166 (36.0%)** | **17147 (100.0%)** | **14851** |

| Graph | Questions | Checked | Unchecked | Linked to a skill |
|---|---|---|---|---|
| cs | 10020 | 8274 (82.6%) | 1746 | 10020 (100.0%) |
| me | 1477 | 395 (26.7%) | 1082 | 1477 (100.0%) |
| econ | 1136 | 261 (23.0%) | 875 | 1136 (100.0%) |
| common | 3131 | 668 (21.3%) | 2463 | 3131 (100.0%) |
| design | 620 | 620 (100.0%) | 0 | 620 (100.0%) |
| founder | 542 | 542 (100.0%) | 0 | 542 (100.0%) |
| upsc | 221 | 221 (100.0%) | 0 | 221 (100.0%) |

Formats: numeric 9293, mcq 4932, short 1724, long 766, proof 241, code 147, msq 44

## 2. Node coverage, EVERYTHING included (core, DE, IDE, HSS, external)

### By knowledge graph
| Scope | L1 any | L1 checked | L2 any | L2 checked | L3 any | L3 checked | Qs on skills | of which checked |
|---|---|---|---|---|---|---|---|---|
| cs | 52/318 (16.4%) | 50/318 (15.7%) | 392/473 (82.9%) | 364/473 (77.0%) | 1220/1820 (67.0%) | 1072/1820 (58.9%) | 8819 | 7294 |
| me | 29/47 (61.7%) | 20/47 (42.6%) | 138/270 (51.1%) | 58/270 (21.5%) | 303/1019 (29.7%) | 71/1019 (7.0%) | 1463 | 395 |
| econ | 26/52 (50.0%) | 20/52 (38.5%) | 118/284 (41.5%) | 40/284 (14.1%) | 226/1091 (20.7%) | 29/1091 (2.7%) | 1051 | 261 |
| common | 14/87 (16.1%) | 12/87 (13.8%) | 92/98 (93.9%) | 61/98 (62.2%) | 342/412 (83.0%) | 208/412 (50.5%) | 4565 | 1658 |
| design | 0/25 (0.0%) | 0/25 (0.0%) | 17/17 (100.0%) | 17/17 (100.0%) | 79/83 (95.2%) | 79/83 (95.2%) | 620 | 620 |
| founder | 0/37 (0.0%) | 0/37 (0.0%) | 15/15 (100.0%) | 15/15 (100.0%) | 69/72 (95.8%) | 69/72 (95.8%) | 542 | 542 |
| upsc | 0/26 (0.0%) | 0/26 (0.0%) | 25/28 (89.3%) | 25/28 (89.3%) | 74/80 (92.5%) | 74/80 (92.5%) | 221 | 221 |
| **ALL** | 124/592 (20.9%) | 109/592 (18.4%) | 816/1185 (68.9%) | 606/1185 (51.1%) | 2313/4577 (50.5%) | 1602/4577 (35.0%) | 17147 | 10981 |

### By programme (all course types the programme takes)
| Scope | L1 any | L1 checked | L2 any | L2 checked | L3 any | L3 checked | Qs on skills | of which checked |
|---|---|---|---|---|---|---|---|---|
| aids | 55/126 (43.7%) | 52/126 (41.3%) | 286/358 (79.9%) | 233/358 (65.1%) | 945/1512 (62.5%) | 680/1512 (45.0%) | 9169 | 4934 |
| cse | 58/129 (45.0%) | 55/129 (42.6%) | 304/381 (79.8%) | 254/381 (66.7%) | 1008/1583 (63.7%) | 761/1583 (48.1%) | 9649 | 5481 |
| econ | 42/108 (38.9%) | 36/108 (33.3%) | 221/382 (57.9%) | 118/382 (30.9%) | 568/1503 (37.8%) | 237/1503 (15.8%) | 5566 | 1919 |
| me | 44/111 (39.6%) | 34/111 (30.6%) | 237/368 (64.4%) | 127/368 (34.5%) | 645/1431 (45.1%) | 279/1431 (19.5%) | 6018 | 2053 |

Course types: External 375, Core 78, DE 73, IDE 66

### By course type
| Scope | L1 any | L1 checked | L2 any | L2 checked | L3 any | L3 checked | Qs on skills | of which checked |
|---|---|---|---|---|---|---|---|---|
| Core | 63/78 (80.8%) | 56/78 (71.8%) | 419/539 (77.7%) | 259/539 (48.1%) | 1313/2227 (59.0%) | 686/2227 (30.8%) | 10871 | 4996 |
| DE | 58/73 (79.5%) | 50/73 (68.5%) | 178/422 (42.2%) | 133/422 (31.5%) | 364/1743 (20.9%) | 253/1743 (14.5%) | 2446 | 1760 |
| IDE | 3/66 (4.5%) | 3/66 (4.5%) | 16/18 (88.9%) | 11/18 (61.1%) | 53/83 (63.9%) | 36/83 (43.4%) | 727 | 374 |
| External | 0/375 (0.0%) | 0/375 (0.0%) | 0/0 (–) | 0/0 (–) | 0/0 (–) | 0/0 (–) | 0 | 0 |

## 3. Node coverage, CORE courses only

### By knowledge graph
| Scope | L1 any | L1 checked | L2 any | L2 checked | L3 any | L3 checked | Qs on skills | of which checked |
|---|---|---|---|---|---|---|---|---|
| cs | 20/24 (83.3%) | 20/24 (83.3%) | 136/151 (90.1%) | 124/151 (82.1%) | 540/675 (80.0%) | 444/675 (65.8%) | 5065 | 3249 |
| me | 17/21 (81.0%) | 15/21 (71.4%) | 123/163 (75.5%) | 56/163 (34.4%) | 323/659 (49.0%) | 80/659 (12.1%) | 1788 | 464 |
| econ | 15/21 (71.4%) | 12/21 (57.1%) | 91/152 (59.9%) | 36/152 (23.7%) | 233/639 (36.5%) | 47/639 (7.4%) | 1562 | 508 |
| common | 11/12 (91.7%) | 9/12 (75.0%) | 76/80 (95.0%) | 50/80 (62.5%) | 301/341 (88.3%) | 184/341 (54.0%) | 4224 | 1456 |
| **ALL core** | 63/78 (80.8%) | 56/78 (71.8%) | 419/539 (77.7%) | 259/539 (48.1%) | 1313/2227 (59.0%) | 686/2227 (30.8%) | 10871 | 4996 |

### By programme (core only)
| Scope | L1 any | L1 checked | L2 any | L2 checked | L3 any | L3 checked | Qs on skills | of which checked |
|---|---|---|---|---|---|---|---|---|
| aids | 28/33 (84.8%) | 26/33 (78.8%) | 191/206 (92.7%) | 153/206 (74.3%) | 745/897 (83.1%) | 534/897 (59.5%) | 8036 | 3953 |
| cse | 28/33 (84.8%) | 26/33 (78.8%) | 189/206 (91.7%) | 155/206 (75.2%) | 767/908 (84.5%) | 574/908 (63.2%) | 8274 | 4257 |
| econ | 26/33 (78.8%) | 21/33 (63.6%) | 167/232 (72.0%) | 86/232 (37.1%) | 513/957 (53.6%) | 212/957 (22.2%) | 5213 | 1714 |
| me | 28/33 (84.8%) | 24/33 (72.7%) | 199/243 (81.9%) | 106/243 (43.6%) | 603/978 (61.7%) | 254/978 (26.0%) | 5668 | 1842 |

## 4. Comparison: everything vs core only (L3 skills, any question)

| Programme | All: L3 | Core: L3 | All: L2 | Core: L2 | All: L1 | Core: L1 |
|---|---|---|---|---|---|---|
| aids | 945/1512 (62.5%) | 745/897 (83.1%) | 286/358 (79.9%) | 191/206 (92.7%) | 55/126 (43.7%) | 28/33 (84.8%) |
| cse | 1008/1583 (63.7%) | 767/908 (84.5%) | 304/381 (79.8%) | 189/206 (91.7%) | 58/129 (45.0%) | 28/33 (84.8%) |
| econ | 568/1503 (37.8%) | 513/957 (53.6%) | 221/382 (57.9%) | 167/232 (72.0%) | 42/108 (38.9%) | 26/33 (78.8%) |
| me | 645/1431 (45.1%) | 603/978 (61.7%) | 237/368 (64.4%) | 199/243 (81.9%) | 44/111 (39.6%) | 28/33 (84.8%) |

## 5. Distribution of questions per L1 (core course), n=78


L1 core courses by number of questions (any) (n=78; median 104.5, mean 173, max 1133)
| Questions | Courses | % |
|---|---|---|
| 0 | 15 | 19.2% |
| 1-9 | 1 | 1.3% |
| 10-49 | 11 | 14.1% |
| 50-99 | 11 | 14.1% |
| 100-199 | 19 | 24.4% |
| 200-499 | 15 | 19.2% |
| 500+ | 6 | 7.7% |

L1 core courses by number of CHECKED questions (n=78; median 27.0, mean 76, max 495)
| Questions | Courses | % |
|---|---|---|
| 0 | 22 | 28.2% |
| 1-9 | 4 | 5.1% |
| 10-49 | 29 | 37.2% |
| 50-99 | 7 | 9.0% |
| 100-199 | 4 | 5.1% |
| 200-499 | 12 | 15.4% |
| 500+ | 0 | 0.0% |

| Skills in course | Courses |
|---|---|
| 0-0 | 11 |
| 1-9 | 0 |
| 10-24 | 13 |
| 25-49 | 51 |
| 50-99 | 3 |
| 100-999 | 0 |

| Course | Graph | Topics | Skills | Skills w/ Q | Qs | Checked |
|---|---|---|---|---|---|---|
| CSX64 Capstone Project | cs | 0 | 0 | 0 | 0 | 0 |
| CSX65 Summer Internship / Summer Proje | cs | 0 | 0 | 0 | 0 | 0 |
| CSX66 Project - I | cs | 0 | 0 | 0 | 0 | 0 |
| CSX67 Project - II | cs | 0 | 0 | 0 | 0 | 0 |
| MEX35 Technical Writing and Presentati | me | 5 | 20 | 0 | 0 | 0 |
| MEX59 Summer Internship | me | 0 | 0 | 0 | 0 | 0 |
| MEX60 Project - I | me | 0 | 0 | 0 | 0 | 0 |
| MEX61 Project - II | me | 0 | 0 | 0 | 0 | 0 |
| HSX46 International Trade and Investme | econ | 5 | 34 | 0 | 0 | 0 |
| HSX50 Critical Economic Reading and Se | econ | 8 | 37 | 0 | 0 | 0 |
| HSX52 Health Economics | econ | 8 | 30 | 0 | 0 | 0 |
| HSX65 Summer Internship | econ | 0 | 0 | 0 | 0 | 0 |
| HSX66 Project - I | econ | 0 | 0 | 0 | 0 | 0 |
| HSX78 Project - II | econ | 0 | 0 | 0 | 0 | 0 |
| IKX01 Indian Knowledge System (IKS) | common | 0 | 0 | 0 | 0 | 0 |
| CSX27 Internet of Things | cs | 5 | 24 | 1 | 3 | 3 |
| HSX49 Environmental Economics | econ | 7 | 29 | 2 | 12 | 9 |
| HSX44 Econometrics - II | econ | 6 | 32 | 2 | 14 | 9 |
| CSX14 IT Workshop | cs | 6 | 20 | 2 | 15 | 15 |
| HSX47 Debates in Indian Economy | econ | 7 | 35 | 3 | 20 | 0 |
| MEX25 Engineering Software Laboratory | me | 4 | 20 | 8 | 21 | 0 |
| HSX51 Indian Financial System | econ | 8 | 40 | 4 | 22 | 0 |
| HSX48 Categorical Data Analysis | econ | 6 | 29 | 2 | 23 | 18 |
| CSX25 Cyber Security | cs | 5 | 23 | 5 | 28 | 28 |
| MEX14 Engineering Materials | me | 10 | 42 | 10 | 32 | 23 |
| CSX28 Computer Vision | cs | 4 | 19 | 5 | 36 | 25 |
| HSX38 History of Economic Thought | econ | 9 | 33 | 19 | 36 | 0 |
| MEX12 Thermodynamics | me | 8 | 40 | 7 | 58 | 45 |
| MEX03 Mechanical Fabrication | common | 4 | 17 | 15 | 59 | 0 |
| MEX18 Heat and Mass Transfer | me | 7 | 41 | 13 | 60 | 42 |
| MEX26 Numerical Methods for Engineers | me | 8 | 30 | 20 | 61 | 18 |
| CSX23 Natural Language Processing | cs | 7 | 30 | 16 | 62 | 33 |
| HSX37 Multivariate Analysis and Introd | econ | 8 | 30 | 14 | 63 | 18 |
| HSX43 Econometrics -I | econ | 10 | 41 | 15 | 75 | 27 |
| MEX20 Mechanical Measurements and Inst | me | 12 | 41 | 13 | 86 | 27 |
| CSX10 Optimization Techniques | cs | 5 | 25 | 18 | 88 | 67 |
| HSX01 English for Professionals | common | 4 | 24 | 14 | 89 | 33 |
| CHX02 Chemistry | common | 4 | 23 | 15 | 98 | 0 |
| HSX40 Growth and Development | econ | 11 | 44 | 32 | 103 | 9 |
| MEX24 Manufacturing Technology - I | me | 12 | 42 | 23 | 106 | 24 |
| CSX13 Artificial Intelligence | cs | 6 | 27 | 19 | 112 | 92 |
| CSX15 Data Analytics and Visualization | cs | 7 | 23 | 17 | 114 | 45 |
| MEX17 Kinematics and Dynamics of Machi | me | 9 | 41 | 26 | 114 | 0 |
| HSX35 Mathematical Statistics | econ | 11 | 42 | 25 | 116 | 27 |
| CSX08 Artificial Intelligence Concepts | cs | 4 | 25 | 21 | 120 | 66 |
| MEX31 Applied Thermodynamics and Turbo | me | 9 | 41 | 23 | 127 | 36 |
| HSX42 Macroeconomic Theory | econ | 7 | 37 | 28 | 128 | 27 |
| HSX45 Mathematical Economics | econ | 9 | 41 | 13 | 133 | 84 |
| MEX13 Fluid Mechanics | me | 11 | 41 | 27 | 135 | 36 |
| MEX23 Design of Machine Elements | me | 12 | 41 | 30 | 136 | 15 |
| MEX05 Dynamics | me | 7 | 41 | 15 | 139 | 54 |
| MEX34 Industrial Engineering and Opera | me | 12 | 41 | 19 | 142 | 18 |
| MEX19 Mechanics of Solids | me | 11 | 41 | 24 | 146 | 42 |
| CSX21 Machine Learning | cs | 5 | 29 | 23 | 166 | 132 |
| PHX01 Physics | common | 8 | 31 | 28 | 183 | 21 |
| MEX32 System Dynamics and Control | me | 8 | 42 | 33 | 197 | 42 |
| MEX33 Manufacturing Technology - II | me | 9 | 42 | 22 | 198 | 27 |
| CSX16 Computer Architecture | cs | 6 | 24 | 24 | 213 | 203 |
| CSX26 Deep Learning | cs | 8 | 39 | 33 | 216 | 137 |
| CEX01 Engineering Graphics | common | 6 | 17 | 11 | 218 | 29 |
| MEX22 Data Analytics and Machine Learn | me | 9 | 30 | 24 | 231 | 48 |
| CSX22 Compiler | cs | 7 | 34 | 34 | 245 | 244 |
| HSX41 Microeconomic Theory | econ | 10 | 45 | 36 | 289 | 63 |
| CSX12 Database and Warehousing | cs | 10 | 44 | 33 | 294 | 216 |
| HSX36 Fundamentals of Economics | econ | 10 | 42 | 37 | 307 | 90 |
| CSX19 Operating System | cs | 9 | 43 | 43 | 395 | 339 |
| EEX02 Electrical Sciences | common | 8 | 38 | 33 | 397 | 43 |
| CSX20 Computer Network | cs | 10 | 43 | 43 | 399 | 315 |
| CSX11 Formal Language and Automata The | cs | 6 | 41 | 41 | 430 | 297 |
| MAX01 Calculus and Linear Algebra | common | 7 | 35 | 35 | 439 | 317 |
| CSX02 Foundations of Programming | common | 13 | 47 | 47 | 458 | 285 |
| HSX39 Probability and Stochastic Proce | econ | 12 | 42 | 21 | 483 | 193 |
| MAX02 Probability Theory and Ordinary  | common | 7 | 29 | 25 | 590 | 259 |
| CSX07 Digital Logic and Computer Organ | cs | 12 | 54 | 54 | 671 | 174 |
| CSX09 Discrete Mathematics | cs | 11 | 46 | 46 | 703 | 495 |
| MEX04 Engineering Mechanics | common | 4 | 21 | 19 | 815 | 42 |
| CSX03 Data Structure | common | 15 | 59 | 59 | 895 | 427 |
| CSX06 Algorithm | cs | 20 | 94 | 94 | 1133 | 481 |
