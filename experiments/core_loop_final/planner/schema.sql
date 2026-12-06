-- Prototype 2 state and mastery engine tables (ARCHITECTURE.md section 3). Re-runnable.
-- No foreign keys into stream 4's kg_* tables: a graph reload (build.py --reset) must never delete student state.
-- The engine checks skill and question ids against the graph itself.

CREATE TABLE IF NOT EXISTS cl_p2_config (
    version    serial PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    active     boolean NOT NULL DEFAULT false,
    note       text NOT NULL DEFAULT '',
    "values"   jsonb NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS cl_p2_config_one_active ON cl_p2_config (active) WHERE active;

-- Keep legacy versions intact for replay and activate attempt-aware evidence for new events.
WITH previous AS (
    UPDATE cl_p2_config SET active = false
    WHERE active AND NOT ("values" ? 'attempt_evidence')
    RETURNING "values"
)
INSERT INTO cl_p2_config (active, note, "values")
SELECT true, 'attempt-aware evidence', "values" || '{"attempt_evidence":true}'::jsonb FROM previous;

CREATE TABLE IF NOT EXISTS cl_p2_fsrs_params (
    version    serial PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    active     boolean NOT NULL DEFAULT false,
    weights    double precision[] NOT NULL CHECK (cardinality(weights) = 21),
    meta       jsonb NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS cl_p2_fsrs_params_one_active ON cl_p2_fsrs_params (active) WHERE active;

CREATE TABLE IF NOT EXISTS cl_p2_student (
    student_id  text PRIMARY KEY,
    fsrs_scale  double precision NOT NULL DEFAULT 1.0 CHECK (fsrs_scale > 0),
    created_at  timestamptz NOT NULL DEFAULT now()
);

-- One row per completed course attempt.
CREATE TABLE IF NOT EXISTS cl_p2_course_grade (
    student_id   text NOT NULL REFERENCES cl_p2_student (student_id) ON DELETE CASCADE,
    course_id    text NOT NULL,
    grade        real NOT NULL CHECK (grade BETWEEN 0 AND 1),
    completed_at timestamptz NOT NULL,
    PRIMARY KEY (student_id, course_id, completed_at)
);

CREATE TABLE IF NOT EXISTS cl_p2_topic_state (
    student_id     text NOT NULL REFERENCES cl_p2_student (student_id) ON DELETE CASCADE,
    skill_id       text NOT NULL,  -- canonical skill (kg_skill_canonical)
    theta          double precision NOT NULL,
    var            double precision NOT NULL CHECK (var > 0),
    b_ref          double precision NOT NULL,
    fsrs_s         double precision,
    fsrs_d         double precision,
    last_review_at timestamptz,
    passed_items   text[] NOT NULL DEFAULT '{}',
    last_was_miss  boolean NOT NULL DEFAULT false,
    n_answers      integer NOT NULL DEFAULT 0,
    status         text NOT NULL CHECK (status IN ('new', 'practising', 'proven')),
    due_at         timestamptz,
    prior_source   text NOT NULL,
    updated_at     timestamptz NOT NULL,
    engine_version text NOT NULL,
    config_version integer NOT NULL REFERENCES cl_p2_config (version),
    PRIMARY KEY (student_id, skill_id),
    CHECK ((fsrs_s IS NULL) = (last_review_at IS NULL))
);
ALTER TABLE cl_p2_topic_state ADD COLUMN IF NOT EXISTS follow_up_at timestamptz;
ALTER TABLE cl_p2_topic_state ADD COLUMN IF NOT EXISTS review_session text;
ALTER TABLE cl_p2_topic_state ADD COLUMN IF NOT EXISTS missed_items text[] NOT NULL DEFAULT '{}';
ALTER TABLE cl_p2_topic_state ADD COLUMN IF NOT EXISTS memory_from_course boolean NOT NULL DEFAULT false;

-- Append-only: one row per (event, skill). `event` holds the raw input, so the whole state can be rebuilt from here.
CREATE TABLE IF NOT EXISTS cl_p2_answer_log (
    id             bigserial PRIMARY KEY,
    event_id       text NOT NULL,
    student_id     text NOT NULL REFERENCES cl_p2_student (student_id) ON DELETE CASCADE,
    at             timestamptz NOT NULL,
    kind           text NOT NULL CHECK (kind IN ('answer', 'aggregate')),
    question_id    text,
    skill_id       text NOT NULL,
    event          jsonb NOT NULL,
    y              real NOT NULL,
    weight         real NOT NULL,
    note           text NOT NULL DEFAULT '',
    a              real NOT NULL,
    b              real NOT NULL,
    c              real NOT NULL,
    p_before       real NOT NULL,
    theta_before   double precision NOT NULL,
    var_before     double precision NOT NULL,
    recall_before  real NOT NULL,
    theta_after    double precision NOT NULL,
    var_after      double precision NOT NULL,
    fsrs_review    boolean NOT NULL,
    fsrs_grade     smallint CHECK (fsrs_grade BETWEEN 1 AND 4),
    fsrs_s_after   double precision,
    fsrs_d_after   double precision,
    status_before  text NOT NULL,
    status_after   text NOT NULL,
    due_before     timestamptz,
    due_after      timestamptz,
    config_version integer NOT NULL REFERENCES cl_p2_config (version),
    fsrs_version   integer NOT NULL REFERENCES cl_p2_fsrs_params (version),
    fsrs_scale     double precision NOT NULL,
    item_version   integer NOT NULL
);
CREATE INDEX IF NOT EXISTS cl_p2_answer_log_student ON cl_p2_answer_log (student_id, id);
CREATE UNIQUE INDEX IF NOT EXISTS cl_p2_answer_log_event_skill ON cl_p2_answer_log (event_id, skill_id);
ALTER TABLE cl_p2_answer_log ADD COLUMN IF NOT EXISTS independent_recall boolean NOT NULL DEFAULT true;

-- Question difficulty (ARCHITECTURE.md section 12). The seed is the starting guess, written once per question from
-- stream 4's rank and never changed. A version is a full set of calibrated difficulties from the nightly batch;
-- version 1 is empty (every question at its seed). The live engine reads one active version; the log records it.
CREATE TABLE IF NOT EXISTS cl_p2_item_seed (
    question_id   text PRIMARY KEY,
    rank          real,
    prior_b       double precision NOT NULL,
    seeded_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS cl_p2_item_version (
    version    serial PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    active     boolean NOT NULL DEFAULT false,
    meta       jsonb NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS cl_p2_item_version_one_active ON cl_p2_item_version (active) WHERE active;

CREATE TABLE IF NOT EXISTS cl_p2_item_param (
    version     integer NOT NULL REFERENCES cl_p2_item_version (version),
    question_id text NOT NULL REFERENCES cl_p2_item_seed (question_id),
    b           double precision NOT NULL,
    var         double precision NOT NULL CHECK (var > 0),
    n_answers   integer NOT NULL,
    PRIMARY KEY (version, question_id)
);

-- ---------------------------------------------------------------------------------------------- onboarding (ONBOARDING.md 2)
-- Raw facts with their source, never computed guesses, each stamped with when we learned it: a starting guess uses only
-- facts recorded by the moment it is worked out, so replay stays exact when Stage B adds facts later.

ALTER TABLE cl_p2_course_grade ADD COLUMN IF NOT EXISTS source text NOT NULL DEFAULT 'record'
    CHECK (source IN ('record', 'you_said'));
ALTER TABLE cl_p2_course_grade ADD COLUMN IF NOT EXISTS recorded_at timestamptz;  -- NULL: known from completed_at on
ALTER TABLE cl_p2_course_grade ADD COLUMN IF NOT EXISTS minor_id text CHECK (btrim(minor_id) <> '');
ALTER TABLE cl_p2_course_grade ADD COLUMN IF NOT EXISTS semester integer CHECK (semester >= 1);
ALTER TABLE cl_p2_course_grade ADD COLUMN IF NOT EXISTS summer boolean NOT NULL DEFAULT false;
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint WHERE conrelid = 'cl_p2_course_grade'::regclass
          AND contype = 'p' AND pg_get_constraintdef(oid) = 'PRIMARY KEY (student_id, course_id)'
    ) THEN
        ALTER TABLE cl_p2_course_grade DROP CONSTRAINT cl_p2_course_grade_pkey,
            ADD PRIMARY KEY (student_id, course_id, completed_at);
    END IF;
END $$;

-- Append-only: the latest row recorded by a moment is the profile at that moment.
CREATE TABLE IF NOT EXISTS cl_p2_student_profile (
    student_id      text NOT NULL REFERENCES cl_p2_student (student_id) ON DELETE CASCADE,
    recorded_at     timestamptz NOT NULL,
    programme       text,                      -- kg_courses.programmes key: cse, aids, me
    year            smallint CONSTRAINT cl_p2_student_profile_year_positive CHECK (year >= 1),
    semester        smallint CONSTRAINT cl_p2_student_profile_semester_positive CHECK (semester >= 1),
    not_passed      text[] NOT NULL DEFAULT '{}',  -- earlier compulsory courses the student says they have not passed
    hours_per_week  real CHECK (hours_per_week >= 0),
    session_minutes real CHECK (session_minutes >= 0),
    constraints     jsonb NOT NULL DEFAULT '{}',   -- for the planner only; never touches mastery
    source          text NOT NULL DEFAULT 'you_said',
    PRIMARY KEY (student_id, recorded_at)
);

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'cl_p2_student_profile'::regclass AND conname = 'cl_p2_student_profile_semester_check'
    ) THEN
        ALTER TABLE cl_p2_student_profile
            DROP CONSTRAINT cl_p2_student_profile_semester_check,
            DROP CONSTRAINT IF EXISTS cl_p2_student_profile_year_check,
            ADD CONSTRAINT cl_p2_student_profile_semester_positive CHECK (semester >= 1),
            ADD CONSTRAINT cl_p2_student_profile_year_positive CHECK (year >= 1);
    END IF;
END $$;

-- Append-only: the latest row per goal recorded by a moment says whether it is a goal then.
CREATE TABLE IF NOT EXISTS cl_p2_goal (
    student_id  text NOT NULL REFERENCES cl_p2_student (student_id) ON DELETE CASCADE,
    goal_id     text NOT NULL,
    recorded_at timestamptz NOT NULL,
    active      boolean NOT NULL DEFAULT true,
    is_leading  boolean NOT NULL DEFAULT false,
    source      text NOT NULL DEFAULT 'you_said',
    PRIMARY KEY (student_id, goal_id, recorded_at)
);

-- Append-only: the latest row per target (a skill or a course) recorded by a moment is the claim then.
CREATE TABLE IF NOT EXISTS cl_p2_claim (
    student_id  text NOT NULL REFERENCES cl_p2_student (student_id) ON DELETE CASCADE,
    target_id   text NOT NULL,
    recorded_at timestamptz NOT NULL,
    level       text NOT NULL CHECK (level IN ('confident', 'rusty', 'never', 'withdrawn')),
    source      text NOT NULL DEFAULT 'you_said',
    PRIMARY KEY (student_id, target_id, recorded_at)
);

ALTER TABLE cl_p2_answer_log ADD COLUMN IF NOT EXISTS context text NOT NULL DEFAULT 'practice'
    CHECK (context IN ('practice', 'onboarding'));
-- True on the first answer of a card a finished course started (ONBOARDING.md 4.5): the tuner leaves those cards out.
ALTER TABLE cl_p2_answer_log ADD COLUMN IF NOT EXISTS fsrs_from_course boolean NOT NULL DEFAULT false;
CREATE INDEX IF NOT EXISTS cl_p2_answer_log_onboarding ON cl_p2_answer_log (student_id, id) WHERE context = 'onboarding';
-- Spreading reads y, weight, b and c back from the log, and replay must match live exactly: keep them at full precision.
ALTER TABLE cl_p2_answer_log ALTER COLUMN y TYPE double precision, ALTER COLUMN weight TYPE double precision,
    ALTER COLUMN a TYPE double precision, ALTER COLUMN b TYPE double precision, ALTER COLUMN c TYPE double precision;

-- Standalone minor catalogue. Course IDs and goal IDs are logical references, not KG foreign keys.
CREATE TABLE IF NOT EXISTS cl_p2_minor (
    minor_id text PRIMARY KEY,
    title text NOT NULL,
    offering_department text NOT NULL,
    credits numeric NOT NULL CHECK (credits > 0),
    minimum_cpi numeric NOT NULL CHECK (minimum_cpi BETWEEN 0 AND 10),
    excluded_programmes text[] NOT NULL,
    requires_mba_dual_degree boolean NOT NULL,
    source_page text NOT NULL
);

CREATE TABLE IF NOT EXISTS cl_p2_minor_course (
    course_id text PRIMARY KEY,
    title text,
    semester integer NOT NULL CONSTRAINT cl_p2_minor_course_semester_positive CHECK (semester >= 1),
    credits numeric NOT NULL CHECK (credits > 0),
    contact_hours numeric CHECK (contact_hours >= 0)
);
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'cl_p2_minor_course'::regclass AND conname = 'cl_p2_minor_course_semester_check'
    ) THEN
        ALTER TABLE cl_p2_minor_course
            DROP CONSTRAINT cl_p2_minor_course_semester_check,
            ADD CONSTRAINT cl_p2_minor_course_semester_positive CHECK (semester >= 1);
    END IF;
END $$;
ALTER TABLE cl_p2_minor_course ADD COLUMN IF NOT EXISTS ltp numeric[] CHECK (cardinality(ltp) = 3);
ALTER TABLE cl_p2_minor_course ADD COLUMN IF NOT EXISTS curriculum_page integer CHECK (curriculum_page > 0);
ALTER TABLE cl_p2_minor_course ADD COLUMN IF NOT EXISTS curriculum_sha256 text;

CREATE TABLE IF NOT EXISTS cl_p2_minor_requirement (
    minor_id text NOT NULL REFERENCES cl_p2_minor (minor_id),
    course_id text NOT NULL REFERENCES cl_p2_minor_course (course_id),
    choice_group integer CHECK (choice_group > 0),
    PRIMARY KEY (minor_id, course_id)
);

CREATE TABLE IF NOT EXISTS cl_p2_minor_course_goal_weight (
    course_id text NOT NULL REFERENCES cl_p2_minor_course (course_id),
    goal_id text NOT NULL,
    weight double precision CHECK (weight >= 0),
    skill_weights jsonb NOT NULL DEFAULT '{}',
    source text NOT NULL,
    CHECK ((source = 'unmapped') = (weight IS NULL)),
    PRIMARY KEY (course_id, goal_id)
);
ALTER TABLE cl_p2_minor_course_goal_weight DROP CONSTRAINT IF EXISTS cl_p2_minor_course_goal_weight_source_check;
ALTER TABLE cl_p2_minor_course_goal_weight ADD CONSTRAINT cl_p2_minor_course_goal_weight_source_check
    CHECK (source IN ('existing_skill_tags', 'syllabus_reviewed', 'unmapped', 'curated'));

CREATE TABLE IF NOT EXISTS cl_p2_minor_course_syllabus (
    course_id text PRIMARY KEY REFERENCES cl_p2_minor_course (course_id),
    source_title text NOT NULL,
    source_page integer CHECK (source_page > 0),
    source_sha256 text,
    topics text[] NOT NULL,
    skill_evidence jsonb NOT NULL
);
ALTER TABLE cl_p2_minor_course_syllabus ALTER COLUMN source_page DROP NOT NULL;
ALTER TABLE cl_p2_minor_course_syllabus ALTER COLUMN source_sha256 DROP NOT NULL;
ALTER TABLE cl_p2_minor_course_syllabus ADD COLUMN IF NOT EXISTS description text;
ALTER TABLE cl_p2_minor_course_syllabus ADD COLUMN IF NOT EXISTS review_status text NOT NULL DEFAULT 'verified'
    CHECK (review_status IN ('verified', 'draft'));

-- Weekly study plans are versioned separately from semester course schedules.
CREATE TABLE IF NOT EXISTS cl_p2_week_plan (
    student_id text NOT NULL REFERENCES cl_p2_student (student_id) ON DELETE CASCADE,
    week_start date NOT NULL,
    version integer NOT NULL,
    planned_at timestamptz NOT NULL,
    plan jsonb NOT NULL,
    change jsonb NOT NULL,
    PRIMARY KEY (student_id, week_start, version)
);
