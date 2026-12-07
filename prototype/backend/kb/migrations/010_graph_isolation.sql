-- Graphs can't merge (kg-retrieval-plan step 1). The loader already keeps them apart; this makes Postgres refuse any edge
-- that breaks the rules, from Adminer edits or a future loader bug too:
--   founder, design, upsc: both ends in the edge's graph;
--   cs, me: each end in that graph or in common, never in the other department's graph;
--   common: both ends in common.
-- An edge's graph is the graph of its non-common end (common when both ends are in it). A trigger fills graph,
-- src_graph and dst_graph from the nodes, so the loader and the seed keep writing (src, dst, type, w).
-- Re-runnable, like every migration.

ALTER TABLE IF EXISTS kg_edges DROP CONSTRAINT IF EXISTS kg_edges_src_graph_fkey;  -- they depend on the key below
ALTER TABLE IF EXISTS kg_edges DROP CONSTRAINT IF EXISTS kg_edges_dst_graph_fkey;
ALTER TABLE kg_nodes DROP CONSTRAINT IF EXISTS kg_nodes_id_graph_key;
ALTER TABLE kg_nodes ADD CONSTRAINT kg_nodes_id_graph_key UNIQUE (id, graph);

ALTER TABLE kg_edges ADD COLUMN IF NOT EXISTS graph text;
ALTER TABLE kg_edges ADD COLUMN IF NOT EXISTS src_graph text;
ALTER TABLE kg_edges ADD COLUMN IF NOT EXISTS dst_graph text;

CREATE OR REPLACE FUNCTION kg_edges_fill_graph() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    SELECT graph INTO NEW.src_graph FROM kg_nodes WHERE id = NEW.src;
    SELECT graph INTO NEW.dst_graph FROM kg_nodes WHERE id = NEW.dst;
    NEW.graph := CASE WHEN NEW.src_graph = 'common' THEN NEW.dst_graph ELSE NEW.src_graph END;
    RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS kg_edges_fill_graph ON kg_edges;
CREATE TRIGGER kg_edges_fill_graph BEFORE INSERT OR UPDATE OF src, dst ON kg_edges
    FOR EACH ROW EXECUTE FUNCTION kg_edges_fill_graph();

-- edges loaded before this migration
UPDATE kg_edges e SET src = e.src WHERE e.graph IS NULL;  -- fires the trigger

ALTER TABLE kg_edges ALTER COLUMN graph SET NOT NULL;
ALTER TABLE kg_edges ALTER COLUMN src_graph SET NOT NULL;
ALTER TABLE kg_edges ALTER COLUMN dst_graph SET NOT NULL;

-- moving a node to another graph carries its edges' end graphs along, and the check below then decides
ALTER TABLE kg_edges DROP CONSTRAINT IF EXISTS kg_edges_src_graph_fkey;
ALTER TABLE kg_edges ADD CONSTRAINT kg_edges_src_graph_fkey FOREIGN KEY (src, src_graph)
    REFERENCES kg_nodes (id, graph) ON DELETE CASCADE ON UPDATE CASCADE;
ALTER TABLE kg_edges DROP CONSTRAINT IF EXISTS kg_edges_dst_graph_fkey;
ALTER TABLE kg_edges ADD CONSTRAINT kg_edges_dst_graph_fkey FOREIGN KEY (dst, dst_graph)
    REFERENCES kg_nodes (id, graph) ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE kg_edges DROP CONSTRAINT IF EXISTS kg_edges_graph_check;
ALTER TABLE kg_edges ADD CONSTRAINT kg_edges_graph_check CHECK (
    src_graph IN (graph, 'common') AND dst_graph IN (graph, 'common')
    AND (graph NOT IN ('founder', 'design', 'upsc') OR (src_graph = graph AND dst_graph = graph)));

CREATE INDEX IF NOT EXISTS kg_edges_graph_idx ON kg_edges (graph);
