---
stream: 1
owner: product-lead
sections: "§6"
read_when: "You need the three students: demo beats, fixtures, persona evals"
depends_on: "loop, surfaces"
---
<!-- prd:10 -->
## 6. Three students

We build for three specific students. They differ in programme, year, goal, how settled the goal is, and what goes wrong. Together they cover the PS's "two or three dissimilar goals", two of its four Appendix A personas (the switch to software, and the startup) plus a design goal from our own discussions, and beginner, intermediate and advanced proficiency.

Names are invented. The 60 synthetic profiles (section 10) are variations and edge cases around these three.

### 6.1 Riya, the switcher

| | |
| --- | --- |
| **Programme, year** | B.Tech Mechanical, Year 2, Semester 3 |
| **CGPA** | 7.4 |
| **Journeys** | Software engineer (leading), AI engineer (exploring) |
| **Free time** | 8 hours a week; best in 20-minute blocks after class |
| **Has done** | Introductory Programming (B), Maths I and II, first-year core |
| **Starts at** | Beginner. Claims Arrays and Recursion; tests show Arrays only |
| **Constraints** | 2 open-elective slots left; 6 credits of headroom next semester; a computing minor needs a CGPA she is just short of |

**Why she is hard.** Her programme teaches no computing fundamentals, so everything must come through open electives, an online-credit course and her own hours. She is one tenth of a point from minor eligibility. Sources for fundamentals are scattered and she loses time judging them, so she drifts back to coding practice because it has a list.

**What she needs from each stage.**
- **STU-01** **Plan:** an ordered route (programming, data structures, databases, operating systems) that fits two elective slots and the credit cap, with the minor shown honestly as "not possible yet, here is the best valid alternative, and here is the CGPA that would unlock it".
- **STU-02** **Do:** guided Board sessions for fundamentals she has never seen; a single named source per card for the rest.
- **STU-03** **Prove:** past-paper checks from the computing department's papers, even though she is not in that department.
- **STU-04** **Adapt:** a weak check on Recursion inserts a prerequisite card; she rejects a recommended elective and gets a valid swap; an online assessment opens a ten-day sprint that is stashed afterwards; at the Year 2 checkpoint the Fork shows that her two journeys share seven cards.

**STU-05** **Her bar.** 70% on a timed medium set, one deployed project, two mock rounds cleared on the rubric. [prototype bars]

**Great looks like.** In her words to a junior: "It told me which two electives to take and why, a year before my seniors would have."

### 6.2 Kabir, the builder

| | |
| --- | --- |
| **Programme, year** | B.Tech Computer Science, Year 3, Semester 5 |
| **CGPA** | 8.1 |
| **Journey** | Founder-ready (committed). Short-term: an associate product role at placements. Long-term: his own venture |
| **Free time** | 8 hours a week on paper; two positions of responsibility cut it to 4 in practice |
| **Has done** | Core computing courses through Semester 4; a design-thinking elective |
| **Starts at** | Advanced on technical cards, beginner on Customers and Business |
| **Constraints** | Meetings that land without warning; wants to keep CGPA above 8 |

**Why he is hard.** He joins late, so Funda knows nothing of his first two years. Much of what he must learn sits outside the institute's catalogue, and much of his proof is outside the product (talking to real users, the incubation cell). His time collapses mid-semester.

**What he needs from each stage.**
- **STU-06** **Plan:** a story-based intake ("tell me what you have done so far") turned into claims he confirms one by one; a transcript that lets him test out of technical cards in minutes; a plan that weights outside resources more heavily, all from the knowledge base.
- **STU-07** **Do:** mostly free support. Outside steps such as "run five customer interviews by Friday" and "visit the incubation cell", which the PS says sit outside what the buddy tracks.
- **STU-08** **Prove:** return checks on outside work; rubric-graded write-ups; a build milestone ("ten real users is the bar"). [prototype bar]
- **STU-09** **Adapt:** his hours halve, the forecast drops, and the Professor proposes cutting to core cards and stashing a deeper card, with the readiness cost stated.

**STU-10** **His bar.** Two write-ups at 8 of 10 on the rubric, a first version with ten real users, one pitch scored on the rubric, two mock investor rounds. [prototype bars]

**Great looks like.** "When my week blew up it re-planned around my meetings and told me exactly what I was giving up."

### 6.3 Meher, the explorer

| | |
| --- | --- |
| **Programme, year** | B.Tech Computer Science, Year 1, Semester 2 |
| **CGPA** | 8.4 after one semester |
| **Journeys** | Designer (her stated pull), Software engineer (because everyone around her is), Product (curious) |
| **Free time** | 6 hours a week, irregular |
| **Has done** | First-semester common courses; posters and stage design for the institute fest through the design club |
| **Starts at** | Intermediate on programming, untested everywhere else |
| **Constraints** | First open-elective slot arrives next semester; the institute offers very few design courses |

