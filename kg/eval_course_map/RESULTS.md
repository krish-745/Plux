# Results

## Stage 1: the shortlist, no model (D0, tune half, recall of the topic's real skills in the top K)

| Query | Search | Skill vectors | @5 | @10 | @20 | @30 | @50 | shared-skill @20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| course + topic | embedding | name | .358 | .538 | .687 | .772 | .846 | .612 |
| topic | embedding | name | .394 | .548 | .675 | .738 | .801 | .628 |
| topic | embedding | ctx | .366 | .520 | .649 | .712 | .785 | .678 |
| course + topic | embedding + keyword (RRF) | name | .321 | .485 | .672 | .752 | .831 | .595 |
| topic | keyword only | name | .290 | .371 | .508 | .593 | .699 | .471 |
| course + topic | top-down (lambda .3) | name | .169 | .260 | .384 | .472 | .561 | .694 |
| topic + the course's other topics | embedding | name | .233 | .374 | .543 | .634 | .753 | .405 |

- Sibling topics in the query hurt a lot. Keyword search alone is weak on short names, and fusing it with embeddings
  does not beat embeddings alone.
- Top-down boosts shared skills (.69 to .74 against .61 to .68) but hurts overall recall; a union with flat search is
  the thing to test next.
- Recall at 20 is only about .69 and at 50 about .85: a bare topic name does not name all of its skills.

## Stage 2: the model picks from the shortlist (tune half)

Metric: strict precision/recall against the topic's own real skills in the seed. "Course precision" also counts a pick
as right when it belongs to another topic of the same course. A pick of the same idea defined in another course
("Frequent itemsets and association rules" for "Association rule mining") counts as wrong in both, so both are lower
bounds. Settings tried, best F0.5 per row (n = picks kept per topic, min = model score kept, 3 is "clearly taught"):

| Setting | Best row | P | R | F0.5 |
| --- | --- | --- | --- | --- |
| K=20, topic only | n5 min3 | .723 | .338 | .589 |
| K=30, topic only | n3 min1 | .663 | .411 | .590 |
| K=30 plus 10 top-down | n5 min3 | .724 | .343 | .592 |
| K=50, topic only | n5 min3 | .714 | .373 | .604 |
| K=30, parent topics shown to the model (leak-free) | n5 min3 | .724 | .404 | .625 |
| K=50, parent topics shown | n5 min3 | .740 | .406 | .635 |
| K=30, parent topics shown, effort medium | n5 min3 | .729 | .409 | .630 |

(A first run of "parent topics shown" scored .72 because it showed the held-out topic's own name; fixed and rerun.)

- Showing each candidate's existing parent topics helps (+.035). Top-down, keyword fusion and sibling topics don't.
- K=50 and effort medium gain under .01: inside noise, so K=30 and the default low effort.
- The model almost never answers "none" (98% of topics linked), so a gate is needed. Cosine of the best skill to the
  topic: real topics (names) median .65, reworded .58, off-subject .34. Gate at .45 keeps 100% / 98% of real topics and
  blocks 85% of off-subject topics; with the model's min score 3 the false-link rate on off-subject topics is 2.8%.
- Without a model, cosine only (top 3 above .55) gets F0.5 .37: a last resort, not a plan.

## Chosen settings (picked on the tune half)

K = 30 shortlist from embedding search (query "course: topic. description", name-and-alias skill vectors), parent
topics shown to the model, up to 5 picks per topic, keep model score 3 only, gate at best cosine .45, effort low.

## Targets for the report half, written before the run

| Set | Target |
| --- | --- |
| D0 real names | F0.5 >= .55, strict precision >= .65, topic hit >= .85 |
| D1 reworded | F0.5 >= .52, strict precision >= .65 |
| D2 off-subject | false-link rate <= 8% of topics |

## Report half, one run with the chosen settings

| Set | Target | Result | Met |
| --- | --- | --- | --- |
| D0 real names (129 topics) | F0.5 >= .55, P >= .65, topic hit >= .85 | F0.5 .648, P .751, R .420, topic hit .882, course precision .848 | yes |
| D1 reworded (129 topics) | F0.5 >= .52, P >= .65 | F0.5 .642, P .765, R .390, course precision .842 | yes |
| D2 off-subject (72 topics) | false-link rate <= 8% | 9.7% (7 of 72 topics) | **no** |

The seven off-subject links (`offlinks.py`):
- Five are real matches to skills in the shared `common` graph, which every pool includes: Lathe operations, Truss
  analysis, Beam bending and Stress transformation (common has mechanics) and a compiler "Name resolution" topic matched
  to "Variable scope and lifetime" (common has programming basics). The "near" labels for those courses were wrong.
- Two are arguable: "Diction practice" to a phonetics skill and "Jury trial" to a dispute-resolution skill.
- The target is not changed after the fact. A cleaner D2 would drop near-subject courses that `common` covers.

Without a model (cosine only, top 3 above .55): F0.5 .38 on D0 and .34 on D1, so the no-model path is a last resort.

## Repeatability (cache bypassed, three runs, tune half, 129 topics)

Identical kept picks for 66.7% of topics across run pairs, mean Jaccard .86. So the same course can map differently on
a rerun. The picks must be stored with the change set at propose time, and preview and apply must use those stored
picks, never ask again.

## What this means for the build

- Shortlist: embedding search, K=30, query "course: topic. description", name-and-alias skill vectors. No keyword
  fusion, no sibling topics.
- Model: one call per course, parent topics shown, up to 5 picks, keep score 3, effort low.
- Gate: best cosine .45 before the model; below it a topic is unmapped.
- Store the picks (repeatability), and report strict P .75 / R .42 against the seed's own links (course-level
  precision .85). Recall is low by design: with no human review, an unmapped topic is better than a wrong link.

