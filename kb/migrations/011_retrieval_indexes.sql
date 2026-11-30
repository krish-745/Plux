-- Indexes on foreign-key columns that had none (kg-retrieval-plan step 3): source_of and the retrieval joins use them.
-- Same names as prototype 1.1's retrieve.SCHEMA, so either can run first. Re-runnable, like every migration.
CREATE INDEX IF NOT EXISTS kg_questions_stem_id ON kg_questions (stem_id);
CREATE INDEX IF NOT EXISTS kg_notes_document_id ON kg_notes (document_id);
CREATE INDEX IF NOT EXISTS kg_resources_document_id ON kg_resources (document_id);
CREATE INDEX IF NOT EXISTS kg_question_sources_document_id ON kg_question_sources (document_id);
