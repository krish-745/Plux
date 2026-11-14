# How good are the L3 nodes? An audit against the course outlines

Written on 15 Nov 2026 by stream 5, for stream 4. It checks the 1,882 micro-topics (L3) from `KG_THREE_LEVELS.md` against the outlines they were cut from (64 course syllabi in the CSE curriculum PDF, 578 topics at L2). The question: are the L3 nodes the right size, and does each one name something a student can learn and be tested on?

**Short answer: no, not as cut.** About 58% (roughly 1,100) are usable as they are. The other 42% are broken, too tiny, not testable, or too big. A cleaned set should land near 1,600 nodes, about 2.8 per topic.

## Method

1. Every one of the 1,882 nodes was classed by rules: noise, fragment, generic single word, list member, "soft" (introduction, history, applications), lab logistics, tool name, too long, or ok.
2. The rules miss things, so I read 250 nodes from the "ok" class by hand (two random samples of 150 and 100) and judged each one. 32 of 150 and 19 of 100 were bad: about **20% of "ok" is still bad**.
3. Per course, I compared the number of L3 nodes with the number of L2 topics and with the course's size.

The node list with its class is in `data/real/kg3/l3_nodes_audit.csv` (git-ignored: it holds syllabus text).

## What is wrong, by kind

| Kind | Nodes (rules) | Example | What to do |
| --- | --- | --- | --- |
| Fragment: a cut mid-phrase | 198 | "Types of graphs (simple", "Recursion vs", "Fictitious" (from "fictitious forces"), "Graph theory in" | rejoin with its neighbour; mostly caused by cutting inside brackets |
| Noise | 40 | "etc", "and CD)", "the", "Introduction to" | drop |
| Generic single word | 91 | "techniques", "applications", "protocols", "privacy", "Computer" | drop, or rename into a real concept ("Privacy" in Generative AI -> "privacy risks of training data") |
| List member: one item of an enumeration | 61 | "UPDATE", "NFC", "SSID", "parabola", "hyperbola", "MIMD" | merge into the parent ("SQL data manipulation", "conic sections") |
| Soft, not testable | 63 | "Introduction to Databases", "Historical evolution of AI", "Applications of blockchain technology", "Some ongoing research topics" | fold into the first real node of the topic; never a node of its own |
| Lab logistics | 11 | "Coding sessions in class using C++", "mini project", "Laboratory", "(2 weeks)" | drop; labs are activities, not concepts |
| Tool or product name | 22 | "Kafka", "Tableau", "Power BI", "Apache Cassandra", "Python" | move to learning resources; the concept is "stream processing", not "Kafka" |
| Too long: a lump of several concepts | 33 | "Brute force algorithms- Exhaustive search Greedy algorithms Divide and conquer algorithms" | split |
| Still bad inside "ok" (from the hand check) | about 270 | "made leak proof", "(RPC)", "Service-Level", "text data", "I/O", "Database Management and Administration" (a whole course) | same fixes as above |

The two directions matter equally. **Too tiny:** about 390 nodes by rule, plus most of the residual. These are words, not things to learn. **Too big:** whole chapters left as one node. Discrete Mathematics is the clearest case: its 9 L3 nodes are its 9 topics ("Graph theory", "Counting & Combinatorics"), each a fortnight of teaching.

**Relevance.** Every node comes from the outline, so none is off-syllabus. The problem is that a few are obscure or not examinable: "Waves of innovation" (Edge Computing), "Some ongoing research topics" (Blockchain), "Necessity" (Computational Data Analysis). These are in the soft and fragment counts.

**Duplicates across courses.** 17 concepts (24 spellings) appear in two courses: asymptotic notations, decision trees, linear regression, MST, MapReduce, modular arithmetic, NP-completeness, point estimation, hypothesis testing, leader election, page replacement, small-world networks, DBSCAN, convexity, shortest paths, code vulnerabilities and databases. Each should be one node shared by both courses, so a student who proves it once does not prove it twice.

## Course by course

L3/L2 is micro-topics per topic. "Flagged" counts rule hits only, so it understates the problem by about a fifth.

