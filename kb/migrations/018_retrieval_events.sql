-- 04d section 2 fallbacks (04h section 5). A hash of the question, never the text.
CREATE TABLE IF NOT EXISTS retrieval_events (
  id bigserial PRIMARY KEY, turn_id bigint, query_sha text, graphs text[], reason text, ms jsonb,
  at timestamptz DEFAULT now());
