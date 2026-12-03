-- T212: full-text retrieval alongside course notes. External text is opt-in at the port.
CREATE TABLE IF NOT EXISTS kg_external_passages (
    graph text NOT NULL,
    id text NOT NULL,
    source_id text NOT NULL,
    source_sha256 text NOT NULL CHECK (source_sha256 ~ '^[0-9a-f]{64}$'),
    skill_ids text[] NOT NULL CHECK (cardinality(skill_ids) > 0),
    provenance text NOT NULL CHECK (provenance = 'external'),
    passage jsonb NOT NULL,
    tsv tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', coalesce(passage->>'text', '')), 'A') ||
        setweight(to_tsvector('english', coalesce(passage->>'section', '')), 'B') ||
        setweight(to_tsvector('english', coalesce(passage->>'source_title', '')), 'C')
    ) STORED,
    PRIMARY KEY (graph, id),
    CHECK (passage->>'kind' = 'ext_chunk' AND passage->>'status' IN ('ship', 'ship_nc', 'internal'))
);
CREATE INDEX IF NOT EXISTS kg_external_passages_tsv ON kg_external_passages USING gin (tsv);
CREATE INDEX IF NOT EXISTS kg_external_passages_source ON kg_external_passages (graph, source_id);
