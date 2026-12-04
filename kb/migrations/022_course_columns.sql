-- T233: load course metadata columns from seed/rules/course_columns.jsonl into kg_courses.
-- Course type mapping: Core -> Core, DE / SPEC -> DE, IDE / HSS / minor -> IDE (kg/SCHEMA.md).
-- Re-runnable, like every migration.
ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS mode text;
ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS semester_offered text
    CHECK (semester_offered IS NULL OR semester_offered IN ('odd', 'even', 'both'));
ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS source_locator text;
ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS as_of text;
ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS verified_by text;
