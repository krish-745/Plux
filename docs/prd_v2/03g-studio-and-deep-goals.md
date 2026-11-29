---
part: 03g
title: Studio and the deep goals
owner: product-lead
read_when: "You build or grade work that a multiple-choice question can't test (design, founder, UPSC mains, quant reasoning), or you need what makes Quant, Designer, Founder, UPSC and higher studies deep"
---

# 3g. Studio and the deep goals

Decided by the product lead on 2026-11-29: Quant, Designer (UX, UI and AX) and Founder are targeted Deep (declared only once KG-02's readiness report passes), UPSC gets stronger, and we collect whatever data that needs. The goals and their depth rule are in `02` §2.3. This part covers how students in those goals learn, practise and prove skills, given that a design or founder skill can't be proven by multiple choice. Requirements are R-355 to R-372 (`05d`). Sizes are [untested] estimates.

Source tags as in `research/`: *seen* = page or abstract read; *lead* = search result only, so check it before it reaches the report.

## 1. The grading rule for open work

**What the evidence says.**
- Model judges are weak at open critique. GPT-4o found 21% of the usability issues experts found, and its repeat runs agreed at κ 0.50 (arXiv 2506.16345, *lead*).
- Model feedback on UI screens is still below designers (UICrit, UIST 2024, arXiv 2407.08850, *seen*).
- Holistic essay scoring reaches about QWK 0.6 against people (arXiv 2604.00259, *seen*). Another study found low agreement and unstable repeat runs (arXiv 2508.02442, *seen*).
- Pitch scores track investors only loosely (ρ about 0.5, *lead*).

So we never let a model's open opinion be the proof. Four rules:

| ID | Rule |
| --- | --- |
| STU-01 | **Known answer first.** We build the artefact, so we know what's wrong with it: a screen with planted flaws, an interview script with planted leading questions, a customer with hidden facts, a market with a hidden fair value. Grading is "which planted items did the student find or fix?" Code checks a fix by measuring the changed artefact. A model is used only to match the student's free text to the planted list. That's classification, which is far more reliable than open scoring |
| STU-02 | **Code checks every number and everything measurable**: contrast, target size, spacing, unit economics, P&L, word count, structure, and the final answers in a proof problem |
| STU-03 | **Open rubric scores show as "Practised", never "Proven"**, until that task type's grader agrees with people: κ ≥ 0.6 and exact agreement ≥ 65% on 50 human-labelled pieces, reported together. Then the task gets proof weight 0.6 (`04e` §4). Rubrics use an anchored 0 to 5 scale with reference examples, graded 3 times, counting only when the gradings agree (M5's rule) |
| STU-04 | **Outside evidence counts after a viva.** A shipped app, a design file export, logged customer interviews or a landing page's sign-up count is logged as outside proof (medium weight), and confirmed by a project viva (M8) |

## 2. Studio: where students make things

Studio is a **tab inside Arena** (`03` §3.14), not a seventh place. Each task opens with a one-line brief at the top, the workspace in the middle and Plux in the dock. It ends with a report card. All of it runs offline, and screens are drawn from JSON specs by our components, never from model-written HTML (BT-12).

| Workspace | What the student does | Used by |
| --- | --- | --- |
| **Canvas** | Edits a screen built from our own components (frames, text, buttons, inputs, colour and type tokens); draws flows as screens joined by arrows. Code measures contrast, target size, spacing-grid fit, alignment and type scale live | Designer, Founder (landing page) |
| **Pad** | A structured document with named sections, a word counter and structure detection | Critique, interview script, SOP, mains answer, proof working, decision memo |
| **Sheet** | A small spreadsheet with formulas; code recomputes every cell | Unit economics, runway, market sizing, CSAT data questions |
| **Talk** | Role play and interviews (M5, M6), with a transcript and a rubric report | Customer, investor, interview board, professor, probability interview |
| **Game** | A real-time exercise with a clock | Market-making (M20), mental maths sprint (M21) |

**STU-05 The report card.**
- What code checked, pass or fail per check, each with the place on the artefact it refers to.
- What the rubric said, with its status: Practised, or Counts once the κ gate has passed.
- One next step.
- It saves to the Notebook (`03` §3.15) and moves the cards it proves.

