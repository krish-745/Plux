-- Student data for the Professor (stream 6), next to stream 4's kg_* tables in the same database.
-- Test students only: no names, roll numbers or grades (CLAUDE.md "Never").
--
-- Graph ids (goal, course, skill, topic, question) are kept as text without foreign keys on purpose:
-- kg/build.py --load-seed --reset deletes every kg_* row and reloads, so a foreign key would either block that
-- reload or cascade and delete student data with it. The server checks graph ids when it writes.
-- Re-runnable: every statement is IF NOT EXISTS.

CREATE TABLE IF NOT EXISTS student_profiles (
    id                  text PRIMARY KEY,                    -- 'lab-<n>'
    label               text NOT NULL,                       -- 'lab student 3'
    programme           text CHECK (programme IN ('cse', 'aids')),
    semesters_done      int CHECK (semesters_done BETWEEN 0 AND 8),
    goal_id             text,                                -- kg_goals.id
    minutes_per_session int NOT NULL DEFAULT 30 CHECK (minutes_per_session BETWEEN 5 AND 240),
    created_at          timestamptz NOT NULL DEFAULT now(),
    updated_at          timestamptz NOT NULL DEFAULT now()
);

-- Courses the student finished. Not copied into evidence: "passed the course" is worked out from here each time.
CREATE TABLE IF NOT EXISTS student_courses_done (
    student_id text NOT NULL REFERENCES student_profiles (id) ON DELETE CASCADE,
    course_id  text NOT NULL,                                -- kg_courses.id
    source     text NOT NULL CHECK (source IN ('said', 'from_semesters')),
    PRIMARY KEY (student_id, course_id)
);

-- A placement check or a prove-it run.
CREATE TABLE IF NOT EXISTS student_sessions (
    id          bigserial PRIMARY KEY,
    student_id  text NOT NULL REFERENCES student_profiles (id) ON DELETE CASCADE,
    kind        text NOT NULL CHECK (kind IN ('placement', 'test_out')),
    topic_ids   text[] NOT NULL DEFAULT '{}',
    status      text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done', 'stopped')),
    result      jsonb NOT NULL DEFAULT '{}',
    created_at  timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz
);

-- One fact about one skill: exactly the engine's Evidence record (engine/types.py).
CREATE TABLE IF NOT EXISTS student_evidence (
    id         bigserial PRIMARY KEY,
    student_id text NOT NULL REFERENCES student_profiles (id) ON DELETE CASCADE,
    skill_id   text NOT NULL,                                -- kg_skills.id (a leaf)
    item_id    text,                                         -- kg_questions.id
    kind       text NOT NULL CHECK (kind IN ('check', 'claim', 'grade', 'review', 'milestone')),
    passed     boolean NOT NULL,
    strength   text NOT NULL CHECK (strength IN ('strong', 'medium', 'weak')),
    unseen     boolean NOT NULL DEFAULT false,
    alone      boolean NOT NULL DEFAULT false,
    source     text NOT NULL CHECK (source IN ('placement', 'placement_course', 'test_out', 'practice')),
    session_id bigint REFERENCES student_sessions (id) ON DELETE SET NULL,
    at         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS student_evidence_student_idx ON student_evidence (student_id, skill_id);

-- Each question asked and answered.
CREATE TABLE IF NOT EXISTS student_attempts (
    id           bigserial PRIMARY KEY,
    session_id   bigint NOT NULL REFERENCES student_sessions (id) ON DELETE CASCADE,
    student_id   text NOT NULL REFERENCES student_profiles (id) ON DELETE CASCADE,
    question_id  text NOT NULL,                              -- kg_questions.id
    topic_id     text NOT NULL,                              -- kg_topics.id
    answer_text  text,
    correct      boolean,
    checked_by   text CHECK (checked_by IN ('code', 'model')),
    check_detail jsonb NOT NULL DEFAULT '{}',
    asked_at     timestamptz NOT NULL DEFAULT now(),
    answered_at  timestamptz
);
CREATE INDEX IF NOT EXISTS student_attempts_student_idx ON student_attempts (student_id, question_id);

-- Every plan made, for history and compare.
CREATE TABLE IF NOT EXISTS student_plans (
    id              bigserial PRIMARY KEY,
    student_id      text NOT NULL REFERENCES student_profiles (id) ON DELETE CASCADE,
    goal_id         text NOT NULL,
    readiness       real NOT NULL,
    steps           jsonb NOT NULL,
    graph_loaded_at text,
    made_at         timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS student_conversations (
    id         bigserial PRIMARY KEY,
    student_id text NOT NULL REFERENCES student_profiles (id) ON DELETE CASCADE,
    state      jsonb NOT NULL DEFAULT '{}',
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS student_turns (
    id              bigserial PRIMARY KEY,
    conversation_id bigint NOT NULL REFERENCES student_conversations (id) ON DELETE CASCADE,
    role            text NOT NULL CHECK (role IN ('student', 'professor')),
    text            text NOT NULL,
    meta            jsonb NOT NULL DEFAULT '{}',
    created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS student_turns_conversation_idx ON student_turns (conversation_id, id);
