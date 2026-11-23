-- Prototype 2 state and mastery engine tables (ARCHITECTURE.md section 3). Re-runnable.
-- No foreign keys into stream 4's kg_* tables: a graph reload (build.py --reset) must never delete student state.
-- The engine checks skill and question ids against the graph itself.

CREATE TABLE IF NOT EXISTS p2_config (
    version    serial PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    active     boolean NOT NULL DEFAULT false,
    note       text NOT NULL DEFAULT '',
    "values"   jsonb NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS p2_config_one_active ON p2_config (active) WHERE active;

CREATE TABLE IF NOT EXISTS p2_fsrs_params (
    version    serial PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    active     boolean NOT NULL DEFAULT false,
    weights    double precision[] NOT NULL CHECK (cardinality(weights) = 21),
    meta       jsonb NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS p2_fsrs_params_one_active ON p2_fsrs_params (active) WHERE active;

CREATE TABLE IF NOT EXISTS p2_student (
    student_id  text PRIMARY KEY,
    fsrs_scale  double precision NOT NULL DEFAULT 1.0 CHECK (fsrs_scale > 0),
    created_at  timestamptz NOT NULL DEFAULT now()
);

-- Inputs to the prior: one row per course the student has finished.
CREATE TABLE IF NOT EXISTS p2_course_grade (
    student_id   text NOT NULL REFERENCES p2_student (student_id) ON DELETE CASCADE,
    course_id    text NOT NULL,
    grade        real NOT NULL CHECK (grade BETWEEN 0 AND 1),
    completed_at timestamptz NOT NULL,
    PRIMARY KEY (student_id, course_id)
);

CREATE TABLE IF NOT EXISTS p2_topic_state (
    student_id     text NOT NULL REFERENCES p2_student (student_id) ON DELETE CASCADE,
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
    config_version integer NOT NULL REFERENCES p2_config (version),
    PRIMARY KEY (student_id, skill_id),
    CHECK ((fsrs_s IS NULL) = (last_review_at IS NULL))
);

-- Append-only: one row per (event, skill). `event` holds the raw input, so the whole state can be rebuilt from here.
CREATE TABLE IF NOT EXISTS p2_answer_log (
    id             bigserial PRIMARY KEY,
    event_id       text NOT NULL,
    student_id     text NOT NULL REFERENCES p2_student (student_id) ON DELETE CASCADE,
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
    config_version integer NOT NULL REFERENCES p2_config (version),
    fsrs_version   integer NOT NULL REFERENCES p2_fsrs_params (version),
    fsrs_scale     double precision NOT NULL,
    item_version   integer NOT NULL
);
CREATE INDEX IF NOT EXISTS p2_answer_log_student ON p2_answer_log (student_id, id);
CREATE UNIQUE INDEX IF NOT EXISTS p2_answer_log_event_skill ON p2_answer_log (event_id, skill_id);

-- Question difficulty (ARCHITECTURE.md section 12). The seed is the starting guess, written once per question from
-- stream 4's rank and never changed. A version is a full set of calibrated difficulties from the nightly batch;
-- version 1 is empty (every question at its seed). The live engine reads one active version; the log records it.
CREATE TABLE IF NOT EXISTS p2_item_seed (
    question_id   text PRIMARY KEY,
    rank          real,
    prior_b       double precision NOT NULL,
    seeded_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS p2_item_version (
    version    serial PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    active     boolean NOT NULL DEFAULT false,
    meta       jsonb NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS p2_item_version_one_active ON p2_item_version (active) WHERE active;

CREATE TABLE IF NOT EXISTS p2_item_param (
    version     integer NOT NULL REFERENCES p2_item_version (version),
    question_id text NOT NULL REFERENCES p2_item_seed (question_id),
    b           double precision NOT NULL,
    var         double precision NOT NULL CHECK (var > 0),
    n_answers   integer NOT NULL,
    PRIMARY KEY (version, question_id)
);

-- ---------------------------------------------------------------------------------------------- onboarding (ONBOARDING.md 2)
-- Raw facts with their source, never computed guesses, each stamped with when we learned it: a starting guess uses only
-- facts recorded by the moment it is worked out, so replay stays exact when Stage B adds facts later.

ALTER TABLE p2_course_grade ADD COLUMN IF NOT EXISTS source text NOT NULL DEFAULT 'record'
    CHECK (source IN ('record', 'you_said'));
ALTER TABLE p2_course_grade ADD COLUMN IF NOT EXISTS recorded_at timestamptz;  -- NULL: known from completed_at on

-- Append-only: the latest row recorded by a moment is the profile at that moment.
CREATE TABLE IF NOT EXISTS p2_student_profile (
    student_id      text NOT NULL REFERENCES p2_student (student_id) ON DELETE CASCADE,
    recorded_at     timestamptz NOT NULL,
    programme       text,                      -- kg_courses.programmes key: cse, aids, me
    year            smallint CHECK (year BETWEEN 1 AND 6),
    semester        smallint CHECK (semester BETWEEN 1 AND 12),
    not_passed      text[] NOT NULL DEFAULT '{}',  -- earlier compulsory courses the student says they have not passed
    hours_per_week  real CHECK (hours_per_week >= 0),
    session_minutes real CHECK (session_minutes >= 0),
    constraints     jsonb NOT NULL DEFAULT '{}',   -- for the planner only; never touches mastery
    source          text NOT NULL DEFAULT 'you_said',
    PRIMARY KEY (student_id, recorded_at)
);

-- Append-only: the latest row per goal recorded by a moment says whether it is a goal then.
CREATE TABLE IF NOT EXISTS p2_goal (
    student_id  text NOT NULL REFERENCES p2_student (student_id) ON DELETE CASCADE,
    goal_id     text NOT NULL,
    recorded_at timestamptz NOT NULL,
    active      boolean NOT NULL DEFAULT true,
    is_leading  boolean NOT NULL DEFAULT false,
    source      text NOT NULL DEFAULT 'you_said',
    PRIMARY KEY (student_id, goal_id, recorded_at)
);

-- Append-only: the latest row per target (a skill or a course) recorded by a moment is the claim then.
CREATE TABLE IF NOT EXISTS p2_claim (
    student_id  text NOT NULL REFERENCES p2_student (student_id) ON DELETE CASCADE,
    target_id   text NOT NULL,
    recorded_at timestamptz NOT NULL,
    level       text NOT NULL CHECK (level IN ('confident', 'rusty', 'never', 'withdrawn')),
    source      text NOT NULL DEFAULT 'you_said',
    PRIMARY KEY (student_id, target_id, recorded_at)
);

ALTER TABLE p2_answer_log ADD COLUMN IF NOT EXISTS context text NOT NULL DEFAULT 'practice'
    CHECK (context IN ('practice', 'onboarding'));
-- True on the first answer of a card a finished course started (ONBOARDING.md 4.5): the tuner leaves those cards out.
ALTER TABLE p2_answer_log ADD COLUMN IF NOT EXISTS fsrs_from_course boolean NOT NULL DEFAULT false;
CREATE INDEX IF NOT EXISTS p2_answer_log_onboarding ON p2_answer_log (student_id, id) WHERE context = 'onboarding';
-- Spreading reads y, weight, b and c back from the log, and replay must match live exactly: keep them at full precision.
ALTER TABLE p2_answer_log ALTER COLUMN y TYPE double precision, ALTER COLUMN weight TYPE double precision,
    ALTER COLUMN a TYPE double precision, ALTER COLUMN b TYPE double precision, ALTER COLUMN c TYPE double precision;