## 3. New modalities, M12 to M23

These add to MOD-10 (`03` §3.3); MOD-11's defaults per goal are in §4 below.

| ID | Modality | Goal | What happens | Graded by | Strength |
| --- | --- | --- | --- | --- | --- |
| M12 | **Fix this screen** | Designer | A screen with 3 to 6 planted flaws (failing contrast, small targets, broken grid, no error state, unclear primary action). The student fixes it on Canvas | Code measures each fix (WCAG 1.4.3: 4.5:1 for text, *seen*; target size per WCAG 2.5.8; grid and alignment tolerances) | Strong |
| M13 | **Heuristic critique** | Designer | The student lists issues on a planted screen, with severity, against Nielsen's ten heuristics | Model matches each issue to the planted list; code scores recall and precision; severity is a rubric | Strong on recall; severity is Practised until its κ gate |
| M14 | **Flow redesign** | Designer (UX) | Given a brief and today's flow, the student draws a new flow and writes a rationale | Code checks steps, dead ends, error and empty states, back paths; rubric for the rationale | Medium |
| M15 | **Design for an agent (AX)** | Designer (AX) | The student writes a tool description, a confirmation step before an irreversible action, and failure and hand-off states for a narrow agent | **Scripted runs against our own agent harness**: does the agent call the tool correctly, confirm before acting, and hand off on the planted failures? Checked by code on outcomes | Strong |
| M16 | **Numbers case** | Founder, consulting | Unit economics (CAC, LTV, payback), runway and market sizing in Sheet, with stated assumptions | Code recomputes every cell and checks that assumptions are stated; a rubric for whether the assumptions are sensible | Strong on numbers |
| M17 | **Customer interview** | Founder | Part 1: rewrite a script with planted leading, hypothetical and pitching questions (Mom Test principles). Part 2: interview a simulated customer who holds 5 hidden facts | Part 1: match to the planted list. Part 2: **code counts which hidden facts surfaced** and flags pitching turns | Strong |
| M18 | **Decision case** | Founder | A short case with an expert's decision and reasons, written by the team or taken from an openly licensed case. The student decides and justifies | Code compares the decision with the expert's; rubric for the reasons | Medium |
| M19 | **Pitch to a panel** | Founder | A 3-minute pitch, spoken or typed, to two investor characters who probe | Rubric | Practised only (weak evidence) |
| M20 | **Market-making game** | Quant | Quote a two-sided market against simulated order flow with a hidden fair value; update and skew for inventory | Code: P&L, spread discipline, inventory risk, update speed | Strong |
| M21 | **Mental maths sprint** | Quant, UPSC CSAT | 80 four-option arithmetic items in 8 minutes; no going back; +1 right, −1 wrong (the reported "80 in 8" format, *lead*) | Code | Strong |
| M22 | **Proof problem** | Quant | 1 to 4 written problems in probability, combinatorics or game theory, with full working in Pad (the campus written-test style, *lead*) | Code checks the final answers; rubric for the reasoning | Medium |
| M23 | **Mains answer** | UPSC | A 150 or 250 word answer in Pad within a word limit (M7, extended) | Code checks word count, structure (intro, body, conclusion) and coverage of what the question asks; rubric for content | Practised until its κ gate |

## 4. Each deep goal: map, learn, prove, mock, data

