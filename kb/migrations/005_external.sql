-- External courses, files and new-skill areas (D016, kg/SCHEMA.md). Re-runnable, like every migration.
-- origin: internal or external on every node except skills and goals; the planner filters on it.

ALTER TABLE kg_nodes ADD COLUMN IF NOT EXISTS origin text;
ALTER TABLE kg_nodes DROP CONSTRAINT IF EXISTS kg_nodes_origin_check;
-- 'upload' (live uploads, 015) is allowed here too: every migration re-runs on start, so this line must accept rows
-- that later migrations allow
ALTER TABLE kg_nodes ADD CONSTRAINT kg_nodes_origin_check CHECK (origin IN ('internal', 'external', 'upload'));
ALTER TABLE kg_nodes DROP CONSTRAINT IF EXISTS kg_nodes_kind_check;
ALTER TABLE kg_nodes ADD CONSTRAINT kg_nodes_kind_check
    CHECK (kind IN ('course', 'topic', 'skill', 'question', 'stem', 'note', 'goal', 'area', 'resource'));

-- an area (a group of new external skills) is stored like a topic
ALTER TABLE kg_topics DROP CONSTRAINT IF EXISTS kg_topics_kind_check;
ALTER TABLE kg_topics ADD CONSTRAINT kg_topics_kind_check CHECK (kind IN ('topic', 'area'));

-- an external course (an MIT course, a book) has no semester or credits
ALTER TABLE kg_courses DROP CONSTRAINT IF EXISTS kg_courses_course_type_check;
ALTER TABLE kg_courses ADD CONSTRAINT kg_courses_course_type_check CHECK (course_type IN ('Core', 'DE', 'IDE', 'External'));
ALTER TABLE kg_courses ALTER COLUMN semester DROP NOT NULL;
ALTER TABLE kg_courses ALTER COLUMN credits DROP NOT NULL;
ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS url text;
ALTER TABLE kg_courses ADD COLUMN IF NOT EXISTS licence text;

CREATE TABLE IF NOT EXISTS kg_resources (               -- one external file, video, post or platform
    id               text PRIMARY KEY,
    kind             text NOT NULL DEFAULT 'resource' CHECK (kind = 'resource'),
    name             text NOT NULL,
    role             text NOT NULL CHECK (role IN ('teach', 'practice', 'video', 'discussion', 'platform')),
    ord              int,                                  -- position in its course
    url              text,
    licence          text,
    document_id      uuid REFERENCES documents(id),        -- null for links and videos we do not hold
    solution_sha256  text,                                 -- a pset's or exam's paired solution file
    summary          text,                                 -- a video's transcript summary
    FOREIGN KEY (id, kind) REFERENCES kg_nodes(id, kind) ON DELETE CASCADE
);
