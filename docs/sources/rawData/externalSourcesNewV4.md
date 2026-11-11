External sources for the two personas, V4 · 11 Nov 2026

# External sources V4: four fields, two personas, and shareable links for what we can't download

V4 keeps **every source in V3** (which already contains V2 and extends V1), regroups them by the **four fields** the buddy serves, and adds **new link-only resources** plus resources that earlier versions **dropped because they could not be downloaded**, as long as we may share their links.

What V4 does **not** repeat (it links instead):

| Topic | Where it lives |
| --- | --- |
| Licence rule (ship / ship_nc / link), ToS rule, per-item licences, GFDL rule | V3 §2 |
| MIT OCW slugs | V1 §4 (career), V3 §8.1 (core Mech), V3 §9.1 (core CS) |
| Per-source download notes | V1 §5, V3 §5–§9 |
| Manifest format | V3 §11, plus `ExternalScraping/ScrapMethods.md` §8 |
| Where each licence was checked | V1 §10, V3 §14 |
| How to scrape, the share check for links, info files | `ExternalScraping/ScrapMethods.md` |

Licences of **new** V4 rows have **not** been checked. Every new row is `link·pending` or `verify` until someone runs the share check (ScrapMethods §4.I.1) or the licence check. Sizes are not repeated; see V3 §3. This is not legal advice.

---

## 0. What changed from V3

- **Organised by field, not by source type.** Each field section lists what we **download** and what we **link**, grouped by sub-area. Each sub-area maps to skills.
- **New link-only resources** (about 80 rows): Indian startup schemes and compliance portals, founder tools, Stanford ML courses, DSA and SQL practice sites, library docs, simulation/CAD learning, YouTube explainer channels, Berkeley/CMU CS courses, and NPTEL/SWAYAM course pages per field.
- **Restored as links:** SWAYAM course pages, e-PG Pathshala, Saylor, single posts from Medium/Substack/dev.to/Reddit/HN, Grinstead & Snell, QuantEcon. Each was dropped earlier because it could not or should not be downloaded (§7).
- **A `field` tag** for the manifest, chunks and graph (§2): `entrepreneurship · sde_aiml · core_mech · core_cse`.

---

## 1. Personas × fields

| Field | Tag | P1 `cs_founder` (CS student building a startup) | P2 `mech_to_tech` (Mech student aiming for SDE / AI-ML / data) |
| --- | --- | --- | --- |
| **A. Entrepreneurship and product** | `entrepreneurship` | **Primary goal** | — |
| **B. SDE and AI/ML** | `sde_aiml` | Technical-founder stack (web, system design, software construction) | **Primary goal** |
| **C. Core Mechanical** | `core_mech` | — | **Degree track**: semester exams, GATE ME, core-job fallback |
| **D. Core CSE** | `core_cse` | **Degree track**: semester exams, GATE CS, placements | SDE depth (OS, DBMS, networks) |

Persona details, mastery bars and skill paths: V3 §1. P2's mastery bar from the PS: 70%+ on timed SQL and statistics sets, one end-to-end analytics project, two mock interviews.

---

## 2. How to read the tables

**Status**

| Status | Meaning |
| --- | --- |
| `ship` | Download; may become seed data (CC BY, BY-SA, CC0, PD, MIT, Apache, BSD, OGL) |
| `ship_nc` | Download; non-commercial licence, tag `nc:true` |
| `verify` | Licence not confirmed. Not downloaded until checked; falls back to `link` if the check fails |
| `link` | URL + title + our own summary only. Already listed in V1–V3 |
| `link·pending` | **New in V4.** Link only, and the share check (ScrapMethods §4.I.1) has not been run yet |

**Access:** `free` · `login` (free account needed) · `audit` (free to audit, paid certificate) · `paid`.
**Since:** the version that first listed the row (V1, V2, V3, **V4**).

Download rows are kept short: one line per source with a pointer to its full V1/V3 entry.

---

## 3. Field A: Entrepreneurship and product (P1)

**Sub-areas and skill tags:**

| Sub-area | Skill tags |
| --- | --- |
| A1 Opportunity and customer discovery | `opportunity_discovery`, `customer_development` |
| A2 Business models and lean startup | `business_model`, `lean_startup` |
| A3 Product design and product management | `product_design`, `product_management` |
| A4 Marketing and sales | `marketing`, `sales` |
| A5 Finance and fundraising | `startup_finance`, `fundraising`, `accounting` |
| A6 Legal, IP and Indian compliance | `legal_ip`, `company_compliance` |
| A7 Pitching, negotiation and communication | `pitching`, `negotiation`, `communication` |
| A8 Indian ecosystem, schemes and incubation | `startup_ecosystem` |

### 3.1 Download (ship / ship_nc / verify)

