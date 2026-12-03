---
id: "note_priority_ai_nlp_named_entity_recognition"
title: "Scoring named entities by exact boundaries and type"
graph: "cs"
course_code: "CSX23"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: nlp_named_entity_recognition, w: 1.0}
sources:
  - title: "Token classification"
    url: https://huggingface.co/docs/course/en/chapter7/2
    licence: Apache-2.0
---

Named entity recognition identifies text spans and assigns types such as person, location, or organisation. A token classifier may emit BIO tags. A B tag starts a mention, an I tag continues a mention, and O marks a token outside any mention. The suffix on B and I gives the entity type. To score named entities, first turn token labels into spans. Represent each predicted span using its start position, end position, and label. Preserve sentence boundaries when forming spans.

With strict exact-match scoring, the predicted boundary and type must both match a gold mention. A prediction covering only part of a gold span receives no exact-match credit. A prediction with the correct boundary and wrong type also misses under strict scoring. A wrong type usually contributes both a false positive for the predicted mention and a false negative for the unrecovered gold one. Some evaluations allow partial overlap or ignore type. These choices can give different scores, so use the protocol named in the exercise.

Precision is the number of exact matches divided by the number of predictions. Recall is the number of exact matches divided by the number of gold mentions. When pooling counts over many sentences, micro-F1 is twice the match count divided by the combined number of predicted and gold mentions. This is equivalent to the harmonic mean of micro-precision and micro-recall when the relevant denominators are nonzero. Macro averaging gives equal influence to more groups, depending on which grouping is used. Token accuracy answers a different question because each outside token can count toward it.

## Worked example

Take the gold spans (2–3, ORG), (5, LOC) and (8, PER). The predicted spans are (2–3, ORG), (5, PER) and (8, PER). The first and third spans match strictly. Precision and recall are each 2/3, and F1 is 4/(3+3)=2/3. If boundaries alone are required, token 5 also becomes a match. Boundary-only F1 rises to 1. The gap between the two scores comes from a type error, so it can help to count type errors alongside boundary misses.

## Check yourself

One sentence gives two exact matches out of two predictions and two gold mentions. Another gives one match out of three predictions and four gold mentions. Across both, there are three matches, five predictions, and six gold mentions. Micro-F1 is 6/11. Check that you have pooled counts before taking the ratio. Averaging the sentence-level F1 values would also depend on the short first sentence and produce a different result.
