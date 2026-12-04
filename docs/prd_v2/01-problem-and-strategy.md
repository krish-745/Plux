---
part: 01
title: Problem and strategy
owner: product-lead
read_when: "You need the why: the problem, what students told us, the market, our thesis and moat, the north star"
---

# 1. Problem and strategy

## 1.1 The problem

Adobe's brief names it: every student arrives with a different background and leaves with a different ambition, but the degree is one-size-fits-all, and students work out the rules and the route through seniors and word of mouth (`docs/PS.md` §1).

The v2 brief adds a sharper edge: **students can't keep up with what the market now asks for, and often don't learn the latest skills** (`mvp_v2 prompt`, Problems 1). Two forces make this worse in 2026:

- **The skills move faster than the syllabus.** A course designed five years ago teaches the fundamentals well and the current tools late, so the gap is filled by YouTube, free courses and AI chat, in no order and with no check.
- **AI changes which skills are worth having.** Students hear that junior roles are being automated and don't know what to do about it (§1.6).

## 1.2 What 30 students told us

Source: 30 interview transcripts in two rounds (20 and 10) supplied by the product lead on 19 Nov, coded in `research/01_users_psychology.md` §1 (pain points P1 to P19, anonymised records). **All counts in this PRD trace to that table; when a round is added, re-run it there, then grep this folder for "of 30" and the P-numbers to update them.** No names, grades or projects appear here.

**Who.** 7 computing family, 4 maths and computing, 6 economics, 13 core engineering (one Chemical). Years 2 to 5; no first-years. Goal families overlap: software or tech 12, quant or finance 8, higher studies 7, AI 6, product or founder 4, MBA or CAT 3, consulting 3, **UPSC 2, design 0**. Round one used a goal-screening script; round two asked about format, self-checks, dropped work and what they want from an AI buddy, mostly in Hinglish or Hindi.

| # | Finding | Count | What it means for the product |
| --- | --- | --- | --- |
| P11 | **Learning starts and stops: the strongest pattern.** Dropped something they started, often two or three times | 9 of the 10 asked in round two | The default unit must be small enough to start on a bad day, and **restarts must be cheap and shame-free**: a dropped topic resumes where the evidence says (R-164) |
| P1 | **Practice stops when the week fills** | Round one: 4 of 5 asked did zero problems last week; campus roles, clubs and deadlines in both rounds | Plans survive busy weeks at a small dose and bend around meetings (campus weather, OUT-12) |
| P8 | **Real progress happens off-system** | 23 of 30 | Outside evidence must come in and be checked (proof wallet, OUT-10) |
| P6 | **Almost nobody takes mocks** | 1 of the 8 who talked about mocks | Timed mocks and mock interviews are the missing modality (`03` §3.3) |
| P16 | **Self-checks are home-made**: a project, a test site, asking AI to quiz them; nobody has an outside check that says where they stand | 9 of round two described one | An honest outside check (rapid fire, mocks) is itself a reason to use Plux |
| P9 | **AI is the first tutor, and it disappoints** | Round two: 7 of 10 use AI as a main tool; 2 said AI questions are too basic or don't match their course | **Course-pattern practice** from the institute's own papers is our clearest edge over a chatbot (R-165) |
| P3 | **Goals move** | 10 of 30, plus 2 who shifted within a field; 4 vague | Journeys, explore-then-converge and Just talk are core (PRN-04) |
| P5 | **Fundamentals have gaps students may not see** | 2 of the 4 given a quick check missed a basic their goal needs | Test, don't trust (PRN-01); rapid fire |
| P7 | **CGPA matters late** | 6 of round one had a target above their CPI; 3 of round two said grades now hold them back | CPI runway (R-142) |
| P10 | **Courses rarely feel useful to the goal** | 6; mostly the 9 of 30 who are branch switchers | Fit band computed from courses **and real hours** (`02` §2.4) |
| P13 | **Exams stack up with no plan** | 6 | Exam timelines against the semester (MOCK-01) |
| P14 | **Finding a professor is luck** | 6 worked with one, found by cold calls, favourites, LinkedIn or family | Faculty match from seeded public pages |
| P17 | **Big topics overwhelm, so they get avoided** | 3 | Bite-sized units; the Board splits a big card into steps |
| P18 | **Setbacks and learning alone end practice** (a falling rating, not being picked, nobody alongside) | 3 | No public ratings that can fall; a study pair (BUD-01) |
| P19 | **Money limits structure** (no paid courses; a UPSC batch that costs too much) | 2 | A free, structured plan is the product; **try before you pay** sprints for UPSC and CAT (R-166) |
| P12 | **Career myths go unchecked** | 2 | Just talk answers with sources |
| P15 | **Code-mixing is normal** | Most of round two in Hinglish or Hindi | Hinglish conversation (`03` §3.4) |