| Resource | Sub-areas | Status | Since | Details |
| --- | --- | --- | --- | --- |
| MIT OCW Sloan and product courses: 15.390, 15.393, 15.392, 15.391, 15.431, 15.387, 15.835, 15.395, 15.351, 15.371, RES.15-009, 15.783J, 15.356, 2.009, 15.358, 15.401, 15.501, 15.810, 15.615, 15.912, 15.665, 15.279 | A1–A7 | ship_nc | V1 | V1 §4 (slugs) |
| OpenStax *Entrepreneurship*, *Intro to Business 2e*, *Principles of Management*, *Principles of Marketing*, *Principles of Accounting Vol. 1* | A1, A2, A4, A5 | ship (check each copyright page) | V1 | V1 §5.1 |
| Swanson, *Entrepreneurship and Innovation Toolkit* | A1, A2 | ship | V1 | V1 §5.9 |
| *Entrepreneurial Strategy* (OAPEN) | A2, A5 | verify | V1 | V1 §5.9 |
| US SBA Learning Platform (SBA-authored parts) | A2, A4, A5 | ship | V1 | V1 §5.9 |
| Scrum Guide 2020; GOV.UK Service Manual; 18F Guides | A3 | ship | V1 | V1 §5.9 |
| GitLab Handbook (product, engineering, job families) | A3 | ship (verify version) | V2 | V3 §5.1 |
| Open Practice Library | A1, A3 | ship (verify) | V2 | V3 §5.1 |
| Business Model Canvas; Lean Canvas | A2 | verify | V2 | V3 §5.1 |
| Project Management Stack Exchange; Software Engineering SE | A3 | ship (per item) | V2 | V3 §6.1 |
| Wikibooks *Entrepreneurship*; Wikipedia glossary terms | A1–A5 | ship | V2 | V3 §5.3 |
| arXiv / OpenAlex: entrepreneurship and innovation papers (licence-filtered) | A1, A2 | per item | V2 | V3 §6.2 |
| DOAJ metadata: open-access journals in entrepreneurship and engineering education | A1, A2 | verify | V2 | V3 §6.2 |
| O\*NET 11-1021 and ESCO entrepreneurial skills | all | ship | V1 | V1 §5.10 |
| Saylor business courses (Saylor-written parts) | A2, A4, A5 | verify (CC BY 3.0 reported; read terms) | earliest spec, restored in **V4** | §7 |

### 3.2 Link only, from V1–V3

| Resource | What it gives | Sub-areas | Access | Status | Since |
| --- | --- | --- | --- | --- | --- |
| Y Combinator Startup School and Startup Library (`ycombinator.com`) | Free founder course, essays and videos | A1–A7 | free / login | link | V1, V2 |
| Paul Graham essays (`paulgraham.com`) | Startup ideas, growth, doing things that don't scale | A1, A2 | free | link | V1 |
| Stanford CS183B "How to Start a Startup" | Lecture videos and notes | A1–A7 | free | link | V1 |
| Steve Blank blog and Lean LaunchPad (`steveblank.com`) | Customer development | A1, A2 | free | link (some docs could be ship_nc) | V1 |
| a16z; First Round Review | Fundraising, hiring, go-to-market | A4, A5 | free | link | V2 |
| Lenny's Newsletter (free posts); SVPG; *Shape Up* (`basecamp.com/shapeup`) | PM career, discovery, shaping | A3 | free / paid | link | V2 |
| Mind the Product; Product School; Intercom on Product; Atlassian Team Playbook; Reforge | PM frameworks, workshop plays, growth | A3 | free / paid | link | V2 |
| Startup India (`startupindia.gov.in`); Atal Innovation Mission; NASSCOM 10000 Startups; MeitY Startup Hub | Indian schemes, incubators, funding | A8 | free | link | V2 |
| Startup India learning programme | Free founder course | A1–A8 | login | link | V2 |
| NPTEL: Entrepreneurship Essentials, Entrepreneurship, Entrepreneurship and IP Strategy, Legal Compliance for Incorporating a Startup (IDs in V1 §6) | Indian-context lectures | A1, A6 | free | link | V1 |

### 3.3 Link only, new in V4

| Resource | What it gives | Sub-areas | Access | Status |
| --- | --- | --- | --- | --- |
| **A-N1 Indian schemes and compliance** | | | | |
| Startup India Seed Fund Scheme (`seedfund.startupindia.gov.in`) | Early-stage grants via incubators; eligibility and process | A5, A8 | free | link·pending |
| DPIIT startup recognition (on `startupindia.gov.in`) | How a startup gets recognised; tax and compliance benefits | A6, A8 | free | link·pending |
| Startup India IPR support (SIPP) and IP India (`ipindia.gov.in`) | Patent and trademark filing, fee rebates for startups | A6 | free | link·pending |
| Ministry of Corporate Affairs (`mca.gov.in`) | Company incorporation (SPICe+) and filings | A6 | free | link·pending |
| BIRAC BIG scheme (`birac.nic.in`) | Grants for deep-tech and biotech startups | A5, A8 | free | link·pending |
| **A-N2 Founder networks and communities** | | | | |
| Wadhwani Foundation entrepreneurship programmes (`wadhwanifoundation.org`) | Founder learning programmes in India | A1–A8 | login | link·pending |
| Product Hunt (`producthunt.com`) | Launching a product; seeing what others ship | A4 | free | link·pending |
| Indie Hackers (`indiehackers.com`) | Founder interviews with revenue numbers | A1, A4, A5 | free | link·pending |
| **A-N3 Founder tools and templates** | | | | |
| YC SAFE documents (`ycombinator.com/documents`) | Standard early-stage investment documents | A5, A6 | free | link·pending |
| Stripe Atlas guides (`stripe.com/atlas/guides`) | Incorporation, equity, business basics for founders | A5, A6 | free | link·pending |
| Carta Learn (`carta.com/learn`) | Cap tables, equity, fundraising terms | A5 | free | link·pending |
| Sequoia "Writing a business plan" (`sequoiacap.com`) | The classic pitch-deck outline | A7 | free | link·pending |
| **A-N4 Courses (audit or free)** | | | | |
| MITx on edX: Entrepreneurship 101 / 102 (`edx.org`) | Customer discovery and product, MIT Launch style | A1, A3 | audit | link·pending |
| Coursera entrepreneurship specialisations (e.g. Wharton) (`coursera.org`) | Opportunity, launch, growth, financing | A1–A5 | audit | link·pending |
| SWAYAM / NPTEL entrepreneurship and management course pages (`swayam.gov.in`, `nptel.ac.in`) | Indian credit-eligible courses (PS mentions NPTEL/SWAYAM credit) | A1–A6 | login | link·pending (course page links only; never scraped) |
| e-PG Pathshala management modules (`epgp.inflibnet.ac.in`) | Postgraduate management modules | A2, A4, A5 | free | verify → link |
| **A-N5 Books to buy or borrow** (paid links, never copied) | | | | |
| *The Mom Test* (Fitzpatrick) | Customer interviews that don't lie | A1 | paid | link·pending |
| *Disciplined Entrepreneurship* (Aulet) | 24-step venture process | A1–A7 | paid | link·pending |
| *The Lean Startup* (Ries); *Zero to One* (Thiel); *Inspired* (Cagan) | Lean method; strategy; product management | A2, A3 | paid | link·pending |

