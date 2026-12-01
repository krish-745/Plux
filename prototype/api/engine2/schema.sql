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
ALTER TABLE p2_student ADD COLUMN IF NOT EXISTS live_epoch integer;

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
CREATE INDEX IF NOT EXISTS p2_answer_log_student_item ON p2_answer_log (student_id, question_id);
CREATE INDEX IF NOT EXISTS p2_answer_log_student_item ON p2_answer_log (student_id, question_id);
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
ALTER TABLE p2_item_param
    ADD COLUMN IF NOT EXISTS calibrated boolean GENERATED ALWAYS AS (n_answers >= 30) STORED;
ALTER TABLE p2_item_param
    ADD COLUMN IF NOT EXISTS calibrated boolean GENERATED ALWAYS AS (n_answers >= 30) STORED;

CREATE TABLE IF NOT EXISTS p2_evidence_factors (
    evidence_id bigint PRIMARY KEY REFERENCES p2_answer_log(id) ON DELETE CASCADE,
    w_source double precision NOT NULL,
    w_mode double precision NOT NULL,
    hints integer NOT NULL,
    f_time double precision NOT NULL,
    f_conf double precision NOT NULL,
    t_skill double precision NOT NULL,
    w double precision NOT NULL
);

CREATE TABLE IF NOT EXISTS p2_unit_state (
    student_id text NOT NULL REFERENCES p2_student(student_id) ON DELETE CASCADE,
    unit_id text NOT NULL,
    theta double precision NOT NULL,
    var double precision NOT NULL,
    b_ref double precision NOT NULL,
    fsrs_s double precision,
    fsrs_d double precision,
    last_review_at timestamptz,
    passed_items text[] NOT NULL,
    last_was_miss boolean NOT NULL,
    n_answers integer NOT NULL,
    status text NOT NULL,
    due_at timestamptz,
    prior_source text NOT NULL,
    updated_at timestamptz NOT NULL,
    engine_version text NOT NULL,
    config_version integer NOT NULL REFERENCES p2_config(version),
    PRIMARY KEY (student_id, unit_id)
);

CREATE TABLE IF NOT EXISTS p2_shadow_verdicts (
    student_id text NOT NULL,
    unit_id text NOT NULL,
    at timestamptz NOT NULL,
    rule text NOT NULL,
    proven boolean NOT NULL,
    detail jsonb NOT NULL,
    PRIMARY KEY (student_id, unit_id, at, rule)
);
CREATE INDEX IF NOT EXISTS p2_shadow_verdicts_at ON p2_shadow_verdicts (at DESC) WHERE rule = 'v2';
CREATE INDEX IF NOT EXISTS p2_shadow_verdicts_at ON p2_shadow_verdicts (at DESC) WHERE rule = 'v2';

CREATE TABLE IF NOT EXISTS p2_trigger_log (
    id bigserial PRIMARY KEY,
    student_id text NOT NULL,
    trigger text NOT NULL,
    unit_id text NOT NULL,
    inputs jsonb NOT NULL,
    fired_at timestamptz,
    action text
);
CREATE INDEX IF NOT EXISTS p2_trigger_log_history ON p2_trigger_log (student_id, unit_id, trigger, id DESC);

CREATE TABLE IF NOT EXISTS p2_review_shadow (
    review_id bigint PRIMARY KEY,
    rung integer,
    ladder_recall double precision,
    fsrs_r double precision,
    passed boolean
);