**What students asked for, unprompted** (round two): a plan that bends around meetings; daily tracking with honest, even harsh, feedback; practice in their own course's pattern; a check of their plan against what seniors did; and one said daily voice chats with an AI that knew his goals were the best guidance he'd had. Three doubted any tool can fix consistency, which is the bar we have to clear.

**Market shift, not panic.** Nobody was asked about AI fear. What showed up was pressure to keep up: one moving to end-to-end ML because companies want it, one feeling pushed to learn new stacks (`research/01` §2.4).

Caveats: 30 students at one institute; round one screened goals and did not probe pain, so many pain points are inferred from behaviour. No first-years, no current backlog, no design goal, a thin UPSC base (2). The survey is at zero responses. A third round on these gaps is Q-INT in `10`.

## 1.3 The market

From a web scan on 2026-11-19 (sources in `research/` and below). Company figures are self-reported unless marked.

- **The best evidence for AI tutors comes from narrow, well-designed ones.** A Harvard randomised trial of a purpose-built tutor in one physics course (Kestin, Miller et al., *Scientific Reports*, 2025) is the most cited result. We could not open the paper to confirm the effect size.
- **Access is not learning.** The largest independent trial of a mass-market tutor, Khanmigo (NBER w35620, 18 schools, two years), found about 0.14 SD for a full year of use. The median student used it on only a third of practice days. The authors say engagement is the binding constraint. **For us this is important background**, from one trial elsewhere: there, the tutor's quality was not the bottleneck; getting students to come back was.
- **General AI tutors don't know your institute.** ChatGPT Study Mode, Gemini Guided Learning (LearnLM) and Claude's learning mode all teach Socratically and adapt to level. None knows the syllabus, the credit rules, the calendar or the past papers.
- **Indian test prep sells mock tests, not adaptive teaching.** UPSC apps sell test series. Placement prep sells courses and guarantees, with many user complaints about the guarantees.
- **AI mock interviews mostly score delivery** (filler words, pace, keywords). Few score the content of the answer against a stated rubric, and none ties the questions to the student's own courses and projects.
- **Duolingo shows the game layer works at scale**, and also where it breaks: its 2025 "AI-first" announcement caused a public backlash. Students like a playful product; they distrust one that feels like it is replacing people.

## 1.4 White space

What none of them do, and what we can:

1. **A plan inside the student's real degree.** Courses by code, credit caps, prerequisites, semester offerings and the exam calendar, tied to a career goal.
2. **Mastery from evidence, not usage.** A visible bar on every skill, proof states, and the kind of test the goal itself uses.
3. **Mock interviews scored on content**, about the courses the student took and the projects they built, in the language they think in.
4. **One product for many goals**, including the ones placement prep ignores (higher studies, civil services, finance).
5. **Honest numbers.** We report what our evals measured and what they didn't.

## 1.5 Thesis and moat

**Thesis (kept from v0.2): proof is the currency.** The plan is built from proof, sessions exist to produce proof, and readiness is the weighted sum of proof.

