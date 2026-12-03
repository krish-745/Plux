-- Live uploads, round 2 (docs/architecture/live-ingest-test-plan.md, A9 and A10). Re-runnable, like every migration.
-- next_attempt_at: when a queued or retrying upload may be claimed again (backoff after a provider outage, or a deferral
--   while the same file is being processed elsewhere). The worker claims only rows whose time has come.
-- graphs: every graph the upload wrote notes into, so resetting any of them undoes the whole upload (graph keeps the
--   majority graph shown to the admin).

ALTER TABLE kg_uploads ADD COLUMN IF NOT EXISTS next_attempt_at timestamptz NOT NULL DEFAULT now();
ALTER TABLE kg_uploads ADD COLUMN IF NOT EXISTS graphs text[] NOT NULL DEFAULT '{}';

-- uploads saved before this migration: their graphs from their notes
UPDATE kg_uploads u SET graphs = g.graphs
FROM (SELECT n.document_id, array_agg(DISTINCT k.graph ORDER BY k.graph) AS graphs
      FROM kg_notes n JOIN kg_nodes k ON k.id = n.id AND k.origin = 'upload' GROUP BY n.document_id) g
WHERE u.document_id = g.document_id AND u.graphs = '{}';

CREATE INDEX IF NOT EXISTS kg_uploads_due_idx ON kg_uploads (status, next_attempt_at);
