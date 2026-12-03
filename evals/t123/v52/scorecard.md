# Data quality scorecard

**bank v52 · INCOMPLETE**

- Release `origin/wbs/4.5-bank-v52` at `7960dce60eedf35298ba01b4fe411db042788d9b`
- Bank SHA `0accbfccae7845be8758115ea9a9456a2267539fd22cf0fab4bf4cee689b7f53`
- PRD §6.10 gates · 1 PASS, 3 FAIL, 4 PARTIAL, 8 BLOCKED

Historical audit `3cf6e9c01b7d7e34e9e15bb93f1c34ebdb8d57a8:docs/data-completeness-report.md`.

## PYQ queues

| Check | v38 count / population | Current count / population | Current outside quarantine |
| --- | ---: | ---: | ---: |
| PYQ source rows without exam year | 1,141/3,268 (34.9%) | 1,141/3,268 (34.9%) | 728 |
| Objective PYQs with an unverified stored key | 44/1,351 (3.3%) | 61/1,328 (4.6%) | 51 |
| PYQs with key-only structural failures | 416/3,268 (12.7%) | 376/3,268 (11.5%) | 169 |
| PYQs flagged for missing context | 688/3,268 (21.1%) | 677/3,268 (20.7%) | 677 |

## PRD §6.10 checks

| Check | Dimension | Bar | v38 | Current | Measured evidence |
| --- | --- | --- | --- | --- | --- |
| DQ-01 | Validity | 100% schema-valid course, rule and minor rows | BLOCKED | BLOCKED | — |
| DQ-02 | Integrity | 0 duplicate or unresolved references | PARTIAL | PARTIAL | 0 duplicate codes, 0 duplicate slots, 0 unresolved slots, 0 dangling edges |
| DQ-03 | Integrity | 0 prerequisite cycles | PARTIAL | PARTIAL | 0 unresolved skill DAG nodes |
| DQ-04 | Consistency | 100% cross-source agreement or listed exceptions | BLOCKED | BLOCKED | — |
| DQ-05 | Consistency | 100% term policy compliance or listed exceptions | BLOCKED | BLOCKED | — |
| DQ-06 | Accuracy | 100% human verification of rule values | BLOCKED | BLOCKED | — |
| DQ-07 | Accuracy | Wilson lower bound ≥ 0.85 on skill-edge audit, plus frozen skill review | BLOCKED | BLOCKED | — |
| DQ-08 | Accuracy | Model vs human κ ≥ 0.6 | BLOCKED | BLOCKED | — |
| DQ-09 | Accuracy | ≥ 95% matching blind-solver keys on released items | PARTIAL | PARTIAL | G3 verdicts 2,248/2,261 (99.4%), release coverage proxy 2,248/16,183 (13.9%) |
| DQ-10 | Completeness | ≥ 95% complete core catalogue per programme; electives reported | FAIL | FAIL | AI & DS Core 0/33 (0.0%) · AI & DS DE 0/30 (0.0%) · AI & DS IDE 0/63 (0.0%) · CSE Core 0/33 (0.0%) · CSE DE 0/33 (0.0%) · CSE IDE 0/63 (0.0%) · Economics Core 0/33 (0.0%) · Economics DE 0/23 (0.0%) · Economics IDE 0/52 (0.0%) · Mechanical Core 0/33 (0.0%) · Mechanical DE 0/15 (0.0%) · Mechanical IDE 0/63 (0.0%) |
| DQ-11 | Completeness | Report goal units with ≥ 2 gradable release items | PASS | PASS | ai_engineer 316/316 (100.0%) · designer 79/83 (95.2%) · founder 69/72 (95.8%) · gate_cs 737/738 (99.9%) · quant 240/240 (100.0%) · software_engineer 253/253 (100.0%) |
| DQ-12 | Completeness | 4/4 rule kinds sourced or marked not published | BLOCKED | BLOCKED | — |
| DQ-13 | Currentness | 100% dated sources and current-semester catalogue | FAIL | FAIL | 0/11,345 (0.0%) |
| DQ-14 | Traceability | 100% facts with source and page or row | FAIL | FAIL | document joins 9,518/9,518 (100.0%), 1 note locator anomalies |
| DQ-15 | Bank hygiene | < 2% near duplicates and no released missing-figure items | PARTIAL | PARTIAL | 0/1072 figure-flagged items machine-checked |
| DQ-16 | Profiles | All edge case, plannability, privacy and survey checks | BLOCKED | BLOCKED | — |

## Human sample

