# ME graph coverage (B.Tech in Mechanical Engineering)

Generated 2026-11-18 from kg/me/me/out/coverage.json and graph.json. Rebuild those with `build.py --graph me`, then regenerate this file.

## Summary

- 111 courses (33 core, 78 electives), 1431 leaf skills.
- 3444 questions and 3285 notes linked to the programme's courses.
- 863 skills (60%) have no question; 811 (57%) have no note.
- 163 questions name a topic no skill covers (`unmatched_questions` in coverage.json).
- 0 untaught prerequisites (gaps.json).
- Semester 4 (MEX17 to MEX20) and Fluid Mechanics (MEX13) gained questions and notes on 2026-11-17 from the semester-4 Drive export.
- Lab manuals and lab reports were added as notes on 2026-11-18: 323 notes from 102 lab documents (document kind `lab`), linked to skills like other notes. Students' cover-page names and roll numbers are removed before tagging.

## Gaps

### Core courses with no material (8)

Syllabus-only trees: skills exist, nothing to practise or read. More scraping would fill them.

| Course | Name | Sem | Type | Questions | Notes | Skills | Skills with no question | Skills with no note |
|---|---|---|---|---|---|---|---|---|
| IKX01 | Indian Knowledge System (IKS) | 2 | Core | 0 | 0 | 0 | 0 | 0 |
| MEX05 | Dynamics | 3 | Core | 0 | 0 | 32 | 30 | 22 |
| MEX12 | Thermodynamics | 3 | Core | 0 | 0 | 40 | 37 | 18 |
| MEX14 | Engineering Materials | 3 | Core | 0 | 0 | 42 | 40 | 35 |
| MEX35 | Technical Writing and Presentations | 6 | Core | 0 | 0 | 20 | 20 | 20 |
| MEX59 | Summer Internship | 7 | Core | 0 | 0 | 0 | 0 | 0 |
| MEX60 | Project - I | 7 | Core | 0 | 0 | 0 | 0 | 0 |
| MEX61 | Project - II | 8 | Core | 0 | 0 | 0 | 0 | 0 |

### Core courses with questions or notes, not both (2)

| Course | Name | Sem | Type | Questions | Notes | Skills | Skills with no question | Skills with no note |
|---|---|---|---|---|---|---|---|---|
| MEX03 | Mechanical Fabrication | 2 | Core | 55 | 0 | 17 | 2 | 9 |
| MEX24 | Manufacturing Technology - I | 5 | Core | 82 | 0 | 40 | 20 | 40 |

### Electives with no material (75 of 78)

