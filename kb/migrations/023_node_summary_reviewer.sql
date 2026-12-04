ALTER TABLE kg_node_summaries
    ADD COLUMN IF NOT EXISTS reviewed_by text;
