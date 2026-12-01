-- Bank trust (PRD v2 04h §5, R-026, R-039, 04f §5). load_pg.stamp fills trust, needs_figure and bank_version from the
-- seed when it loads; raw_difficulty (4 to 16, 04e §5) is known for generated items only.
-- kg_option_signals is not made: kg_answer_grading.signals (017) holds it.
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS trust text NOT NULL DEFAULT 'proposed'
    CHECK (trust IN ('proposed', 'machine-checked', 'person-checked', 'calibrated'));
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS raw_difficulty int CHECK (raw_difficulty BETWEEN 4 AND 16);
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS needs_figure bool NOT NULL DEFAULT false;
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS bank_version int;
CREATE TABLE IF NOT EXISTS bank_releases (
    version int PRIMARY KEY, sha text, manifest jsonb, loaded_at timestamptz NOT NULL DEFAULT now());
