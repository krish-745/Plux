-- Generated questions (bank/SPEC.md, T034 B.7): code writes the stem and computes the key, so they have no source
-- document. kg_answer_grading holds what auto-grading needs beyond the answer: the accepted tolerance for a numeric
-- answer, the reason each wrong mcq option is wrong, and the data source an estimation item cites (CC BY attribution).
ALTER TABLE kg_questions DROP CONSTRAINT IF EXISTS kg_questions_source_check;
ALTER TABLE kg_questions ADD CONSTRAINT kg_questions_source_check
    CHECK (source IN ('pyq', 'tutorial', 'assignment', 'derived', 'generated'));

CREATE TABLE IF NOT EXISTS kg_answer_grading (
    question_id         text PRIMARY KEY REFERENCES kg_questions(id) ON DELETE CASCADE,
    tolerance           real,     -- numeric: accepted absolute error
    log_tolerance       real,     -- estimation: accepted |log10(guess) - log10(answer)|
    distractor_reasons  text[],   -- mcq: one per option, empty for the key
    checked_by          text NOT NULL,  -- how code cross-checked the key
    source              jsonb     -- estimation: {dataset, indicator, country, year, value, licence, attribution, url}
);
