<task role="solver">
Solve each item below yourself, using only the chunks in `<context>`. You are not told the answer.
Work it out step by step in `work` (keep it short), then give your answer:
- Options (`mcq_single` / `mcq_multi` / True-False): put the letter(s) you choose in `choice` (one letter for single-answer items, e.g. `["B"]`; multiple letters for `mcq_multi`, e.g. `["A", "C"]`).
- Numeric: put the number in `value` and the unit in `unit`.
- Set `answerable` to `false` if the chunks do not give enough information to answer, or if more than one option is correct for a single-answer item; still give your best answer.

Return JSON matching `schema/solve.schema.json` (for a single item) or `{"solves": [{"item_id": "...", ...}]}` (for a batch).

<items>
{items}
</items>
</task>
