# O7 proposal: the claim check's word list

From tech-3, for the tech lead to sign (T150, DECISIONS O7). Written 3 Dec.

## What we're asking you to sign

The claim check catches a reply that gets the graph wrong. For example, it says A builds on B when the graph says it's the other way round. To spot a claim, it has to recognise skill and course names in a sentence, and that recognition rests on a word list. Until you sign the list, the prerequisite check stays off in the app (`CLAIM_CHECK=1` turns it on).

The prerequisite part of the list is your A3 code in `prototype/api/claims.py`. I didn't change it. I'm proposing we sign it as it is, plus the three claim kinds T150 added.

## Where the names come from

- **Skills:** each skill's name from the graph, its short name (the part before a colon or bracket) and its aliases. In the app these come from the `kg_skills` table and reload at most every 5 minutes. Offline and in evals, they come from all the seed graphs combined. That gives 4,435 skills, 10,925 names and 3,767 prerequisite links.
- **Prerequisite wording:** the phrases in `CONN_F`, `CONN_R`, `EXTRA_F` and `EXTRA_R` ("builds on", "needs", "comes before", "prerequisite for" and so on), matched on word stems.
- **Courses (new):** the course id, the course code, and the course name when it's at least 6 characters or more than one word. 1,212 names.
- **Counts (new):** a number followed by papers, cards, skills, questions, courses, topics or checks. The number has to appear in what the tools returned this turn.
- **Proof (new):** proven, mastered, strong at, solid at, ready for, weak at, beginner, intermediate, advanced. The tool results have to say that word.

## What the list leaves out

Each rule below means some real claims go unchecked. That's the price of fewer false blocks.

| Rule | What it drops | Example of what slips through |
| --- | --- | --- |
| Names shorter than 4 characters | 395 names, mostly acronyms (BFS, CDF, KNN, LDA) | "Least squares and the normal equations leans on SVD." |
| A name shared by more than 2 skills | 28 names (k-means, decision trees, DBSCAN, data cleaning) | "k-means leans on hierarchical clustering." |
| The stop list (graph, tree, set, function, algorithm, data, system, model, network, analysis, design, method, basics, introduction, overview, concepts, theory) | Nothing in today's seed graphs is named only one of these words, so it drops no names yet. It guards against future graph data | None today |

All four planted claims the check misses come from these rules. SVD is too short, and k-means and k-nearest neighbours (twice) are each shared by more than 2 skills.

## Scores

| Check | Caught | Good sentences wrongly blocked |
| --- | --- | --- |
| T150 bar: prerequisite (`evals.plux`) | 96 of 100 | 0 of 200 |
| T150: all four kinds (`evals.plux`) | 141 of 145 | 0 of 245 |
| Your 580-sentence set (`python -m evals.claims`) | 77% (exact wording 99%, paraphrased 81%, loose 18%) | 1.8% |

The 90 rows for the three new kinds (45 planted, 45 good) were generated from the rules themselves. They show the wiring works. They don't show how the check handles real model wording. The 580-sentence set is the better test of that, and it says loose paraphrase is where we're weak.

## Two things to decide

1. **Course, count and proof checks run in the app today, without a signature.** Only the prerequisite check is gated. They never block a good sentence in the tests (0 of 45). I'd keep them on. The other option is to put them behind `CLAIM_CHECK` too, which costs us their catches until you sign.
2. **Short acronyms.** Today's list skips SVD, BFS, PCA and the like. The sharper option is to let in any acronym of under 4 characters that's an alias of exactly one skill. That would catch the SVD miss. The cost is unmeasured: short words collide with ordinary text, so it needs a run on the 580-sentence set before we turn it on. I'd sign today's list first and test this separately.

## To sign

If you're happy, add one line to `docs/backend/DECISIONS.md` under O7: "Signed: the claim lexicon and stop list in `prototype/api/claims.py` as of commit X, plus Plux's course, count and proof lists." After that, `CLAIM_CHECK=1` can be the default.
