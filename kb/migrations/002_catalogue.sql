-- Official academic facts. Every row names its source page and a status.
-- status: verified (checked against the authority document) | proposed | rejected

CREATE TABLE IF NOT EXISTS programmes (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug        text NOT NULL UNIQUE,
    name        text NOT NULL,
    degree      text,
    department  text,
    source_document_id uuid REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS courses (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code        text NOT NULL,
    curriculum_version text NOT NULL DEFAULT 'current',
    title       text NOT NULL,
    department  text,
    credits     numeric,
    ltp         text,                     -- lecture-tutorial-practical string as printed
    description text,
    academic_year int,
    allowed_branches text[],
    external_ref text,                    -- catalogue id; instructor names are deliberately not stored
    source_document_id uuid REFERENCES documents(id),
    source_page int,
    status      text NOT NULL DEFAULT 'verified',
    UNIQUE (code, curriculum_version)
);

CREATE TABLE IF NOT EXISTS course_code_aliases (
    alias       text NOT NULL,
    course_id   uuid NOT NULL REFERENCES courses(id),
    method      text NOT NULL,            -- exact | normalised | title_match
    status      text NOT NULL DEFAULT 'proposed',
    PRIMARY KEY (alias, course_id)
);

CREATE TABLE IF NOT EXISTS programme_courses (
    programme_id uuid NOT NULL REFERENCES programmes(id),
    course_id    uuid NOT NULL REFERENCES courses(id),
    semester     int,
    course_type  text,                    -- core | elective | open | lab | other
    source_document_id uuid REFERENCES documents(id),
    source_page  int,
    status       text NOT NULL DEFAULT 'proposed',
    PRIMARY KEY (programme_id, course_id)
);

CREATE TABLE IF NOT EXISTS course_prerequisites (
    course_id        uuid NOT NULL REFERENCES courses(id),
    prerequisite_id  uuid NOT NULL REFERENCES courses(id),
    requirement_kind text NOT NULL DEFAULT 'strict',
    source_document_id uuid NOT NULL REFERENCES documents(id),
    source_page      int NOT NULL,
    quote            text NOT NULL,
    status           text NOT NULL DEFAULT 'proposed',
    PRIMARY KEY (course_id, prerequisite_id),
    CHECK (course_id <> prerequisite_id)
);

CREATE TABLE IF NOT EXISTS academic_rules (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_type   text NOT NULL,            -- credit_limit | minor_eligibility | online_credit_cap | attendance | ...
    summary     text NOT NULL,
    expression  jsonb,                    -- machine-evaluable form
    source_document_id uuid NOT NULL REFERENCES documents(id),
    source_page int NOT NULL,
    quote       text NOT NULL,
    status      text NOT NULL DEFAULT 'proposed'
);
