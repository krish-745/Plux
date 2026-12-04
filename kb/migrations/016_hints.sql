-- Hints (PRD v2 R-034, 03d §2): rung 1 a nudge, rung 2 a worked step; rung 3 "just show me" is kg_answers.solution.
-- Written per question from the text seed (kg/hints/); a question with none has no row.
CREATE TABLE IF NOT EXISTS kg_hints (
    question_id  text PRIMARY KEY REFERENCES kg_questions(id) ON DELETE CASCADE,
    nudge        text NOT NULL,
    step         text NOT NULL
);