---

## 4. Field B: SDE and AI/ML (P2 primary; P1 technical stack)

**Sub-areas and skill tags:**

| Sub-area | Skill tags |
| --- | --- |
| B1 Python and programming | `python`, `programming` |
| B2 Maths for CS: discrete maths, linear algebra, probability, statistics | `discrete_maths`, `linear_algebra`, `probability`, `statistics` |
| B3 DSA and competitive programming | `dsa`, `competitive_programming` |
| B4 Databases and SQL (timed bar) | `sql`, `databases` |
| B5 Web and full stack | `web_dev`, `frontend`, `backend` |
| B6 Systems, tooling and Git | `git`, `shell`, `operating_systems` |
| B7 Machine learning | `machine_learning` |
| B8 Deep learning and LLMs | `deep_learning`, `nlp_llm` |
| B9 Data analytics project | `data_analysis`, `analytics_project` |
| B10 Interview prep and mock interviews | `interview_prep` |
| B11 System design | `system_design` |

### 4.1 Download (ship / ship_nc / verify)

| Resource | Sub-areas | Status | Since | Details |
| --- | --- | --- | --- | --- |
| MIT OCW career CS/ML courses: 6.100L, 6.0002, 6.S096, 6.1200J, 18.06SC, 18.05, 18.650, 18.065, 6.006, 6.046J, 6.5830, 6.1810, 6.033, 6.004, 6.005, 6.170, 6.036, 6.034, 6.S191, 6.7960, 15.071, 15.773, 2.086, 2.087 | B1–B9 | ship_nc | V1 | V1 §4 |
| Harvard CS50 (x, Python, SQL, AI, Web) | B1, B4, B5, B7 | ship_nc | V1 | V1 §5.2 |
| Full Stack Open | B5 | ship_nc | V1 | V1 §5.3 |
| *Pro Git*; MIT Missing Semester; Software Carpentry | B6, B4, B1 | ship_nc / ship | V1 | V1 §5.4 |
| *Think Stats* 3e, *Think Bayes* 2e | B2 | ship_nc | V1 | V1 §5.5 |
| *Dive into Deep Learning* | B8 | ship | V1 | V1 §5.5 |
| Microsoft ML / Data Science / AI / Web Dev "for Beginners" (with quizzes) | B1, B5, B7, B9 | ship | V1 | V1 §5.5 |
| Erickson *Algorithms*; *Open Data Structures*; cp-algorithms | B3 | ship | V1 | V1 §5.6 |
| Coding Interview University; Tech Interview Handbook; System Design Primer | B10, B11 | ship | V1 | V1 §5.7 |
| OpenStax *Introductory Statistics 2e*; *Introduction to Python Programming* | B1, B2 | ship | V1 | V1 §5.1 |
| Distill.pub | B7, B8 | ship | V2 | V3 §5.2 |
| Hugging Face LLM Course | B8 | ship | V2 | V3 §5.2 |
| freeCodeCamp curriculum | B1, B4, B5 | verify | V2 | V3 §5.2 |
| Exercise banks: Exercism, Project Euler, SQL Murder Mystery, Microsoft quizzes, OCW/CS50 psets | B1, B3, B4 | ship / ship_nc | V1 | V1 §5.8 |
| Stack Overflow (`sql`, `python`, `pandas`, `algorithm`, `git`, `reactjs`, `node.js`); Cross Validated; Data Science SE; AI SE | B1–B8 | ship (per item, flagged) | V2 | V3 §6.1 |
| Wikibooks *Algorithms*, *Data Structures*, *SQL*, *Python Programming*, *Statistics* | B1–B4 | ship | V2 | V3 §5.3 |
| arXiv (cs.LG, stat.ML, cs.CL surveys), OpenAlex, Papers with Code archive | B7, B8 | per item / ship | V2 | V3 §6.2 |
| Personal blogs with a stated CC licence | B5–B8 | per blog | V2 | V3 §5.4 |
| O\*NET 15-1252, 15-2051, 15-2041; ESCO; crosswalk | all | ship | V1 | V1 §5.10 |
| QuantEcon lectures | B2, B9 | ship (CC BY-SA 4.0 per the earliest spec; reconfirm) | earliest spec, restored in **V4** | §7 |
| Grinstead & Snell, *Introduction to Probability* | B2 | verify (GNU FDL, V3 §2 rule 3) | earliest spec, restored in **V4** | §7 |

### 4.2 Link only, from V1–V3

