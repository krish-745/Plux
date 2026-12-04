---
id: T240
type: task
owner: tech-1
status: open
stream: 4
approver: tech-lead
links: [T230, T217, T239, R-023, R-027, R-130, DQ-11, 04f]
feeds: [2, 5]
assigned_by: tech-3 (proposed; tech lead confirmed 4 Dec)
updated: 2026-12-04
---
# T240: Questions for the courses that can't prove anything yet

**Why:** a student can only reach Proven on a unit that has 2 or more machine-checked questions (R-023). Otherwise the card says "not checkable yet". The courses below have modules and skills on the base, but 0 or almost 0 keyed questions. A student on these courses gets no proof at all. Two of them, Corporate Finance and Financial Markets and Derivatives, are exactly the courses Quant should lean on.

**Measured on the base (903d4263), 4 Dec:**

| Course | Skills | Keyed questions |
| --- | --- | --- |
| HSX46 International Trade and Investment (Econ core) | 34 | 0 |
| HSX50 Critical Economic Reading (Econ core) | 37 | 0 |
| HSX52 Health Economics (Econ core) | 30 | 0 |
| HSX61 Corporate Finance (Econ DE) | 40 | 0 |
| HSX72 Financial Market and Derivatives (Econ DE) | 42 | 0 |
| MEX14 Engineering Materials (ME core) | 42 | 0 |
| MEX20 Mechanical Measurements (ME core) | 41 | 0 |
| MEX24, MEX33 Manufacturing I and II (ME core) | 42 each | 4 and 6 |
| CSX27 Internet of Things (CS core) | 24 | 3 |
| CSX30, CSX54, CSX60 (CS DEs) | 18 to 25 | 0 |

**Do:**
1. Wait for T230's key overlay to land, then measure again. Past-paper keys may fix part of MEX14, MEX20 and the Manufacturing courses. Only write questions for what's still empty.
2. For each remaining course, write item families in the bank (`bank/families/`), the same way `gate_numeric` and `quant_numeric` are built. Answers are checked by code: SymPy, `fractions`, or enumeration. Numeric and MCQ first.
3. Aim for 3 machine-checked questions per unit (R-027). The floor is 2 (R-023).
4. Every item goes through G1 and the quarantine gate, with skill IDs and `tests` weights.
5. Don't copy problems from copyrighted books (organiser answer on problem sets). Use the course's own notes and open textbooks (OpenStax, MIT OCW) only as topic guides.

**Check first:** add a test that, for each course in the table, counts units with 2 or more released machine-checked questions.

**Done when:** every course in the table has at least 80% of its units at 2 or more keyed questions on the base, and DQ-11 in `evals/data_quality.py` reports the new counts.

**Skip:** project and internship courses (CSX64 to 67, MEX59 to 61, HSX65, 66, 78). They're proven by milestones, not questions.

**Owner confirmed (tech lead, 4 Dec):** tech-1, as proposed. Questions are written from the data we already have (no new collection, product decision of 3 Dec). Official UPSC, GATE and NIOS papers stay links only (PRD 10b P11).

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