| Course | L2 topics | L3 nodes | L3/L2 | Flagged by rule | Verdict |
| --- | --- | --- | --- | --- | --- |
| Electrical Sciences | 14 | 87 | 6.2 | 20 (23%) | too heavy: lab items, tool lists and long enumerations |
| Big Data Analytics | 16 | 79 | 4.9 | 42 (53%) | too heavy: lab items, tool lists and long enumerations |
| Graph Theory | 17 | 68 | 4.0 | 32 (47%) | too heavy: lab items, tool lists and long enumerations |
| Mechanical Fabrication | 29 | 52 | 1.8 | 14 (27%) | too heavy: lab items, tool lists and long enumerations |
| Internet of Things | 21 | 52 | 2.5 | 19 (37%) | too heavy: lab items, tool lists and long enumerations |
| Formal Language and Automata Theory | 12 | 44 | 3.7 | 8 (18%) | mostly usable |
| Database and Warehousing | 9 | 44 | 4.9 | 16 (36%) | many broken or vague nodes |
| Statistical Machine Learning | 13 | 42 | 3.2 | 11 (26%) | mostly usable |
| Computer Graphics | 11 | 42 | 3.8 | 9 (21%) | mostly usable |
| Physics | 11 | 41 | 3.7 | 11 (27%) | mostly usable |
| Compiler | 7 | 41 | 5.9 | 13 (32%) | mostly usable |
| Object-Oriented Programming | 8 | 41 | 5.1 | 8 (20%) | mostly usable |
| Social Networks | 12 | 41 | 3.4 | 14 (34%) | mostly usable |
| Distributed Computing | 10 | 40 | 4.0 | 13 (32%) | mostly usable |
| Computational Data Analysis | 12 | 39 | 3.2 | 5 (13%) | mostly usable |
| Computer Forensics | 12 | 39 | 3.2 | 5 (13%) | mostly usable |
| Generative AI | 16 | 38 | 2.4 | 14 (37%) | many broken or vague nodes |
| Wireless Networks | 5 | 38 | 7.6 | 15 (39%) | many broken or vague nodes |
| Calculus and Linear Algebra | 4 | 35 | 8.8 | 2 (6%) | mostly usable |
| Principles of Programming Languages | 9 | 34 | 3.8 | 17 (50%) | many broken or vague nodes |
| Data Analysis and Visualization | 8 | 34 | 4.2 | 11 (32%) | mostly usable |
| Chemistry | 4 | 33 | 8.2 | 3 (9%) | mostly usable |
| Cryptography | 11 | 33 | 3.0 | 1 (3%) | mostly usable |
| English for Professionals | 4 | 32 | 8.0 | 12 (38%) | many broken or vague nodes |
| Probability Theory and Ordinary Differential Equations | 3 | 32 | 10.7 | 8 (25%) | mostly usable |
| Operating System | 11 | 32 | 2.9 | 2 (6%) | mostly usable |
| Information Retrieval | 8 | 31 | 3.9 | 8 (26%) | mostly usable |
| Combinatorial Optimization | 10 | 31 | 3.1 | 5 (16%) | mostly usable |
| Engineering Mechanics | 6 | 28 | 4.7 | 1 (4%) | mostly usable |
| Engineering Graphics | 7 | 27 | 3.9 | 8 (30%) | mostly usable |
| Data Mining | 9 | 27 | 3.0 | 17 (63%) | many broken or vague nodes |
| Time Series Analysis | 10 | 26 | 2.6 | 5 (19%) | mostly usable |
| Optimization Techniques | 8 | 25 | 3.1 | 1 (4%) | mostly usable |
| Computer Architecture | 7 | 25 | 3.6 | 3 (12%) | mostly usable |
| Edge Computing | 13 | 25 | 1.9 | 12 (48%) | many broken or vague nodes |
| Text Mining | 10 | 24 | 2.4 | 10 (42%) | many broken or vague nodes |
| Parallel computing | 6 | 24 | 4.0 | 11 (46%) | many broken or vague nodes |
| Quantum Computing | 6 | 23 | 3.8 | 0 (0%) | mostly usable |
| Computer Network | 8 | 22 | 2.8 | 6 (27%) | mostly usable |
| Introduction to Data Science | 6 | 22 | 3.7 | 6 (27%) | mostly usable |
| Artificial Intelligence | 11 | 21 | 1.9 | 2 (10%) | mostly usable |
| IT Workshop | 7 | 21 | 3.0 | 6 (29%) | mostly usable |
| Machine Learning | 6 | 21 | 3.5 | 9 (43%) | many broken or vague nodes |
| Bioinformatics | 11 | 21 | 1.9 | 7 (33%) | mostly usable |
| Cloud Computing | 6 | 20 | 3.3 | 7 (35%) | many broken or vague nodes |
| Algorithm | 6 | 19 | 3.2 | 3 (16%) | mostly usable |
| Software Engineering | 6 | 19 | 3.2 | 2 (11%) | mostly usable |
| Pattern Recognition | 7 | 19 | 2.7 | 8 (42%) | many broken or vague nodes |
| Multimedia Systems | 10 | 19 | 1.9 | 6 (32%) | mostly usable |
| Graph Machine Learning | 8 | 19 | 2.4 | 6 (32%) | mostly usable |
| Multivariate Analysis | 7 | 19 | 2.7 | 7 (37%) | many broken or vague nodes |
| Computer Security | 7 | 19 | 2.7 | 2 (11%) | mostly usable |
| Data Structure | 9 | 18 | 2.0 | 5 (28%) | mostly usable |
| Cyber Security | 5 | 17 | 3.4 | 1 (6%) | mostly usable |
| Agile Computing | 9 | 16 | 1.8 | 5 (31%) | mostly usable |
| Program Analysis and Verification | 8 | 16 | 2.0 | 4 (25%) | mostly usable |
| Foundations of Programming | 12 | 15 | 1.2 | 6 (40%) | many broken or vague nodes |
| Bayesian Data Analysis | 3 | 14 | 4.7 | 4 (29%) | too thin: syllabus is terse; nodes are whole chapters |
| Drone Data Processing | 6 | 14 | 2.3 | 4 (29%) | too thin: syllabus is terse; nodes are whole chapters |
| Digital Logic and Computer Organization | 8 | 13 | 1.6 | 0 (0%) | too thin: syllabus is terse; nodes are whole chapters |
| Blockchain Technology | 8 | 11 | 1.4 | 3 (27%) | too thin: syllabus is terse; nodes are whole chapters |
| Discrete Mathematics | 9 | 9 | 1.0 | 0 (0%) | too thin: syllabus is terse; nodes are whole chapters |
| Artificial Intelligence Concepts | 2 | 5 | 2.5 | 3 (60%) | too thin: syllabus is terse; nodes are whole chapters |
| Deep Learning | 4 | 4 | 1.0 | 0 (0%) | too thin: syllabus is terse; nodes are whole chapters |