**v2 adds: a deterministic core with a living surface.** Our internal brief bets that most teams will arrive with a good core loop and that we win on what sits around it. That is our assumption, not Adobe's weighting: the rubric scores the loop and gives no novelty bonus, so the core has to win on its own first, and every surface feature has to show a measured outcome (R-390).

| Layer | Who does it | Why it is hard to copy |
| --- | --- | --- |
| **Ground truth** | Code over the institute's graph: courses, rules, calendar, past papers, about 4,900 questions [built] | Months of scraping, OCR and tagging; every edge has a source and a status (D004, D013) |
| **The engine** | Code: belief per micro-skill, proof rule, struggle detection, review ladder, CP-SAT planner [built] | Tested on simulated students with hidden truth (D017, D019) |
| **The data** | Every action is an event (PRN-09): attempts, time, hints, confidence, swipes, voice turns, skips, returns | The more we log per minute of use, the better the engine calibrates. This is the flywheel |
| **The experience** | The LLM and the voice: character, conversation, generated lessons, role play, explanations | Taste, copy and psychology, checked by blind review and real students |

**The flywheel.** Richer events give better calibration. Better calibration gives plans that feel right ("it knew what I didn't know"). Plans that feel right bring the student back. Coming back makes more events. The Khanmigo trial says the weak link is "coming back", so the game layer is not decoration: it is what feeds the engine.

## 1.6 AI anxiety as a product problem

Students worry that AI will take the jobs they are training for. A product that ignores this feels out of touch. One that exploits it ("learn AI or be replaced!") is manipulative. Our stance (PRN-11): **name the fear, show the evidence, give a plan.** Features are in `03-experience.md` §3.11.

## 1.7 North star

**Product north star (v2): proofs that survive their first review, per active student-week** (`research/03` §3.8). It joins learning (a proof), retention of the skill (it survived a review), and engagement (they came back for the review). "Active week" means at least one check that week, so idle students can't be counted out. It replaces v0.2's "readiness gained per week", which rewards proofs that are later forgotten. Needs real use, so it is **reported, not targeted**, until we have students.

**Built-in headroom (the brief's OQ on a north star "so high our own approach won't reach it").** On simulated students we know the true mastery (the hidden truth files in `evals/`). An **oracle** planner that knows it exactly gets the most possible in the same hours. Every engine and plan score is reported as an **oracle share**:

> oracle share = (ours − baseline) ÷ (oracle − baseline), same students, same hours

The bar is **0.9 of the oracle** [untested; a hypothesis, undefined when the oracle and the baseline tie]. We expect to sit well below it, so every round has measured room to climb, and the number can't be gamed by an easier test set.

**Same-model baselines.** The same suites run on the same GPT-5.6 model and effort through two simpler systems: a **plain model** (profile and notes pasted into one prompt, no engine; roughly a weaker competing entry) and **no model** (our engine alone). The gap to the plain model is our lift, shown per suite (`06` §6.4).

**Input metrics** (the levers under the north star): time to a stable first plan, proof-days per week, evidence events per active minute (more events is not better calibration by itself), calibration error, plan validity, share of sessions ending in a check. Targets and checks: `06-measures-and-evals.md`.

We still do not use streak length or time in the app as success measures (v0.2 §13). They are levers, not outcomes.

## Sources

- `docs/PS.md`; `mvp_v2 prompt` (product lead, 2026-11-19); interview transcripts (not in the repo)
- NBER working paper w35620, https://www.nber.org/papers/w35620
- Kestin, Miller et al., *Scientific Reports* 2025, DOI 10.1038/s41598-025-97652-6
- LearnLM, arXiv 2412.16429
- ChatGPT Study Mode, https://techcrunch.com/2025/07/29/openai-launches-study-mode-in-chatgpt
- Duolingo backlash, https://www.fastcompany.com/91338068
- Mock interview tools, https://blog.google/outreach-initiatives/grow-with-google/interview-warmup/ and https://www.g2.com/products/final-round-ai/reviews
