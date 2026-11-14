-- Documents: one row per source file. Evidence only: nothing here is an official fact or an inferred relation.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    sha256        text NOT NULL UNIQUE,
    title         text,
    doc_type      text,
    bucket        text NOT NULL,
    department    text,
    course_code   text,            -- current code when the folder gave one
    course_raw    text,            -- raw folder or paper code (old codes kept as found)
    exam_year     int,
    semester      text,
    exam_kind     text,
    page_count    int,
    ingestion_status text NOT NULL DEFAULT 'loaded',
    dev_only      boolean NOT NULL DEFAULT true,   -- true until the product lead clears it to ship
    ship_candidate boolean NOT NULL DEFAULT false,
    dev_path      text              -- dev-only locator; never exported
);
CREATE INDEX IF NOT EXISTS documents_course_idx ON documents (course_code);
CREATE INDEX IF NOT EXISTS documents_type_idx ON documents (doc_type);
