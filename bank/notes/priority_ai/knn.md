---
id: "note_priority_ai_knn"
title: "Choosing neighbours and counting their votes"
graph: "cs"
course_code: "CSX21"
authorship: "project"
as_of: "2026-12-01"
covers:
  - {skill: knn, w: 1.0}
sources:
  - title: "Nearest Neighbors"
    url: https://scikit-learn.org/stable/modules/neighbors.html
    licence: BSD-3-Clause
---

A nearest-neighbours classifier stores examples with their labels. To predict a query, it measures the distance from the query to each example, ranks those examples, and asks the nearest ones to vote. The number of examples that get a vote is k. For ordinary binary voting, each neighbour contributes one vote, and the class with the larger count wins. State a tie rule whenever the setup can produce equal votes or equal distances at the boundary.

Manhattan distance adds the absolute coordinate differences. Euclidean distance takes the square root of the sum of their squares. Squared Euclidean distance preserves the ranking, so it is sufficient when a question asks which point is nearest. A distance metric can change the order of candidate points. Its choice also interacts with feature scales. If one feature varies by thousands while another varies by tenths, the first can dominate both metrics. Fit scaling on the training split and apply the same transform to validation or test queries.

With k = 1, a single nearby mislabeled example can change a prediction. A larger k cancels some local noise, but can also swallow a small cluster into a larger surrounding class. Select k using validation data and measure the final result once on a held-out test set. For distance-weighted voting, closer examples carry more influence. If using inverse distance, specify how the implementation treats an exact match before computing reciprocals.

## Worked example

The query is (0,0). The training points are A=(4,0) labelled 0, B=(3,2) labelled 1, and C=(0,5) labelled 1. Manhattan distances are 4, 5 and 5, so A alone wins for k = 1. Squared Euclidean distances are 16, 13 and 25, so B wins for k = 1 with the Euclidean metric. With k = 3, all three points vote and class 1 wins by two votes to one under either metric. Computing distances, selecting neighbours and counting votes are three distinct steps.

## Check yourself

Three selected neighbours have distances 1, 2 and 4 and labels 0, 1 and 1. What happens if we switch from equal voting to inverse-distance voting? Equal votes choose class 1 by two to one. Under inverse distance, class 0 gets weight 1 and class 1 gets 1/2 + 1/4 = 3/4. The ordering of neighbours has stayed fixed, so the reversal comes entirely from the weighting rule.

Try the same exercise after rescaling one coordinate. The nearest point can change even though the original labels and sample order stay fixed.
