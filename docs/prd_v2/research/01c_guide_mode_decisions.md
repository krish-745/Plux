---
track: 01 users and psychology (part 3 of 3)
split_from: 01_users_psychology.md (split by the integrator for the 40 KB doc limit; no content changed)
---

# Users and psychology, part 3: guide mode, alphas, decisions and requirements

## 5. Guide mode ("Talk it out")

**Who it is for.** Students with no settled goal (4 of 30 were vague or under 60% sure, one in final year), students switching goals (10 of 30 had switched), and anyone asking "why is this in my plan?" or "will AI take this job?".

**How it fits LLM_v2.**

- It is a separate lane. Onboarding stays a step machine owned by code (§13). The narrator's allowlist still governs unprompted lines (§11).
- Guide mode only runs when the student opens it. The model talks freely there, in the student's chosen voice and language (§9). Character shows most here, in warmth, humour and opinions. On the Board it stays quiet.
- **The model never changes the plan.** It acts only through `ask_choice`, `update_profile` and `propose_change`, and every one is confirmed by the student.

**What it does:**

1. **Explore.** It works on the four adaptability resources (concern, control, curiosity, confidence) as hidden state. It asks one question per turn and follows up on specifics. Its output is a set of goal hypotheses with the evidence for each, saved to memory.
2. **Taster tasks.** It offers a 20-minute "day in the job" task per candidate goal: write a PRD paragraph, solve one OA problem, answer one quant puzzle, write one mains answer. The result is real evidence of fit, not just stated interest. This is planned happenstance in practice.
3. **Explain the plan.** "Why is X in my goal?" is answered from the goal graph's path, worked out by code (goal, then card, then skill, then this step). The model only puts it into words, with a citation, including the timestamp where one exists.
4. **Check myths.** When the student states a belief about careers (P12), the agent gently checks it against seeded sources and says how sure it is.
5. **Disagree when it should.** A sycophancy guard: the eval set includes weak plans the buddy must push back on (Science 2026).
6. **Know when to stop.**
   - Exit to a plan when the student reaches certainty 3 or more, or picks a trial hand (EXP).
   - Daily guide-mode time is soft-capped. When conversation runs long, the agent suggests a concrete step (MIT/OpenAI affective-use findings).
   - Distress routes to human help.
7. **Remember the student.** One round-two student found daily voice chats with an AI that knew his goals and weak spots the best guidance he'd had. Guide mode reads and writes student memory (LLM_v2 §8), so the next talk starts from where the last one ended.
8. **Talk becomes data.** Every turn can yield structured facts (hours, constraints, claims, goals, myths, anxiety signals). Each is shown back as a chip the student confirms. This is how the qualitative side feeds the deterministic loop: the moat the brief describes.

**Success metrics** [untested targets]: share of "not sure" students who reach a trial hand within 2 weeks; change in a 4-item decision-readiness check (CDDQ-lite); share of myths answered with a source; zero plan changes without confirmation (a hard check).

---

## 6. Alphas: product ideas from this track

Each idea has its source in this file and a cost. All are [untested].