HSX03 Literature: Voices and Culture, HSX04 Diasporic Literature from South Asia, HSX05 Soft Skills, HSX06 Feminist Writing in India, HSX07 Language Human Mind and Indian Society, HSX08 Introductory Sociology, HSX09 Introduction to Demography, HSX10 Fundamentals of Management, HSX11 Data Science, HSX12 Introductory Microeconomics, HSX13 International Economics, CBX01 Environmental Science and Engineering, CEX04 Construction Technology and Management, CHX03 Green Science and Technology, EEX04 Introduction to Electric Vehicle Technology, HSX14 Science, Technology and Society, HSX15 Healthcare Management, HSX16 Entrepreneurship, HSX17 Operations Management, HSX18 People Management, MAX04 Introduction to Numerical Methods, MAX05 Complex Analysis, MMX01 Structure and Properties of Materials, PHX03 Fundamentals of Electromagnetism, PHX04 Waves and Particles, PHX05 Fuel Cell Fundamentals, CBX02 Introduction to Sustainable Engineering, CEX05 Green Building, CHX04 Synthesis of Industrially Important Inorganic Molecules, ECX01 Introduction to Communication System, HSX19 Gender and Women's Studies: An Introduction, HSX20 Fundamentals of Speech Acoustics, HSX21 Globalization and Social Change, HSX22 Innovation and Entrepreneurship, HSX23 Financial Economics, HSX24 Development Economics, MAX06 An Introduction to Computational Commutative Algebra, MAX07 Partial Differential Equations, MMX02 Microscopy and X-ray Diffraction, PHX06 Energy Materials Processing, PHX07 Mechanics in Physics, CBX03 Bioprocess Engineering, CEX06 Smart Transportation, CEX07 Industrial Pollution and Control, CHX05 Analytical Chemistry, CSX47 Data Analysis and Visualization, ECX02 Quantum Computing Fundamentals, HSX25 IPR: Introduction, Application and Protection, HSX26 3Ls: Leadership, Literature and Life, HSX27 Gender in Indian Cinema, HSX28 Media and Linguistics, HSX29 Sociology of Development, HSX30 Industrial Psychology, HSX31 Business Ethics, HSX32 Critical and Creative Writing, HSX33 Forensic Linguistics, HSX34 Supply Chain Management, MAX08 Number Theory and Algebra, MAX09 Theory of Relativity, MEX39 Tribology and Surface Engineering, MEX40 Basics of Computational Fluid Dynamics, MEX42 Vehicle Dynamics, MEX43 Mathematical Modelling of Computer Aided Design, MEX44 Energy Engineering, MEX62 Industrial Automation, MMX03 Nanomaterials, PHX08 Photovoltaics and Fuel Cell Technology, MEX45 Finite Element Method, MEX47 Mechanics, Processing and failure of Composite Materials, MEX48 Mechanical Characterization of Materials, MEX49 Internal Combustion Engines, MEX50 Micro-manufacturing, MEX51 Energy Methods and Variational Principles in Applied Mechanics, MEX52 Failure Analysis of Engineering Materials, MEX53 Hydraulic Machines.

### Lost at linking

- 6 papers whose course could not be identified were left out.
- 14 duplicate question ids were dropped (the same paper scanned twice).
- 319 note chunks got no skill (title pages, indexes, unreadable scans).

## Gold sheet

30 items of ME's own material (20 notes, 8 of them merged or split chunks, and 10 questions), drawn by
`FUNDA_GRAPH=me uv run pipeline/gold_sample.py` (seed 15) into work/me/gold/gold_sample.csv. Bar: 27 of 30 with the first
skill right.

- First pass (Claude, 2026-11-16): 26 of 30, one short of the bar. Misses: a four-stroke walkthrough tagged to engine
  losses, a PCA slide tagged to eigenvalues, a course-admin page, and an isolator question tagged to instruments.
  Boundaries: 19 of 20 notes are one coherent topic (the admin page is not).
- tech-1 skipped the hand check (2026-11-16): Claude's 26 of 30 stands as the result, below the bar.

- Second pass on the new material (Claude, 2026-11-18): 30 items added after the first pass (12 semester-4 notes, 8 lab
  notes, 10 questions), drawn by work/me/sem4_scripts/gold_new.py (seed 18) into work/me/gold/gold_sample_new.csv.
  27 of 30 have the first skill right, meeting the bar (lab notes: 7 of 8). Misses: a vernier and micrometer reading note
  tagged to instrument resolution, a convection-coefficient note tagged to Fourier's law, and a gear tooth-load note tagged
  to gear-train ratios. Boundaries: 19 of 20 notes are one coherent topic (OCR of spring sketches is mixed into the gear-load note).

## All core courses