| Gate | Stratum | Sample / target | Assessed | Sensible / bar | Wilson 95% | Paired | κ | Status |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| G-EDGE | AI & DS | 50/50 | 0 | 0/45 | — | 0 | — | BLOCKED: awaiting human labels |
| G-EDGE | CSE | 50/50 | 0 | 0/45 | — | 0 | — | BLOCKED: awaiting human labels |
| G-EDGE | Economics | 50/50 | 0 | 0/45 | — | 0 | — | BLOCKED: awaiting human labels |
| G-EDGE | Mechanical | 50/50 | 0 | 0/45 | — | 0 | — | BLOCKED: awaiting human labels |
| G-TAG | All programmes | 20/20 | 0 | 0/18 | — | 0 | — | BLOCKED: awaiting human labels |

Review sheets `g_edge_labels.csv` and `g_tag_labels.csv` are bound to the release commit.

## Known issues

- **DQ-01 · tech-pm / tech-3** — Formal course/rule/minor schema and typed policy input required.
- **DQ-02 · tech-1 / tech-3** — Packaged key, slot and edge checks ran. Sourced academic prerequisites required.
- **DQ-03 · tech-1 / tech-3** — Skill prerequisite graphs checked for cycles. Academic prerequisite rows required.
- **DQ-04 · tech-3** — Reconciled curriculum PDF, course-page and graph evidence required.
- **DQ-05 · tech-3** — Verified academic prerequisites and term offerings required.
- **DQ-06 · product lead** — Human rule census against quoted clauses required.
- **DQ-07 · product lead / tech-pm** — Human stratified accuracy, frozen-skill validation and Wilson interval required.
- **DQ-08 · product lead / tech-pm** — Human and tagger labels with agreement, abstentions and confusion matrix required.
- **DQ-09 · tech-1** — G3 receipts and packaged G4 keys checked. The blind-solver release bar still needs a complete receipt.
- **DQ-10 · tech-1 / tech-3** — Core catalogue field coverage measured against the 95% bar. Types reported separately.
- **DQ-12 · tech-3** — Typed policy rows or documented not-published statuses required for all four rule kinds.
- **DQ-13 · tech-3** — Document effective dates checked. Current-term cross-source evidence required.
- **DQ-14 · tech-3** — Document joins, note page locators and question numbers checked. Source snapshots and sources.csv required.
- **DQ-15 · tech-1** — Figure flags and exact prompt matches audited. Question vectors are needed for the release duplicate rate at the PRD threshold.
- **DQ-16 · tech-pm / product lead** — Full profile release receipt required for runtime plannability, PS cases, privacy and survey marginals.
- **G-EDGE · product lead** — Complete and record independent human review.
- **G-TAG · product lead** — Complete and record independent human review.
- **T123 queues · tech-1** — Open PYQ queues still need source-backed repairs and receipts. Queue counts include quarantined items and track the packaged inventory.
- **DQ-16 · tech-pm / product lead** — The synthetic profile Croissant-RAI manifest and runtime assessment remain pending.

## Limits

- Item difficulty and discrimination require real response evidence.
- Privacy assessment of synthetic profiles belongs in DQ-16.

## Changelog

- v38: source-backed exam years and four historical PYQ repairs.
- v43: 31 T123 repairs and expanded quick-check supply.
- v47: served-item completeness quarantine and missing-receipt inventory.
- v49: served-key rechecks and additional goal practice.
- v51: expanded mock-band supply.
- bank v52: follow-up T123 repair ledger included.

## DATA receipts

Paths refer to the pinned release tree.

- Historical PYQ repairs (4 records) · `7960dce6:kg/gates/pyq_repairs_v38.json`
- Source-backed exam dates (3 records) · `7960dce6:kg/gates/pyq_archive_exam_dates.json`
- T123 PYQ repairs first shipped in v43 (31 records) · `7960dce6:kg/gates/pyq_repairs_t123.json`
- T123 exam-year queue review (1,141 records) · `7960dce6:kg/gates/t123_exam_years.json`
- T123 key-only queue review (416 records) · `7960dce6:kg/gates/t123_key_only.json`
- T123 objective-key queue review (44 records) · `7960dce6:kg/gates/t123_objective_keys.json`
- T123 missing-context queue review (688 records) · `7960dce6:kg/gates/t123_missing_context.json`
- Generated practice, including quick-check supply, G4 fingerprints (9,550 records) · `7960dce6:kg/gates/g4_receipts.json`
- Disputed-key quarantine (10 records) · `7960dce6:kg/gates/g3_serving_quarantine.json`
- Served-item completeness quarantine (14 records covering 1,603 items) · `7960dce6:kg/gates/served_completeness_quarantine.json`
- Served items awaiting receipts, by group (20 records covering 1,699 items) · `7960dce6:kg/gates/served_missing_receipt_inventory.json`
- Served key rechecks (376 records) · `7960dce6:kg/gates/served_key_checks.json`
- Follow-up T123 row-level repair receipts (2,274 records) · `7960dce6:bank/receipts/t123_repairs.jsonl`
