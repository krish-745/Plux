-- A video's length in seconds (null for every other resource). Re-runnable, like every migration.
ALTER TABLE kg_resources ADD COLUMN IF NOT EXISTS duration_s int CHECK (duration_s > 0);
