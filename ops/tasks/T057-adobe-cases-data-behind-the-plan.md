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

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T047](T047-build-item-families.md)/[T048](T048-premade-hints-for-premade-questions.md) inputs and lawful seed, [T033](T033-minors-rules-online-credit.md) only for real rules; keep all other work runnable

**Release the bank and Adobe data dependencies**

**Rows:** R-026 R-027 R-039 R-047 R-131 R-133 R-134 R-242 R-266 R-267 R-278. **Owner:** tech-1; tech-3 retains source ownership; tech-pm independently replays and product lead controls UI acceptance.
- Goal/boundary: questions serve and prove only at the right trust, with lawful content and qualified figures. Reuse v29 release/diffs and T047/T048, not all conflicting branches; T033 authoritative rules, graph T034. Do not relabel all automated checks as person-checked.
- Paths/base: `kg/*`, `seed_data/*`, `bank/*` at reconciled SHA then T054; upstream T041 source-use manifest. Existing release test `kg/test_release.py`; `needs_figure`/trust expected in serve and proof query, not just admin fields.
- Check B→S: `pytest kg/test_release.py` where present; regenerate twice byte-identical and compare manifest. Record G1–G7 and fast lane G1/G3/G4 with planted 20 wrong keys, ≥8/10 ambiguous, 10/10 duplicates and 10/10 missing figures detected (R-266); ≤3% wrong keys in a fresh stratified sample, label human vs machine. Report all eligible units and separately fixed high-weight denominator: R3 100% of ≥0.7 goal units for Software/AI plus ME→Software core at required scope; one item, proposed-only, missing figure or exposure never proves. Freeze same-release bands. Distinct users' two reports quarantine, repeat by one cannot substitute; release/version changes preserve historical valid proof unless wrong-key correction with approved replay. Admin queue receives seeded doubtful edge from outcomes, not a claimed causal verdict. For Adobe 4/7 provide actual sourced offerings/goal row releases; blocked 2/3 when verified rules absent, never paste academic constants.
- Handoff: Data/Mastery. Versioned seed, data dictionary, licence limits, all-skill/high-weight and sampled counts, exact checks, signer; unblock T052/T056/T070. Fallback verify filters and release checks on synthetic bank with documented limitations.

## Note from tech-1, 2026-12-01 (late): what each case needs

- **Cases 2 and 3 (credit and elective-slot rules, CGPA and minor thresholds): blocked on T033, which needs three things only people can give.** (1) An owner. T033 is still tech-3's and open; say whether it moves to tech-1. (2) The extractor outputs. `minors_extract.py`, `rules_extract.py` and `syllabus_html.py` live on `origin/wbs/3.2-site-scraper` and `origin/wbs/6.1-integration`; their outputs and the page snapshots are not in git, so someone must run them or say where the snapshots are on a laptop. (3) A person to check about 30 `rule` values against their quoted clauses and fill in `verified_by`, and to say whether the minor CGPA cut-off is `not published`. tech-1 will not guess any value. Once (1) and (2) exist, tech-1 loads the `minor`, `open_elective`, `rule` and `online_course` tables into the seed.
- **Case 4 (offering semester): the data is there, the source is not.** All 78 common, 59 cs, 44 econ and 36 me programme courses have a semester (0 without). What is missing is the source document for each programme file (`kg/<graph>/<programme>/program.json`). tech-1 needs the document name and page for each programme, with the institute host masked and the snapshot SHA-256 in the private manifest (rule `constraints.data.institute`).
- **Case 7 (software to higher studies): the CPI runway and exam timeline rows are not in the seed.** They are facts (typical CPI cut-offs for higher studies, exam dates), not generated data. The product lead has to say which sources count and who writes them. tech-1 will not invent numbers.
- **Cases 5 and 6 (a stronger score proves a card): ready.** Release v33 lists the topics with 3 or more machine-checked questions per goal in `ops/insights/T057-data.md`. Quant 63%, Designer 63%, Founder 61% of units pass; GATE CS 45%, AI 22%, SWE 19% do not reach 60%, so on those goals the proof rule falls back as D019 describes.

## Learning-loop eval note (2026-12-02)

`codex/prd-v2-learning-loop` at `1a3444c2` provides a 51-skill source manifest and 494 new draft items for release review. Under assumed admission, global empty prerequisite pools fell from 1,247 to 1,212 of 1,733 with this wave alone. In the combined staged arms, 15 of 23 saved transcript-backed weeks still had an empty prerequisite pool, down from 23. All 31 transcript fixtures reached intake, including nine AI & Data Science learners. Eight registration/credit/slot conflicts still prevented complete plans. The eval stages rows temporarily; use T041 provenance and QB-02 release checks before importing items into a release.

With the residual wave at `5513726b`, none of the 23 saved transcript weeks had a held topic waiting on an empty prerequisite pool. The same eight constraint stops remain. The combined staged inventory contains 650 eligible quizzes and 38 worked exercises across the 688 items. Globally, 1,199 of 1,733 prerequisite skills still have zero eligible quizzes. Use the first-week findings to prioritize admission while keeping the global inventory denominator visible.