| Goal | Goal map | Learn | Prove (offered first) | Goal-level mock | Data to collect | Size |
| --- | --- | --- | --- | --- | --- | --- |
| **Quant** (SCO-17) | A goal node over the ~300 quant-related skills already in the seed, plus new nodes: estimation, market making, options basics, betting and Kelly | Board probability scenes; worked solutions; Plux talks through each puzzle | M1 and M3 from item families, M21, M20, M22, M5 (a probability interview by voice) | **Quant online test**: an 8-minute mental maths sprint, 15 probability and expected-value items, sequences, then a market-making round | Item families we write ourselves (dice, coins, cards, urns), with exact answers by `fractions` and SymPy, cross-checked by enumeration or Monte Carlo. **No items from copyrighted books** (*Heard on the Street*, Mosteller and Zhou are treated as all rights reserved). Firm formats from public candidate reports, labelled "reported". The 8 quant interviews, as counts | 3 days |
| **Designer: UX, UI, AX** (SCO-14) | The design graph (71 skills) plus a **UX research** branch and an **AX branch** (~12 skills: tool and capability descriptions, confirmation and undo, failure and hand-off, showing uncertainty, conversation design) | Measured Board scenes; worked before-and-after redesigns; a studio critique with Plux | M12, M13, M14, M15, M8 (portfolio viva), STU-04 outside work | **Design exercise**, 45 minutes: critique a planted screen, fix it, write the rationale | **30 planted-flaw screens** built from our own components (no copyrighted screenshots), each with an expert issue list from the team's designer; 50 human-labelled critiques for the κ gate; 10 AX scenarios with scripted test conversations | 4 days |
| **Founder** (SCO-13) | The founder graph (69 skills) plus a numbers branch (unit economics, runway, sizing, pricing) | Short cases; worked interview transcripts; Board scenes on the numbers | M16, M17, M18, M19 (practice), outside steps (talk to 5 customers, logged), M8 | **Founder day**: a 15-minute numbers case, a customer interview with hidden facts, a 3-minute pitch | **10 simulated customers** with hidden facts; **20 decision cases** with expert answers; the **incubation cell, clubs, competitions and events** as seed data with neutral names (§5) | 3 to 4 days |
| **UPSC** (SCO-16) | A general-studies outline, CSAT, an optional-subject chooser, and the interview | Links to NCERT (link only: NCERT text is copyrighted, so we never redistribute it); our own summaries; NIOS material only where its file says CC BY-NC-SA | Prelims and CSAT mocks (M4) with negative marking; M21 for CSAT numeracy; M23; M5 (the interview board) | **Prelims format**: GS paper I (100 × 2 marks, −1/3 per wrong answer) and CSAT (80 × 2.5 marks, −0.83, qualifying at 33%). These figures are from coaching sources (*lead*); check them against the official notification | Official past papers and answer keys **only once their reuse terms are confirmed**; until then, items we write in the official format. Optional-subject choices from the annual reports (verify first). 50 human-labelled mains answers for the κ gate | 3 days |
| **Higher studies** (SCO-15) | GATE CS = the CSE graph; MS = GRE quant, a research-skills branch and the SOP | Board; worked SOPs; a paper-summary walkthrough | GATE: M3 and M4 from the CSE bank plus official papers (licence checked). MS: GRE quant from the quant families, an SOP in Pad (rubric), a professor role play (M6) | **GATE-format mock**; GRE quant section | GATE past papers and keys (terms checked); **faculty pages** with neutral names (§5) | 2 days |

**Where each card's data comes from (2026-11-29).** `docs/sources/deep-goals/source-map.yaml` maps every card to its sources, card by card. It covers learn, prove and mock material, each source's licence and status, the collection method, and a generation spec wherever no open source has answers. T041 (stream 3) collects it and T034 loads it (R-378). What the check found:
- **UPSC:** its website policy allows reuse only "after taking proper permission". Official papers stay links, and prelims items are written by us in the official format until the product lead's ask is answered.
- **GATE:** the 2026 organiser site has papers and keys but states no reuse terms, so they stay links too.
- **NIOS:** shows no open licence, so it's link only.
- **Options basics:** this learn gap is filled by MIT OCW 15.401 (CC BY-NC-SA).
- **Founder (a finding, not a decision):** the target stays Deep, but the count is **8 of 12 cards code-graded (67%)**, under the 80% bar. The route to 10 of 12 (83%):
  - make `framing_a_problem` a known-answer case pick;
  - count viva-checked outside work (STU-04) as graded proof for `first_version`, which is the product lead's call.
  - `picking_a_segment` rests on historical-outcome cases, so it is soft.
- **Designer:** reaches Deep at exactly 80% (12 of 15). That needs the team's designer to write the 30 planted-flaw issue lists, and the `laws_of_ux` keys (model-written, anchored to a cited sentence, 10% checked by a person) to be accepted as code-graded. Without that it's 73%, which is Strong.
- **People are the bottleneck:** 312 labels and checks, in 7 days. There are no permission asks: the licence pass on 2026-11-29 made UPSC and GATE papers, OpenStax and the PAIR guidebook link-only, under the PS's rule of public institute information, open licences or consented data only (T041). The order to do them in is in the map's `fit_before_6_dec`.