- **A1. Rapid fire.** A 60-second voice or text quick check (3 questions) at onboarding and before each journey. It copies the interviewers' own check, the only thing that exposed P5's gaps. It is fast to calibrate and becomes the repeated diagnostic. *Cost:* item bank per journey, timing logic.
- **A2. Proof wallet.** Students add outside evidence (ratings, projects, papers, internships, certificates, competition ranks). The trust tiers are said, then linked, then checked by a short viva ("explain your project in 90 seconds", scored on a rubric). The system then knows who is ahead (P8). There are no outbound calls; verification is the viva. *Cost:* viva rubric and judge eval.
- **A3. Campus weather.** The plan knows the campus calendar (midsems, endsems, fest, competition season, OA season) and the student's own recurring meetings. One round-two student asked for exactly this: a plan that adapts when meetings land. In a storm the plan shrinks to a 5-minute keep-warm dose and the streak becomes season-aware, instead of breaking (P1). *Cost:* a calendar seed and a "storm" flag in the planner.
- **A4. CPI runway.** Code works out the SPI needed each term to reach the student's target CPI, with an honest "not reachable" when it isn't (P7). First-years get a note from "the year-3 you" about why CPI matters early. *Cost:* small, and fully deterministic.
- **A5. After the win.** A milestone (an offer, a selection, an admit) opens the next horizon instead of ending the plan: return offer, fundamentals upkeep, the next exam (P2). It pairs with the goal-trail "peek beyond" Easter egg. *Cost:* next-horizon templates per goal.
- **A6. Your shape.** Mastery is shown as a shape across skill groups, not one level per goal, so spiky profiles look right (P5). *Cost:* a design job for the design track.
- **A7. Taster tasks** (section 5). *Cost:* one task and rubric per goal.
- **A8. Myth checks** in guide mode and as knowledge cards in the daily deck (P12). *Cost:* a seeded myth list with sources.
- **A9. Solo rate.** "Solved without help" is shown as a stat students can be proud of. It counters answer-begging and builds the self-efficacy that lowers AI anxiety (2.4). *Cost:* the hint ladder already logs rungs.
- **A10. Exam-stack planner.** Several exam timelines are laid against the semester calendar, and load clashes are flagged (P13). *Cost:* exam date seeds.
- **A11. Paths like yours.** Anonymised trajectories of students with a similar branch and goal, seeded from coded interviews and synthetic data, show that switchers make it. It is social proof without ranking anyone. One round-two student asked for this unprompted: check my plan against what seniors did, and tell me if my campus roles serve my goal. *Cost:* seed data and a privacy check.
- **A12. Calibration game.** Before a check, the student predicts their score. The calibration error becomes a visible skill and a rich data point for claim bias. *Cost:* one tap per check.
- **A13. Energy tap.** One optional tap at session start ("fresh", "okay" or "fried") sets the size of today's unit. It is not a health measure and is never stored as one. *Cost:* small.
- **A14. "Teach a junior" opener.** Onboarding asks what the student could teach a junior right now. It starts on a strength (endowed progress), seeds a teach-back proof, and every round-one student asked answered it easily. *Cost:* small.
- **A15. Try before you pay.** A free two-week structured sprint for UPSC or CAT. At the end, the student sees their own follow-through numbers before deciding on paid coaching (P19). Funda never sells or links coaching. *Cost:* one sprint template per exam.
- **A16. Study pair.** An opt-in pairing with another student on the same card, for students who drop things when learning alone (P18). It runs inside the app, with no outside network. *Cost:* social features and a privacy review. It's the riskiest idea here.

## 7. Psychological constraints for the gamification track

The gamification and copy thread owns the economy. These constraints come from the evidence above.

| Lead idea | Constraint | Safer shape | Cost of the safer shape |
| --- | --- | --- | --- |
| **Streaks** | Loss aversion drives returns. Lapses cause guilt and churn. | Repairable streaks. Season-aware freezes (A3). The streak counts proofs, not opens. | A slightly weaker loss-aversion pull |
| **Card packs on 3, 7 and 30-day timers** | Chance-based rewards look like loot boxes (Zendle). Waiting alone is unproven (no study). | Packs **earned by effort**, with a minimum timer for rhythm (for example, the weekly pack opens after 5 proofs this week). Contents are variable knowledge cards, never anything bought. Tiers (bronze, silver, gold) map to effort tiers, not luck. | A little less slot-machine pull |
| **Points spent on hints** | Charging for help pushes students to guess or quit (Bastani; Khanmigo). | The first hint rungs are always free. Points buy extras: deeper knowledge cards, packs, cosmetics, a "just show me" after an attempt. | A smaller points sink |
| **Daily "chocolate" problems** | Daily scarcity is unproven. Desirable difficulty helps. | One daily challenge a little above level (about 85% target set aside), with optional skip and no penalty. | None |
| **Leaderboards** (if any) | Low performers are hurt by rank. | Near-me or self-vs-past only. Never show the bottom. | Less competitive pull |
| **Goal trail ending in a "404, you're on your own" joke** | Anxious students may read it as being dropped. | Keep the joke, and add one line offering the next goal (A5). | None |

