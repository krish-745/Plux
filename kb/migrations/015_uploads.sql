-- Live uploads (docs/architecture/live-ingest.md): an admin's file becomes notes linked to skills, at runtime.
-- Uploaded notes are ordinary kg_nodes/kg_notes/kg_edges/kg_note_parts rows with origin 'upload' and a documents row with
-- bucket 'admin_upload', so retrieval reads them unchanged. Seed export leaves them out (kg/load_pg.py); a reset removes
-- them. Re-runnable, like every migration.

ALTER TABLE kg_nodes DROP CONSTRAINT IF EXISTS kg_nodes_origin_check;
ALTER TABLE kg_nodes ADD CONSTRAINT kg_nodes_origin_check CHECK (origin IN ('internal', 'external', 'upload'));

-- One row per uploaded file. The file's bytes stay here so an upload can be processed again (a prompt change, a retry
-- after a provider outage) without the uploader sending it again; deleting the row deletes them.
--   status: queued -> reading -> matching -> tagging -> saving -> embedding -> done | partial
--           rejected (we can't use it: off-topic, already in the graph, no teaching content, nothing matches)
--           failed (could not be processed: unreadable file, the model's answer failed its checks twice)
--           failed_retrying (the model provider is down; the worker tries again)
CREATE TABLE IF NOT EXISTS kg_uploads (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    filename     text NOT NULL,
    sha256       text NOT NULL,
    data         bytea,
    status       text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'reading', 'matching', 'tagging', 'saving',
                     'embedding', 'done', 'partial', 'rejected', 'failed', 'failed_retrying')),
    message      text,                 -- what the uploader sees: why it was rejected, or what was saved
    graph        text,                 -- the graph most of its notes went into
    document_id  uuid REFERENCES documents(id) ON DELETE SET NULL,
    report       jsonb,                -- per-step numbers: courses voted, list size, groups kept, calls, seconds, tokens
    attempts     int NOT NULL DEFAULT 0,
    created_at   timestamptz NOT NULL DEFAULT now(),
    updated_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS kg_uploads_status_idx ON kg_uploads (status);
CREATE INDEX IF NOT EXISTS kg_uploads_sha_idx ON kg_uploads (sha256);

-- Topics the model said no listed skill fits: what to add to the graph next. Never turned into skills automatically.
CREATE TABLE IF NOT EXISTS kg_upload_missing (
    upload_id  uuid NOT NULL REFERENCES kg_uploads(id) ON DELETE CASCADE,
    topic      text NOT NULL,
    pages      int[] NOT NULL DEFAULT '{}',
    PRIMARY KEY (upload_id, topic)
);

-- Model answers by (call type, prompt version, model, input hash): the model is not repeatable at temperature 0, so the
-- same file must read its earlier answer to get the same result.
CREATE TABLE IF NOT EXISTS kg_llm_cache (
    key        text PRIMARY KEY,
    kind       text NOT NULL,
    version    text NOT NULL,
    response   jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
