---
id: T040
type: task
owner: product-lead
status: open
stream: 1
feeds: [4, 2, 6]
assigned_by: product-lead
links: [R-357, R-358, R-361, R-362, R-366, R-367, R-370]
updated: 2026-11-29
---
# T040: Content packs and human labels for the deep goals

**Why:** Studio's tasks need a known answer (STU-01), and the rubric graders need people's labels before they count (STU-03). None of this can be generated blind. A person writes or checks every piece (`03g` §4, §6).

**Do (split across the team):**
- **Design:**
  - 30 planted-flaw screens, built from our components, each with an expert issue list;
  - 10 AX scenarios with a known-good and a known-bad design;
  - 50 labelled critiques.
- **Founder:**
  - 10 simulated customers, each with 5 hidden facts;
  - 20 decision cases with expert answers and reasons;
  - 5 interview scripts with planted leading questions;
  - 50 labelled pitches or decision memos.
- **UPSC:**
  - prelims and CSAT items in the official format (self-written until reuse terms are confirmed);
  - 50 labelled mains answers;
  - format figures checked against the official notification.
- **Quant:**
  - check the firm formats used for the mock against public candidate reports, and label them "reported";
  - 20 labelled proof-problem solutions.

**Rules:**
- No copyrighted screenshots, book problems or NCERT text.
- No real student work in labels unless the student consents.
- No names.

**Done when:** each pack loads into the seed, and each rubric task type has 50 labels with κ and exact agreement reported.

## PRD v2 delivery check

**Prepare content packs and human rubric labels**

**Rows:** R-370. **Owner:** product-lead; tech-pm evaluates, tech lead signs rubric-use policy.
- Goal/boundary: grade open work only to the validated scope. Reuse T040 packs for T039/T083; reviewers label independently before any model score is used, no identifiable work exported.
- Paths/base: product-approved label/pack locations and synthetic release fixtures; do not alter bank/agent code. Consent, use and separate grade scales must be defined first.
- Check H: 50 independently labelled artifacts per rubric task type; compare κ, exact agreement, abstentions and confusion matrix. Test seed-loading/license, planted wrong rubric mapping and hold out examples used for training. Report per modality, never pool a failed type into an average.
- Handoff: Mastery. Versioned labels/aggregate receipt for T083 and T089; feasibility without labels: prepare anchors and synthetic known-answer cases only.

## Assessable work for Designer and Founder

Prioritise Studio tasks with checkable outcomes, including contrast and target-size checks for Designer and unit-economics and market-sizing checks for Founder. Show the worked feedback and replay grading through the same student flow used in the judged candidate. Track completion against the frozen goal-card list and the 80% Deep target. Count open-work rubrics after the human-agreement gate in the PRD passes. See T072 for what the app shows when a route has partial evidence.
