# Reading list: AI product management and user research
_Compiled 2026-11-06. Each entry verified by opening the URL._

## Patterns to follow (synthesis)
1. Interview people about a recent, real purchase or switch, not what they would do; ask what started the search and what they tried first. (sources: Mom Test; Moesta talk; JTBD site)
2. Map the struggling moment and the four forces (push, pull, anxiety, habit) before proposing features, since a switch needs push and pull to beat anxiety and habit. (sources: JTBD site; Moesta talk)
3. Make discovery a standing weekly habit and start small, with one customer touchpoint, instead of waiting for a complete program. (sources: Torres Y Oslo 2024; Torres OST)
4. Build an opportunity solution tree from one outcome down to opportunities, candidate solutions and the assumptions to test, and keep revising it. (sources: Torres OST)
5. Design the viral result card around the value the student gets, so sharing follows from the core product; treat the share loop as something to optimise and rework, not a trick. (sources: Andrew Chen)
6. Expect self-selected, bursty responses from WhatsApp and Instagram shares; screen for bots and speeders before analysis and log what you removed. (sources: NN/g survey bots)
7. Let AI draft survey questions, but have a human check scale balance and respondent burden, then pilot with real students; use AI as a co-researcher while people make the final calls. (sources: NN/g AI survey writing; Mollick)
8. Use the survey to find interview candidates and the interviews to explain the survey; never treat AI-simulated respondents as evidence about students. (sources: NN/g synthetic users; Torres Y Oslo 2024)
9. Write specs as short issues with acceptance criteria and a narrow scope, not long user stories or sprawling PRDs. (sources: Linear Method)
10. Start evals with error analysis on real student interactions, then turn the failure modes into evals that act as living requirements. (sources: Lenny evals with Hamel Husain and Shreya Shankar; Anthropic demystifying evals)
11. Grade outcomes rather than exact paths, mix code, model and human graders, and keep a held-out task set to avoid overfitting. (sources: Anthropic demystifying evals; Anthropic writing tools; Aman Khan evals guide)
12. Decide trade-offs by measurement: start with the simplest workflow, add complexity only when outcomes improve, and set success metrics and readiness tests before each launch. (sources: Anthropic building effective agents; Intercom NPI)

## Sources

### Rob Fitzpatrick — The Mom Test (2013)
https://www.momtestbook.com/

**Takeaway:** The book teaches how to ask customers about their past behaviour and specific problems, instead of pitching the idea or asking whether they would buy. Its central warning is that polite people will mislead you if you ask hypotheticals. It is short and practical, which suits a student team new to interviews.
**Use when:** Writing the interview guide for the 30-minute deep interviews.

### Teresa Torres — Opportunity Solution Trees (n.d.)
https://www.producttalk.org/opportunity-solution-tree/

**Takeaway:** An opportunity solution tree is a visual map that starts with a desired outcome, branches into customer needs and pain points, then into candidate solutions and the assumption tests for each. It keeps discovery tied to a business outcome rather than a feature list. Torres presents it as a working map for ongoing discovery.
**Use when:** Setting the research question and choosing which opportunities the interviews should test.

### Teresa Torres — Y Oslo 2024: When It Comes to Discovery, Something Is Better Than Nothing (2024)
https://www.producttalk.org/2024/12/y-oslo-2024/

**Takeaway:** Continuous discovery belongs to the whole product team, engineers included, and a team should start with the smallest habit, such as one weekly customer touchpoint. Torres rejects the idea that a team skipping some practices is failing, since "good" depends on context.
**Use when:** Planning a realistic research cadence for a student team balancing exams and deadlines.

### Jobs to Be Done — Bob Moesta and Chris Spiek (n.d.)
https://jobstobedone.org/

**Takeaway:** The site teaches jobs to be done through recorded real switch interviews, a purchase timeline and articles. Its core model is the forces of progress: people switch when push and pull outweigh anxiety and habit. It also introduces the struggling moment that comes before any switch.
**Use when:** Designing the switch timeline questions and deciding what counts as a real switch.

### Bob Moesta — Understanding Your Customer Jobs-to-be-Done (2023)
https://businessofsoftware.org/talks/understanding-your-customer-jtbd/

**Takeaway:** Moesta argues customers hire products to make progress through a struggling moment, so the real job is the context and outcome, not a feature list. Interview recent buyers to reconstruct what triggered the purchase, and surface the push, pull, anxiety and habit forces. The talk was given at a 2023 Business of Software event.
**Use when:** Preparing the 30-minute interview script and the timeline section of it.

