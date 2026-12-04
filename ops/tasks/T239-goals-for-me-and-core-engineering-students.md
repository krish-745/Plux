---
id: T239
type: decision-ask
owner: product-lead
status: done
stream: 4
approver: tech-lead
links: [T126, T213, T237, T240, SCO-15, 10b, 03e]
feeds: [4, 5]
assigned_by: tech-3 (proposed)
updated: 2026-12-04
---
# T239: Should ME and core-engineering students get goals of their own? (GATE ME, data analyst)

**The ask, in one line:** let us add two goals on top of data we already hold: GATE ME, and data analyst. Yes or no?

**Why it matters:**
- ME is one of our four programmes, but it has no goal. `kg/me/goals.json` is an empty list on every branch. An ME student is only ever measured against CS goals.
- The PS's own product example is "2nd-year Mechanical student aiming for a data-analytics role". We have no data-analyst goal, so that example can't be shown honestly.
- In our interviews, 13 of 30 students were core engineering.
- GATE is the usual route to PSU jobs and an M.Tech for core students. We have a full GATE CS goal (738 skills, 7,199 keyed questions, a mock), but nothing for GATE ME.

**Why it needs your yes:** two earlier calls stand in the way.
- PRD `10b` D2, as quoted in T126: "No ME-only goal nodes for now".
- The 3 Dec decision in T126 and T124: "The available data is the complete data set… no further data collection."

Both new goals reuse data we already have. GATE ME needs one public link, the GATE ME syllabus, and nothing else new.

**What we already hold:**
- The ME graph: 21 core courses and about 1,000 skills.
- The GATE aptitude notes, the verbal question family, and the GATE CS mock layout (10 aptitude, 9 maths, 46 technical).
- 88 NPTEL ME courses in the catalogue (T033, waiting in T237).
- 27 ME outside sources (T213).
- For data analyst: statistics, regression, SQL and data-analysis skills already in the CS and common graphs, plus ME's MEX22 Data Analytics and ML (228 questions).

**Options:**
1. **Obvious:** add both goals as `needs` links onto existing skills. GATE ME follows the GATE syllabus subjects; data analyst gets about 40 skills. Cost: about 1 day for tech-1. Gain: ME gets the same product as CSE (DSY-10), and the PS example works.
2. **Sharper:** GATE ME only, plus a PSU line in `seed/dated`. Cost: about half a day. Leaves the data-analyst example still missing.
3. **No:** keep T126's rule. ME students stay priced against CS goals, and we say so in the report.

**Recommendation:** option 1.

**Known weak spots if yes:** answer keys are thin on several GATE ME subjects. Materials (MEX14) and Measurements (MEX20) have 0 keyed questions; Manufacturing I and II have 4 and 6; Heat and Mass Transfer has 22. That's covered by T230 (past-paper keys) and T240 (our own questions).

**Done when:** the product lead picks an option here. If it's 1 or 2, tech-1 opens the build ticket, and its check is that every key skill (weight 0.7 or more) has 2 or more gradable questions (DQ-11).

**Note (4 Dec, tech-3):** on the user's go-ahead, tech-3 built option 1's GATE ME half as a staged proposal in `seed/core_engg/` (T252), even though `10b` D2 and the 3 Dec "stop collecting" call both say no. Nothing is loaded into `kg/` or `bank/`. The product lead can still say no here, and the branch then just stays unmerged. T252 also brings MEX14, MEX20, MEX24, MEX33 and MEX18 to 24–27 checked questions each, for T240.

**Decision (tech lead, 4 Dec): no new goal nodes.** The product lead's PRD 10b D2 already settles it: mechanical students get the shared goals (software, AI, analytics, quant, GATE, higher studies) through the shared skill pool, with no ME-only goal nodes. A data-analyst goal for ME students is the shared analytics goal. GATE ME as its own goal is out. The product decision of 3 Dec (no further data collection) also applies. Only the product lead can reopen this, by changing D2.
