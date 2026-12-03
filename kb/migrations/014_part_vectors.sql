-- Vectors for note parts (kg_note_parts, migration 012), so a long note is matched by the piece that answers, and its
-- citation names that piece's pages. Same rules as kg_vectors (013): one vector per part per model, `model` holds the
-- name and size, a changed part_text makes the vector stale by text_sha, exact search (about 2.3k parts).
-- Re-runnable.
CREATE TABLE IF NOT EXISTS kg_part_vectors (
    model     text NOT NULL,
    note_id   text NOT NULL,
    ord       int  NOT NULL,
    text_sha  text NOT NULL,          -- sha256 of the part_text embedded
    embedding halfvec NOT NULL,
    PRIMARY KEY (model, note_id, ord),
    FOREIGN KEY (note_id, ord) REFERENCES kg_note_parts (note_id, ord) ON DELETE CASCADE
);
