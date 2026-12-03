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

**Release the bank and Adobe data dependencies**

**Rows:** R-026 R-027 R-039 R-047 R-131 R-133 R-134 R-242 R-266 R-267 R-278. **Owner:** tech-1; tech-3 retains source ownership; tech-pm independently replays and product lead controls UI acceptance.
- Goal/boundary: questions serve and prove only at the right trust, with lawful content and qualified figures. Reuse v29 release/diffs and T047/T048, not all conflicting branches; T033 authoritative rules, graph T034. Do not relabel all automated checks as person-checked.
- Paths/base: `kg/*`, `seed_data/*`, `bank/*` at reconciled SHA then T054; upstream T041 source-use manifest. Existing release test `kg/test_release.py`; `needs_figure`/trust expected in serve and proof query, not just admin fields.
- Check B→S: `pytest kg/test_release.py` where present; regenerate twice byte-identical and compare manifest. Record G1–G7 and fast lane G1/G3/G4 with planted 20 wrong keys, ≥8/10 ambiguous, 10/10 duplicates and 10/10 missing figures detected (R-266); ≤3% wrong keys in a fresh stratified sample, label human vs machine. Report all eligible units and separately fixed high-weight denominator: R3 100% of ≥0.7 goal units for Software/AI plus ME→Software core at required scope; one item, proposed-only, missing figure or exposure never proves. Freeze same-release bands. Distinct users' two reports quarantine, repeat by one cannot substitute; release/version changes preserve historical valid proof unless wrong-key correction with approved replay. Admin queue receives seeded doubtful edge from outcomes, not a claimed causal verdict. For Adobe 4/7 provide actual sourced offerings/goal row releases; blocked 2/3 when verified rules absent, never paste academic constants.
- Handoff: Data/Mastery. Versioned seed, data dictionary, licence limits, all-skill/high-weight and sampled counts, exact checks, signer; unblock T052/T056/T070. Fallback verify filters and release checks on synthetic bank with documented limitations.

## v34 release acceptance

Use the fixed T047 priority sets, record the bank and graph SHAs, and show the before/after counts alongside the exact questions each judged route can serve. Read back the same package after fresh seed and upgrade. Verify release guards keep disputed keys and incomplete figures out of student practice and check that existing difficulty bands and receipts replay. Run the approved original GATE drafts through the normal learner path and validate format, section coverage, answer keys and full score replay before promotion. Quant's passing forms are a regression check. R-047 needs a fresh stratified human sample on the candidate, with separate results for wrong keys, ambiguity and missing context and a wrong-key rate of at most 3%.

## v35 local verification

Bank SHA `f8881a0c52cb0b6732888d0167debb81c87aafa66d492f38dea180a000b10133`. The candidate has 10,950 questions, including 6,466 machine-checked and 4,484 proposed. All prior difficulty bands were preserved. Two runs of `python -m kg.release` reproduced the current manifest. Run `python -m evals data_quality --out-dir <output-dir>` to reproduce coverage. The overall gate is incomplete, including the academic source and human audit checks. The final wrong-key sample is still pending.

On disposable PostgreSQL, tests verified fresh seeding, in-place v34 upgrade, preservation of an existing answer edit and machine-checked membership for all 120 new items. The GATE draft tests replayed learner scoring on three original forms, with draft selection pinned to v34 membership and eligibility rechecked against v35. The drafts remain opt-in pending release acceptance. Quant and bank-trust regression tests passed. Docker image build was unavailable.

## v37 local verification

The v37 audit recorded 11,129 questions and 6,733 machine-checked. The original Software and AI priority lists reached 61/61 and 58/58. The current release audit remains incomplete. Draw the pinned 10% human sample with `python -m kg.audit.bank_sample --out <new-review.csv>`. Reviewers record wrong key, ambiguity and missing context independently. The sample contains 1,113 questions. Transfer into the admin review queue and human verdicts remain open, alongside the full PRD gate receipts and the Mechanical-to-Software route checks.

## Mechanical Software route and R-047 review

Admin Coverage shows the Mechanical Software priority route against the active bank, including direct tests from the study plan and outside checks. A Mechanical learner can answer an offered Software outside step from the normal plan. The attempt is scoped to that student, skill and current goal.

R-047 reviewers can draw the release sheet with `python -m kg.audit.bank_sample --out <new-sample.csv>` and resolve sampled prompts and keys locally with `python -m kg.audit.bank_sample --review-packet --out <new-packet.jsonl>`. Keep the packet local. Use `yes`, `no` or `unsure` for each defect and enter the reviewer ID. Score the completed or in-progress sheet with `python -m kg.audit.bank_sample --reviews <sample.csv> --out <new-results.json>`. The results show assessed counts and defect rates by department or graph and question format. M-31 uses the live trusted subset and caps wrong keys at 3%. The sample contains 1,113 items, of which 663 are trusted. Human verdicts and admin queue integration remain open.
