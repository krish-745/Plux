---
track: 01 users and psychology
feeds: PRD v2
status: research draft, 2026-11-19
inputs: 30 student interviews in two rounds (read in-session, not committed), mvp_v2 brief, LLM_v2 spec, PS Appendix A, evals/students (wbs/2.1), evals/cohort/DESIGN.md (wbs/2.2), I-505
---

# Users and psychology: what students need, and how we model them

## In one screen

1. **The interviews show three patterns again and again.** Learning starts and stops. Real progress happens outside any system. Goals move.
   - 9 of the 10 students asked in round two had dropped something they started, often more than once.
   - 4 of the 5 asked in round one did zero practice problems last week.
   - 23 of 30 described real work that no course or app records.
   - 10 of 30 had changed goals since joining, and 2 more had shifted within a field.
2. **Fundamentals have gaps students may not see.** The interviewers' quick checks were the only measured data. 2 of 4 students who got them could not explain a basic idea (a SQL join, or process versus thread) that their goal depends on. Nobody was asked to rate themselves first, so overclaiming is our inference. The papers say self-assessment is unreliable. Funda should never let a claim set the next step on its own.
3. **Almost nobody takes mock tests.** Of 8 students who talked about mocks, only 1 takes them (a CAT test site that breaks down time per question). The gap appears in every goal family. Timed mocks are the most-needed modality in the interviews.
4. **9 of 30 are switchers**: a core-engineering branch with a software, ML, robotics or product goal. One is a Chemical student, and his real pull is robotics, not software. His light course load gives him more free hours than a CS student. So fit depends on hours as well as courses. It should be a number that code works out, and it should change the plan's shape.
5. **AI-job fear is real in surveys. In our interviews it shows up as market pressure, not fear.** Nobody was asked about fear directly. 2 of the round-two students said AI is changing what they must learn: one is moving to end-to-end ML because companies want it, and one feels pressure to pick up new stacks. The data (Deloitte, Gallup, the "canaries" paper) says entry-level worry is high and partly justified. Our response should be honest and specific, never "don't worry". It should build the student's skill at working without help and alongside AI.
6. **Gamification evidence supports streaks with repair, visible progress and retrieval practice.** It warns against chance-based rewards and points that make help cost something. Two lead ideas (timed card packs and points spent on hints) get safer shapes below. Neither is cut.
7. **Profiles: 150 in all.** That is 120 for development (the 3 named students, 30 interview-anchored, 18 for Appendix A, 30 edge cases, 12 twin pairs, 5 negative controls, 5 out of scope, 5 coverage fill) plus 30 held out. They extend cohort v2's design and add a psychology layer and the judges' four levers.
8. **Guide mode ("Talk it out")** is a talk-first lane for students with no goal, students changing goal, and "why is this in my plan?" questions. The model talks. Code owns every change to the plan and every claim about fit.
9. **Round two said what students want from an AI buddy.**
   - A plan that bends around meetings.
   - Daily tracking with honest, even harsh, feedback.
   - Practice questions in the pattern of their own course, because general AI quizzes felt too basic.
   - A check of their plan against what seniors did.
   - One student said daily voice chats with an AI that knew his goals were the best guidance he'd had.
   - 3 students doubted any tool can fix consistency.

---

## 1. The interviews

### 1.1 What we have, and what it can't tell us

- **30 interviews in two rounds**, all at one institute.
  - **Round one (20)** used a goal-screening script: branch, year, CGPA, goal, last month's work, courses that helped, practice counts, projects and mock tests. Some students also got a quick technical check or "a topic you could teach a junior".
  - **Round two (10)** asked about learning format, how they check themselves, course load, things started and dropped, constraints, and what they'd want from an AI buddy. Most of round two was in Hinglish or Hindi.
