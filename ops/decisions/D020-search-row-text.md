---
id: D020
type: decision
owner: tech-1
status: proposed
stream: 4
feeds: [2, 6]
links: [D018, I-405, T030]
updated: 2026-11-19
---
# D020: what a skill-tree row says when it is searched and embedded

Taken by tech-1 on 2026-11-17. It changes `docs/architecture/kg-retrieval-plan.md` step 6, which said a skill is embedded from "its name, aliases and definition".

1. **Search covers all three levels at once** (D018). The student never picks a level; one ranked list holds courses (L1), topics (L2) and skills (L3).
2. **Each node has one row of text**, used both for word match and for its vector (the `kg_search_rows` view, `kb/migrations/013_vectors.sql`):
   - L3, a skill: its L2 names, its name, its aliases (`<L2s> · <skill> · <aliases>`);
   - L2, a topic: its name, then its skills' names;
   - L1, a course or Skill Map area that holds topics: its name, then its L2 names.
3. **No definitions.** Skills have none written by a person, and generated ones would put model words into the search text.
4. **No L1 name on skill rows.** It made a course's name match every skill in the course.
5. **Word match weights** the row's own name (A), its aliases (B) and its parent or child names (C), and adds a name-fit term, so a query that is a topic's name finds that topic first (`find_nodes`, tech-1's `evals/sources/levels_eval.py`).

**Why:** one text for both halves of the search means a rename re-embeds exactly what word match sees. The bake-off (I-405) found the L2 name on skill rows lifts skill MRR (0.785 to 0.812) and costs nothing else.

**What it costs:** a skill whose name is vague and has no aliases is found only through its topic. A skill under two topics carries both names.

**Open:** none for the product lead; this is how search works, not what the student sees.