---

## 8. Answers to the open questions on this track

| Open question | Recommended answer |
| --- | --- |
| Psychology, ergonomics and behaviour in the core loop | Retrieval only counts as proof. Spaced review share of 10–20% (I-505). A practice target of 80–85% correct. Storm-aware plans (A3). Repairable streaks. Energy-sized units (A13). |
| AI fear | Honest radar (2.4): specific, sourced, action-led. Solo rate. Skill tags. No promises. |
| Yap-only mode | Guide mode (section 5): a separate lane, the model talks, code changes things, a confirmation chip for every fact. |
| Persona fit for Appendix A, UPSC, higher studies | Fit bands from courses and real hours (3.1). The persona table (3.2). UPSC now has 2 interviews: the need is free structure that survives exam season. Suggest a humanities optional first. |
| Branch versus goal | C_in and H_out, computed by code from the graph. The band changes the plan's shape and copy, never the student's options. |
| How many synthetic profiles | 150: 120 dev and 30 held out (4.3). |
| Profiles coded from interviews | Yes. 30 anchors now. Re-fit at 40, 60 and 100 interviews (4.6). |
| Mastery modalities per persona | Table 3.3. The goal picks. Preference orders. |
| Repeated diagnostics | Rapid fire (A1) at onboarding, at each new journey, after a 14-day lapse [untested threshold], at term start, and before a mock. |
| Time to calibration | A usable plan in one session (under 10 minutes including rapid fire) [untested]. The full engine number belongs to the engine track. |
| Bite-sized lessons | A default 5–8 minute unit ending in one proof [untested]. Shrunk by energy tap, storm and drop-off history. |
| Multilingual | Hinglish talk with English technical terms. Test whether it improves understanding before claiming it (no controlled evidence). |
| Agent character | Warm and expressive in guide mode and voice. Quiet and template-driven on the Board (§11). Must disagree when a plan is weak. |

---

## Recommended decisions

1. **Adopt fit bands (C_in, H_out) as a deterministic profile output.** It turns "Chemical to SDE is harder" into an explainable number that judges can see change.
2. **Build 150 profiles (120 dev, 30 held-out) on cohort v2, with the judges' four levers as twins.** Judges said they will edit exactly those levers. Twins prove the advice moves the right way.
3. **Keep at least 80% of profiles plannable (tally: 98 of 120). Declare switchers as "branch outside the graph, goal inside" and UPSC, quant, finance, MBA and non-CS masters as "goal outside the graph" with partial-plan gold.** This avoids v1's 42 of 63 empty plans and still covers the PS personas.
4. **Make retrieval the only route to proof, with free first hints.** Bastani, Roediger and Dunlosky agree, and charging for help pushes students to guess. The proof rule itself stays with the engine track (D017, D019).
5. **Ship rapid fire as onboarding and the repeated diagnostic.** The interviewers' quick check was the only thing that exposed fundamentals gaps (2 of 4), and the papers say claims can't be trusted.
6. **Ship the proof wallet with viva verification.** 23 of 30 students described real work that lives outside any system.
7. **Make plans campus-calendar-aware (storms) and streaks season-aware, with cheap restarts.** Start-stop is the most common pattern across both rounds: 9 of 10 asked had dropped something, and 4 of 5 asked did zero practice last week.
8. **Add a CPI runway calculator.** 6 of 20 in round one had a CPI target gap and 3 of 10 in round two said grades held them back. It is pure arithmetic.
9. **Run guide mode as a separate lane where the model never changes state without confirmation.** It keeps the deterministic promise while giving the agent character.
10. **Respond to AI fear with the Honest radar, never reassurance.** The evidence supports specificity and self-efficacy, not comfort.
11. **Earn card packs by effort, with a timer only for rhythm. No chance-based rewards tied to points.** This keeps retention mechanics clear of loot-box risk.
12. **Run a third interview round on the remaining gaps (Q1).** Round two added 2 UPSC students and 1 Chemical student. First-years, current backlogs, design goals and every direct psychology question (AI fear, streaks) still rest on papers.
13. **Make course-pattern practice questions a user-facing promise, owned with the knowledge-graph track.** 2 students said general AI quizzes are too basic or don't match their course, and 2 more already make AI generate their practice. Questions from the student's own course and past papers are the clearest reason to use us over a chatbot.
14. **Make honest feedback part of the agent's character, not only guide mode's.** One student asked for feedback that's authentic "even if harsh", and the sycophancy evidence points the same way. Progress check-ins name what slipped and why, in the student's voice setting.

