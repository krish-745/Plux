---
stream: 1
owner: product-lead
sections: "§11, §12"
read_when: "You work on the demo script or check rubric coverage"
depends_on: "students, scope"
---
<!-- prd:16 -->
## 11. The demo

A 3 to 5 minute video, and the same path live.

| ID | Beat | Shows | Rubric line |
| --- | --- | --- | --- |
| DEMO-01 | 1. Riya signs up, claims two skills, is checked, sees "You're N skills from SDE-ready" | Onboarding, short adaptive diagnosis, evidence by strength | Mastery, Personalisation |
| DEMO-02 | 2. Her plan: two electives and an online-credit course by code; the minor shown as not possible yet with the best valid option | Valid plan, real codes, "not possible" | Personalisation, Adaptation |
| DEMO-03 | 3. Ten minutes on the Board: a live lesson on Search trees, a miss, a walk-through, a variant passed alone. The card moves | Learning, practice, feedback, mastery | UX, Mastery |
| DEMO-04 | 4. Time machine, three weeks on: a weak Recursion check. A change card inserts a prerequisite and says why | Adaptation with reasons | Adaptation |
| DEMO-05 | 5. She rejects an elective. One tap for the reason, a valid swap, the trade-off stated | Student override | Adaptation |
| DEMO-06 | 6. Admin moves a course to another semester. "This affects 12 plans." Riya's desk shows the change | Admin, re-processing | Data, Engineering |
| DEMO-07 | 7. Kabir's hours halve. The forecast drops; the Professor proposes trimming to core | A different student, a different plan | Personalisation |
| DEMO-08 | 8. Meher's checkpoint. The Fork: three journeys, proof against pull. She leads with one | Explore then converge; interest against evidence | Adaptation, Product Thinking |
| DEMO-09 | 9. "Why did my plan change?" in the dock, mid-lesson, then back to the lesson | Memory, side question, explanation | UX |

---

## 12. Rubric coverage

| Dimension | Weight | What in Funda serves it | Wing |
| --- | --- | --- | --- |
| Data and Knowledge Base | 15% | Sourced, dated records; rules as data; cards mapped to courses; data-quality note; admin impact preview | Data and knowledge |
| Personalisation | 15% | Facts with strength; first plan valid against all constraints and sized to weekly hours and the calendar; codes cited; test-out so nothing known is reassigned | Personalisation |
| Adaptation | 15% | Change cards with reasons and costs; the events table; "Not this"; "not possible" with the best valid option; the Fork; multi-semester runs in the time machine | Adaptation |
| Mastery Evaluation | 15% | A bar on every card; proof states; placement in 12 questions or fewer; answers computed by code; reviews; milestones | Mastery |
| User Experience and Design | 15% | One next step; the Board; the desk; You; conversation that remembers, handles side questions, returns to the plan and asks when a goal is vague | Experience, Agent |
| Product Thinking | 15% | A named problem, three explicit students, the loop, explore then converge, the measures in section 13 | Product lead |
| Engineering | 10% | Experience requirements below; the proposes-checks-decides split; safe handling of off-topic and injected text | Agent and engineering |

**Experience requirements for engineering.** These are what the student must feel; the tech lead owns how.

- **NFR-01** Home appears with a next step without waiting on a model.
- **NFR-02** A lesson's first chapter starts within about three seconds, with named steps shown while it loads. [prototype: named loading steps]
- **NFR-03** A plan proposal arrives within about ten seconds, with progress shown.
- **NFR-04** A model timeout or rate limit never shows an error. The student gets the stock scene or a plain "I'll have that in a moment".
- **NFR-05** The same student state always gives the same plan.

The PS's "small asks" are tracked line by line in `docs/ps-checklist.md`.

---

<!-- /prd:16 -->