| Resource | What it gives | Sub-areas | Access | Status | Since |
| --- | --- | --- | --- | --- | --- |
| LeetCode (Top Interview 150, SQL 50) | DSA and timed SQL practice | B3, B4, B10 | login | link | V2 |
| HackerRank (Interview Prep Kit, SQL and Python tracks) | Timed SQL and Python sets | B1, B4, B10 | login | link | V2 |
| GeeksforGeeks; InterviewBit | DSA, DBMS and OS articles; company-wise experiences | B3, B4, B10 | free | link | V2 |
| NeetCode (`neetcode.io`) | NeetCode 150 roadmap and videos | B3 | free | link | V2 |
| Codeforces; CodeChef; AtCoder | Contests and archives | B3 | login | link | V2 |
| StrataScratch; DataLemur | Real company SQL and analytics questions | B4, B9 | free / paid | link | V2 |
| Kaggle (competitions, datasets) | Data for the end-to-end project | B9 | login | link | V2 |
| Pramp; Exponent; interviewing.io | Mock interviews | B10 | free / paid | link | V2 |
| Google SRE book and Workbook (`sre.google`) | Reliability engineering | B11 | free | link | V2 |
| Engineering blogs (Netflix, Uber, Meta, Airbnb, Stripe, Cloudflare, Flipkart, Swiggy, Zerodha); Martin Fowler; High Scalability; ByteByteGo | System-design write-ups | B11 | free / paid | link | V2 |
| ML blogs: Lilian Weng, Chris Olah, Jay Alammar, Chip Huyen, Eugene Yan, Sebastian Raschka, Andrej Karpathy | ML and LLM explainers | B7, B8 | free | link | V2 |
| roadmap.sh | Role roadmaps | B1–B11 | free | link | V1 |
| ISLR (`statlearning.com`); *Python Data Science Handbook*; *Mathematics for ML* (`mml-book.github.io`); Murphy *Probabilistic ML* | ML and maths textbooks (free to read, not open) | B2, B7 | free | link | V1 |
| Elements of AI; Kaggle Learn | Intro AI; short ML lessons | B7 | free / login | link | V1 |
| The Odin Project; mooc.fi Python MOOC; *Think Python* | Web curriculum; Python course; Python book | B1, B5 | free | link (verify could move to ship_nc) | V1 |
| freeCodeCamp News articles | Tutorials and career articles | B1, B5 | free | link | V2 |
| NPTEL P2 courses: Programming/DSA in Python, Data Science for Engineers, Introduction to ML, Deep Learning, DBMS | Indian-syllabus lectures | B1–B8 | free | link | V1 |

### 4.3 Link only, new in V4

| Resource | What it gives | Sub-areas | Access | Status |
| --- | --- | --- | --- | --- |
| **B-N1 University ML/DL courses** | | | | |
| Stanford CS229 Machine Learning (`cs229.stanford.edu`) | Lecture notes and problem sets | B7 | free | link·pending |
| Stanford CS231n (`cs231n.stanford.edu`) | Convolutional networks for vision | B8 | free | link·pending |
| Stanford CS224n (`web.stanford.edu/class/cs224n`) | NLP with deep learning | B8 | free | link·pending |
| fast.ai Practical Deep Learning (`course.fast.ai`) | Top-down, code-first DL | B8 | free | link·pending |
| Google Machine Learning Crash Course (`developers.google.com/machine-learning/crash-course`) | Short ML course with exercises | B7 | free | verify (could move to ship if CC BY) |
| DeepLearning.AI short courses (`deeplearning.ai`) | LLM and agent mini-courses | B8 | login | link·pending |
| Andrew Ng Machine Learning Specialization (Coursera) | Standard intro ML | B7 | audit | link·pending |
| **B-N2 Video explainers** | | | | |
| Karpathy "Neural Networks: Zero to Hero" (`karpathy.ai/zero-to-hero.html`) | Build backprop and GPT from scratch | B8 | free | link·pending |
| 3Blue1Brown (`3blue1brown.com`) | Visual linear algebra, calculus, neural nets | B2, B8 | free | link·pending |
| StatQuest (`statquest.org`) | Statistics and ML explained simply (supports the timed-stats bar) | B2, B7 | free | link·pending |
| **B-N3 Official library documentation** | | | | |
| Python tutorial (`docs.python.org`) | Official language tutorial | B1 | free | verify (PSF licence; could move to ship) |
| pandas user guide (`pandas.pydata.org/docs`) | Data wrangling reference | B9 | free | verify (could move to ship) |
| scikit-learn user guide (`scikit-learn.org`) | ML algorithms with examples | B7 | free | verify (could move to ship) |
| PyTorch tutorials (`pytorch.org/tutorials`) | DL framework tutorials | B8 | free | verify (could move to ship) |
| **B-N4 DSA practice and visualisation** | | | | |
| Striver's A2Z DSA sheet (`takeuforward.org`) | Ordered DSA sheet popular for Indian placements | B3, B10 | free | link·pending |
| CSES Problem Set (`cses.fi/problemset`) | 300 classic algorithm problems | B3 | login | link·pending |
| USACO Guide (`usaco.guide`) | Structured competitive-programming path | B3 | free | link·pending |
| VisuAlgo (`visualgo.net`) | Animated data structures and algorithms | B3 | free | link·pending |
| **B-N5 SQL practice (timed SQL bar)** | | | | |
| SQLBolt (`sqlbolt.com`) | Interactive SQL lessons | B4 | free | link·pending |
| SQLZoo (`sqlzoo.net`) | Interactive SQL exercises | B4 | free | link·pending |
| PostgreSQL Exercises (`pgexercises.com`) | Graded PostgreSQL problems | B4 | free | link·pending |
| Mode SQL tutorial (`mode.com/sql-tutorial`) | SQL for analysts | B4, B9 | free | link·pending |
| Select Star SQL (`selectstarsql.com`) | Interactive SQL book | B4 | free | link·pending |
| **B-N6 Web and curricula** | | | | |
| MDN Web Docs (`developer.mozilla.org`) | Web platform reference and guides | B5 | free | verify (CC BY-SA reported; could move to ship) |
| OSSU Computer Science (`github.com/ossu/computer-science`) | Free self-taught CS curriculum (list of courses) | B1–B6 | free | link·pending |
| Teach Yourself CS (`teachyourselfcs.com`) | Book and lecture list for core CS | B2–B6 | free | link·pending |
| **B-N7 Interviews and careers** | | | | |
| Hello Interview (`hellointerview.com`) | System-design interview guides | B11 | free / paid | link·pending |
| levels.fyi | Role levels and pay benchmarks | B10 | free | link·pending |
| *Designing Data-Intensive Applications* (Kleppmann) (`dataintensive.net`) | Data systems book | B11 | paid | link·pending |
| **B-N8 Cloud learning** | | | | |
| AWS Skill Builder; Google Cloud Skills Boost; Microsoft Learn | Free cloud fundamentals paths | B5, B6 | login | link·pending |
| **B-N9 SWAYAM / NPTEL course pages for P2** | | | | |
| SWAYAM / NPTEL: Programming in Python, DSA, DBMS, Introduction to ML, Deep Learning, Data Science for Engineers | Credit-eligible courses (PS mentions NPTEL/SWAYAM credit) | B1–B8 | login | link·pending (pages only) |
| **B-N10 Single posts from closed platforms** | | | | |
| Hand-picked Medium / Substack / dev.to / Hashnode posts; single Reddit or HN threads | Specific high-quality explainers or interview experiences | B1–B11 | free | link·pending (one URL at a time, never crawled) |

