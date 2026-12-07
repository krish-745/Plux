-- Core loop (final) tables. Prefix cl_. No foreign keys into kg_* or p1_*/p2_* tables, so it can sit beside them.
-- Append-only: cl_answer_log and every *_version table. One active row per version table.

CREATE TABLE IF NOT EXISTS cl_item (
  item_id     text PRIMARY KEY,
  skill_id    text NOT NULL,
  family      text NOT NULL,
  format      text NOT NULL,
  n_options   integer,
  difficulty  double precision,            -- authored 1..10
  split       text NOT NULL DEFAULT 'practice' CHECK (split IN ('practice', 'holdout')),
  expected_ms double precision,
  seed_b      double precision NOT NULL,   -- difficulty mapped to b at registration; never changes
  active      boolean NOT NULL DEFAULT true,
  registered_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS cl_item_skill ON cl_item (skill_id) WHERE active;

CREATE TABLE IF NOT EXISTS cl_item_version (
  version    serial PRIMARY KEY,
  active     boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  meta       jsonb NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS cl_item_version_one_active ON cl_item_version (active) WHERE active;

CREATE TABLE IF NOT EXISTS cl_item_param (
  version     integer NOT NULL REFERENCES cl_item_version (version),
  item_id     text NOT NULL,
  b           double precision NOT NULL,
  var         double precision NOT NULL CHECK (var > 0),
  n_answers   integer NOT NULL DEFAULT 0,
  calibrated  boolean NOT NULL DEFAULT false,
  through_log_id bigint NOT NULL DEFAULT 0, -- answers up to this log id are in b
  PRIMARY KEY (version, item_id)
);

CREATE TABLE IF NOT EXISTS cl_fsrs_params (
  version    serial PRIMARY KEY,
  active     boolean NOT NULL DEFAULT false,
  weights    double precision[] NOT NULL CHECK (cardinality(weights) IN (21, 34)),  -- 34: FSRS-7; 21: old FSRS-6 rows
  created_at timestamptz NOT NULL DEFAULT now(),
  meta       jsonb NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS cl_fsrs_one_active ON cl_fsrs_params (active) WHERE active;
-- FSRS-7 switch: databases made before it only allowed 21 weights (store._ensure then activates FSRS-7 defaults)
ALTER TABLE cl_fsrs_params DROP CONSTRAINT IF EXISTS cl_fsrs_params_weights_check;
ALTER TABLE cl_fsrs_params ADD CONSTRAINT cl_fsrs_params_weights_check CHECK (cardinality(weights) IN (21, 34));

-- IRT only (engine 1.1): no LKT weights table and no LKT -> IRT gate table. Databases made before keep
-- cl_lkt_params and cl_gate, unused; nothing reads or writes them now.

CREATE TABLE IF NOT EXISTS cl_learner (
  learner_id text PRIMARY KEY,
  wins       double precision NOT NULL DEFAULT 0,
  fails      double precision NOT NULL DEFAULT 0,
  trace      double precision NOT NULL DEFAULT 0,
  n          integer NOT NULL DEFAULT 0,
  theta      double precision NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS cl_skill_state (
  learner_id text NOT NULL,
  skill_id   text NOT NULL,
  status     text NOT NULL CHECK (status IN ('new', 'practising', 'proven')),
  retention  text CHECK (retention IN ('retained', 'at_risk')),
  pending    text CHECK (pending IN ('confirm', 'review_confirm')),
  stage      text NOT NULL CHECK (stage IN ('lkt', 'irt')),
  model      jsonb NOT NULL,
  mastery    jsonb,
  card       jsonb NOT NULL DEFAULT '[]',
  seen       jsonb NOT NULL DEFAULT '{}',
  clean_calibrated integer NOT NULL DEFAULT 0,
  lapses     integer NOT NULL DEFAULT 0,
  proven_at  timestamptz,
  review_due_at timestamptz,
  last_at    timestamptz,
  engine_version text NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (learner_id, skill_id)
);
CREATE INDEX IF NOT EXISTS cl_skill_due ON cl_skill_state (learner_id, review_due_at) WHERE status = 'proven';
ALTER TABLE cl_skill_state ADD COLUMN IF NOT EXISTS recent jsonb NOT NULL DEFAULT '[]';
ALTER TABLE cl_skill_state ADD COLUMN IF NOT EXISTS episode_attempts integer NOT NULL DEFAULT 0;
ALTER TABLE cl_skill_state ADD COLUMN IF NOT EXISTS stuck boolean NOT NULL DEFAULT false;

CREATE TABLE IF NOT EXISTS cl_answer_log (
  id          bigserial PRIMARY KEY,
  event_id    text NOT NULL UNIQUE,
  learner_id  text NOT NULL,
  skill_id    text NOT NULL,
  item_id     text NOT NULL,
  at          timestamptz NOT NULL,
  mode        text NOT NULL,
  stage       text NOT NULL,
  first_correct boolean,
  final_correct boolean,
  hints       integer NOT NULL,
  revealed    boolean NOT NULL,
  active_ms   integer,
  first_exposure boolean NOT NULL,
  b           double precision NOT NULL,
  c           double precision NOT NULL,
  item_calibrated boolean NOT NULL,
  p_irt       double precision NOT NULL,
  theta_before double precision NOT NULL,
  var_before  double precision NOT NULL,
  theta_after double precision NOT NULL,
  var_after   double precision NOT NULL,
  learner_theta_before double precision NOT NULL,
  calib_ok    boolean NOT NULL,
  mastery_score double precision NOT NULL,
  certified   boolean NOT NULL,
  fsrs_grade  smallint,
  status_before text NOT NULL,
  status_after  text NOT NULL,
  retention_before text,
  retention_after  text,
  item_version integer NOT NULL,
  fsrs_version integer NOT NULL,
  config      text NOT NULL,
  engine_version text NOT NULL,
  logged_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS cl_log_learner ON cl_answer_log (learner_id, skill_id, id);
-- IRT only (engine 1.1): logs made before have LKT columns that new rows leave empty. They are kept (old rows'
-- LKT predictions stay readable) and only lose NOT NULL.
DO $$
DECLARE col text;
BEGIN
  FOREACH col IN ARRAY ARRAY['p_lkt', 'x_lkt', 'lkt_version', 'gate_version'] LOOP
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_name = 'cl_answer_log' AND column_name = col AND table_schema = current_schema()) THEN
      EXECUTE format('ALTER TABLE cl_answer_log ALTER COLUMN %I DROP NOT NULL', col);
    END IF;
  END LOOP;
END $$;
CREATE INDEX IF NOT EXISTS cl_log_calib ON cl_answer_log (item_id, id) WHERE calib_ok;
ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS rapid_guess BOOLEAN NOT NULL DEFAULT FALSE;
-- B1PL mastery and its two levels (engine 1.2). Old rows: s2, no level.
ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS mastery_engine TEXT NOT NULL DEFAULT 's2';
ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS level_before TEXT;
ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS level_after TEXT;
ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS advanced_score DOUBLE PRECISION;
ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS answer_changed BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS timed BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE cl_answer_log ADD COLUMN IF NOT EXISTS resources_before INTEGER NOT NULL DEFAULT 0;

CREATE TABLE IF NOT EXISTS cl_job_run (
  id         bigserial PRIMARY KEY,
  job        text NOT NULL,
  started_at timestamptz NOT NULL DEFAULT now(),
  result     jsonb NOT NULL
);

-- Weekly plans are versioned snapshots; event IDs make retries return the original result.
CREATE TABLE IF NOT EXISTS cl_week_plan (
  learner_id text NOT NULL,
  week_start date NOT NULL,
  version integer NOT NULL,
  payload jsonb NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (learner_id, week_start)
);
CREATE TABLE IF NOT EXISTS cl_week_event (
  learner_id text NOT NULL,
  event_id text NOT NULL,
  week_start date NOT NULL,
  version integer NOT NULL,
  payload jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (learner_id, event_id)
);
CREATE TABLE IF NOT EXISTS cl_week_availability (
  learner_id text NOT NULL,
  event_id text NOT NULL,
  effective_at timestamptz NOT NULL,
  weekly_minutes integer NOT NULL CHECK (weekly_minutes >= 0),
  day_overrides jsonb NOT NULL DEFAULT '{}',
  PRIMARY KEY (learner_id, event_id)
);
CREATE INDEX IF NOT EXISTS cl_week_availability_latest
  ON cl_week_availability (learner_id, effective_at DESC);
CREATE TABLE IF NOT EXISTS cl_week_session_event (
  learner_id text NOT NULL,
  event_id text NOT NULL,
  week_start date NOT NULL,
  at timestamptz,
  event_type text NOT NULL CHECK (event_type IN ('session_completed','session_missed','session_early_stop')),
  payload jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (learner_id, event_id)
);
CREATE INDEX IF NOT EXISTS cl_week_session_history ON cl_week_session_event (learner_id, week_start, at);

-- Resource events: what a learner was shown, opened, completed or dismissed. event_id makes writes idempotent.
-- No foreign keys into kg_* tables (another stream owns that data).
CREATE TABLE IF NOT EXISTS cl_resource_event (
  event_id    TEXT PRIMARY KEY,
  learner_id  TEXT NOT NULL,
  skill_id    TEXT NOT NULL,
  resource_id TEXT NOT NULL,
  trigger     TEXT NOT NULL,
  action      TEXT NOT NULL CHECK (action IN ('shown', 'opened', 'completed', 'dismissed')),
  at          TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS cl_resource_event_learner ON cl_resource_event (learner_id, skill_id, at);

-- Exam timetable per learner (replaced as a whole on each save) and the revision target grade.
CREATE TABLE IF NOT EXISTS cl_exam (
  learner_id text NOT NULL,
  exam_id    text NOT NULL,
  course_id  text NOT NULL,
  starts_at  timestamptz NOT NULL,
  ends_at    timestamptz NOT NULL,
  updated_at timestamptz NOT NULL,
  PRIMARY KEY (learner_id, exam_id),
  CHECK (ends_at > starts_at)
);
CREATE TABLE IF NOT EXISTS cl_revision_target (
  learner_id   text PRIMARY KEY,
  target_grade text NOT NULL CHECK (target_grade IN ('A','B','C')),
  updated_at   timestamptz NOT NULL
);
