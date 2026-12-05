-- Several goal graphs in one database (D016): cs (SDE, AI), founder and design. Re-runnable, like every migration.
-- graph: which graph's load wrote the node. A graph's reset and seed export touch only its own nodes, so loading
-- founder never empties cs. Ids never collide across these three (prefixes x_, fnd_, des_). common is kg/common (the
-- first year and the IDE/HSS pool) as its own graph, loaded once: cs, me and econ load on top of it, so they share a database.

ALTER TABLE kg_nodes ADD COLUMN IF NOT EXISTS graph text NOT NULL DEFAULT 'cs';
ALTER TABLE kg_nodes DROP CONSTRAINT IF EXISTS kg_nodes_graph_check;
ALTER TABLE kg_nodes ADD CONSTRAINT kg_nodes_graph_check CHECK (graph IN ('cs', 'me', 'econ', 'founder', 'design', 'upsc', 'common'));
CREATE INDEX IF NOT EXISTS kg_nodes_graph_idx ON kg_nodes (graph);