What the extremes say:

- **Too thin (7 courses, fewer than 15 nodes):** Deep Learning (4; its page lists only prerequisites), Artificial Intelligence Concepts (5), Discrete Mathematics (9), Blockchain (11), Digital Logic and Computer Organization (13), Bayesian Data Analysis (14), Drone Data Processing (14). The syllabus text is too short to cut. These need micro-topics written from the subject, not from the PDF, or the student gets a few huge nodes.
- **Too heavy (5 courses, over 45 nodes):** Electrical Sciences (87, much of it lab experiments), Big Data Analytics (79, many tool names), Graph Theory (68, long bracketed lists), Mechanical Fabrication and Internet of Things (52 each). Cutting tools, labs and enumerations brings each to about 30 to 45.
- **High ratio but fine:** Probability and ODE (10.7 per topic) and Calculus (8.8) have only 3 to 4 headed units, each with a dense, clean list. Their nodes are real concepts; their L2 is too coarse, not their L3. Splitting each unit into 2 or 3 topics fixes the ratio.

## What a good L3 node looks like (a rule for whoever writes them)

1. A noun phrase of 2 to 6 words that names one idea: "page replacement algorithms", "dual simplex method", "pointer arithmetic".
2. Testable with 1 to 3 short questions, and learnable in 20 to 60 minutes.
3. Not an instance of something (no "SSID", "parabola": use the family), not a tool (tools go to resources), not an introduction, history or list of applications, not a lab session.
4. One node per idea across the whole catalogue, linked from every course that teaches it.
5. 2 to 6 per topic, and 20 to 40 per 3-credit course. Outside that band, check the topic.

## Recommended numbers

| Group | Courses | L3 now | Usable now (est.) | Target after cleanup (est.) |
| --- | --- | --- | --- | --- |
| 7 thin courses | 7 | 70 | about 45 | about 140 (20 each) |
| 5 heavy courses | 5 | 338 | about 170 | about 200 (40 each) |
| The other 52 | 52 | 1,474 | about 880 | about 1,250 |
| **Total** | **64** | **1,882** | **about 1,100** | **about 1,600 (range 1,450 to 1,700)** |

"Usable now" applies the rule classes and the 20% residual from the hand check. "Target" assumes fragments are rejoined (not new nodes), lumps are split, enumerations merge into parents, soft, lab and tool nodes are dropped, and thin courses are written up to 20 nodes. These are estimates from a sample, not a second count.

Two things fall out of this:

- The target is close to the 1,587 leaves the CSE graph already has. **If those leaves are good, the cheaper path is to keep them as L3 and add only L2 on top.**
- **Done on 15 Nov:** the same rules flag 27 of the graph's 1,587 leaves (1.7%), and a hand read of 80 found nearly all good. The existing leaves are the better L3. See `KG_SPLIT_PLAN.md`.
- A mechanical cut is a good **size estimate** and a poor **node list**. The nodes themselves should be written by a model from the outline, reviewed by a person, offline. The rule above is the brief for that.

## Limits

- The rules were written while looking at this data, so they fit it; the hand check is what keeps the estimate honest.
- One person (this session) judged the 250 samples. A second reader would tighten the 20%.
- "Testable" was judged by reading, not by trying to write questions for each node.
