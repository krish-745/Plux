-- The Professor's memory of a student, Claude-style (agreed 2026-11-14): one durable fact per row, with a type, a
-- short name and a one-line description that go into every turn's memory index, and a body read only when needed.
-- The student can see, edit and delete every row. No names, roll numbers, grades or contact details (checked in code,
-- professor/memory.py). Re-runnable.

CREATE TABLE IF NOT EXISTS student_memories (
    id             bigserial PRIMARY KEY,
    student_id     text NOT NULL REFERENCES student_profiles (id) ON DELETE CASCADE,
    type           text NOT NULL CHECK (type IN ('about', 'learning', 'goals', 'pointers')),
    name           text NOT NULL,                     -- short-kebab-case, unique per student
    description    text NOT NULL,                     -- one line, shown in the index every turn
    body           text NOT NULL,                     -- the fact in full, read when relevant
    source         text NOT NULL DEFAULT 'professor' CHECK (source IN ('professor', 'student')),
    source_turn_id bigint,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now(),
    UNIQUE (student_id, name)
);

-- The running summary of turns that have left the recent window (compaction, like a long Claude session).
ALTER TABLE student_conversations ADD COLUMN IF NOT EXISTS summary text NOT NULL DEFAULT '';
ALTER TABLE student_conversations ADD COLUMN IF NOT EXISTS summary_upto bigint NOT NULL DEFAULT 0;  -- last turn id folded in
