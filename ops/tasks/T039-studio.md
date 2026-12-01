---
id: T039
type: task
owner: product-lead
status: open
stream: 1
feeds: [6, 7, 5]
assigned_by: product-lead
links: [R-355, R-356, R-357, R-359, R-360, R-361, R-364, STU-01]
updated: 2026-11-29
---
# T039: Studio, where students make things

**Why:** design, founder, quant reasoning and UPSC mains can't be proven by multiple choice. Studio lets students make and fix real artefacts, and grades what it can with code (`03g`).

**Do:**
1. Add a Studio tab in Arena with five workspaces:
   - **Canvas:** our own components plus colour and type tokens. Live measures for contrast, target size, grid and alignment.
   - **Pad:** sectioned text with a word count and structure detection.
   - **Sheet:** a small spreadsheet whose formulas code recomputes.
   - **Talk:** reuses M5 and M6.
   - **Game:** a market-making round and the 80-in-8 sprint.
2. The report card (STU-05): every code check with its place on the artefact, the rubric status (Practised or Counts), one next step. It saves to the Notebook.
3. Graders: planted-list matching (M13, M17 part 1); the hidden-fact customer (M17 part 2); scripted AX runs on our own agent harness (M15). Everything else is rubric-graded and stays Practised until its κ gate passes (R-356).
4. Everything works offline. Screens are drawn from JSON specs, never model HTML.

**Done when:** the `03g` §6 evals pass for M12, M13, M15, M16, M17, M20 and M21. Each workspace opens a seeded task in the judged build.

Load `design`, `ui-craft` and `copy-voice` before building.