| Course | Name | Sem | Type | Questions | Notes | Skills | Skills with no question | Skills with no note |
|---|---|---|---|---|---|---|---|---|
| CEX01 | Engineering Graphics | 1 | Core | 189 | 200 | 17 | 7 | 7 |
| CSX02 | Foundations of Programming | 1 | Core | 207 | 34 | 47 | 4 | 19 |
| EEX02 | Electrical Sciences | 1 | Core | 240 | 90 | 38 | 7 | 18 |
| HSX01 | English for Professionals | 1 | Core | 56 | 18 | 24 | 13 | 20 |
| MAX01 | Calculus and Linear Algebra | 1 | Core | 111 | 39 | 35 | 3 | 7 |
| PHX01 | Physics | 1 | Core | 159 | 65 | 31 | 4 | 9 |
| CHX02 | Chemistry | 2 | Core | 98 | 62 | 23 | 8 | 15 |
| CSX03 | Data Structure | 2 | Core | 253 | 151 | 59 | 8 | 24 |
| IKX01 | Indian Knowledge System (IKS) | 2 | Core | 0 | 0 | 0 | 0 | 0 |
| MAX02 | Probability Theory and Ordinary Differential Equations | 2 | Core | 147 | 75 | 29 | 6 | 6 |
| MEX03 | Mechanical Fabrication | 2 | Core | 55 | 0 | 17 | 2 | 9 |
| MEX04 | Engineering Mechanics | 2 | Core | 767 | 247 | 21 | 3 | 2 |
| MEX05 | Dynamics | 3 | Core | 0 | 0 | 32 | 30 | 22 |
| MEX12 | Thermodynamics | 3 | Core | 0 | 0 | 40 | 37 | 18 |
| MEX13 | Fluid Mechanics | 3 | Core | 99 | 148 | 41 | 14 | 9 |
| MEX14 | Engineering Materials | 3 | Core | 0 | 0 | 42 | 40 | 35 |
| MEX17 | Kinematics and Dynamics of Machines | 4 | Core | 113 | 206 | 39 | 14 | 7 |
| MEX18 | Heat and Mass Transfer | 4 | Core | 18 | 116 | 40 | 29 | 5 |
| MEX19 | Mechanics of Solids | 4 | Core | 45 | 82 | 40 | 18 | 20 |
| MEX20 | Mechanical Measurements and Instrumentation | 4 | Core | 6 | 157 | 39 | 31 | 6 |
| MEX22 | Data Analytics and Machine Learning Tools for Engineers | 5 | Core | 87 | 148 | 21 | 4 | 2 |
| MEX23 | Design of Machine Elements | 5 | Core | 62 | 191 | 40 | 12 | 5 |
| MEX24 | Manufacturing Technology - I | 5 | Core | 82 | 0 | 40 | 20 | 40 |
| MEX25 | Engineering Software Laboratory | 5 | Core | 21 | 34 | 20 | 12 | 10 |
| MEX26 | Numerical Methods for Engineers | 5 | Core | 43 | 71 | 30 | 10 | 6 |
| MEX31 | Applied Thermodynamics and Turbomachinery | 6 | Core | 91 | 167 | 38 | 19 | 5 |
| MEX32 | System Dynamics and Control | 6 | Core | 135 | 250 | 35 | 9 | 6 |
| MEX33 | Manufacturing Technology - II | 6 | Core | 171 | 580 | 41 | 22 | 0 |
| MEX34 | Industrial Engineering and Operations Research | 6 | Core | 109 | 142 | 39 | 22 | 12 |
| MEX35 | Technical Writing and Presentations | 6 | Core | 0 | 0 | 20 | 20 | 20 |
| MEX59 | Summer Internship | 7 | Core | 0 | 0 | 0 | 0 | 0 |
| MEX60 | Project - I | 7 | Core | 0 | 0 | 0 | 0 | 0 |
| MEX61 | Project - II | 8 | Core | 0 | 0 | 0 | 0 | 0 |

## Electives with material

| Course | Name | Sem | Type | Questions | Notes | Skills | Skills with no question | Skills with no note |
|---|---|---|---|---|---|---|---|---|
| CSX17 | Introduction to Data Science | 4 | IDE | 53 | 0 | 19 | 12 | 19 |
| CSX24 | Computer Graphics | 5 | IDE | 27 | 0 | 28 | 17 | 28 |
| MEX46 | Refrigeration and Cryogenics | 8 | DE | 0 | 12 | 28 | 28 | 22 |