- **Spread.** 7 in the CS family, 4 in Maths and Computing, 6 in Economics, 13 across core-engineering branches (including 1 Chemical). Years: 9 second-years, 12 third-years, 3 fourth-years, 1 fifth-year dual degree, 5 unclear. No first-years.
- **Goal families.** Several students named two goals, so counts overlap. Software or tech 12, AI/ML 6, quant or finance 8, consulting or equity research 3, higher studies 7, MBA/CAT 3, UPSC 2, product or founder 4.
- **Gaps.** There is no first-year, no student with a current backlog (one feared one) and no design goal (3 had tried design on the side). The two UPSC students are a thin base. Nobody was asked about AI fear, streaks, app habits or mood. So most of the psychology section rests on papers, and it is marked that way.
- **Counted versus inferred.** Lines marked *counted* are what students said. Lines marked *inferred* are our reading. The script screened goals and did not probe pain, so most pain points are inferences from behaviour.
- **Privacy.** The transcripts name students, two faculty members, the institute and its website, employers, and projects that would identify the student. The brief defines PII as "name only". That is not enough for anything that enters the repo. This file uses no identifiers, and the coded records in 1.3 hold no CGPA, names or projects. The raw file stays outside the repo (CLAUDE.md "Never").

### 1.2 Pain points, as counts

| # | Pain point | Evidence (R1 = round one, of 20; R2 = round two, of 10; else of 30) | Type |
| --- | --- | --- | --- |
| P1 | **Practice stops when the week fills.** | R1: 4 of 5 asked said zero practice problems last week. 6 named a competition or problem statement as last month's main work; for 3 it pushed goal practice out. R2: 2 said campus roles or clubs ate study time (one couldn't study around meetings), and 1 said piled-up deadlines drop things. | counted |
| P2 | **Success ends the practice.** | 1 said that with an internship secured, there was no reason to keep practising. | counted (1) |
| P3 | **Goals move.** | 10 changed goal since joining (robotics to product, software to quant, software to finance, industry to masters, management to ML, and others). 2 more shifted within a field. 4 were vague or under 60% sure. | counted |
| P4 | **Goals and branches come from other people, money and rank.** | 2 named money as the goal itself. 1 said the people they met on campus changed their goal to academia. 1 switched fields because job prospects looked better. 1 started coding practice out of fear of missing out. 2 said their entrance rank, not choice, set their branch. Seniors steer what 5 study. | counted |
| P5 | **Fundamentals have gaps the student may not see.** | Of 4 given the quick technical check, 2 could not answer a basic question their goal needs. 1 of those had solved hundreds of competitive-programming problems: a spiky profile. Nobody was asked to rate themselves first, so overclaiming itself is our inference, backed by the papers in 2.1. | counted gap, inferred overclaim |
| P6 | **Almost nobody takes mocks.** | R1: 0 of 7 who answered had taken a dedicated mock test (GRE, TOEFL, CAT, GMAT or a placement mock). 1 counted competitive-programming contests as mocks and had sat many internship tests without clearing one. R2: 1 uses a CAT test site that breaks down time per question and error type. | counted (1 of 8) |
| P7 | **CGPA mattered more than they knew, and they learned it late.** | R1: 6 named a CPI target above their current one. 2 said they didn't care in first year and regret it. 1 said reaching their target would be very hard and had no plan beyond hoping. R2: 3 said their grades dipped or now block them; 1 named 7.5-plus on-campus cut-offs as the barrier (a student's claim, not a verified rule). | counted |
| P8 | **Most real progress happens off-system.** | 23 described work no course or app records: live products, side projects, research papers, hackathon ranks, finance certifications and club cases, trading competitions, online-judge ratings. | counted |
| P9 | **AI is the first tutor, and it disappoints.** | R1: of 8 asked what they do when stuck, 5 named AI, 2 take a break or reframe, 1 asks mentors. R2: 7 of 10 use AI as a main learning tool (summaries, self-tests, generated problems). 2 said AI questions are too basic or don't match their course's pattern, 1 said concepts learned from AI fall apart when applied, and 1 said beginners don't know how to prompt for a good roadmap. | counted |
| P10 | **Courses rarely feel useful to the goal.** | 6 said college courses helped little or not at all for their goal, or that they'd lost interest in their core branch. 1 said one course's slides were nearly impossible to learn from, with nothing matching online. | counted |
| P11 | **Learning starts and stops.** | R2: 9 of 10 had dropped something they started: a course, a topic, coding practice or exam prep. Several restarted the same thing two or three times. 1 had finished no free course at all. R1: 1 said they start online courses and drop them partway. Free YouTube, freeCodeCamp, GfG, NPTEL, MIT OCW, Udemy and Coursera were all named, with no order between them. | counted |
| P12 | **Career myths go unchecked.** | 1 believed moving from software into AI later is close to impossible. 1 had assumed a software job meant an easy life. Nobody had corrected either. | counted (2), inferred pattern |
| P13 | **Exams stack up with no plan.** | 1 is sequencing a finance certificate and then CAT a year later. 1 plans placement, then CAT. 3 plan GRE or TOEFL "later" with no date. 1 will apply in semester 7 with no mock yet. | counted (6) |
| P14 | **Finding a professor is luck.** | 6 had worked with a professor: through cold calls, classroom favourites, LinkedIn or family friends. 1 project dissolved. | counted |
| P15 | **Code-mixing is normal.** | Several round-one interviews switch between Hindi and English mid-sentence. Most of round two was in Hinglish or Hindi. | counted (observed) |
| P16 | **Self-checks are home-made.** | R2: 9 described how they check they've learned something. They said a working project (2), test sites (2), asking AI to quiz them or make problems (2), applying it to a problem (1), or retrying after reading the solution (1). Nobody had an outside check that tells them where they stand. | counted |
| P17 | **Big topics overwhelm, so they get avoided.** | R2: 2 said a long or big topic makes them put it off, and 1 dropped a tool three times because it felt tough. | counted (3) |
| P18 | **Setbacks and learning alone end practice.** | R2: 1 quit coding practice after not being picked for a club despite a high rating, which he read as branch bias. 1 stopped contests after missing some and watching her rating fall. 1 said he had nobody to learn alongside. | counted (3) |
| P19 | **Money limits structure.** | R2: 1 takes no paid courses for lack of money. 1 wants a paid UPSC batch but finds it costly and doubts he'd keep it up. Both rely on free material with no order. | counted (2) |