---

## 5. Field C: Core Mechanical (P2 degree track)

**Sub-areas and skill tags** (from V3 §9.4):

| Sub-area | Skill tags |
| --- | --- |
| C1 Engineering maths and physics | `engineering_maths`, `physics` |
| C2 Engineering mechanics and strength of materials | `engineering_mechanics`, `strength_of_materials` |
| C3 Theory of machines, vibrations, machine design | `theory_of_machines`, `vibrations`, `machine_design` |
| C4 Thermodynamics and applied thermal | `thermodynamics`, `ic_engines_rac` |
| C5 Fluid mechanics | `fluid_mechanics` |
| C6 Heat transfer | `heat_transfer` |
| C7 Materials and manufacturing, industrial engineering | `materials_science`, `manufacturing`, `industrial_engineering` |
| C8 Control, mechatronics, robotics | `control_systems`, `mechatronics_robotics` |
| C9 CAD, FEA, CFD and numerical methods | `fea_cad` |
| C10 GATE ME practice | `gate_me` |

### 5.1 Download (ship / ship_nc / verify)

| Resource | Sub-areas | Status | Since | Details |
| --- | --- | --- | --- | --- |
| MIT OCW core Mechanical (36 courses: 18.01, 18.02SC, 18.03SC, 18.031, 8.01SC, 2.001, 2.002, 1.050, 16.001, 2.080J, 2.003SC, 2.003J, 2.000, 2.004, 2.14, 16.06, 16.050, RES.2-008, 2.43, 2.06, 2.25, 2.29, 2.051, 2.51, 2.61, 2.007, 2.72, 2.008, 2.854, 2.830J, 2.800, 3.091, 3.012, 2.092, 2.12, 2.737) | C1–C9 | ship_nc | V3 | V3 §8.1 |
| MIT OCW bridge courses 2.086, 2.087; 18.06SC | C1, C9 | ship_nc | V1 | V1 §4 |
| *Engineering Statics* (Baker & Haynes) | C2 | ship_nc | V3 | V3 §8.2 |
| Cleynen *Engineering Thermodynamics*; BCcampus *Introduction to Engineering Thermodynamics* | C4 | ship; ship_nc | V3 | V3 §8.2 |
| Liburdy *Intermediate Fluid Mechanics*; *Applied Fluid Mechanics Lab Manual* | C5 | ship_nc; ship | V3 | V3 §8.2 |
| Dupen *Applied Strength of Materials*; Podut *Strength of Materials Supplement* | C2 | ship_nc; ship | V3 | V3 §8.2 |
| OpenStax *University Physics* 1–3; *Calculus* 1–3 | C1, C4 | ship; ship_nc | V3 | V3 §8.2 |
| LibreTexts Mechanical bookshelf (Roylance, Wierzbicki, Vibrations) | C2, C3 | per item | V3 | V3 §8.3 |
| TU Delft OCW Mech courses | C1–C9 | ship_nc (per course) | V3 | V3 §8.3 |
| Bar-Meir *Basics of Fluid Mechanics* | C5 | verify (GFDL) → link if it fails | V3 | V3 §8.2 |
| Mechanics Map (Penn State) | C2 | verify → link if it fails | V3 | V3 §8.2 |
| Textbook end-of-chapter problems; OCW psets and exams | C10 | per source | V3 | ScrapMethods §4.H |

### 5.2 Link only, from V3

