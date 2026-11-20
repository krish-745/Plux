-- Page-level citations without re-chunking (kg-retrieval-plan step 4). A note stays the unit of meaning (its covers
-- links, its vector); its parts are the original pieces it was grouped from, each with its own pages. A citation names
-- the part that best matches the question or the answer. Only notes grouped from several pieces have parts; any other
-- note is cited by its whole page range. part_text is always a slice of the note's own text. Re-runnable.
CREATE TABLE IF NOT EXISTS kg_note_parts (
    note_id   text NOT NULL REFERENCES kg_notes(id) ON DELETE CASCADE,
    ord       int  NOT NULL,
    pages     int[] NOT NULL,
    part_text text NOT NULL,
    tsv       tsvector GENERATED ALWAYS AS (to_tsvector('english', part_text)) STORED,
    PRIMARY KEY (note_id, ord)
);
CREATE INDEX IF NOT EXISTS kg_note_parts_tsv ON kg_note_parts USING gin (tsv);
