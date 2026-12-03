-- Documents, pages and provenance. Evidence only: nothing here is an official fact or an inferred relation.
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

CREATE TABLE IF NOT EXISTS document_pages (
    id            bigserial PRIMARY KEY,
    document_id   uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page          int  NOT NULL,
    text          text NOT NULL,
    extractor     text NOT NULL,         -- textlayer | chandra-fast | rapidocr
    quality_flag  text NOT NULL DEFAULT 'ok',
    tsv           tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED,
    UNIQUE (document_id, page)
);
CREATE INDEX IF NOT EXISTS pages_tsv_idx ON document_pages USING gin (tsv);

CREATE TABLE IF NOT EXISTS reviews (
    id          bigserial PRIMARY KEY,
    table_name  text NOT NULL,
    row_id      text NOT NULL,
    reviewer    text NOT NULL,           -- team handle, never a name
    decision    text NOT NULL,           -- verified | rejected | edited
    before      jsonb,
    after       jsonb,
    at          timestamptz NOT NULL DEFAULT now()
);