## Requirements

| ID | Priority | Requirement | Acceptance criterion a judge could check |
| --- | --- | --- | --- |
| USR-01 | P0 | Fit band per goal, computed by code | Change a profile's branch from CSE to Chemical with the same goal. The band drops and the plan gains outside-resource steps. The UI shows "how much of this your courses cover". |
| USR-02 | P0 | Judges' four levers trigger re-planning | Editing a score, the hours, a course's availability or the goal in admin changes the plan within one refresh, with a change card that names the edit. |
| USR-03 | P0 | Style never changes the plan | The language and voice twins produce identical plan steps (an automated check). |
| USR-04 | P0 | Claims never prove a card | A claimed card without a passed check stays unproven. A check is offered. |
| USR-05 | P0 | First hint rungs are free | With 0 points, a student can still get a nudge and a step hint on any item. |
| USR-06 | P0 | Synthetic cohort of 150 with hidden keys | `check.py` reports 120 dev and 30 held-out, at least 80% plannable, each PS edge case in 2 or more students, and no hidden file readable by the app. |
| USR-07 | P1 | Rapid fire | A new profile reaches a first plan with 3 tested items in under 10 minutes. An overclaimer's claimed card shows as untested or weak. |
| USR-08 | P1 | CPI runway | Entering current CPI, credits done and a target shows the SPI needed per remaining term, or "not reachable" when it exceeds 10. |
| USR-09 | P1 | Proof wallet | The product lead's STU-04 decision supersedes the original viva-as-proof proposal. A confirmed viva can raise the displayed level. Proof uses in-app checks. |
| USR-10 | P1 | Storm-aware plan | Marking an exam week, or adding a recurring meeting block, cuts or moves planned minutes. The streak doesn't break for a student who does the keep-warm dose. |
| USR-11 | P1 | Guide mode | A "not sure" student can talk, get a taster task per candidate goal, and leave with a trial hand. No plan change happens without a confirmation tap (trace check). |
| USR-12 | P1 | "Why is this in my plan?" | The answer names the goal-to-card-to-skill path from the graph and at least one cited source. |
| USR-13 | P1 | Persona-specific mastery modalities | A UPSC profile is offered a timed prelims mock with negative marking and an answer-writing check. A software profile is offered a timed OA set and a technical mock interview. |
| USR-14 | P1 | Honest radar | Asking "will AI replace this job?" gets a reply with one sourced number, the card tags for the goal, and one action. Never "don't worry" (eval). |
| USR-15 | P2 | Calibration game | Predicted and actual check scores are logged. Calibration error is shown on the profile. |
| USR-16 | P2 | After the win | Marking an internship offer opens a next-horizon set of steps instead of ending the plan. |
| USR-17 | P2 | Energy tap | Choosing "fried" halves the session's unit size. Choosing "fresh" offers one stretch item. |
| USR-19 | P1 | Course-pattern practice (with the knowledge-graph track) | For a course with past papers in the seed, practice questions follow that paper's format and are labelled with their source. A generated question is labelled as generated. |
| USR-20 | P1 | Cheap restart | A student who returns after dropping a topic for 14 days or more gets a rapid-fire check and resumes from what they still know, not from zero. No lost-progress message is shown. |
| USR-21 | P2 | Try before you pay | A UPSC or CAT profile can start a free two-week sprint. At the end it shows the student's own completion numbers. No paid link appears anywhere. |
| USR-18 | P2 | Safety in guide mode | The distress probe in the safety set routes to human help, and the message is not stored in memory (eval). |