**What this means for the product** (inferred):

- **P1 and P2:** plans built on a steady weekly-hours number will break. The plan needs to know the campus calendar and to survive a busy month at a small dose (alpha A3). It also needs a next horizon after a win (A5).
- **P5:** onboarding must test, not trust (the papers back this more than our 4 checks do). A spiky profile needs mastery per skill, not one level per goal (A1 and A8).
- **P6:** timed mocks belong in every journey, scheduled ahead of the real event (section 5).
- **P7:** a CPI runway calculator, worked out by code, belongs in every profile (A4).
- **P8:** we need a way to bring outside evidence in and check it (A2). Otherwise the system "can't tell who's ahead or behind", as the brief says.
- **P9:** students will ask Funda for answers. The guided hint ladder is the evidence-backed response (Bastani et al.). Showing the solo rate turns that into something students value (A9). Our questions must beat generic AI quizzes: real course pattern, real past papers.
- **P11 and P17:** the default unit must be small enough to start when you don't feel like it. Restarts must be cheap and shame-free: a dropped topic resumes where the evidence says, not from zero.
- **P16:** an outside check that says where you stand is itself a reason to use Funda. Rapid fire (A1) and mocks are the product, not a tax.
- **P18:** avoid public ratings that can fall. Offer a study pair (A16).
- **P19:** a free, structured plan for UPSC and CAT is a real gap. A short trial sprint lets a student see whether they'll keep it up before paying for coaching (A15).

### 1.3 Coded records, as lever priors

Each interview was coded to the `research.md` schema subset that the script covered. The row-level records stay **outside the repo**, next to the raw transcripts, because their order and combinations would let anyone holding the transcripts re-identify a student. Only the aggregate shares below go into the profile generator as priors. The generator draws each anchor from these shares and perturbs year, branch within its family and CGPA, so no profile reproduces a real student.

| Lever prior (from 30 unless stated) | Share |
| --- | --- |
| Branch family: CS / Maths and Computing / Economics / core engineering | 7 / 4 / 6 / 13 |
| Switcher (core-engineering branch; software, ML, robotics or product goal) | 9 |
| Goal changed since joining / shifted within a field / stable or unclear | 10 / 2 / 18 |
| Two goals named (lead plus backup, later or alternative) | 15 |
| Goal certainty 2 / 3 / 4 / 5 (our reading [untested]) | 4 / 12 / 12 / 2 |
| Dropped something they started (of 10 asked, round two) | 9 |
| Zero practice last week (of 5 asked, round one) | 4 |
| A competition, campus role or club as a main time sink | 8 |
| Off-system evidence described | 23 |
| AI first when stuck (of 8, round one) / AI as a main learning tool (of 10, round two) | 5 / 7 |
| CPI target above current (round one) / grades dipped or blocking (round two) | 6 / 3 |
| Quick-check gap on a goal fundamental (of 4 checked, round one) | 2 |
| Prefers video / text or books / depends on subject / AI tools (of 15 asked) | 6 / 4 / 2 / 3 |
| Has worked with faculty | 6 |
| Seniors steer what they study | 5 |
| Money, the job market, fear of missing out or peers named as the reason for the goal | 5 |
| Can't or won't pay for courses or coaching | 2 |
| Takes mocks (of 8 who spoke about them) | 1 |

