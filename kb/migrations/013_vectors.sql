-- Kind B retrieval: what hybrid search reads (kg-retrieval-plan step 6; row text from the 2026-11-17 choice).
-- Re-runnable, like every migration.

-- The text each searchable item is matched and embedded on. One view, always in step with the graph tables, so an
-- admin rename shows up at once (its vector is then stale by text_sha and gets re-embedded). Keyword search
-- (retrieve.find_nodes) reads the same columns, so the matched rows and the embedded rows are the same text.
-- Levels by position (tech-1's _NODE_ROWS, 2.5 89391be):
--   L1, a course or area that holds topics: "<name>: <its L2s>"  (a resource collection has no topics: not an L1)
--   L2, a topic part_of an L1:              "<topic>: <its skills>"
--   L3, a skill:                            "<its L2s> · <skill> · <aliases>"  (no L1 prefix: it made a whole course match)
--   a note: its name and whole text;  a resource: its name and summary  (level NULL).
-- name / aliases / ctx are the row's own name, its aliases, and its parent or child names: find_nodes weights them
-- A / B / C. Lists are sorted so the text (and its text_sha) is stable.
DROP VIEW IF EXISTS kg_search_rows;
CREATE VIEW kg_search_rows AS
WITH RECURSIVE
l1 AS (SELECT n.id, n.kind, n.graph, coalesce(c.name, t.name) AS name FROM kg_nodes n
         LEFT JOIN kg_courses c ON c.id = n.id LEFT JOIN kg_topics t ON t.id = n.id
       WHERE n.kind IN ('course', 'area')),
l2 AS (SELECT DISTINCT t.id, t.name, n.graph, e.dst AS l1 FROM kg_topics t
         JOIN kg_nodes n ON n.id = t.id AND n.kind = 'topic'
         JOIN kg_edges e ON e.src = t.id AND e.type = 'part_of' JOIN l1 ON l1.id = e.dst),
-- shortcut: data from before 4.1's ad05f34 can put a middle topic between a skill and its L2, so climb up to 4 hops
-- (as _NODE_ROWS does); drop the climb once the three-level kg is merged here
up (skill, node, d) AS (
  SELECT e.src, e.dst, 1 FROM kg_edges e JOIN kg_nodes s ON s.id = e.src AND s.kind = 'skill' WHERE e.type = 'part_of'
  UNION ALL
  SELECT u.skill, e.dst, u.d + 1 FROM up u JOIN kg_edges e ON e.src = u.node AND e.type = 'part_of'
  WHERE u.d < 4 AND NOT EXISTS (SELECT 1 FROM l2 WHERE l2.id = u.node)),
sk AS (SELECT DISTINCT u.skill, l2.id AS l2, l2.name AS l2_name FROM up u JOIN l2 ON l2.id = u.node),
l3_ctx AS (SELECT skill, string_agg(DISTINCT l2_name, ', ' ORDER BY l2_name) AS ctx FROM sk GROUP BY skill),
l2_ctx AS (SELECT x.l2, string_agg(x.name, ', ' ORDER BY x.name) AS ctx
           FROM (SELECT DISTINCT sk.l2, k.name FROM sk JOIN kg_skills k ON k.id = sk.skill) x GROUP BY x.l2),
l1_ctx AS (SELECT l1, string_agg(DISTINCT name, ', ' ORDER BY name) AS ctx FROM l2 GROUP BY l1),
tree AS (
  SELECT k.id, n.graph, 'skill'::text AS kind, 3 AS level, k.name,
         nullif(array_to_string(k.aliases, ', '), '') AS aliases, x.ctx
  FROM kg_skills k JOIN kg_nodes n ON n.id = k.id LEFT JOIN l3_ctx x ON x.skill = k.id
  UNION ALL
  SELECT t.id, t.graph, 'topic', 2, t.name, NULL, x.ctx
  FROM (SELECT DISTINCT id, name, graph FROM l2) t LEFT JOIN l2_ctx x ON x.l2 = t.id
  UNION ALL
  SELECT l1.id, l1.graph, l1.kind, 1, l1.name, NULL, x.ctx FROM l1 JOIN l1_ctx x ON x.l1 = l1.id)
SELECT id AS item_id, graph, kind, level, name, aliases, ctx,
       CASE WHEN level = 3 THEN concat_ws(' · ', ctx, name, aliases) ELSE concat_ws(': ', name, ctx) END AS row_text
FROM tree
UNION ALL
SELECT k.id, n.graph, 'note', NULL, k.name, NULL, NULL, k.name || E'\n\n' || coalesce(k.note_text, '')
FROM kg_notes k JOIN kg_nodes n ON n.id = k.id
UNION ALL
SELECT r.id, n.graph, 'resource', NULL, r.name, NULL, NULL, concat_ws(E'\n\n', r.name, r.summary)
FROM kg_resources r JOIN kg_nodes n ON n.id = r.id;

-- Word match on notes and resources needs an index (note text is long); skill-tree rows are short enough to match live.
ALTER TABLE kg_notes ADD COLUMN IF NOT EXISTS tsv tsvector
    GENERATED ALWAYS AS (to_tsvector('english', name || ' ' || coalesce(note_text, ''))) STORED;
CREATE INDEX IF NOT EXISTS kg_notes_tsv ON kg_notes USING gin (tsv);
ALTER TABLE kg_resources ADD COLUMN IF NOT EXISTS tsv tsvector
    GENERATED ALWAYS AS (to_tsvector('english', name || ' ' || coalesce(summary, ''))) STORED;
CREATE INDEX IF NOT EXISTS kg_resources_tsv ON kg_resources USING gin (tsv);

-- One vector per item per model. `model` holds the name and size (text-embedding-3-large@1024), and the column has no
-- fixed size, so switching EMBEDDING_MODEL needs no migration. Every vector query filters on model. Search is exact
-- (about 15k vectors: milliseconds); if an index is ever needed, make it partial per model:
--   CREATE INDEX ... USING hnsw ((embedding::halfvec(N)) halfvec_cosine_ops) WHERE model = '...';
CREATE TABLE IF NOT EXISTS kg_vectors (
    model     text NOT NULL,
    item_id   text NOT NULL REFERENCES kg_nodes(id) ON DELETE CASCADE,
    text_sha  text NOT NULL,          -- sha256 of the row text embedded; a changed text means a stale vector
    embedding halfvec NOT NULL,
    PRIMARY KEY (model, item_id)
);
