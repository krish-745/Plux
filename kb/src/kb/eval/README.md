# Retrieval evaluation

## 768 re-run (2026-12-01)

Ran `python -m kb.eval.embed_bakeoff` against an isolated database loaded from the committed seed, using the large embedding model through the configured provider. The run started at revision `cd399f86`; the shared checkout advanced while it was running. It embedded at 3072 dimensions and obtained shorter vectors by truncation and renormalisation, then fused word and vector ranks with reciprocal-rank fusion (RRF).

The gold set scored 42 queries: 4 from the supplied gold file and 38 draft extra queries; 16 supplied queries had no matching covered skill and were excluded as not in the KB. All 42 scored queries had at least one expected note or resource. Skill recall@5 counts a retrieved skill or a retrieved ancestor containing it; item metrics cover expected notes or resources. MRR is reciprocal rank averaged over scored queries. Recall values below are percentages.

| Dimensions | RRF k | Skill recall@5 (%) | Skill MRR | Note/resource recall@5 (%) | Note/resource MRR |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3072 | 10 | 90.5 | 0.836 | 88.1 | 0.646 |
| 3072 | 30 | 92.9 | 0.824 | 85.7 | 0.614 |
| 3072 | 60 | 92.9 | 0.824 | 83.3 | 0.607 |
| 768 | 10 | 90.5 | 0.823 | 83.3 | 0.614 |
| 768 | 30 | 90.5 | 0.818 | 85.7 | 0.599 |
| 768 | 60 | 90.5 | 0.818 | 83.3 | 0.590 |
| 256 | 10 | 90.5 | 0.819 | 83.3 | 0.609 |
| 256 | 30 | 92.9 | 0.804 | 88.1 | 0.597 |
| 256 | 60 | 92.9 | 0.802 | 83.3 | 0.593 |

At k=60, 768 is 2.4 percentage points below 3072 on skill recall@5 and equal on note/resource recall@5. One query is about 2.4 percentage points in this sample. The extra queries are draft and unreviewed, so these figures are not a calibrated production estimate.