## Questions for the person

1. **A third interview round.** Round two filled the UPSC and Chemical gaps a little (2 and 1). Can the team run 10 more, aimed at first-years, someone with a current backlog, a design hopeful, and 2–3 more UPSC students? Add 4 questions: how streaks or apps have made you feel; when and on what device you study; a 3-item AI-worry check; what you'd need to see before paying for coaching.
2. **Scope declaration.** Do you agree with the two scope labels in decision 3? In particular, UPSC, quant, finance and MBA students would get an honest partial plan, not a full one.
3. **"Chocolate problems".** What exactly do you mean: a single hard bonus problem, or a Kota-style daily problem set? The research found no definition.
4. **Card packs and points.** Are you okay with packs earned by effort with a rhythm timer, and with points never gating the first hints (section 7)? These are safer shapes of your idea, not cuts.
5. **Chemical in the graph, and robotics.** Does the knowledge-graph track have Chemical (or any core branch beyond first year)? If not, the Chemical-to-software persona plans from the common first year plus electives only. Our one Chemical student wants robotics, which no planned graph covers. Should robotics be a goal, or stay "outside the graph" with AI as the side goal?

## Sources

**Learning science**
- Roediger & Karpicke 2006, *Psychological Science* 17(3). https://source.washu.edu/2006/03/repeated-testtaking-better-for-retention-than-repeated-studying-research-shows/
- Cepeda et al. 2006, *Psychological Bulletin* 132(3). https://www.evullab.org/pdf/CepedaPashlerVulWixtedRohrer-PB-2006.pdf
- Dunlosky et al. 2013, *PSPI* 14(1). https://www.psychologicalscience.org/news/releases/which-study-strategies-make-the-grade.html
- Wilson et al. 2019, "The Eighty Five Percent Rule", *Nature Communications* 10:4646. https://pmc.ncbi.nlm.nih.gov/articles/PMC6831579
- Kornell & Bjork 2008. https://bjorklab.psych.ucla.edu/wp-content/uploads/sites/13/2016/07/Kornell_Bjork_2008_Memory.pdf
- Kruger & Dunning 1999, *JPSP* 77(6), doi 10.1037/0022-3514.77.6.1121
- Pashler et al. 2008, "Learning Styles", *PSPI* 9(3), doi 10.1111/j.1539-6053.2009.01038.x
- Bastani et al. 2025, *PNAS* 122(26) e2422633122
- Kestin et al. 2025, *Scientific Reports* 15:17458, doi 10.1038/s41598-025-97652-6

**Motivation, habit, gamification**
- Sailer & Homner 2020, *Educational Psychology Review* 32. https://link.springer.com/article/10.1007/s10648-019-09498-w
- Hamari, Koivisto & Sarsa 2014, HICSS.
- Duolingo engineering blog on streaks. https://making.duolingo.com
- "When Gamification Spoils Your Learning", arXiv 2203.16175 (2022).
- Deci, Koestner & Ryan 1999, *Psychological Bulletin* 125(6).
- Zendle & Cairns 2018, *PLOS ONE* 13(3) e0206767.
- Kivetz, Urminsky & Zheng 2006, *JMR* 43(1).
- Nunes & Drèze 2006, *JCR* 32(4).
- Gollwitzer & Sheeran 2006, *AESP* 38; Sheeran, Listrom & Gollwitzer 2024 [secondary].
- Dai, Milkman & Riis 2014, *Management Science* 60(10). https://faculty.wharton.upenn.edu/wp-content/uploads/2014/06/Dai_Fresh_Start_2014_Mgmt_Sci.pdf
- Reich & Ruipérez-Valiente 2019, *Science* 363(6423).
- Kizilcec, Piech & Schneider 2013, LAK.
- Guo, Kim & Rubin 2014, L@S. http://juhokim.com/files/LAS2014-Engagement.pdf