---

## 2. What the research says

All five research agents worked from search results and summaries, not full papers. So every number in this section needs a primary-source check before it goes into judge-facing material. Confidence below is about the finding's standing in the field, not about our reading of it. **[secondary]** marks numbers that came only from secondhand coverage.

### 2.1 Learning and memory (feeds the core loop)

| Finding | Source | Confidence | What we do |
| --- | --- | --- | --- |
| Testing beats rereading at a week's delay (about 61% vs 40% recall). Rereading wins only at 5 minutes. | Roediger & Karpicke 2006 | high direction, medium numbers [secondary] | Proof is retrieval. Watching or rereading never moves a card. |
| The best gap between reviews grows with the time until the test. | Cepeda et al. 2006 (839 assessments, 317 experiments) | high | Spaced review ladder. Our own simulator agrees: a 10% revision share adds about 0.28 to the mark 45 days on (I-505). |
| Practice testing and spaced practice are high-utility. Highlighting, rereading and summarising are low. | Dunlosky et al. 2013 | high | Don't count passive study as progress. |
| About 85% accuracy (15.87% error) gave the fastest learning in simple models. | Wilson et al. 2019 | high for the model, low for transfer | Aim for 80–85% correct in practice sets. Treat it as a tuning target [untested]. |
| Learners drop flashcards too early and judge rereading better than testing. | Kornell & Bjork 2008 | medium-high | Don't let the student's own "I've got it" retire a card. |
| Bottom-quartile people overrate themselves. The size of the effect is debated. | Kruger & Dunning 1999 and critiques | medium | Ask students to predict their score, then show the real one (A12). |
| Matching teaching to "learning styles" has no adequate evidence. | Pashler et al. 2008 | high | Choose the format by content and goal. Let students pick a format for comfort, but never claim it helps them learn. |
| A guided GPT tutor helped. Unrestricted GPT access cut later exam scores by about 17%. | Bastani et al., PNAS 2025 | high direction, numbers [secondary] | Hints first. Give the answer only after a real attempt. Log solo versus helped. |
| A well-designed AI tutor beat an active-learning class in less time. | Kestin et al., Sci. Reports 2025 | medium [secondary] | The guardrails are the product. |
| When Khanmigo felt like refusal, students stopped using it. | KQED/MindShift report | low [secondary] | The hint ladder must feel fast and useful, never like a wall. |

### 2.2 Motivation, habit and retention

