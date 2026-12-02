-- Student-contributed questions (T076, R-210, R-241, DAT-07). A student shares a question they wrote; code checks it, an
-- admin reviews it, and only then is it written into the bank. Until then it lives only in bank_submissions, because the
-- picker (kb.retrieve.questions_for) serves any kg_questions row that has a 'tests' edge and has no status filter.
-- The author is in a second table the review tool never reads; the picker passes bank/intake.authored_ids() to
-- questions_for's `exclude`. A published item is kg_nodes.origin 'student' / kg_questions.source 'student', trust
-- 'proposed' (practice, never proof: no model checks run on student text). A seed reset removes them; seed export skips
-- them. Re-runnable, like every migration.

ALTER TABLE kg_nodes DROP CONSTRAINT IF EXISTS kg_nodes_origin_check;
ALTER TABLE kg_nodes ADD CONSTRAINT kg_nodes_origin_check CHECK (origin IN ('internal', 'external', 'upload', 'student'));

ALTER TABLE kg_questions DROP CONSTRAINT IF EXISTS kg_questions_source_check;
ALTER TABLE kg_questions ADD CONSTRAINT kg_questions_source_check
    CHECK (source IN ('pyq', 'tutorial', 'assignment', 'derived', 'generated', 'student'));

CREATE TABLE IF NOT EXISTS bank_submissions (
    id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    graph             text NOT NULL,                     -- the student's graph: cs, me, econ, founder, design
    format            text NOT NULL CHECK (format IN ('mcq', 'numeric')),  -- the only two code can grade
    question_text     text NOT NULL,
    options           text[],                            -- mcq only, four
    answer            text NOT NULL,                     -- mcq: A to D; numeric: the number as text
    solution          text,
    tolerance         real,                              -- numeric only: accepted absolute error
    suggested_skills  text[] NOT NULL DEFAULT '{}',      -- up to 3, from word match (never a model)
    skill_id          text,                              -- the admin's choice, set on approval
    difficulty        int CHECK (difficulty BETWEEN 1 AND 10),  -- the admin's choice
    status            text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'retired')),
    checks            jsonb NOT NULL DEFAULT '{}',       -- result of each automatic check, with the nearest bank questions
    reject_reason     text,
    question_id       text UNIQUE,                       -- the published kg_questions id, set on approval
    created_at        timestamptz NOT NULL DEFAULT now(),
    reviewed_at       timestamptz
);
CREATE INDEX IF NOT EXISTS bank_submissions_status_idx ON bank_submissions (status, graph);

-- Private. No foreign key to a student: students live in the app's own database. Only bank/intake.authored_ids reads it.
CREATE TABLE IF NOT EXISTS bank_submission_authors (
    submission_id  uuid PRIMARY KEY REFERENCES bank_submissions(id) ON DELETE CASCADE,
    student_id     text NOT NULL
);
CREATE INDEX IF NOT EXISTS bank_submission_authors_student_idx ON bank_submission_authors (student_id);