| Resource | What it gives | Sub-areas | Access | Status | Since |
| --- | --- | --- | --- | --- | --- |
| Lienhard, *A Heat Transfer Textbook* (`ahtt.mit.edu`) | Best free heat-transfer text (personal use only) | C6 | free | link | V3 |
| Åström & Murray, *Feedback Systems* | Control systems | C8 | free | link | V3 |
| Control Tutorials for MATLAB & Simulink (Univ. of Michigan) | Hands-on controls | C8 | free | link | V3 |
| NPTEL core Mech: Engineering Mechanics, Strength of Materials, Kinematics/Dynamics of Machines, Machine Design, Thermodynamics, Fluid Mechanics, Heat Transfer, Manufacturing, IC Engines, RAC, Operations Research | Indian-syllabus lectures | C2–C7 | free | link | V3 |
| GATE ME past papers and answer keys (official organising-institute site for each year) | Timed core practice | C10 | free | link | V3 |
| Virtual Labs (`vlab.co.in`) | Simulated fluids, heat-transfer and machines labs | C3–C6 | free | link | V3 |
| Engineering Toolbox; MechaniCalc | Property tables, formulas, calculators | C2–C6 | free | link | V3 |

### 5.3 Link only, new in V4

| Resource | What it gives | Sub-areas | Access | Status |
| --- | --- | --- | --- | --- |
| **C-N1 Video explainers** | | | | |
| Learn Engineering (YouTube) | Animated explanations of machines, engines, mechanisms | C3, C4 | free | link·pending |
| The Efficient Engineer (YouTube) | Clear videos on mechanics, fluids, heat transfer | C2, C5, C6 | free | link·pending |
| **C-N2 Simulation, CAD and CFD learning** | | | | |
| MATLAB Onramp and Simulink Onramp (`matlabacademy.mathworks.com`) | Free intro to MATLAB and Simulink | C8, C9 | login | link·pending |
| Ansys Innovation Courses (Ansys learning site) | Free FEA and CFD courses with simulations | C2, C5, C9 | login | link·pending |
| SimScale learning (`simscale.com`) | Cloud FEA and CFD tutorials | C9 | login | link·pending |
| Autodesk Fusion for education (`autodesk.com/education`) | CAD/CAM learning and free student licence | C9 | login | link·pending |
| FreeCAD wiki and tutorials (`wiki.freecad.org`) | Open-source CAD | C9 | free | verify (could move to ship if CC BY) |
| OpenFOAM tutorials (official OpenFOAM sites) | Open-source CFD | C5, C9 | free | link·pending |
| **C-N3 Materials** | | | | |
| DoITPoMS (`doitpoms.ac.uk`) | Materials-science teaching packages | C7 | free | verify → link |
| **C-N4 SWAYAM / NPTEL course pages** | | | | |
| SWAYAM / NPTEL core Mech course pages by subject (C2–C7) | Credit-eligible courses aligned with Indian syllabi | C2–C7 | login | link·pending (pages only) |

---

## 6. Field D: Core CSE (P1 degree track; P2 SDE depth)

**Sub-areas and skill tags** (from V3 §9.4):

| Sub-area | Skill tags |
| --- | --- |
| D1 Discrete maths and probability | `discrete_maths`, `probability` |
| D2 Computer organisation and architecture | `computer_architecture` |
| D3 Operating systems | `operating_systems` |
| D4 Computer networks | `computer_networks` |
| D5 Databases | `databases` |
| D6 Theory of computation and compilers | `theory_of_computation`, `compilers` |
| D7 Programming paradigms and software engineering | `software_engineering` |
| D8 Distributed systems, performance, security | `distributed_systems`, `performance`, `security` |
| D9 GATE CS practice | `gate_cs` |

### 6.1 Download (ship / ship_nc / verify)

| Resource | Sub-areas | Status | Since | Details |
| --- | --- | --- | --- | --- |
| MIT OCW core CS (13 courses: 6.042J, 6.041SC, 18.404J, 6.045J, 6.035, 6.0001, 6.172, 6.824, 6.852J, 6.5660, 6.857, 6.829, 6.003) | D1, D4, D6–D8 | ship_nc | V3 | V3 §9.1 |
| MIT OCW core CS from V1: 6.1200J, 6.006, 6.046J, 6.5830, 6.1810, 6.033, 6.004, 6.005 (shared with field B) | D1–D5, D7 | ship_nc | V1 | V1 §4 |
| Peterson & Davie *Computer Networks: A Systems Approach*; Bonaventure CNP3 | D4 | ship | V3 | V3 §9.2 |
| *SICP* 2e | D7 | ship | V3 | V3 §9.2 |
| Nand2Tetris | D2 | ship_nc | V3 | V3 §9.2 |
| Levin *Discrete Mathematics*; Watt & Eng *Database Design* 2e | D1, D5 | verify → link if it fails | V3 | V3 §9.2 |
| CS50 SQL; Missing Semester | D5, D3 | ship_nc | V1 | V1 §5 |
| Software Engineering SE; Stack Overflow | D7 | ship (per item) | V2 | V3 §6.1 |

### 6.2 Link only, from V3

| Resource | What it gives | Sub-areas | Access | Status | Since |
| --- | --- | --- | --- | --- | --- |
| *Operating Systems: Three Easy Pieces* (`ostep.org`) | Standard free OS text; the authors ask people to link | D3 | free | link | V3 |
| CMU 15-445/645 Database Systems | Database internals, lectures | D5 | free | link | V3 |
| MIT 6.5840 Distributed Systems | Raft and MapReduce labs | D8 | free | link | V3 |
| *Crafting Interpreters* (`craftinginterpreters.com`) | Compilers by building an interpreter | D6 | free | link | V3 |
| Stanford CS143 / CS144 public pages | Compilers, networking labs | D4, D6 | free | link | V3 |
| NPTEL core CS: DBMS, OS, Computer Networks, Compiler Design, Theory of Computation, Computer Organisation, Discrete Maths | Indian-syllabus lectures | D1–D6 | free | link | V3 |
| GATE CS past papers and answer keys (official organising-institute site for each year) | Timed core practice | D9 | free | link | V3 |
| GeeksforGeeks GATE CS notes; Gate Overflow (`gateoverflow.in`) | Topic notes and discussed solutions | D9 | free | link | V3 |

