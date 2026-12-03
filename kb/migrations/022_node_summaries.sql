CREATE TABLE IF NOT EXISTS kg_node_summaries (
    id            text PRIMARY KEY REFERENCES kg_nodes(id) ON DELETE CASCADE,
    graph         text NOT NULL,
    summary       text NOT NULL,
    status        text NOT NULL DEFAULT 'proposed' CHECK (status IN ('proposed', 'approved')),
    from_note_ids text[] NOT NULL DEFAULT '{}'
);