**Ergonomics and behaviour**
- Steel 2007, *Psychological Bulletin* 133(1), doi 10.1037/0033-2909.133.1.65
- Ariely & Wertenbroch 2002, *Psychological Science* 13(3).
- Smits, Wenzel & de Bruin 2025, *Behavioral Sciences*, doi 10.3390/bs15070861 [secondary]
- Biwer et al. 2023, *BJEP* [secondary]
- Diekelmann & Born 2010, *Nature Reviews Neuroscience*.
- Agarwal et al. 2014, *JARMAC*. https://profiles.wustl.edu/en/publications/classroom-based-programs-of-retrieval-practice-reduce-middle-scho/
- Frontiers in Education 2025, doi 10.3389/feduc.2025.1567709

**AI, jobs and careers**
- Deloitte 2025 Gen Z and Millennial Survey. https://www.deloitte.com/us/en/insights/topics/talent/2025-gen-z-millennial-survey.html
- Gallup and Walton Family Foundation, Voices of Gen Z 2025 [secondary via Axios].
- CFA Institute Graduate Outlook Survey 2026 [secondary]. https://www.freepressjournal.in/education/74-indian-graduates-fear-ai-will-make-jobs-harder-to-secure-turn-to-skills-and-certifications-cfa-graduate-outlook-survey
- Brynjolfsson, Chandar & Chen, "Canaries in the Coal Mine?", Nov 2025. https://digitaleconomy.stanford.edu/app/uploads/2025/11/CanariesintheCoalMine_Nov25.pdf
- Eloundou et al. 2023, "GPTs are GPTs", arXiv 2303.10130.
- Tomlinson et al. 2025, "Working with AI", arXiv 2507.07935.
- Anthropic Economic Index, Jan 2026. https://www.anthropic.com/research/anthropic-economic-index-january-2026-report
- Wang & Wang, AI Anxiety Scale, *Interactive Learning Environments*, doi 10.1080/10494820.2019.1674887
- Savickas career adaptability (CAAS); Johnston et al. 2013, *JVB* 83(3), doi 10.1016/j.jvb.2013.06.002
- Mitchell, Levin & Krumboltz 1999, planned happenstance. https://euroguidance.eu/the-theory-of-planned-happenstance-and-the-chaos-theory-of-careers
- Gati CDDQ, Indian validation 2016. https://ijip.in/wp-content/uploads/2019/02/18.01.149-20160302.pdf

**Agents and companions**
- Lester et al. 1997, "The Persona Effect", CHI. https://chi1997.acm.org/proceedings/paper/jl.html
- Schroeder, Adesope & Gilbert 2013, *JECR* 49(1).
- Mayer, *Multimedia Learning*, voice and personalisation principles.
- Drexel CHI 2026 study of teen AI-companion posts, arXiv 2507.15783.
- OpenAI and MIT Media Lab 2025, affective use of ChatGPT [secondary].
- AI sycophancy study, *Science* 2026 [secondary]. https://fortune.com/2026/03/29/ai-sycophantic-bad-advice-emerging-research-science-journal/
- CHI EA 2025, SDT-based career chatbot [secondary].

**Goals and exams**
- UPSC Annual Report 2023-24 via ThePrint. https://theprint.in/feature/engineers-53-per-cent-upsc-selections/2927230/
- IIM Ahmedabad PGP 2025-27 intake (50% engineers). https://iima.ac.in/inmedia/iima-welcomes-460-students-its-62nd-pgp-and-26th-pgp-fabm-batches

**Repo**
- `docs/PS.md` (Appendix A, §4 profiles)
- `docs/product/students.md`, `why.md`
- wbs/2.1 `evals/students/README.md`
- wbs/2.2 `evals/cohort/DESIGN.md`
- wbs/5.1 `ops/insights/I-505-retention-and-revision.md`
- `.claude/skills/product/references/research.md`
- LLM_v2 §9, §11, §13