### 6.3 Link only, new in V4

| Resource | What it gives | Sub-areas | Access | Status |
| --- | --- | --- | --- | --- |
| **D-N1 University courses** | | | | |
| Berkeley CS61A / CS61B / CS61C (`cs61a.org` and course sites) | Programming, data structures, machine structures | D2, D7 | free | link·pending |
| CMU 15-213 and the *CS:APP* site (`csapp.cs.cmu.edu`) | Computer systems from the programmer's view | D2, D3 | free (book paid) | link·pending |
| Kurose & Ross author resources (`gaia.cs.umass.edu/kurose_ross`) | Networking lectures, interactive problems | D4 | free | link·pending |
| **D-N2 Practical guides** | | | | |
| Beej's guides (`beej.us/guide`) | Network programming and C | D4 | free | link·pending |
| *The Linux Command Line* (`linuxcommand.org`) | Shell and Linux basics | D3 | free | link·pending |
| Use The Index, Luke (`use-the-index-luke.com`) | SQL indexing and performance | D5 | free | link·pending |
| **D-N3 Video lectures (Indian GATE / semester style)** | | | | |
| Neso Academy (YouTube) | Theory of computation, COA, OS, networks | D2–D6 | free | link·pending |
| Abdul Bari (YouTube) | Algorithms | D1 | free | link·pending |
| Gate Smashers (YouTube) | GATE CS topics: DBMS, OS, CN, TOC | D3–D6, D9 | free | link·pending |
| **D-N4 SWAYAM / NPTEL course pages** | | | | |
| SWAYAM / NPTEL core CS course pages by subject | Credit-eligible courses | D1–D6 | login | link·pending (pages only) |

---

## 7. Previously omitted, now restored as links (or kept out)

Earlier specs dropped these because they could not, or should not, be downloaded. V4 brings back every one whose **link** we may share. Everything below still goes through the share check (ScrapMethods §4.I.1) before a link is stored.

| Item | Where it was dropped | Why | V4 decision | Field |
| --- | --- | --- | --- | --- |
| SWAYAM | Earliest spec; V1 §2; V3 §2 | ToS forbid scraping or bulk download | **Course-page links only**, written by hand (title, coordinator, weeks, exam date, URL). Never fetched | A, B, C, D |
| NPTEL | V1 §6 | Contradictory licence | Link (already in V1–V3); V4 adds per-field course lists | A, B, C, D |
| e-PG Pathshala | Earliest spec; V1 §7 | Licence unconfirmed; out of persona scope | Licence check, otherwise link for management modules | A |
| Saylor | Earliest spec; V1 §7 | Terms not read | Read terms: ship Saylor-written parts if allowed, otherwise link | A |
| GATE past papers | V1 §7 | Out of scope | Link (restored in V3) | C, D |
| Medium, Substack, dev.to, Hashnode | V3 §5.4, §10 | No licence grant; ToS forbid bulk scraping | **Single hand-picked posts** as links | A, B |
| Reddit, Hacker News | V3 §10 | API terms; no content licence | Single threads as links, rarely | A, B |
| Quora, LinkedIn | V3 §10 | ToS forbid scraping | Single public posts as links, only if the share check passes | A, B |
| Grinstead & Snell | V1 §7 | Out of scope | Verify (GFDL); else link | B |
| QuantEcon | V1 §7 | Out of scope | Ship candidate for statistics and data (reconfirm licence) | B |
| Google SRE Workbook (BY-NC-ND) | V3 §7.4 | ND licence | Link (already in V3) | B |
| ISLR, *Python Data Science Handbook*, MML, Murphy PML, OSTEP, Lienhard | V1 §6, V3 §8.4, §9.3 | Free to read, not open | Link (already in V1/V3) | B, C, D |
| Project Gutenberg | V1 §7 | Out of scope (GRE/CAT reading) | **Stays dropped**: no match to the four fields | — |
| Wiktionary | V1 §7 | Out of scope | Stays dropped | — |
| PRS Legislative Research | V1 §7 | UPSC goal, not our personas | Stays dropped (revisit if a UPSC persona is added) | — |
| The Turing Way | V1 §7 | Research goal, not our personas | Stays dropped (revisit for a higher-studies persona) | — |
| LaTeX guides | V1 §7 | Out of scope | Stays dropped | — |
| NCERT, IGNOU | Earliest spec | Out of scope | Stays dropped (revisit for a UPSC persona) | — |

---

## 8. Coverage check by field

✓ = at least one source. "Gap" = nothing yet.