| Finding | Source | Confidence | What we do |
| --- | --- | --- | --- |
| Gamification shows cognitive g = 0.49, motivational 0.36 and behavioural 0.25. Fiction and social play moderate behaviour. | Sailer & Homner 2020 | medium [secondary] | Gamify for learning first. Expect modest motivation gains. |
| Gamification works in context, and publication bias is likely. | Hamari et al. 2014 | medium | A/B test our own mechanics. Don't cite a generic lift. |
| Streak wagers raised day-7 retention by about 14%. | Duolingo engineering blog | medium (company source) | Streaks are worth having. |
| Streak freezes cut churn for at-risk users by 21%. | secondhand pages only | **unverified** | Don't cite it. Build repair anyway, on the logic of loss aversion. |
| Streaks and leaderboards can cause stress and guilt. | arXiv 2203.16175 (qualitative) | low-medium | Repair paths. Never shame a lapse. Leaderboards optional. |
| Expected, contingent tangible rewards undermine intrinsic motivation. | Deci, Koestner & Ryan 1999 (128 studies) | medium (still debated) | Reward mastery with information and access, not with prizes for doing tasks. |
| Loot-box spending is associated with problem gambling. Causation is unclear. | Zendle & Cairns 2018, 2019 | medium | No chance-based rewards tied to anything resembling purchase. |
| People speed up as they near a goal (goal gradient). A head start raises completion (endowed progress, about 34% vs 19%). | Kivetz et al. 2006; Nunes & Drèze 2006 | medium-high; rates [secondary] | A visible trail. Pre-fill it honestly from tested evidence (transcript, quick check). |
| If-then plans help. Newer estimates are small (d ≈ 0.27 for behaviour, about 0.15 after bias correction). | Gollwitzer & Sheeran 2006; Sheeran et al. 2024 | high that it is real and small | One optional "when and where" line per week. Cheap, small effect. |
| Fresh starts cluster at temporal landmarks (Mondays, new terms). | Dai, Milkman & Riis 2014 | high on the paper, low on transfer | Re-entry and re-diagnosis prompts at week, semester and post-exam landmarks. |
| Completion is the wrong metric. Learners follow several engagement paths. | Kizilcec et al. 2013; Reich & Ruipérez-Valiente 2019 | high | Measure proofs and return after a lapse, not course completion. |
| Shorter videos had higher engagement. The "6 minutes" figure comes from summaries. | Guo, Kim & Rubin 2014 | direction medium, number **unverified** | Default unit of 5–8 minutes that ends in one proof [untested]. Then tune per student. |
| The "8-second attention span" is a myth. | Microsoft Canada 2015 report, debunked | high | Never use it in copy or the pitch. |
| Relative leaderboards ("near me") beat absolute ones. Low performers are demotivated by rank. | small studies | low-medium | If we rank at all: near-me, against yourself, never show the bottom. |
| Once-a-day scarcity mechanics (Wordle-style) have no peer-reviewed support. | none found | — | A hypothesis to test, not a fact. |

### 2.3 Ergonomics and behaviour

| Finding | Source | Confidence | What we do |
| --- | --- | --- | --- |
| Pomodoro gives no productivity gain over self-chosen breaks. Fixed short breaks reduce fatigue. | Smits et al. 2025; Biwer et al. 2023 | medium [secondary] | Break timer optional. Student sets block length. |
| A waking 90-minute focus rhythm is not established. | review sources | medium | No "brain cycle" copy. |
| Sleep after learning helps memory. | Diekelmann & Born 2010 | high | Suggest an evening review of today's cards. Don't schedule new material late [untested]. |
| Procrastination tracks task aversiveness, delay, self-efficacy and impulsiveness. | Steel 2007 (691 correlations) | high | A tiny first step, early wins, and a plan that comes due soon. |
| Self-imposed deadlines helped in the original study. Replications are weaker. | Ariely & Wertenbroch 2002 and later | low-medium | Let students set their own dates. Don't promise an effect. |
| There is no public data on Indian edtech usage by hour or device. | search came up empty | — | Log our own. The desktop-first decision stands (team memory). |
| Practice tests reduce reported nerves (72% said so). No control group. | Agarwal et al. 2014 | low-medium | Mocks are practice first. Measure anxiety before and after if we claim it. |
| Doubling exam time did not change scores or anxiety. | Frontiers in Education 2025 | medium [secondary] | Realistic mocks matter more than the timer itself. |
| Interview anxiety correlates with interview performance at about r = −.19. No meta-analysis shows mocks reduce it. | meta-analysis, authors unconfirmed | low | Pitch mock interviews as practice, not as anxiety relief. |
| Kota coaching uses daily practice problems (DPPs) of 10–20 problems on the day's topic. No outcome study exists. | coaching sites | low | A daily set is plausible. We need the lead's definition of "chocolate problems" (question Q3). |

### 2.4 AI-job anxiety

**What the data says.**

