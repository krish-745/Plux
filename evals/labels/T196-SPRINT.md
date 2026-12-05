# T196 label sprint: status

3 Dec 2026. Raters for every batch: tech-pm and the product lead. People label and agents never do. Labelling happens on the review page ([review/README.md](review/README.md)). Batch rules and splits are in [PLAN.md](PLAN.md).

## Ready to label now

| Set | Items | What a person decides | Gate | Where answers go |
| --- | ---: | --- | --- | --- |
| G-EDGE, bank v55 | 200 (50 per programme) | Is the prerequisite link sensible: y / n / unsure | 45 of 50 sensible per programme | `evals/t123/v55/g_edge_labels.csv` |
| G-TAG, bank v55 | 20 | Do the tags and weights fit: y / n / unsure | 18 of 20 | `evals/t123/v55/g_tag_labels.csv` |
| T190 question drafts | 494 code-pass drafts | approve / reject | Both approve to ship, as practice | `evals/t190/out/pack/tune/ratings.jsonl` |
| T145 judge pilot | 18 synthetic replies | pass / fail | Workflow check only: no gate claim | `evals/out/label_packs/tune/ratings.jsonl` |
| Plux packs (T197), wait for rubric | 47 tune + 7 held-out | One tab per type with its own DRAFT choices (guard: block / allow; help reply: good / needs changes; Hindi memory: matches / does not; side span: right / wrong; all with unsure). The product lead confirms them first | κ after the product lead freezes the rubric | same file; held-out stays sealed |

Order: G-EDGE and G-TAG first (small, yes/no), then T190 in batches of about 25, then the T145 pilot and Plux.

## Blocked: what each one needs

| Set | Blocked on | Owner |
| --- | --- | --- |
| T145 full calibration (50 replies per type, κ ≥ 0.6) | The type map and label vocabulary from T090/T109, then an approved live reply run (`evals/labels/T145-GATHER.md`) | tech lead approves the run; tech-pm runs it |
| E8 open answers (20–30 per kind) | The recipe version and the kinds frozen (T173) | product lead |
| Studio rubrics (50 per type) and M13 (100) | Named Studio assets and rubric versions (T195); M13's "0.9" undefined | product lead |
| G1 figure and context flags | Count confirmed and safe item manifest (T192) | tech-1 |
| 14 source rows marked verify | Approved source manifest (T124) | tech-3, tech-1 |
| To-do relevance (50) | Dated source and eligibility checks (T194) | product lead |
| Plux gold paths, claim matches, T089's 85 cases | Graph manifest, claim rubric, T109 port (T197) | tech-3, tech-pm |

Each blocked set uses the same page once its pack exists: add an entry to `review/sets.json`.

## Machine-checked fallback

People label what each gate needs. Everything else keeps `trust = machine-checked` (DECISIONS Merge-8) and is never shown as reviewed or used as proof.

## Done when

Every set above has both raters' labels, a recorded agreement score (κ and exact agreement) and the rater handles per batch. Until then the scorers report INSUFFICIENT or BLOCKED.

## Notes

- v55's `kg/release.py` hashes paths with the OS separator, so the bank hash fails on Windows. `evals/release_scorecard.py` normalises to `/` for now. The proper fix is `as_posix()` in `kg/release.py` (stream 4).
- On Windows, four pack tests fail because they expect Unix file modes (0600). They pass on Linux and macOS.

## Results, 4 Dec 2026 (joint labels)

tech-pm and the product lead labelled every item together, one consensus answer each, stored under tech-pm and marked `joint` (`review/sets.json`). There is no independent second rating, so agreement (κ) is not measured for these sets. The κ gates (Plux, T145 calibration) still need a second, independent pass.

| Gate | Result |
| --- | --- |
| G-EDGE CSE | PASS, 45 of 50 sensible |
| G-EDGE AI & DS | PASS, 49 of 50 sensible |
| G-EDGE Economics | FAIL, 41 of 50 (bar 45) |
| G-EDGE Mechanical | FAIL, 38 of 50 (bar 45) |
| G-TAG | PASS, 20 of 20 |
| T190 ship | 494 of 494 reviewed: 406 approved and ship as practice, 88 rejected |
| T208 queue | Done on the page: 47 dated, 119 studio, 8 key fixes, 85 key clashes, 170 figures |

## DQ-06 ordinance checks for T241, 5 Dec 2026

tech-2 confirmed these nine rule values from `seed/rules/rule.jsonl` at `7a32516d`.

- [x] `R060` (§10) — correct
- [x] `R061` (§12.1(a)) — correct
- [x] `R062` (§11.1(b)) — correct
- [x] `R063` (§11.3) — correct
- [x] `R064` (§13.1) — correct
- [x] `R065` (§13.2) — correct
- [x] `R066` (§8.7) — correct
- [x] `R067` (§7.4) — correct
- [x] `R068` (§4.1) — correct
