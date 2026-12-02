# Retrieval plan: changes to hybrid search (steps 5 and 6)

> tech-1's update to `docs/architecture/kg-retrieval-plan.md`, 16 Nov, copied as given. Item 3 was missing from the note as shared. How prototype 1.1 applies it is in `docs/architecture/prototype-1-1-plan.md` (R6, R7, E5) and `prototype-1-1-part6-llm-and-context.md` (L7).

1. How we merge word match and meaning match
- We use Reciprocal Rank Fusion. Each item gets 1 ÷ (k + its position) from each list, the two are added, and we sort by the total.
- We start with k = 60, the value from the original 2009 paper and Elasticsearch's default. We also try 10 and 30 in the size sweep, which needs no extra API calls.

2. How many skills to keep from the first search
- We don't pick a fixed number up front.
- On the gold set, we take the smallest number that catches the right skill for about 95% of questions.
- Then we check that the bigger pool doesn't make note ranking worse.
- Why we lean towards keeping more: dropping the right skill can't be fixed later, but extra wrong notes can be ranked down.

4. The second search stays
- The first search finds topics. The second finds the passage inside those topics that answers this exact question.
- It reuses the question's embedding, so it adds no API call.

5. Citation page
- As planned, this uses word match only, against the note's original pieces.
- New: match against the generated answer first. It reuses the note's own wording, so it matches better than the student's question.
- Embed the pieces too only if the page hit rate comes out low.

6. Rerankers
- No reranker on notes for now. The pool already removes most wrong matches, and the model writing the answer ignores off-topic notes.
- Optional reranker on the skill search, because that's where a mistake does the most damage. It works by asking the AI model we already call through LiteLLM to pick from the top 15 to 20 skills. That means no new provider and no new key.
- Add it only if the gold set shows the right skill is often in the top 20 but not near the top.

7. What the gold set and sweep must record
- Where the right skill and the right note land for each question.
- The page hit rate.
- Scores for k = 10, 30 and 60.
- Recall at each number of kept skills.

Still open
- Word-match settings: english (merges word forms) or simple (keeps code terms exact). Let the gold set decide.
- Query style: requiring every word often matches nothing on long questions. Test a match-any-word query instead.
