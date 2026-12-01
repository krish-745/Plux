---
id: T057
type: task
owner: tech-1
status: open
stream: 4
feeds: [5, 2, 6]
assigned_by: tech-pm
links: [T033, T034, T047, R-026, R-349, KG-08, JDG-07, JDG-08, JDG-09]
updated: 2026-12-01
---
# T057: Supply the data the Adobe cases depend on

Adobe's eight evaluation use cases are the evaluator's own list. The single table (case, JDG row, PRD rows, owners, what the plan must show) is `ops/handoffs/2026-12-01-tech-pm-adobe-eight-use-cases.md`; read it first and do not copy it here. Proposal for the leads to confirm.

**Why:** cases 2, 3, 4 and 7 need data in the graph and rule tables, and cases 5 and 6 need the bank to support proof on the demo topics.

**Do:**
1. Offering semester for every course in the demo programmes (case 4), with the source.
2. The credit and elective-slot rules (case 2) and the CGPA and minor thresholds (case 3) as rows in the `rule` and `minor` tables, with `not published` where the institute publishes nothing and no guess. **This is T033, which has no active owner today. If the leads move it to you, do it first; if not, tell tech-pm in one line and mark cases 2 and 3 blocked.**
3. Goal graphs ready for a goal change on the demo goals (case 7): software to higher studies needs the CPI runway and exam timeline rows.
4. Bank trust (R-026) and at least 3 machine-checked questions on the demo goals' topics so a stronger score can prove a card (cases 5 and 6).

**Done when:**
- A query for any demo-programme course returns its offering semester, with a source.
- The rule and minor rows for cases 2 and 3 are in the seed, or the task says `not published` for each missing one.
- The readiness table lists the demo topics that can prove a card today.
- tech-pm's suite (T059) can run cases 4 and 7 with no hand-made data.

## Notes

- tech-1, 2026-12-01: cases 2 and 3 are blocked (T033, no active owner). Case 4: every programme course has an offering semester; the programme files do not name their source document. Cases 5 and 6: the topics that can prove a card are listed in `ops/insights/T057-data.md` on `wbs/4.1-knowledge-graphs`. Case 7: the CPI runway and exam timeline rows are not in the seed.
