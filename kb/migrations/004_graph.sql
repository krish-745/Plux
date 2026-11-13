-- Course skill graph (kg/SCHEMA.md, Postgres section). Filled by `python kg/build.py --load` from kg/*.json.
-- Every item has a kg_nodes row and a row in its own table with the same id; (id, kind) keeps each item in the
-- table for its kind. Deleting a kg_nodes row removes the item, its edges and its windows (what --reset relies on).

CREATE TABLE IF NOT EXISTS kg_nodes (
    id    text PRIMARY KEY,
    kind  text NOT NULL CHECK (kind IN ('course', 'topic', 'skill', 'question', 'stem', 'note', 'goal')),
    UNIQUE (id, kind)
);

CREATE TABLE IF NOT EXISTS kg_edges (
    id    bigserial PRIMARY KEY,                 -- so a reviews row can name one edge
    src   text NOT NULL REFERENCES kg_nodes(id) ON DELETE CASCADE,
    dst   text NOT NULL REFERENCES kg_nodes(id) ON DELETE CASCADE,
    type  text NOT NULL CHECK (type IN ('part_of', 'requires', 'tests', 'covers', 'derived_from', 'needs')),
    w     real CHECK (w BETWEEN 0 AND 1),
    UNIQUE (src, dst, type),
    CHECK (src <> dst)
);
-- Walking down (a skill's prerequisites) and walking up ("which skills need this one").
CREATE INDEX IF NOT EXISTS kg_edges_src_idx ON kg_edges (src, type);
CREATE INDEX IF NOT EXISTS kg_edges_dst_idx ON kg_edges (dst, type);

CREATE TABLE IF NOT EXISTS kg_courses (
    id           text PRIMARY KEY,
    kind         text NOT NULL DEFAULT 'course' CHECK (kind = 'course'),
    name         text NOT NULL,
    course_code  text NOT NULL,
    programmes   text[] NOT NULL DEFAULT '{}',   -- cse, aids
    semester     int,
    course_type  text NOT NULL CHECK (course_type IN ('Core', 'DE', 'IDE')),
    credits      numeric,
    has_lab      boolean NOT NULL DEFAULT false,
    FOREIGN KEY (id, kind) REFERENCES kg_nodes(id, kind) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS kg_topics (
    id    text PRIMARY KEY,
    kind  text NOT NULL DEFAULT 'topic' CHECK (kind = 'topic'),
    name  text NOT NULL,
    FOREIGN KEY (id, kind) REFERENCES kg_nodes(id, kind) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS kg_goals (                  -- a career goal; links to skills by 'needs' edges, w = relevance
    id    text PRIMARY KEY,
    kind  text NOT NULL DEFAULT 'goal' CHECK (kind = 'goal'),
    name  text NOT NULL,
    FOREIGN KEY (id, kind) REFERENCES kg_nodes(id, kind) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS kg_skills (
    id       text PRIMARY KEY,
    kind     text NOT NULL DEFAULT 'skill' CHECK (kind = 'skill'),
    name     text NOT NULL,
    aliases  text[] NOT NULL DEFAULT '{}',
    FOREIGN KEY (id, kind) REFERENCES kg_nodes(id, kind) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS kg_questions (
    id             text PRIMARY KEY,
    kind           text NOT NULL CHECK (kind IN ('question', 'stem')),
    source         text CHECK (source IN ('pyq', 'tutorial', 'assignment', 'derived')),  -- the JSON's source_kind
    format         text CHECK (format IN ('mcq', 'msq', 'short', 'long', 'numeric', 'code', 'proof')),
    question_text  text,                                    -- empty until the text seed exists
    difficulty     int CHECK (difficulty BETWEEN 1 AND 10), -- comparative rank of a model rating, recomputed by every load
    stem_id        text REFERENCES kg_questions(id) ON DELETE CASCADE,
    FOREIGN KEY (id, kind) REFERENCES kg_nodes(id, kind) ON DELETE CASCADE,
    CHECK ((kind = 'stem') = (source IS NULL)),            -- a question has a source, a stem has none
    CHECK (kind = 'question' OR (difficulty IS NULL AND stem_id IS NULL))
);

CREATE TABLE IF NOT EXISTS kg_question_sources (       -- where a pyq, tutorial or assignment question came from; derived questions have none
    question_id  text PRIMARY KEY REFERENCES kg_questions(id) ON DELETE CASCADE,
    document_id  uuid NOT NULL REFERENCES documents(id),
    exam         text,                                  -- MSE, ESE, quiz; empty for tutorials and assignments
    year         int,
    number       text,
    marks        numeric,
    paper_marks  numeric
);

CREATE TABLE IF NOT EXISTS kg_answers (                -- options, answer key and worked solution, from the text seed
    question_id  text PRIMARY KEY REFERENCES kg_questions(id) ON DELETE CASCADE,
    options      text[],                                -- mcq and msq only
    answer       text,
    solution     text,
    unsolvable   text,                                  -- why there is no answer (the text lacks a figure or data)
    CHECK ((answer IS NULL) <> (unsolvable IS NULL))     -- exactly one of: an answer, or a reason there is none
);

CREATE TABLE IF NOT EXISTS kg_notes (
    id           text PRIMARY KEY,
    kind         text NOT NULL DEFAULT 'note' CHECK (kind = 'note'),
    name         text NOT NULL,
    document_id  uuid REFERENCES documents(id),
    pages        int[] NOT NULL DEFAULT '{}',
    note_text    text,                                  -- empty until the text seed exists
    tsv          tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(note_text, ''))) STORED,
    FOREIGN KEY (id, kind) REFERENCES kg_nodes(id, kind) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS kg_notes_tsv_idx ON kg_notes USING gin (tsv);

-- Option A of the notes-and-chunks question: vectors per window, because most notes exceed the embedder's 256 tokens (I-402).
CREATE TABLE IF NOT EXISTS kg_note_windows (
    note_id    text NOT NULL REFERENCES kg_notes(id) ON DELETE CASCADE,
    window_no  int  NOT NULL,
    embedding  halfvec(384) NOT NULL,
    PRIMARY KEY (note_id, window_no)
);
CREATE INDEX IF NOT EXISTS kg_note_windows_emb_idx ON kg_note_windows USING hnsw (embedding halfvec_cosine_ops);

-- The courses each node rolls up into, walking part_of up (a ref gives a node several parents).
-- shortcut: walks the whole tree on every query (fine at ~7k nodes); make it a materialised view refreshed by --load if it shows up slow.
CREATE OR REPLACE VIEW kg_node_courses AS
WITH RECURSIVE up (node_id, at) AS (
    SELECT id, id FROM kg_nodes WHERE kind IN ('topic', 'skill')
    UNION
    SELECT up.node_id, e.dst FROM up JOIN kg_edges e ON e.src = up.at AND e.type = 'part_of'
)
SELECT up.node_id, up.at AS course_id
FROM up JOIN kg_nodes n ON n.id = up.at AND n.kind = 'course';