**MOD-11 additions (defaults).**

| Goal | Offered first | Also offered |
| --- | --- | --- |
| Quant | M21, M3, M20, M5 (probability) | M22, M4, M11 |
| Designer | M12, M13, M15, M8 | M14, M9 |
| Founder | M16, M17, M8 | M18, M19, M6 |
| Civil services | M4 (prelims and CSAT), M21, M23 | M5, M9 |

The student's own record still adjusts these, and MOD-12 holds: any modality can be asked for.

## 5. Campus data, and how it stays anonymous (KG-09)

Yes, we collect it. It's public, it makes Appendix A personas 2 and 4 real, and the agreed citation rule already covers it (`10` §10.1c, brain `constraints.data.institute`).

| Data | What we collect | What ships |
| --- | --- | --- |
| Faculty | Research areas and keywords, open positions, courses taught | **"Prof. A (machine learning, robotics)"**: a neutral label, areas and courses by code. No names, photos, paper titles or links, because any of those can identify the institute |
| Incubation cell | Programmes, application cycles, eligibility, what each stage asks for | "The entrepreneurship cell", with its programmes and dates |
| Clubs and competitions | Domain, activities, recruitment season, flagship events | "The robotics club", "a design club", "an annual hackathon", with month and domain |
| Events and calendar | Placement season, internship drives, fests | Months only, as plan constraints |

**The rules:**
- Real snapshots and the mapping from labels to real names stay in the gitignored private folder.
- `scripts/anonymity-check.sh` runs on the **uncompressed** seed, because it can't read inside archives (`10` §10.5).
- The buddy says plainly that clubs and the incubation cell sit outside what it tracks (Appendix A persona 4).

Owner: tech-1 (stream 4) collects and loads it, reusing stream 3's scraper (T034).

## 6. Evals

| Mechanism | Eval | Bar* |
| --- | --- | --- |
| Planted-flaw tasks (M12, M13, M17 part 1) | A reference solver finds every planted item; a blank answer scores 0; a fix that breaks another check fails | 100% |
| Matching free text to the planted list | 100 student-style answers labelled by a person | Accuracy ≥ 0.9 |
| Hidden-fact customer (M17 part 2) | A scripted good interviewer surfaces at least 4 of 5 facts; a pitching interviewer surfaces at most 1 | Both hold, pass^3 |
| AX scripted runs (M15) | A known-good and a known-bad design per scenario | Good passes, bad fails, 10 of 10 |
| Market game (M20) | Same seed gives the same flow; a zero-skill quoter loses money; a fair-value quoter beats it | Deterministic; ordering holds |
| Item families (quant, CSAT) | Exact answer against enumeration or Monte Carlo | 100% agree, or the item is dropped |
| Rubric graders (M13 severity, M14, M18, M19, M22, M23) | κ and exact agreement on 50 human labels per task type | κ ≥ 0.6 and ≥ 65% before proof weight |

Bars marked * are first guesses, and the ratchet raises any bar met twice. These rows join `06` §6.9.

## 7. Order, and what to cut first if time runs out

The total is about 15 to 17 working days of work across streams, against 7 days left. That only fits if 4 or 5 people work in parallel.

**Build order:**
1. Quant: cheapest and the most provable.
2. Designer M12 and M15: code-graded.
3. Founder M16 and M17.
4. UPSC prelims and CSAT mocks.
5. The rubric graders and their κ gates.
6. M14, M18, M19 and M23 polish.

**If we must cut** (the product lead decides; nothing is cut yet):

| Cut | Saves | Costs |
| --- | --- | --- |
| M19 pitch panel | ~1 day | A founder demo beat; it's weak evidence anyway |
| M14 flow redesign | ~1 day | UX depth; M12 and M13 still prove UI |
| M22 proof problems | ~0.5 day | Graviton-style practice |
| The κ gate for M23 | ~1 day of labelling | Mains answers stay Practised; UPSC stays "Strong", not Deep |