| Field | Sub-area | Download | Link |
| --- | --- | --- | --- |
| A | A1 Opportunity, customer discovery | OCW 15.390, Swanson, Open Practice Library | YC, Steve Blank, *The Mom Test*, edX Entrepreneurship 101 |
| A | A2 Business model, lean | OpenStax *Entrepreneurship*, BMC/Lean Canvas (verify) | PG essays, *Lean Startup* |
| A | A3 Product, PM | OCW 15.783J/2.009, GitLab Handbook, Scrum Guide, PM SE | SVPG, Lenny, *Shape Up*, *Inspired* |
| A | A4 Marketing, sales | OCW 15.835, 15.387, OpenStax *Marketing* | a16z, First Round, Product Hunt |
| A | A5 Finance, fundraising | OCW 15.431, 15.391, OpenStax *Accounting* | YC SAFE, Carta Learn, Seed Fund Scheme |
| A | A6 Legal, IP, compliance | OCW 15.615 | MCA, IP India, DPIIT, Stripe Atlas |
| A | A7 Pitching, negotiation | OCW 15.665, 15.279 | YC Startup School, Sequoia business plan |
| A | A8 Indian ecosystem | — **gap**: no openly licensed Indian ecosystem text | Startup India, AIM, NASSCOM, MeitY, BIRAC, Wadhwani |
| B | B1 Python | CS50P, OCW 6.100L, OpenStax Python | Python tutorial (verify), NPTEL |
| B | B2 Maths and statistics | OCW 18.05/18.650/18.06SC, Think Stats, Cross Validated | 3Blue1Brown, StatQuest, MML |
| B | B3 DSA | OCW 6.006, Erickson, cp-algorithms, Exercism | LeetCode, NeetCode, Striver A2Z, CSES |
| B | B4 SQL (timed) | CS50 SQL, SQL Murder Mystery, SO `sql` | SQLBolt, PGExercises, StrataScratch, DataLemur |
| B | B5 Web | Full Stack Open, CS50 Web, Web-Dev-For-Beginners | MDN (verify), Odin |
| B | B6 Systems, tooling | Missing Semester, Pro Git, OCW 6.1810 | Cloud learning paths |
| B | B7 ML | OCW 6.036, ML-For-Beginners, Distill | CS229, Andrew Ng, scikit-learn docs |
| B | B8 DL, LLMs | D2L, HF LLM Course, OCW 6.S191 | CS231n, CS224n, fast.ai, Karpathy |
| B | B9 Analytics project | OCW 15.071, Data-Science-For-Beginners | Kaggle, Mode SQL |
| B | B10 Interview prep | Tech Interview Handbook, CIU | Pramp, Exponent, interviewing.io, levels.fyi |
| B | B11 System design | System Design Primer | SRE book, ByteByteGo, Hello Interview, DDIA |
| C | C1 Maths, physics | OCW 18.01–18.03SC, 8.01SC, OpenStax | 3Blue1Brown |
| C | C2 Mechanics, SoM | OCW 2.001/2.002, Statics, Dupen | NPTEL, The Efficient Engineer, Ansys |
| C | C3 Machines, vibrations, design | OCW 2.003SC, 2.007, 2.72 | NPTEL, Learn Engineering |
| C | C4 Thermo, applied thermal | OCW 16.050, 2.61, Cleynen | NPTEL, Virtual Labs |
| C | C5 Fluids | OCW 2.06, Liburdy, lab manual | The Efficient Engineer, OpenFOAM |
| C | C6 Heat transfer | OCW 2.051, 2.51 | Lienhard, NPTEL |
| C | C7 Materials, manufacturing | OCW 3.091, 2.008, 2.854 | DoITPoMS, NPTEL |
| C | C8 Control, mechatronics | OCW 2.004, 2.14, 2.737 | Åström & Murray, CTMS, Simulink Onramp |
| C | C9 CAD, FEA, CFD | OCW 2.092, 2.086, 2.29 | Ansys, SimScale, Fusion, FreeCAD |
| C | C10 GATE ME | OCW psets, textbook problems | GATE ME papers |
| D | D1 Discrete maths, probability | OCW 6.1200J, 6.042J, 6.041SC | Abdul Bari, NPTEL |
| D | D2 Architecture | OCW 6.004, Nand2Tetris | CS61C, CS:APP, Neso Academy |
| D | D3 OS | OCW 6.1810 | OSTEP, Gate Smashers |
| D | D4 Networks | Peterson & Davie, CNP3 | Kurose-Ross, Beej, CS144 |
| D | D5 Databases | OCW 6.5830, CS50 SQL | CMU 15-445, Use The Index Luke |
| D | D6 TOC, compilers | OCW 18.404J, 6.045J, 6.035 | *Crafting Interpreters*, Neso Academy |
| D | D7 Paradigms, SE | SICP, OCW 6.005 | CS61A/B |
| D | D8 Distributed, security | OCW 6.824, 6.5660, 6.172 | MIT 6.5840 |
| D | D9 GATE CS | OCW psets | GATE CS papers, Gate Overflow |

**Gap:** A8 has no downloadable source. Indian ecosystem information will come only from official government links, with our own summaries.

---

## 9. Before anyone scrapes (V4 additions)

V3 §12 and V1 §9 still apply. Add:

1. Run the **share check** (ScrapMethods §4.I.1) on every `link·pending` row. Record the per-host result in `config/share_rules.yaml`, then change the status to `link`, or move the row to `logs/excluded.jsonl`.
2. Check the licences of the `verify` rows that could move to ship: Google ML Crash Course, Python docs, pandas, scikit-learn, PyTorch tutorials, MDN, FreeCAD wiki, DoITPoMS, QuantEcon, Grinstead & Snell, Saylor, e-PG Pathshala.
3. Pick the actual SWAYAM and NPTEL courses for each field by hand (title, coordinator, weeks, exam date, URL). Store links only.
4. Choose the single posts from Medium, Substack, dev.to, Reddit and HN by hand. Each must pass the share check.
5. Find the official GATE ME and GATE CS pages for recent years. The organising institute changes every year, so record the year with each link.
6. Add the `field` tag (`entrepreneurship · sde_aiml · core_mech · core_cse`) to every manifest row, link record and info file (ScrapMethods §7.6).
