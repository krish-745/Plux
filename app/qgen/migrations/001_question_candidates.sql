-- Generated questions and their verdicts (plan §2, decision 4 still open: this sits beside the KB's planned
-- `questions` table until the tech lead and the KB plan agree where items live). Idempotent.
-- Pipeline items stop at `verified`; a person moves them to `reviewed`; two reports or a person move them to `retired`.
CREATE TABLE IF NOT EXISTS question_candidates (
    id              text PRIMARY KEY,              -- qg_ + hash of type, stem, options, key
    skill           text NOT NULL,                 -- the primary leaf skill (`tests`)
    band            text NOT NULL CHECK (band IN ('easy', 'medium', 'hard')),
    type            text NOT NULL,
    lane            text NOT NULL CHECK (lane IN ('bank', 'live', 'reskin')),
    status          text NOT NULL CHECK (status IN ('candidate', 'verified', 'reviewed', 'retired', 'rejected')),
    stage           text,                          -- where a rejected candidate stopped: checks, solver, judge, repair
    item            jsonb,                         -- options already in the code-shuffled order the student sees
    reasons         jsonb NOT NULL DEFAULT '[]',
    verdicts        jsonb NOT NULL DEFAULT '{}',   -- every checklist vote, splits, escalations
    solver          jsonb NOT NULL DEFAULT '{}',   -- every blind solve, with the option order it saw
    checked_answer  jsonb,                         -- the solver's agreeing answer
    provenance      jsonb NOT NULL DEFAULT '{}',   -- tests, derived_from, from_source, model, prompt_version, pack
    usage           jsonb NOT NULL DEFAULT '{}',   -- calls, tokens, reasoning tokens, cost
    difficulty      double precision NOT NULL,     -- 0..1, the engine's scale (logit = Elo); starts from the band
    answers         integer NOT NULL DEFAULT 0,
    reports         integer NOT NULL DEFAULT 0,
    created_at      text NOT NULL
);
CREATE INDEX IF NOT EXISTS question_candidates_pick ON question_candidates (skill, status, band);

CREATE TABLE IF NOT EXISTS question_seen (           -- what a student has been shown, so the pool never repeats
    student_id  text NOT NULL,
    item_id     text NOT NULL,
    correct     integer,                             -- null until answered
    at          text NOT NULL,
    PRIMARY KEY (student_id, item_id)
);

CREATE TABLE IF NOT EXISTS question_events (         -- fallbacks, refills and reports, one row each
    at      text NOT NULL,
    kind    text NOT NULL,
    detail  jsonb NOT NULL DEFAULT '{}'
);