### Hamel Husain and Shreya Shankar — Why AI evals are the hottest new skill for product builders (2025)
https://www.lennysnewsletter.com/p/why-ai-evals-are-the-hottest-new-skill

**Takeaway:** Teams should start with error analysis, reading real user interactions by hand, before writing any evals. Well-built evals can serve as living product requirements that keep testing the AI as it runs. The guests argue that the claim that evals are unnecessary is misleading.
**Use when:** Choosing the first acceptance tests for a tutor's answers.

### Aman Khan — Beyond vibe checks: A PM's complete guide to evals (2025)
https://www.lennysnewsletter.com/p/beyond-vibe-checks-a-pms-complete

**Takeaway:** Khan argues evals are the most underused lever in AI product work, since they show how each component and each change moves outcomes. Unlike pass or fail tests, LLM output is judged on qualitative criteria, so he outlines human, code-based and LLM-as-judge graders. The workflow section is paywalled, so this summary covers only the free part.
**Use when:** Writing a PM-facing eval spec before a build.

### Ethan Mollick — Co-Intelligence: Living and Working with AI (2024)
https://www.penguinrandomhouse.com/books/741805/co-intelligence-by-ethan-mollick/

**Takeaway:** Mollick urges readers to engage with AI as a co-worker, co-teacher and coach, and illustrates this with many real examples. The book is practical about where AI helps and where human judgement must stay in charge. It is a good primer for a team without AI research experience.
**Use when:** Setting ground rules for how the team uses AI tools in research and synthesis.

### Linear — The Linear Method (n.d.)
https://linear.app/method

**Takeaway:** The Linear Method lists practices such as writing issues rather than user stories, setting useful goals, scoping projects down and building with users. It treats the issue tracker as the spec: short, tied to work, and checked against outcomes. The page is a summary, and the linked sub-pages hold the detail.
**Use when:** Writing the requirements for a first release.

### Anthropic — Building effective AI agents (2024)
https://www.anthropic.com/engineering/building-effective-agents

**Takeaway:** The most reliable agent systems Anthropic has seen use simple, composable patterns rather than heavy frameworks. Teams should start with the simplest solution and add complexity only when it demonstrably improves outcomes, measuring as they go. It is a practical reference for choosing an architecture.
**Use when:** Choosing an architecture and deciding whether a feature needs an agent at all.

### Anthropic — Writing effective tools for agents, with agents (2025)
https://www.anthropic.com/engineering/writing-tools-for-agents

**Takeaway:** Build realistic, multi-step evaluation tasks with verifiable outcomes, run them in simple loops, and read the transcripts to find weak tool descriptions. Keep a held-out test set to avoid overfitting. The post is about tools, but the method transfers to product features.
**Use when:** Designing a test set for any tool or feature.

### Anthropic — Demystifying evals for AI agents (2026)
https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents

**Takeaway:** Start early with a small set of realistic tasks drawn from real failures, and grade the outcome rather than the exact path. Combine code-based, model-based and human graders. The post also warns to read transcripts, watch for saturated evals, and pair evals with production monitoring and user feedback.
**Use when:** Setting up the evaluation process and success metrics for the MVP.

### OpenAI — Working with evals (n.d.)
https://developers.openai.com/api/docs/guides/evals

**Takeaway:** The guide explains how to build evals with a data source config and testing criteria (graders). The page also says the Evals platform is being wound down: read-only access from 31 October 2026 and shutdown on 30 November 2026. Check the deprecation page before relying on any of it.
**Use when:** Only as a reference for eval concepts. Do not build on this platform.

### Andrew Chen — 5 crucial stages in designing your viral loop (n.d.)
https://andrewchen.com/5-crucial-stages-in-designing-your-viral-loop

**Takeaway:** Chen describes five stages: strategise how users find and share, build a minimal loop, launch with a small paid test, optimise by A/B testing and shortening the flow, then refine the experience and retention. Loops built on the product's core are more durable than copied tactics. If optimisation fails, he recommends revisiting the value proposition. The page shows no date.
**Use when:** Designing the share loop for the result card.

### Marty Cagan — Experimentation, AI and the Product Model (2026)
https://www.svpg.com/experimentation-ai-and-the-product-model/

**Takeaway:** Cagan argues experimentation should become a core product competency, mixing qualitative and quantitative methods, with product teams running their own experiments and getting coaching. As AI makes building cheaper, the hard part is deciding what to build and why. That makes discovery more important, not less.
**Use when:** Justifying why discovery comes before build, and deciding who runs experiments.

### Julie Zhuo — Product thinking thread (2021)
https://threadreaderapp.com/thread/1357748477548089344

