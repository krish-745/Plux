---
stream: 1
owner: product-lead
sections: "§9"
read_when: "You need who owns what in the product, or the shared records (9.1)"
depends_on: "systems"
---
<!-- prd:13 -->
## 9. Wings

Six wings, one owner each. Owners are set in `team.yaml`.

### 9.1 What every wing shares

Wings can go deep independently because they meet at three shared records and nowhere else.

| ID | Record | Holds |
| --- | --- | --- |
| REC-01 | **Evidence** | Who; which card; what kind of check; the result; help used; time taken; strength; source; when; which item |
| REC-02 | **Change** | What moved; what triggered it; which rule or reasoning; readiness and dates before and after; tier; status; who decided |
| REC-03 | **Fact** | Something known about the student; its source; its strength; when it was true |

**REC-04** A wing may add fields. No wing may change the plan or a card's state except through these.

Each wing's brief uses the brain's four ambition levels: **Floor** (the MVP), **Contender**, **Winner**, **Beyond**.

### 9.2 Data and knowledge

**Mission.** Be the ground everything else stands on. Rubric: Data and Knowledge Base, 15%.

**Owns.** Courses, modules and rules; journeys, cards and their bars; the question bank; resources; places and people; the calendar; where every record came from.

| ID | Level | Bar |
| --- | --- | --- |
| WNG-01 | Floor | The breadth numbers in section 10. Every record has a source and a date. Every card has at least one course or resource and at least eight questions. Seed data loads from plain files. Anonymised |
| WNG-02 | Contender | Past papers tagged to cards with their year. Each course mapped to the cards it feeds. The calendar. A data-quality note generated from checks, not written by hand |
| WNG-03 | Winner | An admin edit shows its impact before saving. Outside resources point to the exact section to read |
| WNG-04 | Beyond | Lecture segments by timestamp for one journey. Senior and alumni paths, consented or clearly labelled as invented. Faculty research areas |

**Open questions.** The card list in Appendix A needs ratifying. Design sources need a licence check: openly licensed design guides can be bundled; public tool documentation and tutorials stay as links with our own summaries until cleared. Placement-cell interview material is not collected.

### 9.3 Personalisation

**Mission.** Make the first plan, and every explanation, unmistakably about this student. Rubric: Personalisation, 15%.

**Owns.** The student's facts and their strengths; onboarding and intake; the first plan; "why this" explanations; value tags.

| ID | Level | Bar |
| --- | --- | --- |
| WNG-05 | Floor | Every fact has a source and a strength. The first plan passes every rule, cites codes, skips proven cards and fits the weekly hours |
| WNG-06 | Contender | Later questions are asked only when they change the plan. Preferences shape support, step length and voice |
| WNG-07 | Winner | Two students with the same goal and different evidence get visibly different plans, and each difference can be explained in one sentence. Late-joiner story intake |
| WNG-08 | Beyond | The teaching approach itself adapts per student |

### 9.4 Adaptation

**Mission.** Make evidence change the plan, visibly and fairly. Rubric: Adaptation, 15%.

**Owns.** Events and the changes they cause; the tiers; sprints; the struggle protocol; the forecast; checkpoints and the Fork; the next-step rule.

| ID | Level | Bar |
| --- | --- | --- |
| WNG-09 | Floor | Each of the PS's six signals and each event in section 8.5 produces a versioned change with its reason. "Not possible" always comes with the best valid option |
| WNG-10 | Contender | Sprints opened from the calendar, with skipped steps restored afterwards. The struggle protocol. Admin edits re-plan |
| WNG-11 | Winner | The Fork with a forecast. Changes disturb as little of the plan as possible. A multi-semester run in the time machine |
| WNG-12 | Beyond | Funda learns each student's pace. The Professor does work between sessions and leaves it on the desk |

### 9.5 Mastery

**Mission.** Decide, reliably, whether a skill has been acquired. Rubric: Mastery Evaluation, 15%.

**Owns.** The bar on every card; checks and how they are graded; evidence strength; proof states; reviews; milestones; placement and test-out.

| ID | Level | Bar |
| --- | --- | --- |
| WNG-13 | Floor | Every card has a bar and eight or more questions with variants. Closed questions are graded by code. Placement in 12 questions or fewer. No card proven without assessed evidence |
| WNG-14 | Contender | Reviews scheduled and fading shown. Open answers graded on a checklist with agreement measured. Test-out |
| WNG-15 | Winner | A build milestone with a viva on the student's own work. Timed sets. A reliability report: the same answer gets the same grade ten times out of ten |
| WNG-16 | Beyond | Spoken mock interviews. Question difficulty learned from use |

### 9.6 Experience

**Mission.** Make the loop felt. Rubric: User Experience and Design, 15%, and most of Product Thinking, 15%. **Owner:** product lead.

**Owns.** Home, Plan, Board, You; the Professor's character and copy; cards; points and streaks; the demo.

| ID | Level | Bar |
| --- | --- | --- |
| WNG-17 | Floor | The full journey for three students, with real data, end to end. Change cards. Proof on every card |
| WNG-18 | Contender | Live-generated lessons on 12 cards. Professor reactions tied to evidence. The Fork |
| WNG-19 | Winner | A lesson feels like one continuous conversation. Replies in the dock use components. Home follows the semester |
| WNG-20 | Beyond | Pack opening; the semester recap; the daily question; voice |

### 9.7 Agent and engineering

**Mission.** Give the Professor a reliable mind, and make the product run anywhere. Rubric: Engineering, 10%, and the conversation half of User Experience. **Owner:** tech lead.

**Owns.** Conversation and memory; turning talk into plan changes; guardrails; the model gateway; admin; the time machine; deployment.

| ID | Level | Bar |
| --- | --- | --- |
| WNG-21 | Floor | Everything in PS section 6: one command to start, no network except the model provider, seed files, reset, admin, a database viewer. Multi-turn conversation that returns from side questions. Memory across sessions |
| WNG-22 | Contender | Plan changes from conversation, checked before shown. Clarifying questions. Off-topic and injection handled. The same input gives the same plan |
| WNG-23 | Winner | The time machine. A student view showing evidence and plan history. Latency and token numbers reported |
| WNG-24 | Beyond | Scheduled agent runs. An evaluation page inside admin |

---

<!-- /prd:13 -->