## Report half on the judges' family: gpt-5.6-luna, effort low (2026-12-01)

Same settings and report half, nothing retuned. Id `openrouter/openai/gpt-5.6-luna` (1.05M context), embeddings
unchanged; 62 calls. The exact judge model id is still the tech lead's call. Repeatability was not measured on it.

| Set | Target | gpt-5.6-luna | Met | gpt-6-luna rerun |
| --- | --- | --- | --- | --- |
| D0 real names | F0.5 >= .55, P >= .65, topic hit >= .85 | F0.5 .638, P .696, R .477, topic hit .919 | yes | F0.5 .653, P .760, R .416 |
| D1 reworded | F0.5 >= .52, P >= .65 | F0.5 .658, P .730, R .470 | yes | F0.5 .645, P .770, R .390 |
| D2 off-subject | false-link rate <= 8% of topics | 13.9% (10 of 72) | **no** | 11.1% (8 of 72) |

The gpt-6-luna column is a fresh run (the cache key gained a salt after the first run, so nothing was replayed). Against
the first run (P .751, off-subject 9.7%) it shows how far one model moves between runs.

### Off-subject, post-hoc relabel

Not a replacement for the row above: the labels were changed after seeing the links, and only linked topics were
rechecked, so this favours the mapper. Topics that `common` really teaches are dropped from the off-subject set
(Lathe operations, Milling operations, Truss analysis, Beam bending, Stress transformation, and Name resolution as
judged in the first analysis).

| Run | Relabelled topics | False links left | Rate |
| --- | --- | --- | --- |
| gpt-5.6-luna | 6 | Diction practice, Jury trial, Buckling, Semantic analysis | 4 of 66 = 6.1% |

An unbiased number needs off-subject courses labelled against `common` before a run.

## Second round (tune half): are 30 and score 3 the best, and is the model needed?

**Shortlist size K** (model pick, parent topics shown, gate .45, n5 min3; D1 = reworded; K=30 from the earlier run: .625 / .614):

| K | 10 | 15 | 20 | 30 | 40 | 50 | 75 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| right skill on the list | .54 | .64 | .69 | .77 | .82 | .85 | .91 |
| F0.5 real names | .586 | .608 | .595 | .625 | .642 | .634 | .639 |
| F0.5 reworded | .566 | .565 | .568 | .614 | .594 | .620 | .597 |

It rises to about K=30 and then plateaus (noise about plus or minus .02). K=30 to 50 are equivalent; beyond 50 costs tokens for nothing. In every row n=5, min=3 was also the best (n, min) pair.

**Selection without the model** (`nonai.py`: score by name vectors, production context vectors, a 70/30 mix, or pseudo-relevance
feedback; keep the top n above a floor and within a margin of the best; floors and margins swept; false links <= 8%):
best F0.5 .37 (P .42, R .24) on real names and .32 on reworded, against .625 with the model. The score scale, fusion and
feedback made no real difference. Search ranks "related" as high as "taught"; a floor or margin cannot separate them.

**AI-written skill names, then search chooses** (`hyde.py`): written, not run. The OpenRouter key hit its $4 limit
("Key limit exceeded"), so no model calls were possible.

Not tested: a cross-encoder reranker (needs a model our provider path may not offer), smaller models, K=10 with parent topics at other n.