**Takeaway:** Zhuo defines product thinking as good instincts about what makes a product useful and well-loved, plus the ability to design toward that outcome. She says the skill grows from curiosity and from studying why products succeed or fail, not from innate talent. This is a third-party reader copy of her X thread.
**Use when:** Framing product-sense training and the interviewers' observation skills.

### Intercom — The new product introduction process: How to make sure your Agent is ready every time you ship (2026)
https://www.intercom.com/blog/npi-how-to-ensure-your-agent-is-ready-every-time-you-ship

**Takeaway:** Intercom treats agent readiness as part of launch planning, so a feature counts as shipped only once the agent can answer questions about it correctly. The checklist includes testing against likely questions and edge cases before launch, with success metrics set in advance. The author is Sean Reid.
**Use when:** Writing a launch checklist and pre-release test plan.

### NN/g — AI Can Help with Survey Writing, But It Still Requires Human Expertise (2026)
https://www.nngroup.com/articles/ai-survey-writing/

**Takeaway:** Generative AI drafts solid first-pass surveys but tends to underestimate respondent burden, produce unbalanced scales, and miss formats such as semantic differentials and rank-order questions. The article's advice is to treat AI as a drafting partner, then have an experienced survey designer review the draft and pilot it with real participants.
**Use when:** Drafting the viral survey questions with AI.

### NN/g — Synthetic Users vs. Human Respondents: Same Conclusion, Less Variation (2026)
https://www.nngroup.com/articles/synthetic-users-vs-human-respondents/

**Takeaway:** In an NN/g comparison, 120 AI-generated respondents reached the same broad conclusion as 604 human tech and design professionals. The synthetic answers clustered around about a dozen labels, while humans produced more than 50, so the rarer perspectives were missing. Synthetic respondents can confirm broad patterns but cannot replace real interviews.
**Use when:** Deciding whether AI personas or synthetic users can stand in for any research step.

### NN/g — Kick the Bots Out of Your Survey Data (2026)
https://www.nngroup.com/articles/survey-bots/

**Takeaway:** Screen survey data for bots before analysis, looking at unusually fast or uniform completion, generic open answers, repeated IP addresses and answers that contradict each other in randomised blocks. Remove a response only when several signals converge, review nearby submissions because bots come in clusters, and document what was removed and why.
**Use when:** Cleaning the viral survey data before drawing any conclusion from it.

## Desk research: how engineering students prepare today (Nov 2026)

Direction only, to confirm in interviews.

- Previous years' question papers (PYQs) are the main end-semester resource, and much preparation happens in the gaps between exams.
- DSA is the filter for software roles. Non-CS students struggle most with OS, DBMS and networks.
- Serious placement prep takes 4 to 6 months from the 2nd year, and the season overlaps end-semester exams.
- Many students don't know which role they want.
- **How students find open courses.** A 2017 traffic study of NPTEL, SWAYAM and two institute-run platforms found:
  - organic search brought most visits, and paid search none;
  - most of NPTEL's search traffic came from topic searches, not its name;
  - YouTube and Facebook led social traffic;
  - on NPTEL, visitors from referrals stayed about twice as long as visitors from search.
  These are dated third-party estimates, so read them as direction: people-led links and topic-first entry points.
- UGC's 2021 SWAYAM regulations reportedly let a programme take up to 40% of a semester's courses online. That figure is secondary; read the gazette and the institute's own rule before relying on it.
- Placement outcomes at other large institutes (NIRF 2025 filings) are recorded in the brain: `entire brain recall "placement figures" --json`.

## Tensions and open questions
- **Evals or PRDs:** Anthropic practitioners describe evals as the new PRD, while Linear keeps specs short and issue-based. Open question: do we need a full PRD, or only short issues plus an eval suite?
- **Viral reach or sample quality:** A shared survey gives fast, self-selected, bursty responses that suit growth loops but not representative findings. Open question: what sample quality does the competition's claims need, and how will the team show it?
- **Discovery depth before build:** Torres advises starting small, while Cagan frames discovery as risk reduction before engineering commits. Open question: how many interviews are enough before building the first version?
- **Vendor risk in eval tooling:** OpenAI's Evals platform shuts down on 30 November 2026, so the eval harness should not depend on it. Open question: which harness will the team use, and where will eval definitions live?
- **Unverified sources:** Shreyas Doshi's LNO and pre-mortem episode, Gibson Biddle's DHM framework and Amazon's PR/FAQ process could not be checked against readable primary text, and Kevin Kwok's "The arc of collaboration" could not be found. Add them only after reading the primary text.