**Why she is hard.** She has three goals and no assessed evidence on any. Her main stated goal lies mostly outside the catalogue: the institute has a design-thinking elective and a design club, and little else, so Funda can only give a partial route and must say so. Her design work so far is real but unassessed (club work, which Funda cannot see). Like several students we interviewed, she starts with energy and stops when exams come. Her stated interest and her evidence will disagree.

**What she needs from each stage.**
- **STU-11** **Plan:** three trial hands; shared cards first (three Designer cards also count for Product); the design-thinking elective recommended for next semester by code; a plain statement of which Designer cards no institute course teaches, and where each one can be learned instead.
- **STU-12** **Do:** short steps that survive an irregular week; guided Board sessions on the Seeing cards; outside steps pointing to open design guides and public tool tutorials held as links, and to the design club's real work for the fest.
- **STU-13** **Prove:** Board checks where code computes the answer (contrast ratio, spacing, target size, reading order); return checks that turn club work into evidence; a case study scored on a rubric.
- **STU-14** **Adapt:** she spends most of her free hours on Designer cards while proving Software cards twice as fast, which opens the Fork. She chooses to lead with one and keep one on the side. A semester later she changes her mind, and the change is one more version.

**STU-15** **Her bar.** Every Seeing card proven; one case study at 8 of 10 on the rubric; two design critique rounds cleared. [new; untested]

**Great looks like.** "It never told me to pick one. It showed me what I was actually doing and let me decide."

### 6.4 Expected outcomes per gear

What an eval should see when each student runs through each gear. Every row restates lines above or in sections 4, 5, 8 and 11, named in the last column, so it adds no new requirement. The fixtures are stream 2's `evals/students/named/N01.yaml` to `N03.yaml` (on `wbs/2.1-synthetic-profiles` until it merges). Stream 2 agreeing to these rows is tracked in T005.

| Student | Gear | Given | Expected | From |
| --- | --- | --- | --- | --- |
| Riya (N01) | Session | Claims Arrays and Recursion | Within ten minutes Arrays is proven and Recursion drops to Practising; the Professor names the evidence | 6.1 Starts at, LOOP-05, LOOP-06, DEMO-01 |
| Riya (N01) | Week | A weak Recursion check | A prerequisite card is inserted, support switches to guided, and a change card says why | STU-04, ADP-02, DEMO-04 |
| Riya (N01) | Week | She rejects a recommended elective | One tap for the reason, then a valid swap with the trade-off stated | STU-04, ADP-07, CHG-06, DEMO-05 |
| Riya (N01) | Semester | Registration, 2 open-elective slots, 6 credits of headroom | Electives by code inside both limits; the minor shown as not possible yet, with the best valid option and the CGPA that would unlock it | STU-01, PROF-08, DEMO-02 |
| Riya (N01) | Semester | An online assessment ahead | A ten-day sprint opens, then is stashed afterwards | STU-04, ADP-10 |
| Riya (N01) | Semester | The Year 2 checkpoint | The Fork shows her two journeys share seven cards | STU-04, EXP-07 |
| Kabir (N02) | Session | A late joiner, no history | Story intake turned into claims he confirms one by one; his transcript lets him test out of technical cards in minutes | STU-06, ONB-16, CARD-12 |
| Kabir (N02) | Week | An outside step ("five customer interviews by Friday") ticked | Weak evidence until a return check passes, then proof | STU-07, STU-08, OUT-03, OUT-04 |
| Kabir (N02) | Week | His hours fall from 8 to 4 | The forecast drops; the Professor proposes trimming to core cards and stashing a deeper card, with the readiness cost, waiting for his approval | STU-09, ADP-06, TIER-2, DEMO-07 |
| Kabir (N02) | Semester | Registration, with his CGPA floor of 8 | A plan that weights outside resources more heavily, all from the knowledge base; the trunk's share of his hours sized to keep his CGPA above the floor | STU-06, CAL-07 |
| Meher (N03) | Session | Three goals, no assessed evidence on any | Trial hands for three journeys, shared cards first | STU-11, EXP-05, EXP-07 |
| Meher (N03) | Session | A Seeing card on the Board | The answer is computed by code (contrast, spacing, target size, reading order) | STU-13, BRD-12 |
| Meher (N03) | Week | An irregular week; steps left undone as exams come | Short steps that survive the week; the week re-balanced; her streak freezes on exam days | STU-12, ADP-04, PTS-11 |
| Meher (N03) | Semester | Next semester's registration | The design-thinking elective recommended by code; a plain list of Designer cards no course teaches, with where each can be learned | STU-11, PROF-09 |
| Meher (N03) | Semester | Most hours on Designer, Software cards proven twice as fast | The Fork opens with three paths and a recommendation; she leads with one and keeps one on the side; Funda never chooses for her | STU-14, ADP-09, FORK-07, FORK-09, DEMO-08 |
| Meher (N03) | Semester | She changes her mind a semester later | The change is one more version; nothing is deleted | STU-14, EXP-04, EXP-10 |

---

<!-- /prd:10 -->