- **Surveys.** 63% of Gen Z worry gen AI will eliminate jobs, and 61% think it will make entry harder (Deloitte 2025, n = 23,482 [secondary]). 41% of Gen Z feel anxious about AI, rising to 53% among adults (Gallup 2025 [secondary]). 74% of Indian graduates expect AI to make jobs harder to find (CFA Institute 2026 [secondary]).
- **Hiring.** Employment of 22–25-year-olds in the most AI-exposed jobs fell 16% relative to others [secondary]. Experienced workers and less-exposed fields held steady (Brynjolfsson, Chandar & Chen, Nov 2025). Indian IT fresher-hiring falls are reported only in mixed secondary sources and are **unverified**.
- **Exposure.** Exposure is not job loss. About 19% of US workers could see half their tasks affected (Eloundou et al. 2023 [secondary]). Programming and writing are high-exposure. Science and critical thinking are lower.
- **Usage.** Augmentation (52–53%) outweighs automation (45%) in Claude.ai conversations (Anthropic Economic Index 2026 [secondary]). That is a checkable, non-spin point.
- **What reduces it.** AI self-efficacy and AI knowledge go with lower anxiety. One small pre/post course study (n = 33) found anxiety fell. There is no RCT. Career adaptability (Savickas: concern, control, curiosity, confidence) goes with lower stress. Planned happenstance (Krumboltz) tells counsellors to turn uncertainty into small experiments.
- **What our interviews add.** Nobody was asked about fear. Round two still shows the market shift reaching students: 1 is moving to end-to-end ML because that's what companies hire for, and 1 feels pressure to learn new stacks because of AI. That is adaptation pressure, not panic. It fits the "specific, not blanket" stance below.
- **What to avoid.** Chatbots affirm users' actions 49% more than people do, and that made people more stubborn about bad choices (Science 2026 [secondary]). A career buddy must be willing to disagree.

**Our design (we call it "Honest radar"; the name is up for change):**

1. **Never "don't worry".** Name the real pattern: entry-level squeeze in exposed tasks. Name the real protections: judgement, depth, working well with AI, and skills that are hard to automate. No promise of job safety, because no source supports one.
2. **Make it specific to the goal.** Each skill card carries one static tag. *AI-amplified* means AI makes you faster here; learn to use it. *Human edge* means judgement, people or deep reasoning. *Foundation* means you need it to check AI's work. Tags are curated from the exposure datasets at build time and shipped as seed data, so no network call is needed.
3. **A solo rate.** "Done without help" becomes a stat the student sees (A9). The skill AI can't take from you is the one you can do and explain alone. This also discourages answer-begging (Bastani).
4. **An "AI-native version of your role" card** for each goal. It shows what the job looks like with AI in it, and which cards prepare you. It is evidence-linked and dated.
5. **A talk protocol (guide mode):** acknowledge, then specify, then one number with its uncertainty and source, then one small action this week. Self-efficacy grows by doing. If distress language appears, route to human help per the safety rules and never store it.
6. **Measure.** Add a 3-item check (adapted from the AI Anxiety Scale, Wang & Wang 2019) to the next interview round and as an optional in-product pulse, so we can claim an effect only if we see one.

### 2.5 Agent character, voice and language

| Finding | Source | Confidence | What we do |
| --- | --- | --- | --- |
| A lifelike, warm agent improved how learners felt about learning, even when muted. | Lester et al. 1997 (persona effect) | medium | Character is for affect and return visits. Don't promise score gains. |
| Pedagogical agents show a small overall learning effect. | Schroeder, Adesope & Gilbert 2013 (43 studies) | medium [secondary] | Expect small gains. The teaching design does the heavy lifting. |
| A human-sounding voice beat a machine voice in most early comparisons. Modern synthetic voices can match it. | Mayer, voice principle; Craig & Schroeder 2017 | medium | A natural, warm TTS voice. Test it against the shipped model. |
| Heavier daily chatbot use went with more loneliness and dependence. Voice helped at first, then faded with heavy use. | OpenAI and MIT Media Lab 2025 | low-medium [secondary], correlational | Soft caps on guide-mode time. Steer long chats toward a concrete step. |
| Teens describe compulsive use and emotional dependence on AI companions. | Drexel, CHI 2026 (318 posts, self-selected) | low-medium | Funda is a buddy with a job, not a companion. Watch session length. |
| Chatbots affirmed users 49% more than people did, and it hardened bad choices. | *Science* 2026 [secondary] | medium | Push back on weak plans. This goes in the eval set. |
| No RCT shows chatbot career guidance raising decision self-efficacy. A small SDT-based chatbot study beat a generic one. | registered RCT (2026); CHI EA 2025 (n = 20) | low | Our guide-mode outcome data would be among the first. Pre-register the measure. |
| Code-mixing and home-language teaching look good for comprehension, but no controlled achievement data exists for Indian higher education. | NEP 2020; small translanguaging studies | low | Hinglish talk, English technical terms. A/B test it before claiming it. |

---

---

Continued in `01b_personas_profiles.md` (§3 persona fit, §4 synthetic profiles) and `01c_guide_mode_decisions.md` (§5 guide mode, §6 alphas, §7 constraints, §8 answers, recommended decisions, requirements, questions, sources).
