-- Option-aligned prerequisite diagnoses for generated MCQs.
ALTER TABLE kg_answer_grading ADD COLUMN IF NOT EXISTS signals text[];
